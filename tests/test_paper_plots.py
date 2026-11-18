"""Plot inputs retain tied observations and saved inferential intervals."""

import copy
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import plot_paper as paper


def _analysis():
    detectors = [{"name": name} for name in ("heuristic", "perplexity", "fast_detect_gpt")]
    attacks = [{"name": name} for name in ("sentence_merge", "noise", "synonym", "instruct_paraphrase")]
    rows = []
    for a in range(4):
        for d, e in ((0, 1), (0, 2), (1, 2)):
            rows.append({"attack": attacks[a]["name"], "attack_index": a,
                         "detector_a": detectors[d]["name"], "detector_a_index": d,
                         "detector_b": detectors[e]["name"], "detector_b_index": e,
                         "sign": "drop_a - drop_b", "contrast": 0.125,
                         "pointwise_ci_95": [-0.25, 0.375],
                         "familywise_ci_95": [-0.5, 0.5], "family_size": 12})
    return {"status": "completed", "config": {"detectors": detectors, "attacks": attacks},
            "analysis_config": {"contrast_family_size": 12}, "contrasts": rows}


def test_ecdf_preserves_tied_observations_without_bins():
    x, y = paper.ecdf([4, 1, 4, 2])
    assert x == [1, 2, 4]
    assert y == [0.25, 0.5, 1.0]
    with pytest.raises(ValueError, match="nonempty"):
        paper.ecdf([])


def test_contrasts_are_saved_values_not_new_intervals(tmp_path):
    data = _analysis()
    path = tmp_path / "analysis.json"
    path.write_text(json.dumps(data))
    result = paper.load_contrasts(path)
    assert result["rows"] == data["contrasts"]
    assert result["rows"][0]["pointwise_ci_95"] == [-0.25, 0.375]
    assert result["rows"][0]["familywise_ci_95"] == [-0.5, 0.5]


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "unfinished", "family", "nonfinite"])
def test_contrasts_refuse_incomplete_or_invalid_evidence(tmp_path, mutation):
    data = copy.deepcopy(_analysis())
    if mutation == "missing":
        data["contrasts"].pop()
    elif mutation == "duplicate":
        data["contrasts"][-1] = data["contrasts"][0]
    elif mutation == "unfinished":
        data["status"] = "running"
    elif mutation == "family":
        data["analysis_config"]["contrast_family_size"] = 24
    else:
        data["contrasts"][0]["pointwise_ci_95"][0] = float("nan")
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        paper.load_contrasts(path)


def test_no_forest_without_both_measured_studies_logs_failure(tmp_path):
    with pytest.raises(ValueError, match="Both real"):
        paper.render(figure="contrasts", results_dir=tmp_path, figures_dir=tmp_path / "figures")
    records = list(tmp_path.glob("paper_figures_*.json"))
    assert len(records) == 1
    record = json.loads(records[0].read_text())
    assert record["status"] == "failed"
    assert record["config"]["bootstrap_resamples"] == 0
    assert not (tmp_path / "figures").exists()


@pytest.mark.parametrize("change", [None, "wrong_analysis", "original_pass", "not_accepted"])
def test_forest_acceptance_context_binds_both_analyses_and_retains_failed_gate(tmp_path, change):
    def save(name, value):
        path = tmp_path / name
        path.write_text(json.dumps(value))
        return {"path": str(path), "sha256": paper.file_info(path)["sha256"]}
    p3 = save("p3.json", _analysis())
    raid = save("raid.json", _analysis())
    failed = save("failed.json", {"status": "failed", "gate": {"gate_passed": False},
                                  "error": {"message": "RAID precision audit is incomplete or requires review"}})
    p3_gate = save("p3-gate.json", {"status": "completed", "study": "P3", "gate": {"gate_passed": True},
                                    "inputs": {"analysis": p3}})
    accepted = {"status": "completed", "study": "RAID", "original_automated_gate_passed": False,
                "post_review_acceptance": {"accepted": True, "original_gate_override": False},
                "precision_review": {"review_required_retained": True},
                "inputs": {"analysis": raid, "failed_gate": failed,
                           "review": save("review.json", {"status": "completed_pending_adjudication"}),
                           "adjudication": save("decision.json", {"production_precision": "production64"})}}
    if change == "wrong_analysis":
        accepted["inputs"]["analysis"] = save("other-analysis.json", {"other": True})
    elif change == "original_pass":
        accepted["original_automated_gate_passed"] = True
    elif change == "not_accepted":
        accepted["post_review_acceptance"]["accepted"] = False
    raid_acceptance = save("accepted.json", accepted)
    if change:
        with pytest.raises(ValueError):
            paper.load_contrast_acceptance(p3_gate["path"], raid_acceptance["path"], p3["path"], raid["path"])
    else:
        result = paper.load_contrast_acceptance(p3_gate["path"], raid_acceptance["path"], p3["path"], raid["path"])
        assert result["raid_original_automated_gate_passed"] is False
        assert result["raid_post_review_accepted"] is True
        assert result["raid_precision_review_flag_retained"] is True
