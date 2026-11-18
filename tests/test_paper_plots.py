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
