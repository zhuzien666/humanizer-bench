"""Generate a score-blind development-only quality sample before P3."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import re
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench.datasets import SavedCorpusDataset  # noqa: E402
from scripts.run_experiment import _corpus_info, _model_info, _provenance, _resolve_config, _write  # noqa: E402


def _select_quality_rows(examples, *, per_quartile, seed, exclude=()):
    """Sample AI rows within fixed full-development length strata."""
    if type(per_quartile) is not int or per_quartile <= 0:
        raise ValueError("per_quartile must be a positive integer")
    candidates = sorted((i for i, e in enumerate(examples) if e.label == 1),
                        key=lambda i: (len(examples[i].text.split()), i))
    excluded, rng, selected = set(exclude), random.Random(seed), []
    for q in range(4):
        pool = [i for i in candidates[len(candidates)*q//4:len(candidates)*(q+1)//4]
                if i not in excluded]
        if len(pool) < per_quartile:
            raise ValueError(f"Quality quartile {q} has only {len(pool)} eligible rows")
        selected.extend(rng.sample(pool, per_quartile))
    return sorted(selected)


def pilot(config_path, *, results_dir=ROOT / "results", seed=29,
          selection_spec=None, run_label=None):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    if run_label is not None and not re.fullmatch(r"[a-z0-9-]+", run_label):
        raise ValueError("Invalid pilot run label")
    stem = "quality-pilot" + (f"-{run_label}" if run_label else "")
    output = Path(results_dir) / started.strftime(f"hf-matched_none_{stem}_%Y%m%d-%H%M.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    record = {"status": "running", "started_at_utc": started.isoformat().replace("+00:00", "Z"),
              "provenance": {}, "config": {}, "results": [],
              "scope": "Attack quality only: no detector is scored and no detector outcome selects attack settings."}
    attacks, row_count, archive = [], 0, output.with_suffix(".rewrites.jsonl")
    try:
        record["provenance"] = _provenance()
        record["provenance"]["script_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        path = Path(config_path)
        path = path if path.is_absolute() else ROOT / path
        config = json.loads(path.read_text())
        effective, components = _resolve_config(config)
        attacks = components["attacks"]
        import torch
        torch.set_num_threads(4)
        random.seed(effective["seed"])
        torch.manual_seed(effective["seed"])
        p2_path = ROOT / "results/hf-matched_fast_detect_gpt_clean_20261117-2155.json"
        p2 = json.loads(p2_path.read_text())
        assert p2["status"] == "completed" and p2["gate"]["gate_passed"]
        dev_manifest_path = p2_path.parent / p2["development_corpus"]["path"]
        assert hashlib.sha256(dev_manifest_path.read_bytes()).hexdigest() == p2["development_corpus"]["sha256"]
        dev = json.loads(dev_manifest_path.read_text())
        corpus_path = dev_manifest_path.parent / dev["corpus_artifact"]["path"]
        examples = list(SavedCorpusDataset(str(corpus_path), dev["corpus_artifact"]["sha256"]))
        selection_description = "eight AI rows per sorted whitespace-length quartile, then original row order"
        if selection_spec is None:
            selected = _select_quality_rows(examples, per_quartile=8, seed=seed)
        else:
            manifest_path = ROOT / selection_spec["path"]
            raw = manifest_path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != selection_spec["sha256"]:
                raise ValueError("Quality selection manifest hash mismatch")
            selection = json.loads(raw)
            if selection["quality_dataset"]["sha256"] != dev["corpus_artifact"]["sha256"]:
                raise ValueError("Quality selection dataset differs from development source")
            group = selection["groups"][selection_spec["group"]]
            selected, seed = group["row_ids"], group["seed"]
            if (not selected or selected != sorted(set(selected))
                    or any(type(i) is not int or i < 0 or i >= len(examples)
                           or examples[i].label != 1 for i in selected)):
                raise ValueError("Invalid quality selection row IDs")
            selection_description = group["selection"]
        record["config"] = {"evaluation_config": effective, "evaluation_config_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                            "quality_dataset": {"path": str(corpus_path), "sha256": dev["corpus_artifact"]["sha256"]},
                            "split": "independent P2 development AI class only", "seed": seed, "threshold": 0.5,
                            "selection": selection_description, "selection_artifact": selection_spec,
                            "selected_development_row_ids": selected,
                            "torch_num_threads": 4, "generation_seed": effective["seed"],
                            "detectors_evaluated": []}
        record["corpus"] = _corpus_info([examples[i] for i in selected])
        _write(output, record)
        with archive.open("x", encoding="utf-8", buffering=1) as handle:
            for a, attack in enumerate(attacks):
                changed = 0
                for position, i in enumerate(selected):
                    ex = examples[i]
                    print(f"Quality pilot {attack.name}: {position+1}/{len(selected)}", flush=True)
                    transformed = attack(ex.text)
                    if not isinstance(transformed, str) or not transformed.strip():
                        raise ValueError(f"Empty or invalid pilot output: {attack.name}, development row {i}")
                    changed += transformed != ex.text
                    row = {"row_id": i, "pilot_position": position, "attack": attack.name, "attack_index": a,
                           "label": ex.label, "source": ex.source, "clean_text": ex.text, "text": transformed,
                           "clean_sha256": hashlib.sha256(ex.text.encode()).hexdigest(),
                           "text_sha256": hashlib.sha256(transformed.encode()).hexdigest(),
                           "details": getattr(attack, "last_details", None)}
                    handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
                    row_count += 1
                record["results"].append({"attack": attack.name, "n": len(selected), "changed": changed, "changed_fraction": changed/len(selected)})
        record["status"] = "completed_pending_quality_review"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc(),
                           "attack_details": [getattr(a, "last_details", None) for a in attacks]}
        raise
    finally:
        if archive.exists():
            record["rewrite_artifact"] = {"path": archive.name, "row_count": row_count,
                                          "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                                          "complete": record["status"] == "completed_pending_quality_review"}
        record["models"] = _model_info({"attacks": attacks})
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        _write(output, record)
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "scripts/configs/p3.json")
    args = parser.parse_args()
    pilot(args.config)
