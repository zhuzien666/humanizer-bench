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
import math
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
    BackTranslationAttack, ContextualSynonymAttack, MlxInstructParaphraseAttack, NoiseAttack, SentenceMergeAttack, Seq2SeqParaphraseAttack, WordNetSynonymAttack,
)
from humanizer_bench.attacks.base import BaseAttack  # noqa: E402
from humanizer_bench._jsonl import iter_jsonl  # noqa: E402
from humanizer_bench.datasets import NonNativeDataset, SavedCorpusDataset, load_hf_dataset  # noqa: E402
from humanizer_bench.detectors import FastDetectGPTDetector, HeuristicDetector, PerplexityDetector  # noqa: E402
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
    if factory is SavedCorpusDataset and "path" in params:
        params["path"] = str((ROOT / Path(params["path"])).resolve())
    if spec["name"] == "synonym" and "wordnet_path" in params:
        params["wordnet_path"] = str((ROOT / Path(params["wordnet_path"])).resolve())
    if spec["name"] == "contextual_synonym":
        for key in ("wordnet_path", "tagger_path"):
            if key in params:
                params[key] = str((ROOT / Path(params[key])).resolve())
    signature = inspect.signature(factory)
    if seed is not None and "seed" in signature.parameters:
        params.setdefault("seed", seed)
    bound = signature.bind(**params)
    bound.apply_defaults()
    return {"name": spec["name"], "params": dict(bound.arguments)}, factory


def _resolve_config(config, component_factories=None):
    defaults = dict(seed=0, threshold=0.5, with_ci=False, n_bootstrap=1000, ci_seed=0)
    if set(config) - (set(defaults) | {"dataset", "detectors", "attacks", "reuse_rewrites_from"}):
        raise ValueError("Unknown experiment options")
    effective = defaults | config
    if "reuse_rewrites_from" in effective:
        reuse = effective["reuse_rewrites_from"]
        if not isinstance(reuse, dict) or set(reuse) != {"path", "sha256"}:
            raise ValueError("Cached rewrite input requires path and sha256")
        effective["reuse_rewrites_from"] = {**reuse, "path": str((ROOT / Path(reuse["path"])).resolve())}
    if not 0 <= effective["threshold"] <= 1:
        raise ValueError("threshold must be in [0, 1]")
    if not isinstance(effective["seed"], int):
        raise ValueError("seed must be an integer")
    if effective["with_ci"] and effective["n_bootstrap"] <= 0:
        raise ValueError("n_bootstrap must be positive")
    factories = {
        "dataset": {"hf-mixed": load_hf_dataset, "nonnative": NonNativeDataset, "hf-matched": SavedCorpusDataset,
                    "raid-source-paired": SavedCorpusDataset},
        "detectors": {"heuristic": HeuristicDetector, "perplexity": PerplexityDetector, "fast_detect_gpt": FastDetectGPTDetector},
        "attacks": {
            "sentence_merge": SentenceMergeAttack,
            "noise": NoiseAttack,
            "back_translation": BackTranslationAttack,
            "synonym": WordNetSynonymAttack,
            "contextual_synonym": ContextualSynonymAttack,
            "paraphrase": Seq2SeqParaphraseAttack,
            "instruct_paraphrase": MlxInstructParaphraseAttack,
        },
    }
    for kind, additions in (component_factories or {}).items():
        if kind not in factories:
            raise ValueError(f"Unknown component kind: {kind}")
        if not all(callable(factory) for factory in additions.values()):
            raise ValueError("Component factories must be callable")
        factories[kind].update(additions)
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
    for package in ("torch", "transformers", "datasets", "huggingface-hub", "tokenizers", "nltk", "mlx", "mlx-lm", "mlx-metal"):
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


class _ScoreArtifact:
    """Flush JSONL rows so failed runs retain completed scores or rewrites."""

    def __init__(self, path):
        self.path = path
        self.handle = path.open("x", encoding="utf-8", buffering=1, newline="\n")
        self.digest = hashlib.sha256()
        self.row_count = 0
        self.expected_rows = None

    def write(self, row):
        line = json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"
        self.handle.write(line)
        self.digest.update(line.encode("utf-8"))
        self.row_count += 1

    def manifest(self, completed=False):
        return {
            "schema_version": 1, "path": self.path.name,
            "row_count": self.row_count, "expected_rows": self.expected_rows,
            "complete": completed and self.row_count == self.expected_rows,
            "sha256": self.digest.hexdigest(),
        }


class _RecordedDetector(BaseDetector):
    """Observe the loop's clean pass, then one pass per attack, in row order."""

    def __init__(self, detector, index, examples, attacks, threshold, artifact):
        self.detector = detector
        self.name = detector.name
        self.index = index
        self.examples = examples
        self.attacks = attacks
        self.threshold = threshold
        self.artifact = artifact
        self.scores = []

    def score(self, text):
        condition_index, row_id = divmod(len(self.scores), len(self.examples))
        if condition_index > len(self.attacks):
            raise ValueError("Unexpected run_matrix scoring pass")
        example = self.examples[row_id]
        attack_index = condition_index - 1 if condition_index else None
        if (attack_index is None or example.label == 0) and text != example.text:
            raise ValueError("Unexpected run_matrix clean/human text order")
        score = float(self.detector.score(text))
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Detector score must be finite and in [0, 1]")
        row = {
            "row_id": row_id, "label": example.label, "source": example.source,
            "detector": self.name, "detector_index": self.index,
            "condition": "clean" if attack_index is None else self.attacks[attack_index].name,
            "attack_index": attack_index, "score": score,
            "prediction": int(score > self.threshold), "abstained": score == 0.5,
            "text": text, "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        }
        details = getattr(self.detector, "last_details", None)
        if details is not None:
            row["details"] = details
        self.artifact.write(row)
        self.scores.append(score)
        return score


class _RecordedAttack(BaseAttack):
    """Archive each completed transformation before any detector is scored."""

    def __init__(self, attack, index, examples, artifact, cache=None):
        self.attack = attack
        self.name = attack.name
        self.index = index
        self.ai_examples = [(i, e) for i, e in enumerate(examples) if e.label == 1]
        self.artifact = artifact
        self.position = 0
        self.cache = cache
        self.failure_details = None

    def transform(self, text):
        if self.position >= len(self.ai_examples):
            raise ValueError("Unexpected run_matrix attack count")
        row_id, example = self.ai_examples[self.position]
        if text != example.text:
            raise ValueError("Unexpected run_matrix attack text order")
        if self.cache is not None:
            saved = self.cache[self.index, row_id]
            transformed, details = saved["text"], saved.get("details")
        else:
            try:
                transformed = self.attack(text)
            except BaseException:
                self.failure_details = {
                    "row_id": row_id, "attack_index": self.index, "attack": self.name,
                    "details": getattr(self.attack, "last_details", None),
                }
                raise
            details = getattr(self.attack, "last_details", None)
        if not isinstance(transformed, str):
            raise ValueError("Attack must return a string")
        row = {
            "row_id": row_id, "attack_index": self.index, "attack": self.name,
            "label": example.label, "source": example.source,
            "clean_text": text, "clean_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "text": transformed, "text_sha256": hashlib.sha256(transformed.encode("utf-8")).hexdigest(),
        }
        if details is not None:
            row["details"] = details
        self.artifact.write(row)
        self.position += 1
        return transformed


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


def _load_rewrite_cache(spec, config, corpus, examples):
    """Accept only a complete, hash-verified archive for byte-identical inputs."""
    def check(condition, message):
        if not condition:
            raise ValueError(f"Cached rewrites: {message}")

    summary_path = Path(spec["path"])
    raw = summary_path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == spec["sha256"], "summary hash mismatch")
    source = json.loads(raw)
    check(source["config"]["attacks"] == config["attacks"], "attack parameters differ")
    check(source["corpus"]["sha256"] == corpus["sha256"], "corpus hash differs")
    artifact = source["rewrite_artifact"]
    check(artifact["complete"] is True and artifact["schema_version"] == 1, "archive is incomplete or unsupported")
    archive_path = summary_path.parent / artifact["path"]
    raw = archive_path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == artifact["sha256"], "archive hash mismatch")
    expected = {(a, i) for a in range(len(config["attacks"])) for i, e in enumerate(examples) if e.label == 1}
    rows = list(iter_jsonl(raw))
    check(len(rows) == artifact["row_count"] == artifact["expected_rows"] == len(expected), "archive row count mismatch")
    cached = {}
    for row in rows:
        a, i = row["attack_index"], row["row_id"]
        key = a, i
        check(type(a) is int and type(i) is int and key in expected and key not in cached, "duplicate or invalid row identity")
        example = examples[i]
        check(row["attack"] == config["attacks"][a]["name"], "attack name differs")
        check((row["label"], row["source"], row["clean_text"]) == (example.label, example.source, example.text), "source identity differs")
        check(row["clean_sha256"] == hashlib.sha256(example.text.encode("utf-8")).hexdigest(), "clean-text hash differs")
        check(isinstance(row["text"], str) and row["text_sha256"] == hashlib.sha256(row["text"].encode("utf-8")).hexdigest(), "rewritten-text hash differs")
        cached[key] = row
    check(set(cached) == expected, "missing rewrite rows")
    return cached, {
        "source_summary": {**spec, "status": source["status"], "provenance": source["provenance"]},
        "source_rewrite_artifact": {**artifact, "path": str(archive_path.resolve())},
        "source_models": source.get("models", []),
        "scope": "complete original rewrites replayed without loading or executing current attack models",
    }


def _model_info(components):
    models = []
    for detector in components.get("detectors", []):
        metadata = getattr(detector, "model_metadata", None)
        if callable(metadata) and not isinstance(detector, (PerplexityDetector, FastDetectGPTDetector)):
            models.append({"component": detector.name, **metadata()})
        if isinstance(detector, PerplexityDetector):
            requested = getattr(detector, "revision", None)
            entry = {"component": detector.name, "model_id": detector.model_name,
                     "requested_revision": requested, "revision": requested}
            if detector._model is not None:
                model = detector._model
                entry.update(
                    revision=getattr(model.config, "_commit_hash", None) or requested,
                    resolved_revision=getattr(model.config, "_commit_hash", None),
                    device=str(model.device), dtype=str(model.dtype),
                    max_input_tokens=512,
                    torch_num_threads=detector._torch.get_num_threads(),
                )
            models.append(entry)
        if isinstance(detector, FastDetectGPTDetector):
            entry = {
                "component": detector.name, "model_id": detector.model_name,
                "revision": detector.revision, "sampling_model_id": detector.model_name,
                "sampling_model_revision": detector.revision,
                "max_input_tokens": detector.max_length, "minimum_english_words": 5,
                "criterion_threshold": detector.criterion_threshold,
                "precision_audit": detector.precision_audit,
                "conditional_moments_dtype": "torch.float64",
                "score_mapping": "uncalibrated sigmoid(raw_discrepancy - criterion_threshold); valid ties nudged away from reserved 0.5",
            }
            if detector._model is not None:
                model = detector._model
                entry.update(
                    resolved_revision=getattr(model.config, "_commit_hash", None),
                    device=str(model.device), dtype=str(model.dtype),
                    torch_num_threads=detector._torch.get_num_threads(),
                )
            models.append(entry)
    for index, attack in enumerate(components.get("attacks", [])):
        if isinstance(attack, MlxInstructParaphraseAttack):
            models.append({"component": attack.name, "attack_index": index,
                           "role": "single-candidate local instruction-model paraphraser", **attack.model_metadata()})
        if isinstance(attack, Seq2SeqParaphraseAttack):
            models.append({"component": attack.name, "attack_index": index,
                           "role": "dedicated local seq2seq paraphraser", **attack.model_metadata()})
        if isinstance(attack, ContextualSynonymAttack):
            entry = {
                "component": attack.name, "attack_index": index,
                "role": "independent masked-LM lexical candidate scorer",
                "model_id": attack.model_name, "revision": attack.revision,
                "loaded_in_current_run": attack._model is not None,
                "requested_model_dtype": "float32", "max_context_tokens": attack.max_context_tokens,
                "context_words_each_side": attack.context_words,
                "resources": {"wordnet_path": attack.wordnet_path, "wordnet_sha256": attack.wordnet_sha256,
                              "tagger_path": attack.tagger_path, "tagger_sha256": attack.tagger_sha256},
            }
            if attack._model is not None:
                entry.update(
                    resolved_revision=getattr(attack._model.config, "_commit_hash", None),
                    device=str(attack._model.device), dtype=str(attack._model.dtype),
                    torch_num_threads=attack._torch.get_num_threads(),
                )
            models.append(entry)
        if isinstance(attack, BackTranslationAttack):
            for model_name, requested, loaded in (
                (attack.forward_model_name, attack.forward_revision, attack._forward),
                (attack.backward_model_name, attack.backward_revision, attack._backward),
            ):
                resolved = getattr(getattr(loaded[1], "config", None), "_commit_hash", None) if loaded else None
                overrides = {"max_length": attack.max_length, "num_beams": attack.num_beams, "do_sample": False}
                generation = getattr(loaded[1], "generation_config", None) if loaded else None
                inherited = generation.to_dict() if hasattr(generation, "to_dict") else {}
                entry = {
                    "component": attack.name, "model_id": model_name,
                    "attack_index": index, "revision": resolved or requested,
                    "requested_revision": requested, "resolved_revision": resolved,
                    "requested_model_dtype": attack.model_dtype,
                    "loaded_in_current_run": loaded is not None, "strict_limits": attack.strict_limits,
                    "max_input_tokens": attack.max_length, "generation_overrides": overrides,
                    "effective_generation_config": inherited | overrides if loaded else None,
                }
                if loaded:
                    entry.update(device=str(loaded[1].device), dtype=str(loaded[1].dtype))
                models.append(entry)
    return models


def _write(path, record):
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def run_experiment(config, *, results_dir=ROOT / "results", component_factories=None, study_metadata=None):
    """Run through the Python API, optionally using call-local component factories.

    User-supplied components need no CLI/registry edits. Their source files and
    declared model metadata are recorded alongside JSON-compatible study context.
    """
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
        "schema_version": 2, "status": "running",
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
            "score_rows": "one row per detector, condition, and example; zero-based row_id indexes the clean corpus; indices disambiguate duplicate names",
            "rewrite_rows": "one row per AI example and attack, saved immediately after transformation; complete archives survive later scoring failure",
        },
        "corpus": None, "models": [], "results": [],
        "score_artifact": None, "rewrite_artifact": None,
    }
    if study_metadata is not None:
        record["study"] = json.loads(json.dumps(study_metadata, allow_nan=False))
    if component_factories:
        sources = {}
        for kind, factories in component_factories.items():
            sources[kind] = {}
            for name, factory in factories.items():
                source = inspect.getsourcefile(factory)
                sources[kind][name] = {"module": factory.__module__, "qualified_name": factory.__qualname__,
                                       "source_path": source,
                                       "source_sha256": hashlib.sha256(Path(source).read_bytes()).hexdigest() if source else None}
        record["component_factory_sources"] = sources
    _write(output, record)
    components = {}
    score_artifact = None
    rewrite_artifact = None
    recorded_attacks = []
    try:
        score_artifact = _ScoreArtifact(output.with_suffix(".scores.jsonl"))
        record["score_artifact"] = score_artifact.manifest()
        rewrite_artifact = _ScoreArtifact(output.with_suffix(".rewrites.jsonl"))
        record["rewrite_artifact"] = rewrite_artifact.manifest()
        effective, components = (_resolve_config(config, component_factories=component_factories)
                                 if component_factories else _resolve_config(config))
        record["config"] = effective
        saved_dataset = isinstance(components["dataset"][0], SavedCorpusDataset)
        if saved_dataset:
            if effective["dataset"]["name"] == "hf-matched":
                record["protocol"]["sampling"] = "all rows of the hash-verified local matched archive, in saved row_id order; no shuffle"
                record["protocol"]["scope"] = "fixed corpus prepared in P1; matching method and remaining confounds are recorded in the corpus preparation manifest"
            elif effective["dataset"]["name"] == "raid-source-paired":
                record["protocol"]["sampling"] = "all rows of the hash-verified local RAID source-paired archive, in saved row_id order; no shuffle"
                record["protocol"]["scope"] = "fixed RAID source-paired corpus; pairs share source title/domain context without length matching or semantic equivalence; source identities are recorded in the corpus preparation manifest"
            else:
                record["protocol"]["sampling"] = "all rows of the hash-verified supplied archive, in saved row_id order; no shuffle"
                record["protocol"]["scope"] = "supplied frozen corpus; task/generator scope is in study context and preparation manifest; no length or semantic pairing is inferred"
        random.seed(effective["seed"])
        print("Loading corpus", flush=True)
        examples = list(components["dataset"][0])
        record["corpus"] = _corpus_info(examples)
        if saved_dataset:
            record["corpus"]["input_artifact"] = dict(effective["dataset"]["params"])
        if not examples:
            raise ValueError("Corpus is empty")
        limit = effective["dataset"]["params"].get("limit")
        if effective["dataset"]["name"] == "hf-mixed" and limit is not None:
            if any(record["corpus"]["counts_by_label"].get(label, 0) != limit for label in ("0", "1")):
                raise ValueError(f"Expected {limit} examples per class; got {record['corpus']['counts_by_label']}")
        cache = None
        if "reuse_rewrites_from" in effective:
            cache, record["rewrite_reuse"] = _load_rewrite_cache(
                effective["reuse_rewrites_from"], effective, record["corpus"], examples,
            )
        n = len(examples)
        score_artifact.expected_rows = n * len(components["detectors"]) * (1 + len(components["attacks"]))
        record["score_artifact"] = score_artifact.manifest()
        rewrite_artifact.expected_rows = sum(e.label == 1 for e in examples) * len(components["attacks"])
        record["rewrite_artifact"] = rewrite_artifact.manifest()
        _write(output, record)
        recorded = [
            _RecordedDetector(d, i, examples, components["attacks"], effective["threshold"], score_artifact)
            for i, d in enumerate(components["detectors"])
        ]
        recorded_attacks = [
            _RecordedAttack(attack, i, examples, rewrite_artifact, cache=cache)
            for i, attack in enumerate(components["attacks"])
        ]
        print(f"Evaluating {n} texts across {len(recorded)} detectors and {len(components['attacks'])} attacks", flush=True)
        matrix = run_matrix(
            recorded, recorded_attacks, dataset=examples,
            **{key: effective[key] for key in ("threshold", "with_ci", "n_bootstrap", "ci_seed")},
        )
        labels = [e.label for e in examples]
        for index, detector in enumerate(recorded):
            if len(detector.scores) != n * (1 + len(components["attacks"])):
                raise ValueError("Unexpected run_matrix score order or count")
            for attack_index in range(len(components["attacks"])):
                result = matrix[index * len(components["attacks"]) + attack_index].as_dict()
                result["detector_index"] = index
                result["attack_index"] = attack_index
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
        failures = [attack.failure_details for attack in recorded_attacks if attack.failure_details is not None]
        if failures:
            record["error"]["attack_failures"] = failures
        raise
    finally:
        if score_artifact is not None:
            score_artifact.handle.close()
            record["score_artifact"] = score_artifact.manifest(record["status"] == "completed")
        if rewrite_artifact is not None:
            rewrite_artifact.handle.close()
            record["rewrite_artifact"] = rewrite_artifact.manifest(completed=True)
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
