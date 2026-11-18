"""A narrow adjudication must not turn the original failed Gate into a pass."""

from copy import deepcopy
from collections import defaultdict
import hashlib
from itertools import combinations
import json
from pathlib import Path

import pytest

from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.detectors.fast_detect_gpt import _score_from_discrepancy
from scripts import analyze_p1 as audit
from scripts import analyze_p3 as paired
from scripts import validate_raid_gate as original
from scripts import validate_raid_post_review as reviewed
from tests.test_raid_gate import cohort as base_cohort


VARIANTS = ("production64", "reference32_at_production_cutoff", "reference32_at_own_development_cutoff")


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False))
    return audit._hash(path)


@pytest.fixture
def build_case(tmp_path, base_cohort):
    def build(change=None):
        config, source, analyzed, registration, metadata, _ = deepcopy(base_cohort)
        paths = {name: tmp_path / (name + ".json") for name in ("registration", "experiment", "analysis", "review")}
        config_path = tmp_path / "config.json"
        registration["config"] = {"path": str(config_path), "sha256": save(config_path, config)}
        registration["frozen_inputs"] = [{"path": str(Path(original.__file__).resolve()), "sha256": audit._hash(original.__file__)}]
        score_rows = list(iter_jsonl(Path(source["score_artifact"]["path"]).read_bytes()))
        groups = defaultdict(list)
        for row in score_rows:
            if row["detector_index"] == 2:
                z = -.00005 if row["row_id"] == 920 else row["details"]["raw_discrepancy"]
                z32 = .0004 if row["row_id"] == (918 if change == "other_human" else 920) else z
                if change == "extra_ai" and row["row_id"] == 1:
                    z32 = -1.
                row["score"] = _score_from_discrepancy(z, 0.)
                row["details"] = {"raw_discrepancy": z, "criterion_threshold": 0., "conditional_variance": 1.,
                                  "centered_log_likelihood": z,
                                  "reference_float32": {"status": "valid", "raw_discrepancy32": z32,
                                                        "conditional_variance32": 1., "centered_log_likelihood32": z32}}
                if change == "incomplete" and row["row_id"] == 922:
                    row["details"]["reference_float32"]["status"] = "invalid"
            groups[row["detector_index"], row["attack_index"]].append(row)
        scores = tmp_path / "review.scores.jsonl"
        scores.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in score_rows))
        source["score_artifact"].update(path=str(scores), sha256=audit._hash(scores))
        raw_sha = save(paths["experiment"], source)
        p2_reference = registration["p2_reference"]["path"]
        if change == "p2_reference":
            other = json.loads(Path(p2_reference).read_text())
            other["calibration"]["reference_float32"]["criterion_threshold"] = .0001
            p2_reference = tmp_path / "unregistered-p2.json"
            save(p2_reference, other)
        analyzed["precision_audit"] = paired.precision_by_condition(source, groups, p2_reference)
        analyzed["source"] = {"path": str(paths["experiment"]), "sha256": raw_sha,
                              "score_artifact": source["score_artifact"], "rewrite_artifact": source["rewrite_artifact"]}
        if change == "tail":
            analyzed["by_domain"]["reviews"]["matrix"][0]["drop"] = .1
        if change == "prefix":
            registration["p2_reference"]["criterion_threshold"] = 1.
        save(paths["analysis"], analyzed)
        save(paths["registration"], registration)
        with pytest.raises(ValueError):
            original.validate(paths["registration"], paths["experiment"], paths["analysis"],
                              registration_sha256=audit._hash(paths["registration"]), experiment_sha256=raw_sha,
                              analysis_sha256=audit._hash(paths["analysis"]), results_dir=tmp_path / "original")
        paths["failed_gate"] = next((tmp_path / "original").glob("*.json"))
        pair_rows = []
        for d in range(3):
            for a in range(4):
                for p in range(500):
                    row = metadata[2 * p]
                    pair_rows.append({"pair_id": row["pair_id"], "domain": row["domain"], "human_row_id": 2*p, "ai_row_id": 2*p+1,
                                      "detector_index": d, "detector": config["detectors"][d]["name"], "attack_index": a, "attack": "noise",
                                      "loss_integer_numerator_clean_correct_minus_attacked_correct": dict.fromkeys(VARIANTS, 0), "loss_denominator": 2})
        loss_path = tmp_path / "review.pair-losses.jsonl"
        loss_path.write_text("".join(json.dumps(row) + "\n" for row in pair_rows))
        domains = [row["domain"] for row in metadata[::2]]
        arguments = {"metric": "scripts.analyze_p3.mean_loss", "truth": [0]*500, "preds_a": [0.]*500, "preds_b": [0.]*500,
                     "strata": domains, "seed": 0, "n_bootstrap": 20000, "ci_values": [.95, 1-.05/12]}
        argument_sha = hashlib.sha256(json.dumps(arguments, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        proof = [{**row, "canonical_original_function_arguments_sha256": dict.fromkeys(VARIANTS, argument_sha), "all_inputs_bitwise_identical": True}
                 for row in analyzed["contrasts"]]
        cells = []
        for domain in ("pooled", "news", "reviews"):
            for a in range(4):
                cells.append({"domain": domain, "attack_index": a, "stored_production_drop_CI95": [0., 0.],
                              "actual_recomputed_CI95": {variant: [0., 0.] for variant in VARIANTS},
                              "counterfactual_max_abs_endpoint_difference_from_recomputed_production": dict.fromkeys(VARIANTS[1:], 0.)})
        review = {"schema_version": 1, "study": "RAID", "status": "completed_pending_adjudication", "validation_passed": True,
                  "inputs": {name: {"path": str(paths[key]), "sha256": audit._hash(paths[key])}
                             for name, key in (("registration", "registration"), ("raw", "experiment"), ("analysis", "analysis"), ("failed_gate", "failed_gate"))},
                  "gate_acceptance": {"original_gate_passed": False, "review_is_gate_override": False, "acceptance_status": "pending explicit adjudication"},
                  "pair_loss_artifact": {"path": loss_path.name, "sha256": audit._hash(loss_path), "row_count": 6000, "expected_rows": 6000, "complete": True},
                  "independent_findings": {"exact_integer_loss_vector_equality": True, "pair_detector_attack_rows_verified": 6000,
                                           "pooled_primary_contrasts_proven_deterministically_unchanged": 12, "unique_prediction_flip_row_ids": [920],
                                           "original_review_required_flag_is_correct": True, "absolute_metrics_and_AUROC_invariant": False},
                  "primary_contrast_invariance_proof": proof,
                  "cell_drop_actual_bootstrap_review": {"function_calls": 36, "n_bootstrap_per_call": 1000, "seed": 0,
                                                       "max_production_recomputed_vs_stored_endpoint_difference": 0.,
                                                       "max_counterfactual_vs_recomputed_production_endpoint_difference": 0., "cells": cells}}
        save(paths["review"], review)
        paths["adjudication"] = tmp_path / "adjudication.md"
        paths["adjudication"].write_text("Retain production64; original_automated_gate_passed=false. Explicit conditional adjudication of "
                                         + audit._hash(paths["review"]) + " and " + paths["failed_gate"].name)
        return paths
    return build


def run(paths, directory):
    return reviewed.validate(**{name + "_path": path for name, path in paths.items()},
                             **{name + "_sha256": audit._hash(path) for name, path in paths.items()}, results_dir=directory)


def test_acceptance_keeps_original_failure_and_all_inputs_immutable(build_case, tmp_path):
    paths = build_case()
    before = {name: path.read_bytes() for name, path in paths.items()}
    result = json.loads(run(paths, tmp_path / "accepted").read_text())
    assert result["status"] == "completed" and result["original_automated_gate_passed"] is False
    assert result["post_review_acceptance"]["accepted"] is True
    assert result["precision_review"]["review_required_retained"] is True
    assert result["precision_review"]["verified_pair_losses"] == 6000
    assert result["precision_review"]["primary_contrasts_with_identical_arguments"] == 12
    assert all(path.read_bytes() == before[name] for name, path in paths.items())
    replay = json.loads(Path(result["automatic_gate_replay"]["path"]).read_text())
    assert replay["status"] == "failed" and replay["gate"]["gate_passed"] is False


@pytest.mark.parametrize("change,match", [("extra_ai", "shared human"), ("other_human", "shared human"),
                                         ("incomplete", "complete"), ("tail", "drop"), ("prefix", "original.*precision"),
                                         ("p2_reference", "registered P2")])
def test_post_review_rejects_any_broader_case_or_unchecked_failure(build_case, tmp_path, change, match):
    paths = build_case(change)
    with pytest.raises(ValueError, match=match):
        run(paths, tmp_path / "failed")
    failed = json.loads(next((tmp_path / "failed").glob("*.json")).read_text())
    assert failed["status"] == "failed" and failed["post_review_acceptance"]["accepted"] is False


def test_review_loss_sidecar_must_match_all_source_pair_identities(build_case, tmp_path):
    paths = build_case()
    review = json.loads(paths["review"].read_text())
    sidecar = paths["review"].parent / review["pair_loss_artifact"]["path"]
    rows = list(iter_jsonl(sidecar.read_bytes()))
    rows[0]["human_row_id"] = 2
    sidecar.write_text("".join(json.dumps(row) + "\n" for row in rows))
    review["pair_loss_artifact"]["sha256"] = audit._hash(sidecar)
    save(paths["review"], review)
    paths["adjudication"].write_text("production64 original_automated_gate_passed=false " + audit._hash(paths["review"]) + " " + paths["failed_gate"].name)
    with pytest.raises(ValueError, match="pair.loss"):
        run(paths, tmp_path / "failed")


def test_pending_diagnostic_is_not_adjudication_authority(build_case, tmp_path):
    paths = build_case()
    paths["adjudication"].write_text("")
    with pytest.raises(ValueError, match="adjudication"):
        run(paths, tmp_path / "failed")
