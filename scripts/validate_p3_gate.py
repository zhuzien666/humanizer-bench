"""Accept Gate P3 only against its hash-frozen study registration.

This archive-only check does not run detectors, regenerate attacks, recalibrate
thresholds or repeat bootstrap draws. It rebuilds point/transition identities,
checks the registered paired-interval protocol and leaves numerical review flags
as a stop. Successful generic analysis alone is insufficient for this Gate.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench._jsonl import iter_jsonl  # noqa: E402
from scripts import analyze_p1 as audit  # noqa: E402
from scripts import analyze_p3 as analysis  # noqa: E402
from scripts.run_experiment import _model_info, _resolve_config  # noqa: E402


def _core_hash():
    digest = hashlib.sha256()
    for path in sorted((ROOT / "humanizer_bench").rglob("*.py")):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def _read(path):
    def invalid(value):
        raise ValueError(f"Nonfinite JSON constant: {value}")
    return json.loads(Path(path).read_text(), parse_constant=invalid)


def _verified(path, expected, name):
    audit._require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected), f"Invalid {name} hash")
    path = Path(path).resolve()
    audit._require(audit._hash(path) == expected, f"{name} hash mismatch")
    return path


def _reference(reference, name):
    path = Path(reference["path"])
    return _verified(path if path.is_absolute() else ROOT / path, reference["sha256"], name)


def _utc(value):
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    audit._require(instant.tzinfo is not None, "Timestamp must include a UTC offset")
    return instant.astimezone(timezone.utc)


def _interval(value, name, lower, upper):
    audit._require(isinstance(value, (list, tuple)) and len(value) == 2
                   and all(type(v) in (int, float) and math.isfinite(v) for v in value)
                   and lower <= value[0] <= value[1] <= upper, f"Invalid paired interval: {name}")


def _committed_registration(path, expected_hash, code_commit, run_commit):
    audit._require(all(isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit)
                       for commit in (code_commit, run_commit)), "Invalid source git commit")
    try:
        relative = path.resolve().relative_to(ROOT)
    except ValueError:
        return {"checked": False, "reason": "registration is outside the repository"}
    committed = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{run_commit}:{relative.as_posix()}"])
    audit._require(hashlib.sha256(committed).hexdigest() == expected_hash, "Run commit does not contain the frozen registration bytes")
    ancestor = subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", code_commit, run_commit], capture_output=True)
    audit._require(ancestor.returncode == 0, "Registered source commit is not an ancestor of the run commit")
    return {"checked": True, "registration_in_run_commit": run_commit, "registered_source_ancestor": code_commit}


def _models(source, components):
    expected = _model_info(components)
    key = lambda row: (row["component"], row.get("attack_index"), row["model_id"])
    actual = source["models"]
    audit._require(len({key(row) for row in actual}) == len(actual), "Duplicate model metadata")
    indexed = {key(row): row for row in actual}
    audit._require(set(indexed) == {key(row) for row in expected}, "Model metadata coverage differs from frozen configuration")
    cached = {}
    if "reuse_rewrites_from" in source["config"]:
        reference = source["config"]["reuse_rewrites_from"]
        original_path = _reference(reference, "cached rewrite summary")
        original = _read(original_path)
        reused = source["rewrite_reuse"]
        audit._require(reused["source_models"] == original["models"], "Cached model metadata differs from original archive")
        cached = {key(row): row for row in original["models"] if row.get("attack_index") is not None}
    variable = {"loaded_in_current_run", "model_config", "quantization", "runtime_versions", "device_info",
                "chat_template_sha256", "effective_generation_config"}
    for configured in expected:
        row = indexed[key(configured)]
        for name, value in configured.items():
            if name not in variable and value is not None:
                audit._require(row.get(name) == value, f"Frozen model metadata differs: {key(row)} {name}")
        if row.get("loaded_in_current_run") is False:
            audit._require(key(row) in cached, "Attack model was not loaded and lacks verified cached provenance")
            row = cached[key(row)]
            for name in ("model_id", "revision", "requested_revision"):
                if configured.get(name) is not None:
                    audit._require(row.get(name) == configured[name], f"Cached model metadata differs: {name}")
        audit._require(isinstance(row.get("device"), str) and row["device"], "Model device metadata is missing")
        if row.get("component") == "instruct_paraphrase":
            audit._require(isinstance(row.get("model_config"), dict) and isinstance(row.get("quantization"), dict)
                           and isinstance(row.get("device_info"), dict) and isinstance(row.get("runtime_versions"), dict)
                           and re.fullmatch(r"[0-9a-f]{64}", row.get("chat_template_sha256") or ""), "Instruction model resource/runtime metadata is incomplete")
        else:
            audit._require(isinstance(row.get("dtype"), str) and row["dtype"], "Model dtype metadata is missing")
        requested = configured.get("requested_revision", configured.get("revision"))
        audit._require(row.get("resolved_revision") in (None, requested), "Actual model revision differs from registered revision")
        if "generation_overrides" in configured:
            effective = row.get("effective_generation_config")
            audit._require(isinstance(effective, dict) and all(effective.get(k) == v for k, v in configured["generation_overrides"].items()),
                           "Effective generation settings differ from frozen settings")
    for spec in source["config"]["attacks"]:
        params = spec["params"]
        if "wordnet_path" in params:
            _verified(params["wordnet_path"], params["wordnet_sha256"], "WordNet resource")


def _matrix(analyzed, source, groups, pairs, attack_count):
    expected = {(d, a) for d in range(3) for a in range(attack_count)}
    cells = analyzed["matrix"]
    actual = [(row["detector_index"], row["attack_index"]) for row in cells]
    audit._require(len(actual) == len(set(actual)) and set(actual) == expected, "Analyzed matrix grid differs from registered study")
    indexed = {}
    for row in cells:
        d, a = row["detector_index"], row["attack_index"]
        audit._require(row["detector"] == source["config"]["detectors"][d]["name"]
                       and row["attack"] == source["config"]["attacks"][a]["name"]
                       and row["n"] == 4000 and row["n_pairs"] == 2000, "Analyzed cell identity/population differs")
        before, after = audit._metrics(groups[d, None]), audit._metrics(groups[d, a])
        rebuilt = {"acc_clean": before["accuracy"], "acc_attacked": after["accuracy"], "drop": before["accuracy"] - after["accuracy"],
                   "fpr_clean": before["fpr"], "fpr_attacked": after["fpr"], "auc_clean": before["auc"], "auc_attacked": after["auc"],
                   "abstention_clean": before["abstention_rate"], "abstention_attacked": after["abstention_rate"]}
        for name, value in rebuilt.items():
            audit._close(row[name], value, f"analyzed {name}")
        loss = [(sum(groups[d, None][i]["prediction"] == groups[d, None][i]["label"] for i in pair)
                 - sum(groups[d, a][i]["prediction"] == groups[d, a][i]["label"] for i in pair)) / 2 for pair in pairs]
        audit._close(sum(loss) / len(loss), row["drop"], "paired drop direction")
        audit._require(row["transitions"] == audit.transition_analysis(groups[d, None], groups[d, a], row["detector"]), "Saved transition identities differ")
        for name in ("acc_clean", "acc_attacked", "fpr_clean", "fpr_attacked", "abstention_clean", "abstention_attacked", "drop"):
            _interval(row["ci_95"][name], name, -1 if name == "drop" else 0, 1)
        audit._require(row["ci_95"]["fpr_clean"] == row["ci_95"]["fpr_attacked"], "Paired human FPR intervals changed")
        indexed[d, a] = row
    family = len(list(combinations(range(3), 2))) * attack_count
    contrasts = analyzed["contrasts"]
    expected_contrasts = {(a, first, second) for a in range(attack_count) for first, second in combinations(range(3), 2)}
    identities = [(row["attack_index"], row["detector_a_index"], row["detector_b_index"]) for row in contrasts]
    audit._require(len(identities) == len(set(identities)) and set(identities) == expected_contrasts, "Direct contrast grid differs from registered study")
    for row in contrasts:
        a, first, second = row["attack_index"], row["detector_a_index"], row["detector_b_index"]
        audit._require(row["attack"] == source["config"]["attacks"][a]["name"]
                       and row["detector_a"] == source["config"]["detectors"][first]["name"]
                       and row["detector_b"] == source["config"]["detectors"][second]["name"], "Contrast names/indices differ")
        audit._close(row["contrast"], indexed[first, a]["drop"] - indexed[second, a]["drop"], "direct contrast direction")
        audit._require(row["family_size"] == family, "Contrast family size differs")
        audit._close(row["per_contrast_family_confidence"], 1 - .05 / family, "Bonferroni confidence")
        audit._require(row["sign"] == "drop(detector_a) minus drop(detector_b); positive means a loses more accuracy", "Contrast sign declaration differs")
        _interval(row["pointwise_ci_95"], "contrast pointwise", -2, 2)
        _interval(row["familywise_ci_95"], "contrast familywise", -2, 2)
        audit._require(row["familywise_ci_95"][0] <= row["pointwise_ci_95"][0]
                       and row["familywise_ci_95"][1] >= row["pointwise_ci_95"][1], "Familywise interval does not contain pointwise interval")
    audit._require(analyzed["analysis_config"]["contrast_family_size"] == family, "Analysis contrast family differs")
    return family


def validate(registration_path, experiment_path, analysis_path, *, registration_sha256, experiment_sha256, analysis_sha256,
             results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("hf-matched_three-detectors_p3-gate_%Y%m%d-%H%M%S-%f.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    record = {"schema_version": 1, "study": "P3", "status": "running", "started_at_utc": started.isoformat().replace("+00:00", "Z"),
              "gate": {"gate_passed": False}, "inputs": {},
              "provenance": {"script_sha256": audit._hash(__file__), "python": platform.python_version(), "platform": platform.platform()},
              "interval_verification": "Archive-derived points/transitions and registered paired CI structure/provenance checked; bootstrap draws are not rerun."}
    try:
        for name, path, expected in (("registration", registration_path, registration_sha256), ("experiment", experiment_path, experiment_sha256),
                                     ("analysis", analysis_path, analysis_sha256)):
            record["inputs"][name] = {"path": str(Path(path).resolve()), "sha256": expected}
            _verified(path, expected, name)
        registration, raw, analyzed = _read(registration_path), _read(experiment_path), _read(analysis_path)
        audit._require(registration["schema_version"] == 1 and registration["study"] == "P3" and registration["status"] == "frozen", "Study registration is not frozen P3 schema 1")
        for reference in registration.get("frozen_inputs", []):
            _reference(reference, "frozen input")
        config_path = _reference(registration["config"], "frozen configuration")
        config, components = _resolve_config(_read(config_path))
        audit._require(raw["status"] == analyzed["status"] == "completed", "Raw experiment and analyzed artifacts must be completed")
        audit._require(raw["config"] == analyzed["config"] == config, "Executed/analyzed configuration differs from frozen configuration")
        audit._require(len(config["detectors"]) == 3 and {spec["name"] for spec in config["detectors"]} == {"heuristic", "perplexity", "fast_detect_gpt"}, "Gate P3 requires the three approved detectors")
        attack_count = len(config["attacks"])
        dimensions = {"n_rows": 4000, "n_pairs": 2000, "detectors": 3, "attacks": attack_count,
                      "scores": 4000 * 3 * (1 + attack_count), "rewrites": 2000 * attack_count,
                      "matrix_cells": 3 * attack_count, "direct_contrasts": 3 * attack_count}
        for name, value in registration.get("expected", {}).items():
            audit._require(name in dimensions and value == dimensions[name], f"Registered expected dimension differs: {name}")
        if "contrast_family_size" in registration["analysis"]:
            audit._require(registration["analysis"]["contrast_family_size"] == 3 * attack_count, "Registered contrast family differs")
        audit._require(attack_count > 0 and config["seed"] == config["ci_seed"] == 0 and config["threshold"] == .5 and config["with_ci"] is False, "Frozen operational/interval protocol differs")
        audit._require(raw["corpus"]["n"] == 4000 and raw["corpus"]["counts_by_label"] == {"0": 2000, "1": 2000}, "Gate P3 population must retain 4,000 rows, 2,000 per class")
        audit._require(_utc(registration["registered_at_utc"]) < _utc(raw["started_at_utc"]), "Study must be registered before raw experiment starts")
        audit._require(_utc(raw["started_at_utc"]) <= _utc(raw["finished_at_utc"]) <= _utc(analyzed["started_at_utc"]), "Raw/analysis timestamps are out of order")
        authorization = registration["authorization"]
        audit._require(authorization["route"] == "quality_limited_controls" and isinstance(authorization["claim_scope"], str) and authorization["claim_scope"].strip()
                       and authorization["limitations"] and all(isinstance(value, str) and value.strip() for value in authorization["limitations"])
                       and authorization["evidence"], "Quality-limited authorization/claim boundary is incomplete")
        for evidence in authorization["evidence"]:
            _reference(evidence, "quality-limited authorization evidence")
        record["authorization"] = authorization
        corpus_path = _reference(registration["corpus"], "P1 corpus")
        audit._require(config["dataset"]["name"] == "hf-matched" and Path(config["dataset"]["params"]["path"]).resolve() == corpus_path
                       and config["dataset"]["params"]["sha256"] == registration["corpus"]["sha256"], "Frozen P1 dataset binding differs")
        preparation = _reference(registration["corpus"]["preparation_manifest"], "P1 preparation manifest")
        prepared = _read(preparation)
        audit._require(prepared["status"] == "completed" and prepared["corpus_artifact"]["sha256"] == registration["corpus"]["sha256"], "P1 preparation binding differs")
        p2_path = _reference(registration["p2_reference"], "P2 reference")
        p2 = _read(p2_path)
        audit._require(p2["status"] == "completed" and p2["gate"]["gate_passed"] is True, "Frozen P2 reference did not pass")
        cutoff = registration["p2_reference"]["criterion_threshold"]
        fd = next(spec for spec in config["detectors"] if spec["name"] == "fast_detect_gpt")
        audit._require(cutoff == p2["calibration"]["criterion_threshold"] == fd["params"]["criterion_threshold"], "P2 production cutoff changed")
        audit._require(fd["params"]["precision_audit"] is True, "Same-forward precision archive is disabled")
        for name in ("model_name", "revision", "max_length"):
            audit._require(fd["params"][name] == p2["config"]["model"][name], "P2 model settings changed")
        registered_source = registration["source_provenance"]
        for name in ("versions", "python", "platform", "machine"):
            if name in registered_source:
                audit._require(raw["provenance"].get(name) == registered_source[name], f"Frozen runtime differs: {name}")
        for name, actual in (("runner_sha256", audit._hash(ROOT / "scripts/run_experiment.py")), ("core_sha256", _core_hash())):
            audit._require(registered_source[name] == raw["provenance"][name] == actual, f"Frozen source hash differs: {name}")
        audit._require(registration["analysis_script_sha256"] == audit._hash(analysis.__file__) == analyzed["provenance"]["script_sha256"], "Frozen analysis script hash differs")
        record["registration_commit"] = _committed_registration(Path(registration_path), registration_sha256, registered_source["git_commit"], raw["provenance"]["git_commit"])
        audit._require(analyzed["source_provenance"] == raw["provenance"] and analyzed["models"] == raw["models"] and analyzed["corpus"] == raw["corpus"], "Analyzed metadata differs from raw source")
        audit._require({"torch", "transformers", "datasets"} <= set(raw["provenance"]["versions"])
                       and all(raw["provenance"]["versions"][name] for name in ("torch", "transformers", "datasets")), "Runtime version metadata is incomplete")
        for name, expected in (("path", str(Path(experiment_path).resolve())), ("sha256", experiment_sha256),
                               ("score_artifact", raw["score_artifact"]), ("rewrite_artifact", raw["rewrite_artifact"])):
            audit._require(analyzed["source"][name] == expected, f"Analysis source binding differs: {name}")
        for name, expected in (("score_artifact", 4000 * 3 * (1 + attack_count)), ("rewrite_artifact", 2000 * attack_count)):
            manifest = raw[name]
            audit._require(manifest["complete"] is True and manifest["row_count"] == manifest["expected_rows"] == expected, f"Gate {name} population differs")
        source, groups, pairs, rewrites, pairing = analysis.validate_archives(experiment_path)
        audit._require(pairing["n_pairs"] == pairing["equal_word_length_pairs"] == pairing["equal_character_length_pairs"] == 2000, "Gate P3 requires all 2,000 saved pairs with exact matched lengths")
        audit._require(analyzed["pairing"] == pairing and pairing["preparation_manifest"]["path"] == str(preparation)
                       and pairing["preparation_manifest"]["sha256"] == registration["corpus"]["preparation_manifest"]["sha256"], "Analyzed saved-pair/preparation binding differs")
        for row in iter_jsonl(corpus_path.read_bytes()):
            audit._require(type(row["candidate_row_id"]) is int and row["candidate_row_id"] >= 0
                           and row["word_count"] == len(row["text"].split()) and row["char_count"] == len(row["text"])
                           and type(row["fold"]) is int, "Frozen candidate/length/fold metadata is invalid")
        _models(source, components)
        if "models" in registration:
            audit._require(len(registration["models"]) == len(source["models"]), "Registered model coverage differs")
            for registered in registration["models"]:
                matching = [row for row in source["models"] if (row["component"], row["model_id"], row["revision"])
                            == (registered["component"], registered["model_id"], registered["revision"])]
                audit._require(len(matching) == 1, "Registered model identity/revision differs")
                for name in ("tokenizer_revision", "criterion_threshold"):
                    if name in registered:
                        audit._require(matching[0].get(name) == registered[name], f"Registered model setting differs: {name}")
        for name in ("n_bootstrap", "contrast_bootstrap", "seed"):
            value = registration["analysis"][name]
            audit._require(type(value) is int and (value >= 0 if name == "seed" else value > 0)
                           and analyzed["analysis_config"][name] == value, f"Registered bootstrap protocol differs: {name}")
        audit._require(config["n_bootstrap"] == registration["analysis"]["n_bootstrap"] and registration["analysis"]["seed"] == 0, "Frozen bootstrap seed/count differs")
        for name, expected in (("drop_metric", "bootstrap_ci_diff(block_accuracy), flatten both members inside metric"),
                               ("contrast_metric", "bootstrap_ci_diff(mean per-pair correctness loss)"),
                               ("family_correction", "Bonferroni familywise 95% intervals in addition to pointwise 95% intervals")):
            audit._require(analyzed["analysis_config"][name] == expected, f"Registered paired interval method differs: {name}")
        family = _matrix(analyzed, source, groups, pairs, attack_count)
        audit._require(analyzed["rewrite_diagnostics"] == analysis.rewrite_diagnostics(rewrites, config["attacks"]), "Rewrite diagnostics differ from archived outputs")
        precision = analyzed["precision_audit"]
        audit._require(precision["complete"] is True and precision["review_required"] is False
                       and all(row["complete"] is True and row["review_required"] is False and row["invalid_reference_rows"] == [] for row in precision["conditions"]),
                       "Unresolved precision audit review flag or incomplete reference archive")
        rebuilt_precision = analysis.precision_by_condition(source, groups, p2_path)
        audit._require(precision == rebuilt_precision, "Saved precision audit differs from frozen-reference reconstruction")
        record.update(source_provenance=raw["provenance"], analysis_provenance=analyzed["provenance"],
                      registered_analysis=registration["analysis"], config=config,
                      gate={"gate_passed": True, "n": 4000, "n_pairs": 2000, "n_detectors": 3, "n_attacks": attack_count,
                            "score_rows": 4000 * 3 * (1 + attack_count), "rewrite_rows": 2000 * attack_count, "contrasts": family},
                      limitations=authorization["limitations"], status="completed")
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
    for name in ("registration", "experiment", "analysis"):
        parser.add_argument("--" + name, type=Path, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    validate(args.registration, args.experiment, args.analysis, registration_sha256=args.registration_sha256,
             experiment_sha256=args.experiment_sha256, analysis_sha256=args.analysis_sha256, results_dir=args.results_dir)
