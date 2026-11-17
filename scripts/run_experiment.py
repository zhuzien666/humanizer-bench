"""Run a JSON-configured experiment through the Python API, saving its evidence.

Example: .venv/bin/python scripts/run_experiment.py --config scripts/configs/p0.json
Paths are resolved from the repository, independently of the caller's directory.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
from importlib.metadata import PackageNotFoundError, version
import inspect
import json
from pathlib import Path
import platform
import random
import subprocess
import sys
import time
import traceback


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench.attacks import (  # noqa: E402
    BackTranslationAttack, NoiseAttack, SentenceMergeAttack,
)
from humanizer_bench.datasets import NonNativeDataset, load_hf_dataset  # noqa: E402
from humanizer_bench.detectors import HeuristicDetector, PerplexityDetector  # noqa: E402
from humanizer_bench.detectors.base import BaseDetector  # noqa: E402
from humanizer_bench.metrics import abstention_rate, false_positive_rate  # noqa: E402
from humanizer_bench.runner import run_matrix  # noqa: E402


def _resolve_spec(spec, factories, seed=None):
    if set(spec) - {"name", "params"}:
        raise ValueError(f"Unknown component options: {spec}")
    factory = factories[spec["name"]]
    params = dict(spec.get("params", {}))
    if spec["name"] == "hf-mixed":
        params.setdefault("human_dataset", "fancyzhx/ag_news")
    signature = inspect.signature(factory)
    if seed is not None and "seed" in signature.parameters:
        params.setdefault("seed", seed)
    bound = signature.bind(**params)
    bound.apply_defaults()
    return {"name": spec["name"], "params": dict(bound.arguments)}, factory


def _resolve_config(config):
    defaults = dict(seed=0, threshold=0.5, with_ci=False, n_bootstrap=1000, ci_seed=0)
    if set(config) - (set(defaults) | {"dataset", "detectors", "attacks"}):
        raise ValueError("Unknown experiment options")
    effective = defaults | config
    if not 0 <= effective["threshold"] <= 1:
        raise ValueError("threshold must be in [0, 1]")
    if not isinstance(effective["seed"], int):
        raise ValueError("seed must be an integer")
    if effective["with_ci"] and effective["n_bootstrap"] <= 0:
        raise ValueError("n_bootstrap must be positive")
    factories = {
        "dataset": {"hf-mixed": load_hf_dataset, "nonnative": NonNativeDataset},
        "detectors": {"heuristic": HeuristicDetector, "perplexity": PerplexityDetector},
        "attacks": {
            "sentence_merge": SentenceMergeAttack,
            "noise": NoiseAttack,
            "back_translation": BackTranslationAttack,
        },
    }
    components = {}
    for kind, choices in factories.items():
        specs = [effective[kind]] if kind == "dataset" else effective[kind]
        if not specs:
            raise ValueError(f"{kind} must not be empty")
        resolved = [_resolve_spec(spec, choices, effective["seed"]) for spec in specs]
        effective[kind] = resolved[0][0] if kind == "dataset" else [s for s, _ in resolved]
        components[kind] = [factory(**spec["params"]) for spec, factory in resolved]
    return effective, components


def _git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def _provenance():
    versions = {}
    for package in ("torch", "transformers", "datasets", "huggingface-hub", "tokenizers"):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = None
    core = hashlib.sha256()
    for path in sorted((ROOT / "humanizer_bench").rglob("*.py")):
        core.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + path.read_bytes())
    return {
        "git_commit": _git("rev-parse", "HEAD"),
        "git_branch": _git("branch", "--show-current"),
        "git_status": _git("status", "--porcelain"),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "core_sha256": core.hexdigest(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "versions": versions,
    }


class _RecordedDetector(BaseDetector):
    """Observe scores from the existing loop without changing its decisions."""

    def __init__(self, detector):
        self.detector = detector
        self.name = detector.name
        self.scores = []

    def score(self, text):
        score = self.detector.score(text)
        self.scores.append(score)
        return score


def _corpus_info(examples):
    digest = hashlib.sha256()
    for example in examples:
        row = json.dumps(asdict(example), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest.update((row + "\n").encode("utf-8"))
    return {
        "n": len(examples),
        "counts_by_label": dict(Counter(str(e.label) for e in examples)),
        "counts_by_source": dict(Counter(e.source for e in examples)),
        "sha256": digest.hexdigest(),
        "hash_format": "UTF-8 JSONL of Example fields, sorted keys, compact separators, ensure_ascii=false",
    }


def _model_info(components):
    models = []
    for detector in components.get("detectors", []):
        if isinstance(detector, PerplexityDetector):
            entry = {"component": detector.name, "model_id": detector.model_name}
            if detector._model is not None:
                model = detector._model
                entry.update(
                    revision=getattr(model.config, "_commit_hash", None),
                    device=str(model.device), dtype=str(model.dtype),
                    max_input_tokens=512,
                    torch_num_threads=detector._torch.get_num_threads(),
                )
            models.append(entry)
    for attack in components.get("attacks", []):
        if isinstance(attack, BackTranslationAttack):
            for lang, loaded in ((f"en-{attack.pivot}", attack._forward),
                                 (f"{attack.pivot}-en", attack._backward)):
                models.append({
                    "component": attack.name, "model_id": f"Helsinki-NLP/opus-mt-{lang}",
                    "revision": getattr(loaded[1].config, "_commit_hash", None) if loaded else None,
                })
    return models


def _write(path, record):
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def run_experiment(config, *, results_dir=ROOT / "results"):
    started = datetime.now(timezone.utc)
    clock = time.perf_counter()
    parts = [config["dataset"]["name"]]
    parts.extend("+".join(s["name"] for s in config[k]) for k in ("detectors", "attacks"))
    if any(not part or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789_-+" for c in part)
           for part in parts):
        raise ValueError("Component names cannot form a safe result filename")
    output = Path(results_dir) / ("_".join(parts) + started.strftime("_%Y%m%d-%H%M.json"))
    output.parent.mkdir(parents=True, exist_ok=True)
    provenance = _provenance()
    # Refuse a same-minute collision before doing any experiment work.
    with output.open("x"):
        pass
    record = {
        "schema_version": 1, "status": "running",
        "started_at_utc": started.isoformat().replace("+00:00", "Z"),
        "config": config, "provenance": provenance,
        "protocol": {
            "sampling": "first nonblank rows in split order; no shuffle; AI corpus then human corpus for hf-mixed",
            "labels": {"0": "human", "1": "AI"},
            "decision_rule": "score > threshold",
            "abstention": "score == 0.5; stays in metric denominators",
            "attack_scope": "AI rows only; each attack starts from clean text and is shared across detectors",
            "confidence_intervals": "95% percentile bootstrap; paired bootstrap for clean-minus-attacked drop",
            "scope": "P0 infrastructure gate; corpus genre and length confounds are unassessed until P1",
        },
        "corpus": None, "models": [], "results": [],
    }
    _write(output, record)
    components = {}
    try:
        effective, components = _resolve_config(config)
        record["config"] = effective
        random.seed(effective["seed"])
        print("Loading corpus", flush=True)
        examples = list(components["dataset"][0])
        record["corpus"] = _corpus_info(examples)
        if not examples:
            raise ValueError("Corpus is empty")
        limit = effective["dataset"]["params"]["limit"]
        if effective["dataset"]["name"] == "hf-mixed" and limit is not None:
            if any(record["corpus"]["counts_by_label"].get(label, 0) != limit for label in ("0", "1")):
                raise ValueError(f"Expected {limit} examples per class; got {record['corpus']['counts_by_label']}")
        recorded = [_RecordedDetector(d) for d in components["detectors"]]
        n = len(examples)
        print(f"Evaluating {n} texts across {len(recorded)} detectors and {len(components['attacks'])} attacks", flush=True)
        matrix = run_matrix(
            recorded, components["attacks"], dataset=examples,
            **{key: effective[key] for key in ("threshold", "with_ci", "n_bootstrap", "ci_seed")},
        )
        labels = [e.label for e in examples]
        for index, detector in enumerate(recorded):
            if len(detector.scores) != n * (1 + len(components["attacks"])):
                raise ValueError("Unexpected run_matrix score order or count")
            for attack_index in range(len(components["attacks"])):
                result = matrix[index * len(components["attacks"]) + attack_index].as_dict()
                scores = detector.scores[n * (attack_index + 1):n * (attack_index + 2)]
                result["abstention_attacked"] = abstention_rate(scores)
                result["fpr_attacked"] = false_positive_rate(
                    labels, [int(s > effective["threshold"]) for s in scores]
                )
                record["results"].append(result)
        record["status"] = "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {
            "type": type(error).__name__, "message": str(error),
            "traceback": traceback.format_exc(),
        }
        raise
    finally:
        record["models"] = _model_info(components)
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        _write(output, record)
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="JSON experiment configuration")
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    run_experiment(json.loads(config_path.read_text()))
