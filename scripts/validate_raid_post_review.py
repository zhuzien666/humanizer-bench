"""Narrow, explicit reassessment of the retained RAID human-920 precision flag.

The frozen automatic Gate is rerun unchanged and must fail at its original
precision stop. Every remaining check is then completed, using its unchanged
helpers. Original observations, flags and automatic failures remain untouched.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import analyze_p1 as audit
from scripts import analyze_p3 as paired
from scripts import analyze_raid as raid
from scripts import validate_p3_gate as prior
from scripts import validate_raid_gate as original
from scripts.run_p2 import _reference_rows
from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.detectors.fast_detect_gpt import _score_from_discrepancy

STOP = "RAID precision audit is incomplete or requires review"
VARIANTS = ("production64", "reference32_at_production_cutoff", "reference32_at_own_development_cutoff")


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _require(condition, message):
    audit._require(condition, "Post-review: " + message)


def _review_evidence(source, groups, pairs, pairing, analyzed, review, review_path, registered_p2):
    precision = analyzed["precision_audit"]
    _require(precision["complete"] is True and precision["review_required"] is True
             and precision["materiality_threshold"] == .001
             and all(r["complete"] is True and r["invalid_reference_rows"] == [] and r["review_required"] is True for r in precision["conditions"]),
             "precision references must be complete, valid and still flagged")
    p2_path = prior._reference(registered_p2, "registered P2 reference")
    claimed = Path(precision["reference"]["path"])
    _require((ROOT / claimed).resolve() == p2_path and precision["reference"]["sha256"] == registered_p2["sha256"], "registered P2 reference differs from precision audit")
    calibration = prior._read(p2_path)["calibration"]
    _require(precision["production_cutoff"] == calibration["criterion_threshold"]
             and precision["development32_cutoff"] == calibration["reference_float32"]["criterion_threshold"], "registered P2 production/development cutoffs differ")
    _require(precision == paired.precision_by_condition(source, groups, p2_path), "saved precision reconstruction differs")
    _require(review["status"] == "completed_pending_adjudication" and review["validation_passed"] is True
             and review["gate_acceptance"] == {"original_gate_passed": False, "review_is_gate_override": False, "acceptance_status": "pending explicit adjudication"},
             "diagnostic is not the required independent pending adjudication")
    f = review["independent_findings"]
    _require(f["exact_integer_loss_vector_equality"] is True and f["pair_detector_attack_rows_verified"] == 6000
             and f["pooled_primary_contrasts_proven_deterministically_unchanged"] == 12
             and f["unique_prediction_flip_row_ids"] == [920] and f["original_review_required_flag_is_correct"] is True
             and f["absolute_metrics_and_AUROC_invariant"] is False, "diagnostic findings exceed the reviewed narrow case")
    fd = next(i for i, spec in enumerate(source["config"]["detectors"]) if spec["name"] == "fast_detect_gpt")
    _require(groups[fd, None][920]["label"] == 0 and pairing["pair_domains"][next(j for j, p in enumerate(pairs) if 920 in p)] == "reviews", "shared human 920 identity/domain differs")
    variants = {name: dict(groups) for name in VARIANTS}
    cutoffs = (precision["production_cutoff"], precision["development32_cutoff"])
    for a in (None, *range(4)):
        rows = groups[fd, a]
        _require(rows[920]["details"] == groups[fd, None][920]["details"], "shared human statistic differs across conditions")
        detailed = [{**row, **row.get("details", {})} for row in rows]
        converted, invalid = _reference_rows(detailed)
        _require(not invalid, "precision references must be complete")
        for row in detailed:
            if row["raw_discrepancy"] is not None:
                q = row["reference_float32"]
                _require(all(math.isfinite(v) for v in (row["raw_discrepancy"], row["conditional_variance"], row["centered_log_likelihood"],
                                                         q["raw_discrepancy32"], q["conditional_variance32"], q["centered_log_likelihood32"]))
                         and row["conditional_variance"] > 0 and q["conditional_variance32"] > 0, "nonfinite or invalid variance in reviewed references")
                audit._close(row["raw_discrepancy"], row["centered_log_likelihood"] / math.sqrt(row["conditional_variance"]), "production statistic components")
        for name, cutoff in zip(VARIANTS[1:], cutoffs):
            values = [{**row, "score": .5 if row["abstained"] else _score_from_discrepancy(row["raw_discrepancy"], cutoff),
                       "prediction": 0 if row["abstained"] else int(row["raw_discrepancy"] > cutoff)} for row in converted]
            changed = [r["row_id"] for r, v in zip(rows, values) if r["prediction"] != v["prediction"]]
            _require(changed == [920] and rows[920]["prediction"] == 0 and values[920]["prediction"] == 1
                     and all((v["score"] == .5) == r["abstained"] for r, v in zip(rows, values)), "only the reviewed shared human flip is allowed; AI/neutral changes are rejected")
            variants[name][fd, a] = values
    numerators, losses, expected_rows = {v: {} for v in VARIANTS}, {v: {} for v in VARIANTS}, []
    for d in range(3):
        for a in range(4):
            for name, gg in variants.items():
                nn = [sum(gg[d, None][i]["prediction"] == gg[d, None][i]["label"] for i in p)
                      - sum(gg[d, a][i]["prediction"] == gg[d, a][i]["label"] for i in p) for p in pairs]
                numerators[name][d, a], losses[name][d, a] = nn, [v / 2 for v in nn]
            _require(all(numerators[name][d, a] == numerators[VARIANTS[0]][d, a] for name in VARIANTS), "per-pair integer losses changed")
            for j, p in enumerate(pairs):
                expected_rows.append({"pair_id": pairing["pair_id_order"][j], "domain": pairing["pair_domains"][j], "human_row_id": p[0], "ai_row_id": p[1],
                                      "detector_index": d, "detector": source["config"]["detectors"][d]["name"], "attack_index": a,
                                      "attack": source["config"]["attacks"][a]["name"],
                                      "loss_integer_numerator_clean_correct_minus_attacked_correct": {v: numerators[v][d, a][j] for v in VARIANTS}, "loss_denominator": 2})
    artifact = review["pair_loss_artifact"]
    path = Path(review_path).parent / artifact["path"]
    prior._verified(path, artifact["sha256"], "review pair-loss sidecar")
    saved_rows = list(iter_jsonl(path.read_bytes()))
    _require(artifact["complete"] is True and len(saved_rows) == artifact["row_count"] == artifact["expected_rows"] == 6000
             and saved_rows == expected_rows and all(type(v) is int for row in saved_rows for v in row["loss_integer_numerator_clean_correct_minus_attacked_correct"].values()), "review pair-loss grid/identities/integers differ")
    proof = review["primary_contrast_invariance_proof"]
    keyed = {(r["attack_index"], r["detector_a_index"], r["detector_b_index"]): r for r in proof}
    _require(len(proof) == len(keyed) == 12, "primary review proof coverage differs")
    argument_hashes = []
    for row in analyzed["contrasts"]:
        a, x, y = row["attack_index"], row["detector_a_index"], row["detector_b_index"]
        hashes = {name: _digest({"metric": "scripts.analyze_p3.mean_loss", "truth": [0] * 500,
                                "preds_a": losses[name][x, a], "preds_b": losses[name][y, a], "strata": pairing["pair_domains"],
                                "seed": 0, "n_bootstrap": 20000, "ci_values": [.95, 1 - .05 / 12]}) for name in VARIANTS}
        entry = keyed[a, x, y]
        _require(len(set(hashes.values())) == 1 and entry["canonical_original_function_arguments_sha256"] == hashes
                 and entry["all_inputs_bitwise_identical"] is True and all(entry[k] == v for k, v in row.items()), "primary review call arguments or retained intervals differ")
        argument_hashes.append({"attack_index": a, "detector_a_index": x, "detector_b_index": y, "sha256": hashes["production64"]})
    cells = review["cell_drop_actual_bootstrap_review"]
    _require(cells["function_calls"] == 36 and cells["n_bootstrap_per_call"] == 1000 and cells["seed"] == 0
             and cells["max_production_recomputed_vs_stored_endpoint_difference"] == cells["max_counterfactual_vs_recomputed_production_endpoint_difference"] == 0, "cell-drop empirical review differs from adjudicated evidence")
    cell_keys = [(r["domain"], r["attack_index"]) for r in cells["cells"]]
    _require(len(cell_keys) == len(set(cell_keys)) == 12 and set(cell_keys) == {(domain, a) for domain in ("pooled", "news", "reviews") for a in range(4)}, "cell-drop review coverage differs")
    for entry in cells["cells"]:
        matrix = analyzed["matrix"] if entry["domain"] == "pooled" else analyzed["by_domain"][entry["domain"]]["matrix"]
        stored = next(r for r in matrix if r["detector_index"] == fd and r["attack_index"] == entry["attack_index"])["ci_95"]["drop"]
        _require(entry["stored_production_drop_CI95"] == stored and set(entry["actual_recomputed_CI95"]) == set(VARIANTS)
                 and all(v == stored for v in entry["actual_recomputed_CI95"].values())
                 and entry["counterfactual_max_abs_endpoint_difference_from_recomputed_production"] == dict.fromkeys(VARIANTS[1:], 0.), "empirical cell-drop interval review differs")
    return {"review_required_retained": True, "materiality_threshold_retained": .001, "verified_pair_losses": 6000,
            "primary_contrasts_with_identical_arguments": 12, "primary_argument_hashes": argument_hashes,
            "cell_drop_empirical_endpoint_difference": 0., "absolute_metric_CIs_claimed_invariant": False,
            "absolute_metrics_and_AUROC_claimed_invariant": False,
            "classification_sensitivity": {"pooled_accuracy": -.001, "pooled_fpr": .002, "reviews_accuracy": -.002, "reviews_fpr": .004}}


def _finish_original_checks(reg, source, groups, pairs, rewrites, pairing, analyzed):
    """Original Gate tail after its precision stop; same helpers and predicates."""
    authorization = reg["authorization"]
    audit._require(authorization["route"] == "quality_limited_controls" and authorization["evidence"] and authorization["claim_scope"].strip() and authorization["limitations"], "RAID quality-limited authorization is missing")
    for evidence in authorization["evidence"]:
        prior._reference(evidence, "RAID authorization evidence")
    spec = reg["analysis"]
    audit._require(spec["strata"] == {"field": "domain", "pairs_by_domain": {"news": 250, "reviews": 250}, "unit": "source_pair_id", "domain_contrasts": "descriptive_only"}, "RAID registered strata differ")
    for key in ("n_bootstrap", "contrast_bootstrap", "seed", "contrast_family_size"):
        audit._require(type(spec[key]) is int and analyzed["analysis_config"][key] == spec[key], f"RAID registered bootstrap/family differs: {key}")
    audit._require(spec["n_bootstrap"] == source["config"]["n_bootstrap"] == 1000 and spec["contrast_bootstrap"] == 20000 and spec["seed"] == 0 and spec["contrast_family_size"] == 12, "RAID primary bootstrap/family protocol differs")
    for key, value in {"bootstrap_unit": "source pair_id; both labels and all detector/condition observations kept together",
                       "stratification": "independent within-domain replacement draws at original domain size; no fixed cross-domain superblocks",
                       "drop_metric": "bootstrap_ci_diff(block_accuracy, strata=pair_domains); flatten both members inside metric",
                       "contrast_metric": "bootstrap_ci_diff(mean per-source-pair correctness loss, strata=pair_domains)",
                       "domain_contrasts": "descriptive point estimates only; no additional inferential family or domain-interaction claim"}.items():
        audit._require(analyzed["analysis_config"][key] == value, f"RAID paired/stratified analysis method differs: {key}")
    original._contrasts(analyzed["contrasts"], source, original._cells(analyzed["matrix"], source, groups, pairs))
    audit._require(set(analyzed["by_domain"]) == {"news", "reviews"}, "RAID domain coverage differs")
    for domain in ("news", "reviews"):
        selected = [pair for pair, tag in zip(pairs, pairing["pair_domains"]) if tag == domain]
        entry = analyzed["by_domain"][domain]
        audit._require(entry["n"] == 500 and entry["n_pairs"] == len(selected) == 250, "RAID domain proportions differ")
        original._contrasts(entry["contrasts_descriptive"], source, original._cells(entry["matrix"], source, groups, selected), descriptive=True)
    audit._require(analyzed["rewrite_diagnostics"] == paired.rewrite_diagnostics(rewrites, source["config"]["attacks"]), "RAID rewrite diagnostics differ")
    dimensions = {"n_rows": 1000, "n_pairs": 500, "detectors": 3, "attacks": 4, "scores": 15000, "rewrites": 2000, "matrix_cells": 12, "direct_contrasts": 12}
    for key, value in reg.get("expected", {}).items():
        audit._require(key in dimensions and value == dimensions[key], f"RAID registered expected dimension differs: {key}")


def validate(registration_path, experiment_path, analysis_path, failed_gate_path, review_path, *, adjudication_path,
             registration_sha256, experiment_sha256, analysis_sha256, failed_gate_sha256, review_sha256, adjudication_sha256, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("raid_three-detectors_post-review-acceptance_%Y%m%d-%H%M%S-%f.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    record = {"schema_version": 1, "study": "RAID", "status": "running", "original_automated_gate_passed": False,
              "post_review_acceptance": {"accepted": False}, "inputs": {}, "started_at_utc": started.isoformat().replace("+00:00", "Z"),
              "provenance": {"script_sha256": audit._hash(__file__), "python": platform.python_version(), "platform": platform.platform(),
                             "git_commit": subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()},
              "validation_scope": "Frozen automatic Gate rerun unchanged to its exact precision stop; original precision reconstruction and every remaining Gate check completed. Primary CI identity is proved from exact original call arguments; no 20k redraw. Bound independent review, not this validator, actually reran36 cell-drop bootstraps. Absolute metric intervals are not declared invariant."}
    try:
        for name, path, digest in (("registration", registration_path, registration_sha256), ("experiment", experiment_path, experiment_sha256),
                                  ("analysis", analysis_path, analysis_sha256), ("failed_gate", failed_gate_path, failed_gate_sha256),
                                  ("review", review_path, review_sha256), ("adjudication", adjudication_path, adjudication_sha256)):
            record["inputs"][name] = {"path": str(Path(path).resolve()), "sha256": digest}
            prior._verified(path, digest, name)
        reg, analyzed, failed, review = map(prior._read, (registration_path, analysis_path, failed_gate_path, review_path))
        frozen = next(r["sha256"] for r in reg["frozen_inputs"] if (ROOT / Path(r["path"])).resolve() == Path(original.__file__).resolve())
        _require(frozen == audit._hash(original.__file__) == failed["provenance"]["script_sha256"], "original frozen Gate source hash differs")
        _require(failed["status"] == "failed" and failed["gate"]["gate_passed"] is False and failed["error"]["type"] == "ValueError"
                 and failed["error"]["message"] == STOP, "original failed Gate is not the exact precision-review stop")
        for name in ("registration", "experiment", "analysis"):
            _require(failed["inputs"][name] == record["inputs"][name], "original failure input bindings differ")
        for name, source_name in (("registration", "registration"), ("raw", "experiment"), ("analysis", "analysis"), ("failed_gate", "failed_gate")):
            _require(review["inputs"][name] == record["inputs"][source_name], "independent diagnostic input bindings differ")
        decision = Path(adjudication_path).read_text()
        _require(bool(decision.strip()) and review_sha256 in decision and Path(failed_gate_path).name in decision
                 and "production64" in decision and "original_automated_gate_passed=false" in decision, "explicit bound adjudication is missing")
        replay_dir = output.parent / (output.stem + ".automatic-replay")
        try:
            original.validate(registration_path, experiment_path, analysis_path, registration_sha256=registration_sha256,
                              experiment_sha256=experiment_sha256, analysis_sha256=analysis_sha256, results_dir=replay_dir)
        except ValueError as error:
            _require(str(error) == STOP, "original replay raised a different validation failure: " + str(error))
        else:
            raise ValueError("Post-review: original precision failure was not reproduced")
        replay_files = list(replay_dir.glob("*.json"))
        _require(len(replay_files) == 1, "original replay evidence is ambiguous")
        replay = prior._read(replay_files[0])
        _require(replay["status"] == "failed" and replay["error"]["message"] == STOP, "original replay result differs")
        record["automatic_gate_replay"] = {"path": str(replay_files[0].resolve()), "sha256": audit._hash(replay_files[0]), "original_gate_still_failed": True}
        source, groups, pairs, rewrites, pairing = raid.validate_archives(experiment_path)
        record["precision_review"] = _review_evidence(source, groups, pairs, pairing, analyzed, review, review_path, reg["p2_reference"])
        _finish_original_checks(reg, source, groups, pairs, rewrites, pairing, analyzed)
        record.update(status="completed", post_review_acceptance={"accepted": True, "production_precision": "registered production64", "original_gate_override": False},
                      config=source["config"], corpus=source["corpus"], models=source["models"], source_provenance=source["provenance"], registered_analysis=reg["analysis"],
                      dimensions={"n_rows": 1000, "n_pairs": 500, "detectors": 3, "attacks": 4, "score_rows": 15000, "rewrite_rows": 2000, "primary_contrasts": 12},
                      coverage_of_original_gate={"prefix_through_precision_stop": "unchanged original validate replay",
                                                "precision_reconstruction_after_stop": "independent exact comparison via paired.precision_by_condition",
                                                "authorization_strata_counts_methods": "original tail predicates retained",
                                                "pooled_and_domain_cells_contrasts": "unchanged original _cells/_contrasts helpers",
                                                "rewrite_diagnostics_expected_dimensions": "original tail predicates retained"},
                      limitations=reg["authorization"]["limitations"] + ["Original automatic Gate remains failed; acceptance is retrospective explicit numerical reassessment.",
                                                                         "Absolute accuracy, FPR, AUROC and their intervals are not precision-invariant claims."])
    except BaseException as error:
        record.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("registration", "experiment", "analysis", "failed-gate", "review", "adjudication"):
        parser.add_argument("--" + name, type=Path, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    names = ("registration", "experiment", "analysis", "failed_gate", "review", "adjudication")
    validate(**{name + "_path": getattr(args, name) for name in names},
             **{name + "_sha256": getattr(args, name + "_sha256") for name in names}, results_dir=args.results_dir)
