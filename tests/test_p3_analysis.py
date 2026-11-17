"""P3 statistics preserve example pairing, detector pairing and archive evidence."""

import hashlib
import json

import pytest

from humanizer_bench.datasets import Example
from humanizer_bench.metrics import bootstrap_ci
from scripts import analyze_p1 as audit
from scripts import analyze_p3 as analysis
from scripts.run_experiment import _corpus_info


def test_block_accuracy_flattens_both_members_and_identical_losses_cancel():
    labels = [(0, 1)] * 4
    clean = [(0, 1)] * 4
    attacked = [(0, 0), (0, 1), (0, 0), (0, 1)]
    assert analysis.block_accuracy(labels, clean) == 1
    assert analysis.block_accuracy(labels, attacked) == 0.75
    loss = [0.5, 0, 0.5, 0]
    compared = analysis.contrast_ci(loss, loss, n_bootstrap=300, family_size=12, seed=0)
    assert compared["contrast"] == 0
    assert compared["pointwise_ci_95"] == compared["familywise_ci_95"] == [0, 0]
    marginal = bootstrap_ci(analysis.mean_loss, [0] * 4, loss, n_bootstrap=300, seed=0)
    assert marginal[1] > marginal[0]
    assert [marginal[0] - marginal[1], marginal[1] - marginal[0]] != compared["pointwise_ci_95"]


@pytest.fixture
def archived_matrix(tmp_path):
    examples = [Example(f"A brief start. This human sentence contains several different words {pair}.", 0, "human")
                if label == 0 else Example(f"Birds fly over trees {pair}. Fish swim under boats {pair}.", 1, "ai")
                for pair in range(6) for label in (0, 1)]
    metadata = [{"row_id": i, "pair_id": i // 2, "label": e.label, "source": e.source,
                 "text": e.text, "text_sha256": hashlib.sha256(e.text.encode()).hexdigest()} for i, e in enumerate(examples)]
    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text("".join(json.dumps(row) + "\n" for row in metadata))
    config = {"dataset": {"name": "hf-matched", "params": {"path": str(corpus), "sha256": audit._hash(corpus)}},
              "detectors": [{"name": "heuristic", "params": {}}, {"name": "perplexity", "params": {"model_name": "distilbert/distilgpt2"}}],
              "attacks": [{"name": "noise", "params": {"rate": 0, "seed": 0}}],
              "threshold": 0.5, "seed": 0, "ci_seed": 0, "n_bootstrap": 20, "with_ci": False}
    rows, rewrites = [], []
    for d, detector in enumerate(config["detectors"]):
        for a in (None, 0):
            for i, example in enumerate(examples):
                score = 0.9 if example.label else 0.1
                rows.append({"row_id": i, "detector_index": d, "detector": detector["name"],
                             "attack_index": a, "condition": "clean" if a is None else "noise",
                             "label": example.label, "source": example.source, "text": example.text,
                             "text_sha256": metadata[i]["text_sha256"], "score": score,
                             "prediction": int(score > 0.5), "abstained": False})
    for row in metadata:
        if row["label"] == 1:
            rewrites.append({**row, "attack_index": 0, "attack": "noise",
                             "clean_text": row["text"], "clean_sha256": row["text_sha256"]})
    scores, rewrite_path = tmp_path / "matrix.scores.jsonl", tmp_path / "matrix.rewrites.jsonl"
    scores.write_text("".join(json.dumps(row) + "\n" for row in rows))
    rewrite_path.write_text("".join(json.dumps(row) + "\n" for row in rewrites))
    result = {"status": "completed", "config": config, "corpus": _corpus_info(examples), "models": [],
              "provenance": {"git_commit": "fixture"}, "results": []}
    for key, path, count in (("score_artifact", scores, len(rows)), ("rewrite_artifact", rewrite_path, len(rewrites))):
        result[key] = {"schema_version": 1, "path": path.name, "row_count": count, "expected_rows": count,
                       "complete": True, "sha256": audit._hash(path)}
    for d, detector in enumerate(config["detectors"]):
        result["results"].append({"detector_index": d, "attack_index": 0, "detector": detector["name"], "attack": "noise",
                                  "n": len(examples), "acc_clean": 1, "acc_attacked": 1, "drop": 0,
                                  "fpr_clean": 0, "fpr_attacked": 0, "auc_clean": 1,
                                  "abstention_clean": 0, "abstention_attacked": 0, "ci_95": None})
    path = tmp_path / "matrix.json"
    path.write_text(json.dumps(result))
    return path, scores, rewrite_path


def test_unchanged_archives_produce_zero_drops_and_contrasts(tmp_path, archived_matrix):
    path, scores, rewrites = archived_matrix
    output = analysis.analyze(path, results_dir=tmp_path / "analysis", n_bootstrap=20, contrast_bootstrap=40)
    result = json.loads(output.read_text())
    assert result["status"] == "completed"
    assert result["pairing"]["n_pairs"] == 6
    assert len(result["matrix"]) == 2
    assert len(result["contrasts"]) == 1
    for cell in result["matrix"]:
        assert cell["drop"] == 0
        assert cell["ci_95"]["drop"] == [0, 0]
        assert cell["acc_clean"] == cell["acc_attacked"] == 1
        assert cell["auc_clean"] == cell["auc_attacked"] == 1
        assert cell["abstention_clean"] == cell["abstention_attacked"] == 0
    assert result["contrasts"][0]["pointwise_ci_95"] == [0, 0]
    assert result["rewrite_diagnostics"][0]["changed_ai_fraction"] == 0


def test_tampered_rewrites_are_a_recorded_failure(tmp_path, archived_matrix):
    path, scores, rewrites = archived_matrix
    rewrites.write_text(rewrites.read_text() + "\n")
    with pytest.raises(ValueError, match="hash"):
        analysis.analyze(path, results_dir=tmp_path / "analysis", n_bootstrap=20, contrast_bootstrap=40)
    failed = json.loads(next((tmp_path / "analysis").glob("*.json")).read_text())
    assert failed["status"] == "failed"
    assert failed["error"]["type"] == "ValueError"


def test_human_score_change_fails_even_with_a_fresh_archive_hash(tmp_path, archived_matrix):
    path, scores, rewrites = archived_matrix
    rows = [json.loads(line) for line in scores.read_text().splitlines()]
    human_attacked = next(row for row in rows if row["label"] == 0 and row["attack_index"] == 0)
    human_attacked["score"] = 0.2
    scores.write_text("".join(json.dumps(row) + "\n" for row in rows))
    result = json.loads(path.read_text())
    result["score_artifact"]["sha256"] = audit._hash(scores)
    path.write_text(json.dumps(result))
    with pytest.raises(ValueError, match="human score invariance"):
        analysis.analyze(path, results_dir=tmp_path / "analysis", n_bootstrap=20, contrast_bootstrap=40)


def test_precision_counterfactual_uses_frozen_development_cutoffs_on_attacks(tmp_path):
    from humanizer_bench.detectors.fast_detect_gpt import _score_from_discrepancy
    params = {"model_name": "same", "revision": "pinned", "max_length": 512, "criterion_threshold": 0.0}
    source = {"config": {"detectors": [{"name": "fast_detect_gpt", "params": params}], "attacks": [{"name": "rewrite"}]}}
    reference = tmp_path / "p2.json"
    reference.write_text(json.dumps({"status": "completed", "gate": {"gate_passed": True},
                                     "config": {"model": {key: params[key] for key in ("model_name", "revision", "max_length")}},
                                     "calibration": {"criterion_threshold": 0.0, "reference_float32": {"complete": True, "criterion_threshold": 0.5}}}))
    groups = {}
    for condition in (None, 0):
        rows = []
        for label in (0, 1):
            raw = -1.0 if label == 0 else 1.0 if condition is None else 0.25
            rows.append({"row_id": label, "label": label, "score": _score_from_discrepancy(raw, 0),
                         "prediction": int(raw > 0), "abstained": False,
                         "details": {"raw_discrepancy": raw, "criterion_threshold": 0.0,
                                     "reference_float32": {"raw_discrepancy32": raw, "status": "valid"}}})
        groups[0, condition] = rows
    result = analysis.precision_by_condition(source, groups, reference)
    attacked = next(row for row in result["conditions"] if row["attack_index"] == 0)
    assert result["development32_cutoff"] == 0.5
    assert attacked["counterfactuals"]["float32_at_production_cutoff"]["prediction_flip_ids"] == []
    assert attacked["counterfactuals"]["float32_at_own_development_cutoff"]["prediction_flip_ids"] == [1]
    assert result["review_required"]
