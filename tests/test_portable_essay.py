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
