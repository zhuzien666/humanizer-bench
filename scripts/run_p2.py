"""Preregister, calibrate once on disjoint development data, then run Gate P2."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench.datasets import SavedCorpusDataset, load_hf_dataset  # noqa: E402
from humanizer_bench.metrics import roc_auc  # noqa: E402
from scripts import analyze_p1 as audit  # noqa: E402
from scripts.prepare_matched_corpus import joint_length  # noqa: E402
from scripts.run_experiment import _corpus_info, _model_info  # noqa: E402


def _path(path):
    path = Path(path)
    return path if path.is_absolute() else ROOT / path


def _write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def _artifact(path, rows=None):
    result = {"path": path.name, "sha256": audit._hash(path)}
    if rows is not None:
        result.update(row_count=rows, expected_rows=rows, complete=True, schema_version=1)
    return result


def validate_author(protocol):
    spec = protocol["author_validation"]
    audit._require(spec["path"] and spec["sha256"], "Author conformance artifact must be frozen before inference")
    path = _path(spec["path"])
    audit._require(audit._hash(path) == spec["sha256"], "Author conformance artifact hash mismatch")
    validated = json.loads(path.read_text())
    audit._require(validated["status"] == "completed" and validated["validation_passed"], "Author conformance validation did not pass")
    audit._require(validated["detector_source_sha256"] == audit._hash(ROOT / "humanizer_bench/detectors/fast_detect_gpt.py"), "Author conformance is stale for this detector source")
    audit._require(all(validated["config"][key] == value for key, value in protocol["model"].items()), "Author conformance model settings differ from protocol")
    return validated


def choose_development(candidates, test_rows, *, needed_pairs=400, seed=0):
    _, all_pairs = audit.matched_indices([joint_length(e.text) for e in candidates], [e.label for e in candidates], seed=seed)
    test_ids = {r["candidate_row_id"] for r in test_rows}
    prefix = {i for pair in all_pairs[:len(test_rows) // 2] for i in pair}
    audit._require(prefix == test_ids, "Frozen test corpus is not the original matching-sequence prefix")
    test_hashes = {r["text_sha256"] for r in test_rows}
    selected, seen, rejected = [], set(), Counter()
    for pair in all_pairs[len(test_rows) // 2:]:
        hashes = [hashlib.sha256(candidates[i].text.encode()).hexdigest() for i in pair]
        if set(pair) & test_ids or set(hashes) & test_hashes:
            rejected["test_overlap"] += 1
        elif len(set(hashes)) != 2 or set(hashes) & seen:
            rejected["duplicate_development_text"] += 1
        else:
            selected.append(pair)
            seen.update(hashes)
            if len(selected) == needed_pairs:
                break
    audit._require(len(selected) == needed_pairs, f"Insufficient disjoint development support: {len(selected)} eligible pairs of {len(all_pairs)} joint pairs after {len(test_rows) // 2} test pairs, need {needed_pairs}")
    return selected, {"test_prefix_verified": True, "available_joint_pairs": len(all_pairs),
                      "rejected_pairs_before_selection": dict(rejected), "selected_pairs": len(selected),
                      "candidate_id_overlap": 0, "text_hash_overlap": 0, "duplicate_development_texts": 0}


def prepare_inputs(protocol, output, record):
    spec = protocol["test_manifest"]
    path = _path(spec["path"])
    audit._require(audit._hash(path) == spec["sha256"], "P1 test manifest hash mismatch")
    manifest = json.loads(path.read_text())
    audit._require(manifest["status"] == "completed", "P1 corpus preparation did not pass")
    artifact = manifest["corpus_artifact"]
    archive = path.parent / artifact["path"]
    test = list(SavedCorpusDataset(str(archive), artifact["sha256"]))
    test_rows = [json.loads(line) for line in archive.read_text().splitlines()]
    record["test_corpus"] = {"manifest_path": str(path.resolve()), "manifest_sha256": spec["sha256"], "corpus": manifest["corpus"], "corpus_artifact": artifact}
    audit._require(_corpus_info(test) == manifest["corpus"], "P1 test corpus contents changed")
    audit._require(Counter(e.label for e in test) == {0: protocol["test_pairs"], 1: protocol["test_pairs"]}, "P1 test class counts differ from protocol")
    print("Preparing independent development corpus from the original full pool", flush=True)
    candidates = list(load_hf_dataset(**manifest["config"]["candidate_loader_params"]))
    pool = _corpus_info(candidates)
    record["candidate_pool"] = pool
    audit._require(all(value == manifest["candidate_pool"][key] for key, value in pool.items()), "Full candidate pool differs from P1")
    for row in test_rows:
        example = candidates[row["candidate_row_id"]]
        audit._require((example.label, example.source, example.text) == (row["label"], row["source"], row["text"]), "Test candidate identity mismatch")
    pairs, evidence = choose_development(candidates, test_rows, needed_pairs=protocol["development_pairs"], seed=protocol["selection_seed"])
    development, dev_rows = [], []
    for pair_id, pair in enumerate(pairs):
        for candidate_id in pair:
            example = candidates[candidate_id]
            words, characters = joint_length(example.text)
            dev_rows.append({"row_id": len(dev_rows), "pair_id": pair_id, "candidate_row_id": candidate_id,
                             "label": example.label, "source": example.source, "text": example.text,
                             "text_sha256": hashlib.sha256(example.text.encode()).hexdigest(),
                             "word_count": words, "char_count": characters})
            development.append(example)
    audit._require(len({r["candidate_row_id"] for r in dev_rows}) == len(dev_rows), "Development candidates repeat")
    audit._require(len({r["text_sha256"] for r in dev_rows}) == len(dev_rows), "Development texts repeat")
    audit._require(not {r["candidate_row_id"] for r in dev_rows} & {r["candidate_row_id"] for r in test_rows}, "Development candidate overlaps test")
    audit._require(not {r["text_sha256"] for r in dev_rows} & {r["text_sha256"] for r in test_rows}, "Development text overlaps test")
    dev_archive = output.with_suffix(".development.corpus.jsonl")
    dev_archive.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in dev_rows))
    dev_manifest = output.with_suffix(".development.json")
    development_manifest = {"status": "completed", "provenance": record["provenance"], "config": protocol,
                            "candidate_pool": pool, "corpus": _corpus_info(development), "selection": evidence,
                            "corpus_artifact": _artifact(dev_archive, len(dev_rows))}
    _write(dev_manifest, development_manifest)
    record["development_corpus"] = _artifact(dev_manifest)
    return development, dev_rows, test, test_rows


def configure_runtime(protocol):
    import torch
    audit._require(protocol["runtime"]["device"] == "cpu" and protocol["runtime"]["model_dtype"] == "torch.float32" and protocol["runtime"]["statistic_dtype"] == "torch.float64", "Runtime protocol differs from implemented model/statistic precision")
    torch.set_num_threads(protocol["runtime"]["torch_num_threads"])


def new_detector(params, cutoff):
    from humanizer_bench.detectors import FastDetectGPTDetector
    return FastDetectGPTDetector(**params, criterion_threshold=cutoff)


def collect(examples, metadata, detector, path, record, field):
    rows = []
    artifact = {"path": path.name, "row_count": 0, "expected_rows": len(examples), "complete": False, "schema_version": 1}
    record[field] = artifact
    try:
        with path.open("x") as handle:
            for i, example in enumerate(examples):
                score = detector.score(example.text)
                details = dict(detector.last_details)
                raw = details["raw_discrepancy"]
                audit._require(math.isfinite(score) and 0 <= score <= 1, "Invalid detector score")
                audit._require((raw is None and score == 0.5 and details["abstention_reason"] is not None) or
                               (raw is not None and math.isfinite(raw) and score != 0.5 and details["abstention_reason"] is None), "Raw-statistic/abstention mismatch")
                if raw is not None:
                    audit._require(int(score > 0.5) == int(raw > detector.criterion_threshold), "Score mapping changed strict raw-z decision")
                row = {"row_id": i, "label": example.label, "source": example.source,
                       "detector": detector.name, "detector_index": 0, "condition": "clean", "attack_index": None,
                       "score": score, "prediction": int(score > 0.5), "abstained": score == 0.5,
                       "text": example.text, "text_sha256": hashlib.sha256(example.text.encode()).hexdigest(),
                       "pair_id": metadata[i]["pair_id"], "candidate_row_id": metadata[i].get("candidate_row_id"), "details": details, **details}
                handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
                handle.flush()
                rows.append(row)
                artifact["row_count"] = len(rows)
        artifact["complete"] = len(rows) == len(examples)
    finally:
        if path.exists():
            artifact["sha256"] = audit._hash(path)
    return rows


def choose_cutoff(rows):
    valid = sorted({r["raw_discrepancy"] for r in rows if r["raw_discrepancy"] is not None})
    audit._require(valid, "No judged development examples for calibration")
    counts = Counter(r["label"] for r in rows)
    audit._require(counts[0] and counts[1], "Development calibration requires both classes")
    candidates = [math.nextafter(valid[0], -math.inf), *[a / 2 + b / 2 for a, b in zip(valid, valid[1:])], math.nextafter(valid[-1], math.inf)]
    def balanced(cutoff):
        correct = Counter(r["label"] for r in rows if int(r["raw_discrepancy"] is not None and r["raw_discrepancy"] > cutoff) == r["label"])
        return (correct[0] / counts[0] + correct[1] / counts[1]) / 2
    score, cutoff = max((balanced(cutoff), cutoff) for cutoff in candidates)
    audit._require(math.isfinite(cutoff), "Calibration selected a nonfinite cutoff")
    return {"criterion_threshold": cutoff, "development_balanced_accuracy": score,
            "candidate_count": len(candidates), "tie_rule": "highest raw-z cutoff", "n": len(rows)}


def evaluate_gate(rows, *, n_bootstrap=1000, seed=0):
    pairs = defaultdict(list)
    for row in rows:
        pairs[row["pair_id"]].append(row)
    audit._require(all(len(pair) == 2 and {r["label"] for r in pair} == {0, 1} for pair in pairs.values()), "Gate bootstrap requires complete matched pairs")
    metrics = audit._metrics(rows)
    rng, units = random.Random(seed), list(pairs.values())
    samples = {key: [] for key in ("accuracy", "auc", "fpr", "abstention_rate")}
    for _ in range(n_bootstrap):
        sample = [row for _ in units for row in rng.choice(units)]
        values = audit._metrics(sample)
        for key in samples:
            samples[key].append(values[key])
    intervals = {}
    for key, values in samples.items():
        values.sort()
        intervals[key] = [values[min(int(p * n_bootstrap), n_bootstrap - 1)] for p in (0.025, 0.975)]
    judged = [r for r in rows if r["raw_discrepancy"] is not None]
    metrics.update(ci_95=intervals, bootstrap_unit="matched pair_id", n_bootstrap=n_bootstrap, seed=seed,
                   raw_z_judged_n=len(judged), judged_coverage=len(judged) / len(rows),
                   raw_z_judged_auc=roc_auc([r["label"] for r in judged], [r["raw_discrepancy"] for r in judged]) if {r["label"] for r in judged} == {0, 1} else None,
                   gate_passed=intervals["auc"][0] > 0.5 and intervals["accuracy"][0] > 0.5)
    return metrics


def run(protocol_path=ROOT / "scripts/configs/p2_protocol.json", *, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("hf-matched_fast_detect_gpt_clean_%Y%m%d-%H%M.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    record = {"schema_version": 1, "run_type": "p2_clean_gate", "status": "running", "stage": "preregistration",
              "started_at_utc": started.isoformat().replace("+00:00", "Z"), "provenance": {}, "results": []}
    try:
        record["provenance"] = audit._provenance()
        record["provenance"]["script_sha256"] = audit._hash(__file__)
        record["protocol_path"], record["protocol_sha256"] = str(_path(protocol_path).resolve()), audit._hash(_path(protocol_path))
        protocol = json.loads(_path(protocol_path).read_text())
        record["config"] = protocol
        validation = validate_author(protocol)
        record["author_validation"] = {"path": protocol["author_validation"]["path"], "sha256": protocol["author_validation"]["sha256"], "validation_passed": validation["validation_passed"]}
        preregistration = output.with_suffix(".preregistered.json")
        _write(preregistration, {"status": "preregistered_before_scoring", "started_at_utc": record["started_at_utc"], "protocol": protocol, "protocol_sha256": record["protocol_sha256"], "provenance": record["provenance"]})
        record["preregistration_artifact"] = _artifact(preregistration)
        record["stage"] = "development_preparation"
        _write(output, record)
        dev, dev_metadata, test, test_metadata = prepare_inputs(protocol, output, record)
        configure_runtime(protocol)
        detector = new_detector(protocol["model"], 0.0)
        record["stage"] = "development_scoring"
        _write(output, record)
        print(f"Scoring {len(dev)} development texts once", flush=True)
        dev_scores = collect(dev, dev_metadata, detector, output.with_suffix(".development.scores.jsonl"), record, "development_score_artifact")
        record["models"] = _model_info({"detectors": [detector]})
        if getattr(detector, "_model", None) is not None:
            audit._require(str(detector._model.device) == protocol["runtime"]["device"] and str(detector._model.dtype) == protocol["runtime"]["model_dtype"], "Loaded model runtime differs from protocol")
        calibration = choose_cutoff(dev_scores)
        calibration.update(development_score_sha256=record["development_score_artifact"]["sha256"], protocol_sha256=record["protocol_sha256"], frozen_at_utc=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"))
        calibration_path = output.with_suffix(".calibration.json")
        _write(calibration_path, calibration)
        record["calibration_artifact"], record["calibration"] = _artifact(calibration_path), calibration
        detector.criterion_threshold = calibration["criterion_threshold"]
        record["stage"] = "test_scoring"
        record["models"] = _model_info({"detectors": [detector]})
        _write(output, record)
        print(f"Scoring {len(test)} untouched test texts once at frozen cutoff", flush=True)
        scores = collect(test, test_metadata, detector, output.with_suffix(".scores.jsonl"), record, "score_artifact")
        record["stage"] = "gate"
        record["gate"] = evaluate_gate(scores, n_bootstrap=protocol["bootstrap"]["n_resamples"], seed=protocol["bootstrap"]["seed"])
        gate = record["gate"]
        record["results"] = [{"detector": detector.name, "attack": "none", "n": len(test), "acc_clean": gate["accuracy"],
                              "fpr_clean": gate["fpr"], "auc_clean": gate["auc"], "abstention_clean": gate["abstention_rate"], "ci_95": gate["ci_95"]}]
        audit._require(gate["gate_passed"], "Gate P2 failed: both all-test AUROC and fixed-cutoff accuracy 95% lower bounds must exceed 0.5; no retuning")
        record["status"], record["stage"] = "completed", "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        _write(output, record)
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=ROOT / "scripts/configs/p2_protocol.json")
    args = parser.parse_args()
    run(args.protocol)
