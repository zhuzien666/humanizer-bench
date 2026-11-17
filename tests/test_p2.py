"""P2 fixes calibration before the held-out gate and preserves matched pairs."""

import hashlib
import json
import math
from pathlib import Path

import pytest

from humanizer_bench.datasets import Example
from scripts import analyze_p1 as analysis
from scripts import run_p2 as p2


def _main_result(directory):
    return next(path for path in directory.glob("*.json")
                if json.loads(path.read_text()).get("run_type") == "p2_clean_gate")


def test_cutoff_uses_development_only_and_breaks_ties_toward_human():
    rows = [{"label": y, "raw_discrepancy": 0.0} for y in (0, 1)]
    fitted = p2.choose_cutoff(rows)
    assert fitted["criterion_threshold"] == math.nextafter(0.0, math.inf)
    assert fitted["development_balanced_accuracy"] == 0.5
    separated = p2.choose_cutoff([{"label": 0, "raw_discrepancy": -1.0}, {"label": 1, "raw_discrepancy": 1.0}])
    assert -1 <= separated["criterion_threshold"] < 1
    assert separated["development_balanced_accuracy"] == 1


def test_pair_bootstrap_retains_balance_and_is_deterministic():
    rows = [{"pair_id": pair, "label": label, "score": 0.5,
             "prediction": 0, "abstained": True, "raw_discrepancy": None}
            for pair in range(3) for label in (0, 1)]
    first = p2.evaluate_gate(rows, n_bootstrap=30, seed=0)
    assert first == p2.evaluate_gate(rows, n_bootstrap=30, seed=0)
    assert first["ci_95"]["accuracy"] == [0.5, 0.5]
    assert first["ci_95"]["auc"] == [0.5, 0.5]
    assert not first["gate_passed"]
    assert first["abstention_rate"] == 1


def test_development_excludes_test_candidates_texts_and_duplicates():
    candidates = [Example(f"alpha foo {i:02d}", 1, "ai") for i in range(12)] + [
        Example(f"human foo {i:02d}", 0, "human") for i in range(12)]
    _, pairs = analysis.matched_indices([p2.joint_length(e.text) for e in candidates], [e.label for e in candidates])
    test_ids = [i for pair in pairs[:2] for i in pair]
    test_rows = [{"candidate_row_id": i, "text_sha256": hashlib.sha256(candidates[i].text.encode()).hexdigest()} for i in test_ids]
    remaining_same_class = next(i for i, e in enumerate(candidates) if i not in test_ids and e.label == candidates[test_ids[0]].label)
    candidates[remaining_same_class] = candidates[test_ids[0]]
    selected, evidence = p2.choose_development(candidates, test_rows, needed_pairs=3, seed=0)
    selected_ids = [i for pair in selected for i in pair]
    selected_hashes = [hashlib.sha256(candidates[i].text.encode()).hexdigest() for i in selected_ids]
    assert not set(selected_ids) & set(test_ids)
    assert not set(selected_hashes) & {r["text_sha256"] for r in test_rows}
    assert len(selected_hashes) == len(set(selected_hashes)) == 6
    assert evidence["test_prefix_verified"]
    assert all(candidates[a].label == 0 and candidates[b].label == 1 for a, b in selected)


def test_gate_failure_is_saved_after_fixed_calibration_and_stops(tmp_path, monkeypatch):
    protocol = json.loads((Path(p2.__file__).parent / "configs/p2_protocol.json").read_text())
    protocol["bootstrap"]["n_resamples"] = 20
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(protocol))
    examples = [Example(f"Example words number {i}.", label, str(label)) for i, label in enumerate([0, 1, 0, 1])]
    metadata = [{"row_id": i, "pair_id": i // 2} for i in range(4)]
    monkeypatch.setattr(p2, "prepare_inputs", lambda *args: (examples, metadata, examples, metadata))
    monkeypatch.setattr(p2, "validate_author", lambda *args: {"validation_passed": True})
    monkeypatch.setattr(p2, "configure_runtime", lambda *args: None)

    class ConstantDetector:
        name = "fast_detect_gpt"

        def __init__(self, params, cutoff):
            self.criterion_threshold = cutoff
            self.last_details = {}
            self.calls = 0

        def score(self, text):
            self.calls += 1
            if self.calls == len(examples) + 1:
                frozen = json.loads(next((tmp_path / "results").glob("*.calibration.json")).read_text())
                assert frozen["criterion_threshold"] == self.criterion_threshold
                assert frozen["reference_float32"]["complete"]
            self.last_details = {"raw_discrepancy": 0.0, "scored_tokens": 5,
                                 "abstention_reason": None, "criterion_threshold": self.criterion_threshold,
                                 "reference_float32": {"raw_discrepancy32": 0.0, "status": "valid"}}
            return math.nextafter(0.5, 0.0) if self.criterion_threshold >= 0 else 0.6

    monkeypatch.setattr(p2, "new_detector", ConstantDetector)
    with pytest.raises(ValueError, match="Gate P2 failed"):
        p2.run(protocol_path, results_dir=tmp_path / "results")
    output = _main_result(tmp_path / "results")
    record = json.loads(output.read_text())
    assert record["status"] == "failed"
    assert not record["gate"]["gate_passed"]
    assert record["score_artifact"]["complete"]
    calibration = output.parent / record["calibration_artifact"]["path"]
    assert json.loads(calibration.read_text())["criterion_threshold"] > 0


def test_missing_author_artifact_is_a_recorded_failure(tmp_path):
    protocol = json.loads((Path(p2.__file__).parent / "configs/p2_protocol.json").read_text())
    protocol["author_validation"] = {"path": str(tmp_path / "missing.json"), "sha256": "0" * 64}
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(protocol))
    with pytest.raises(FileNotFoundError):
        p2.run(protocol_path, results_dir=tmp_path / "results")
    output = _main_result(tmp_path / "results")
    record = json.loads(output.read_text())
    assert record["status"] == "failed"
    assert record["error"]["type"] == "FileNotFoundError"
    assert record["provenance"]["git_commit"]


def test_streaming_keeps_valid_raw_details_when_a_later_score_fails(tmp_path):
    class BrokenDetector:
        name = "fast_detect_gpt"
        criterion_threshold = 0
        calls = 0
        last_details = {}

        def score(self, text):
            self.calls += 1
            self.last_details = {"raw_discrepancy": 1.0, "scored_tokens": 5, "abstention_reason": None}
            if self.calls == 2:
                assert len((tmp_path / "scores.jsonl").read_text().splitlines()) == 1
                return float("nan")
            return 0.7

    examples = [Example("Several words are present here.", label, str(label)) for label in (0, 1)]
    metadata = [{"pair_id": 0}, {"pair_id": 0}]
    record = {}
    with pytest.raises(ValueError, match="Invalid detector score"):
        p2.collect(examples, metadata, BrokenDetector(), tmp_path / "scores.jsonl", record, "score_artifact")
    artifact = record["score_artifact"]
    assert artifact["row_count"] == 1
    assert not artifact["complete"]
    row = json.loads((tmp_path / "scores.jsonl").read_text())
    assert row["details"]["raw_discrepancy"] == row["raw_discrepancy"] == 1.0
    assert artifact["sha256"] == hashlib.sha256((tmp_path / "scores.jsonl").read_bytes()).hexdigest()


def _precision_row(row_id, label, raw64, raw32):
    from humanizer_bench.detectors.fast_detect_gpt import _score_from_discrepancy
    return {"row_id": row_id, "pair_id": row_id // 2, "label": label,
            "raw_discrepancy": raw64, "score": _score_from_discrepancy(raw64, 0),
            "prediction": int(raw64 > 0), "abstained": False,
            "reference_float32": {"raw_discrepancy32": raw32, "status": "valid"}}


def test_precision_audit_keeps_small_near_cutoff_flips_without_changing_production():
    rows = [_precision_row(2 * pair + label, label, 1.0 if label else -1.0, 1.0 if label else -1.0)
            for pair in range(1000) for label in (0, 1)]
    rows[1] = _precision_row(1, 1, 1e-5, -1e-5)
    frozen = p2.calibrate_reference32([_precision_row(0, 0, -1, -1), _precision_row(1, 1, 1, 1)])
    gate = p2.evaluate_gate(rows, n_bootstrap=10, seed=0)
    result = p2.precision_sensitivity(rows, frozen, gate, criterion_threshold=0.0, n_bootstrap=10, seed=0)
    same_cutoff = result["counterfactuals"]["float32_at_production_cutoff"]
    assert same_cutoff["prediction_flip_ids"] == [1]
    assert same_cutoff["prediction_disagreement_rate"] == 1 / 2000
    assert not result["materiality_flag"]
    assert not result["review_required"]
    assert rows[1]["prediction"] == 1
    assert same_cutoff["metric_differences"]["accuracy"] < 0
    assert same_cutoff["paired_difference_ci_95"]["auc"] == [0.0, 0.0]


def test_precision_audit_invalid_reference_is_not_manufactured_abstention():
    rows = [_precision_row(i, i % 2, 1 if i % 2 else -1, 1 if i % 2 else -1) for i in range(4)]
    frozen = p2.calibrate_reference32(rows)
    rows[1]["reference_float32"] = {"raw_discrepancy32": None, "status": "nonpositive_variance"}
    gate = p2.evaluate_gate(rows, n_bootstrap=10, seed=0)
    result = p2.precision_sensitivity(rows, frozen, gate, criterion_threshold=0, n_bootstrap=10, seed=0)
    assert not result["complete"]
    assert result["review_required"]
    assert result["invalid_test_reference_rows"] == [{"row_id": 1, "status": "nonpositive_variance"}]
    assert result["common_judged"]["n"] == 3
    assert result["counterfactuals"] == {}
    assert all(not row["abstained"] for row in rows)


def test_precision_audit_materiality_includes_counterfactual_gate_change():
    dev = [_precision_row(i, i % 2, 1 if i % 2 else -1, 11 if i % 2 else 9) for i in range(4)]
    frozen = p2.calibrate_reference32(dev)
    assert frozen["criterion_threshold"] == 10
    gate = p2.evaluate_gate(dev, n_bootstrap=10, seed=0)
    result = p2.precision_sensitivity(dev, frozen, gate, criterion_threshold=0, n_bootstrap=10, seed=0)
    assert result["materiality_flag"] and result["review_required"]
    assert result["counterfactuals"]["float32_at_production_cutoff"]["gate_verdict_changed"]
    assert result["counterfactuals"]["float32_at_own_development_cutoff"]["prediction_flip_ids"] == []
    assert frozen["criterion_threshold"] == 10


def test_precision_audit_preserves_genuine_missing_signal_without_reference():
    rows = []
    for pair in range(2):
        rows.append({"row_id": pair * 2, "pair_id": pair, "label": 0,
                     "raw_discrepancy": None, "score": 0.5, "prediction": 0, "abstained": True})
        rows.append(_precision_row(pair * 2 + 1, 1, 1, 1))
    frozen = p2.calibrate_reference32(rows)
    assert frozen["complete"]
    gate = p2.evaluate_gate(rows, n_bootstrap=10, seed=0)
    result = p2.precision_sensitivity(rows, frozen, gate, criterion_threshold=0, n_bootstrap=10, seed=0)
    assert result["complete"] and not result["review_required"]
    assert result["genuine_production_abstention_ids"] == [0, 2]
    assert result["common_judged"]["n"] == 2
    assert all(v["abstention_rate"] == 0.5 and not v["prediction_flip_ids"] for v in result["counterfactuals"].values())


def test_passed_old_cross_precision_artifact_cannot_authorize_v2(tmp_path):
    protocol = json.loads((Path(p2.__file__).parent / "configs/p2_protocol.json").read_text())
    artifact = tmp_path / "obsolete_validation.json"
    artifact.write_text(json.dumps({
        "status": "completed", "validation_passed": True,
        "detector_source_sha256": analysis._hash(p2.ROOT / "humanizer_bench/detectors/fast_detect_gpt.py"),
        "config": {**protocol["model"], "validation_policy_version": 1,
                   "comparison": "author32_versus_production64", "real_absolute_tolerance": 1e-4},
    }))
    protocol["author_validation"] = {"path": str(artifact), "sha256": analysis._hash(artifact)}
    with pytest.raises(ValueError, match="policy"):
        p2.validate_author(protocol)
