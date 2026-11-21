"""The portable reader must reject altered evidence and changed estimates."""

import hashlib
import json

import pytest

from examples.portable_essay import trial


@pytest.mark.parametrize("path", ["../escape", "/absolute", "C:/drive", "data\\escape"])
def test_bundle_rejects_nonportable_paths(tmp_path, path):
    with pytest.raises(ValueError, match="relative bundle path"):
        trial.contained_file(tmp_path, path)


def test_bundle_rejects_symlink_escape(tmp_path):
    root = tmp_path/"bundle"
    root.mkdir()
    (tmp_path/"outside").write_text("outside")
    (root/"link").symlink_to(tmp_path/"outside")
    with pytest.raises(ValueError, match="relative bundle path"):
        trial.contained_file(root, "link")


def test_bundle_validates_bytes_before_analysis(tmp_path):
    data = tmp_path/"data.json"
    data.write_bytes(b"original")
    manifest = {"files": {"data.json": hashlib.sha256(data.read_bytes()).hexdigest()}}
    trial.verify_files(tmp_path, manifest)
    data.write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash differs"):
        trial.verify_files(tmp_path, manifest)


def _reference():
    return {"cells": [{"detector": "a", "accuracy": 1.0, "auc_bootstrap_95": [.4, .9]}],
            "paired_drops": [], "clean_generator_contrasts": [], "actual_corpus_size": 90,
            "threshold": .5, "seed": 0, "n_bootstrap": 4000}


def test_comparison_includes_interval_endpoints_but_not_runtime_metadata():
    reference = _reference()
    actual = json.loads(json.dumps(reference))
    actual["git_commit"] = None
    assert trial.compare_results(actual, reference)["numeric_values_checked"] > 4
    actual["cells"][0]["auc_bootstrap_95"][1] = .8
    with pytest.raises(ValueError, match="auc_bootstrap_95"):
        trial.compare_results(actual, reference)


def test_comparison_requires_exact_counts_even_with_numeric_tolerance():
    reference = _reference()
    actual = {**reference, "actual_corpus_size": 90.00000000000001}
    with pytest.raises(ValueError, match="actual_corpus_size"):
        trial.compare_results(actual, reference)


def _summary_case():
    clean = [{"label": y, "score": score} for y, score in
             [(0, .9), (0, .1), (0, .5), (1, .9), (1, .1)]]
    cell = {"generator": "model-a", "detector": "detector-a", "detector_index": 0,
            "condition": "clean", "attack_index": None, "n": 5, "human_n": 3,
            "ai_n": 2, "accuracy": .6, "fpr": 1/3, "tpr": .5, "auc": .5,
            "abstention_rate": .2}
    analysis = {"cells": [cell], "threshold": .5, "actual_corpus_size": 5}
    return analysis, {"model-a": {(0, None): clean}}


def test_summary_explains_rates_using_actual_class_denominators():
    analysis, groups = _summary_case()
    text = trial.summary_markdown(analysis, groups, rewrite_rows=0)
    assert "0.3333 (1/3)" in text
    assert "0.5000 (1/2)" in text
    assert "3 篇真人文本中有 1 篇被误判为 AI" in text
    assert "2 篇 AI 文本中识别出 1 篇" in text
    assert "AUROC" in text and "排序" in text


def test_summary_does_not_count_abstention_as_an_ai_accusation():
    analysis, groups = _summary_case()
    for row in groups["model-a"][0, None]:
        row["score"] = .5
    analysis["cells"][0].update(fpr=0.0, tpr=0.0, accuracy=.6, abstention_rate=1.0)
    text = trial.summary_markdown(analysis, groups, rewrite_rows=0)
    assert "0.0000 (0/3)" in text and "0.0000 (0/2)" in text
    assert "1.0000 (5/5)" in text
    assert "不代表有 50% 概率" in text


def test_summary_rejects_a_rate_that_disagrees_with_saved_text_counts():
    analysis, groups = _summary_case()
    analysis["cells"][0]["fpr"] = 0.0
    with pytest.raises(ValueError, match="summary rate differs"):
        trial.summary_markdown(analysis, groups, rewrite_rows=0)
