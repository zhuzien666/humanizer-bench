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

        def score(self, text):
            self.last_details = {"raw_discrepancy": 0.0, "scored_tokens": 5,
                                 "abstention_reason": None, "criterion_threshold": self.criterion_threshold}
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
