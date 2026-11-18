"""Accept the frozen RAID transfer study without model calls or bootstrap reruns."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
from pathlib import Path
import platform
import sys
import time
import traceback
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench._jsonl import iter_jsonl  # noqa: E402
from scripts import analyze_p1 as audit  # noqa: E402
from scripts import analyze_p3 as paired  # noqa: E402
from scripts import analyze_raid as raid  # noqa: E402
from scripts import validate_p3_gate as prior  # noqa: E402
from scripts.run_experiment import _resolve_config  # noqa: E402


def _source_metadata(metadata, prepared, pairing):
    indexed = defaultdict(list)
    for i, row in enumerate(metadata):
        indexed[row["pair_id"]].append(i)
        for field in ("source_id", "human_source_id", "ai_generation_id", "raid_id", "adv_source_id"):
            try:
                UUID(row[field])
            except (ValueError, TypeError, AttributeError) as error:
                raise ValueError(f"Invalid RAID source UUID: {field}") from error
        audit._require(type(row["fold"]) is int and 0 <= row["fold"] < 5
                       and row["word_count"] == len(row["text"].split()) and row["char_count"] == len(row["text"]), "RAID fold/length metadata differs")
    pairs = [sorted(indexed[value], key=lambda i: metadata[i]["label"]) for value in pairing["pair_id_order"]]
    info = raid.validate_source_pairs(metadata, pairs)
    expected = prepared["pairing"]
    audit._require(expected["n_pairs"] == 500 and expected["selected_source_ids"] == info["source_ids_in_pair_order"], "RAID preparation source IDs differ")
    audit._require(expected["selected_title_count"] == info["unique_domain_titles"], "RAID preparation title count differs")
    titles = lambda rows, key: sorted((r["domain"], r["title"], r[key]) for r in rows)
    audit._require(titles(expected["duplicate_title_counts"], "n_pairs") == titles(info["repeated_title_source_blocks"], "n_source_pairs"), "RAID repeated-title blocks differ")
    counts = Counter((r["domain"], r["fold"], r["label"]) for r in metadata)
    declared = {(r["domain"], r["fold"], r["label"]): r["n"] for r in expected["fold_label_domain_counts"]}
    audit._require(dict(counts) == declared == {(d, f, y): 50 for d in ("news", "reviews") for f in range(5) for y in (0, 1)}, "RAID domain/fold/label allocation differs")


def _config(path):
    config = prior._read(path)
    name = config["dataset"]["name"]
    audit._require(name in ("hf-matched", "raid-source-paired"), "Unknown saved RAID dataset adapter")
    # The alias is script-level only. This also permits read-only validation
    # before that adapter is added to the experiment runner.
    effective, components = _resolve_config(config | {"dataset": config["dataset"] | {"name": "hf-matched"}})
    effective["dataset"]["name"] = name
    return effective, components


def _cells(rows, source, groups, pairs):
    attack_count = len(source["config"]["attacks"])
    keys = [(r["detector_index"], r["attack_index"]) for r in rows]
    audit._require(len(keys) == len(set(keys)) and set(keys) == {(d, a) for d in range(3) for a in range(attack_count)}, "RAID matrix grid differs")
    losses = {}
    for row in rows:
        d, a = row["detector_index"], row["attack_index"]
        audit._require(row["n"] == len(pairs) * 2 and row["n_pairs"] == len(pairs)
                       and row["detector"] == source["config"]["detectors"][d]["name"]
                       and row["attack"] == source["config"]["attacks"][a]["name"], "RAID cell identity/population differs")
        clean, attacked = raid._subset(groups[d, None], pairs), raid._subset(groups[d, a], pairs)
        before, after = audit._metrics(clean), audit._metrics(attacked)
        for name, value in {"acc_clean": before["accuracy"], "acc_attacked": after["accuracy"], "drop": before["accuracy"] - after["accuracy"],
                            "fpr_clean": before["fpr"], "fpr_attacked": after["fpr"], "auc_clean": before["auc"], "auc_attacked": after["auc"],
                            "abstention_clean": before["abstention_rate"], "abstention_attacked": after["abstention_rate"]}.items():
            audit._close(row[name], value, f"RAID {name}")
        losses[d, a] = [(sum(groups[d, None][i]["prediction"] == groups[d, None][i]["label"] for i in pair)
                         - sum(groups[d, a][i]["prediction"] == groups[d, a][i]["label"] for i in pair)) / 2 for pair in pairs]
        audit._close(sum(losses[d, a]) / len(pairs), row["drop"], "source-pair drop direction")
        audit._require(row["transitions"] == audit.transition_analysis(clean, attacked, row["detector"]), "RAID transition identity differs")
        for name in ("acc_clean", "acc_attacked", "fpr_clean", "fpr_attacked", "abstention_clean", "abstention_attacked", "drop"):
            prior._interval(row["ci_95"][name], name, -1 if name == "drop" else 0, 1)
        audit._require(row["ci_95"]["fpr_clean"] == row["ci_95"]["fpr_attacked"], "Human FPR intervals changed")
    return losses


def _contrasts(rows, source, losses, *, descriptive=False):
    attack_count = len(source["config"]["attacks"])
    keys = [(r["attack_index"], r["detector_a_index"], r["detector_b_index"]) for r in rows]
    audit._require(len(keys) == len(set(keys)) and set(keys) == {(a, x, y) for a in range(attack_count) for x, y in combinations(range(3), 2)}, "RAID contrast grid differs")
    for row in rows:
        a, x, y = row["attack_index"], row["detector_a_index"], row["detector_b_index"]
        audit._require(row["attack"] == source["config"]["attacks"][a]["name"]
                       and row["detector_a"] == source["config"]["detectors"][x]["name"]
                       and row["detector_b"] == source["config"]["detectors"][y]["name"], "RAID contrast name/index differs")
        audit._close(row["contrast"], (sum(losses[x, a]) - sum(losses[y, a])) / len(losses[x, a]), "RAID direct contrast direction")
        audit._require(row["sign"] == "drop(detector_a) minus drop(detector_b); positive means a loses more accuracy", "RAID contrast sign differs")
        inference = {"pointwise_ci_95", "familywise_ci_95", "family_size", "per_contrast_family_confidence"}
        if descriptive:
            audit._require(not inference.intersection(row) and row.get("scope") == "Descriptive domain point estimate only; not an additional confirmatory family or a domain-interaction test.", "Domain contrast must remain descriptive only")
        else:
            audit._require(row["family_size"] == 3 * attack_count, "RAID primary contrast family differs")
            audit._close(row["per_contrast_family_confidence"], 1 - .05 / (3 * attack_count), "RAID family confidence")
            for name in ("pointwise_ci_95", "familywise_ci_95"):
                prior._interval(row[name], name, -2, 2)
            audit._require(row["familywise_ci_95"][0] <= row["pointwise_ci_95"][0] and row["familywise_ci_95"][1] >= row["pointwise_ci_95"][1], "RAID familywise interval is not nested")


def validate(registration_path, experiment_path, analysis_path, *, registration_sha256, experiment_sha256, analysis_sha256, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("raid_three-detectors_transfer-gate_%Y%m%d-%H%M%S-%f.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    record = {"schema_version": 1, "study": "RAID", "status": "running", "gate": {"gate_passed": False}, "inputs": {},
              "started_at_utc": started.isoformat().replace("+00:00", "Z"),
              "provenance": {"script_sha256": audit._hash(__file__), "python": platform.python_version(), "platform": platform.platform()},
              "interval_verification": "Points, drops, contrasts, transitions and precision reconstructed; frozen code, source-pair/domain method, seed/draw/family and legal nested CI structure checked; bootstrap CIs not independently redrawn."}
    try:
        for name, path, digest in (("registration", registration_path, registration_sha256), ("experiment", experiment_path, experiment_sha256), ("analysis", analysis_path, analysis_sha256)):
            record["inputs"][name] = {"path": str(Path(path).resolve()), "sha256": digest}
            prior._verified(path, digest, name)
        reg, raw, analyzed = map(prior._read, (registration_path, experiment_path, analysis_path))
        audit._require(reg["schema_version"] == 1 and reg["study"] == "RAID" and reg["status"] == "frozen", "RAID registration is not frozen schema 1")
        for ref in reg.get("frozen_inputs", []):
            prior._reference(ref, "frozen input")
        config, components = _config(prior._reference(reg["config"], "frozen configuration"))
        audit._require(raw["status"] == analyzed["status"] == "completed" and analyzed["study"] == "RAID", "RAID experiment/analysis did not complete")
        audit._require(all(isinstance(raw["provenance"]["versions"].get(name), str) and raw["provenance"]["versions"][name]
                           for name in ("torch", "transformers", "datasets")), "RAID runtime version metadata is incomplete")
        audit._require(config == raw["config"] == analyzed["config"], "RAID executed/analyzed configuration differs")
        audit._require(len(config["detectors"]) == 3 and {r["name"] for r in config["detectors"]} == {"heuristic", "perplexity", "fast_detect_gpt"}
                       and len(config["attacks"]) == 4 and config["seed"] == config["ci_seed"] == 0 and config["threshold"] == .5 and config["with_ci"] is False, "RAID frozen three-detector/four-control protocol differs")
        p3_path = prior._reference(reg["p3_reference"], "P3 Gate reference")
        p3 = prior._read(p3_path)
        audit._require(p3["study"] == "P3" and p3["status"] == "completed" and p3["gate"]["gate_passed"] is True, "P3 Gate did not pass")
        audit._require(all(p3["gate"].get(key) == value for key, value in {"n": 4000, "n_pairs": 2000, "n_detectors": 3, "n_attacks": 4, "contrasts": 12}.items()), "P3 Gate population/family differs")
        audit._require(prior._utc(p3["finished_at_utc"]) < prior._utc(reg["registered_at_utc"]) < prior._utc(raw["started_at_utc"]), "P3 Gate and registration must finish before RAID inference")
        audit._require(prior._utc(raw["started_at_utc"]) <= prior._utc(raw["finished_at_utc"]) <= prior._utc(analyzed["started_at_utc"]), "RAID artifact timestamps differ")
        audit._require(all(config[k] == p3["config"][k] for k in ("detectors", "attacks")), "P3/RAID detector or control settings changed")
        for key, actual in (("runner_sha256", audit._hash(ROOT / "scripts/run_experiment.py")), ("core_sha256", prior._core_hash())):
            audit._require(reg["source_provenance"][key] == raw["provenance"][key] == actual, f"RAID frozen source hash differs: {key}")
        audit._require(raw["provenance"]["core_sha256"] == p3["source_provenance"]["core_sha256"], "P3/RAID core model implementation changed")
        for key in ("versions", "python", "platform", "machine"):
            if key in reg["source_provenance"]:
                audit._require(raw["provenance"].get(key) == reg["source_provenance"][key], f"RAID frozen runtime differs: {key}")
        audit._require(reg["analysis_script_sha256"] == audit._hash(raid.__file__) == analyzed["provenance"]["script_sha256"], "RAID frozen analysis hash differs")
        helpers = analyzed["provenance"].get("helper_sha256", {})
        audit._require(set(helpers) == {"scripts/analyze_p1.py", "scripts/analyze_p3.py", "humanizer_bench/metrics/core.py", "humanizer_bench/_jsonl.py"}, "RAID analysis helper metadata is incomplete")
        for name, digest in helpers.items():
            prior._verified(ROOT / name, digest, "RAID analysis helper")
        record["registration_commit"] = prior._committed_registration(Path(registration_path), registration_sha256, reg["source_provenance"]["git_commit"], raw["provenance"]["git_commit"])
        corpus_path = prior._reference(reg["corpus"], "RAID corpus")
        audit._require(Path(config["dataset"]["params"]["path"]).resolve() == corpus_path and config["dataset"]["params"]["sha256"] == reg["corpus"]["sha256"], "RAID frozen corpus binding differs")
        prepared_path = prior._reference(reg["corpus"]["preparation_manifest"], "RAID preparation manifest")
        prepared = prior._read(prepared_path)
        audit._require(prepared["status"] == "completed" and prepared["corpus_artifact"]["complete"] is True and prepared["corpus_artifact"]["sha256"] == reg["corpus"]["sha256"], "RAID preparation corpus binding differs")
        source, groups, pairs, rewrites, pairing = raid.validate_archives(experiment_path)
        audit._require(source["corpus"]["n"] == 1000 and source["corpus"]["counts_by_label"] == {"0": 500, "1": 500}
                       and source["score_artifact"]["row_count"] == 15000 and source["rewrite_artifact"]["row_count"] == 2000, "RAID complete archive population differs")
        audit._require(analyzed["pairing"] == pairing and pairing["preparation_manifest"]["path"] == str(prepared_path)
                       and pairing["preparation_manifest"]["sha256"] == reg["corpus"]["preparation_manifest"]["sha256"], "RAID source-pair/preparation binding differs")
        _source_metadata(list(iter_jsonl(corpus_path.read_bytes())), prepared, pairing)
        audit._require(analyzed["corpus"] == source["corpus"] and analyzed["models"] == source["models"] and analyzed["source_provenance"] == source["provenance"], "RAID analyzed source metadata differs")
        for key, value in (("path", str(Path(experiment_path).resolve())), ("sha256", experiment_sha256), ("score_artifact", source["score_artifact"]), ("rewrite_artifact", source["rewrite_artifact"])):
            audit._require(analyzed["source"][key] == value, f"RAID analysis source binding differs: {key}")
        prior._models(source, components)
        p2_path = prior._reference(reg["p2_reference"], "P2 reference")
        p2 = prior._read(p2_path)
        fd = next(row for row in config["detectors"] if row["name"] == "fast_detect_gpt")
        audit._require(fd["params"]["criterion_threshold"] == reg["p2_reference"]["criterion_threshold"] == p2["calibration"]["criterion_threshold"] and fd["params"]["precision_audit"] is True, "P2 fixed cutoff/precision changed")
        precision = analyzed["precision_audit"]
        audit._require(precision["complete"] is True and precision["review_required"] is False, "RAID precision audit is incomplete or requires review")
        audit._require(precision == paired.precision_by_condition(source, groups, p2_path), "RAID precision audit differs from archived frozen-cutoff statistics")
        authorization = reg["authorization"]
        audit._require(authorization["route"] == "quality_limited_controls" and authorization["evidence"] and authorization["claim_scope"].strip() and authorization["limitations"], "RAID quality-limited authorization is missing")
        for evidence in authorization["evidence"]:
            prior._reference(evidence, "RAID authorization evidence")
        spec = reg["analysis"]
        audit._require(spec["strata"] == {"field": "domain", "pairs_by_domain": {"news": 250, "reviews": 250}, "unit": "source_pair_id", "domain_contrasts": "descriptive_only"}, "RAID registered strata differ")
        for key in ("n_bootstrap", "contrast_bootstrap", "seed", "contrast_family_size"):
            audit._require(type(spec[key]) is int and analyzed["analysis_config"][key] == spec[key], f"RAID registered bootstrap/family differs: {key}")
        audit._require(spec["n_bootstrap"] == config["n_bootstrap"] == 1000 and spec["contrast_bootstrap"] == 20000 and spec["seed"] == 0 and spec["contrast_family_size"] == 12, "RAID primary bootstrap/family protocol differs")
        for key, value in {"bootstrap_unit": "source pair_id; both labels and all detector/condition observations kept together",
                           "stratification": "independent within-domain replacement draws at original domain size; no fixed cross-domain superblocks",
                           "drop_metric": "bootstrap_ci_diff(block_accuracy, strata=pair_domains); flatten both members inside metric",
                           "contrast_metric": "bootstrap_ci_diff(mean per-source-pair correctness loss, strata=pair_domains)",
                           "domain_contrasts": "descriptive point estimates only; no additional inferential family or domain-interaction claim"}.items():
            audit._require(analyzed["analysis_config"][key] == value, f"RAID paired/stratified analysis method differs: {key}")
        losses = _cells(analyzed["matrix"], source, groups, pairs)
        _contrasts(analyzed["contrasts"], source, losses)
        audit._require(set(analyzed["by_domain"]) == {"news", "reviews"}, "RAID domain coverage differs")
        for domain in ("news", "reviews"):
            selected = [pair for pair, tag in zip(pairs, pairing["pair_domains"]) if tag == domain]
            entry = analyzed["by_domain"][domain]
            audit._require(entry["n"] == 500 and entry["n_pairs"] == len(selected) == 250, "RAID domain proportions differ")
            _contrasts(entry["contrasts_descriptive"], source, _cells(entry["matrix"], source, groups, selected), descriptive=True)
        audit._require(analyzed["rewrite_diagnostics"] == paired.rewrite_diagnostics(rewrites, config["attacks"]), "RAID rewrite diagnostics differ")
        dimensions = {"n_rows": 1000, "n_pairs": 500, "detectors": 3, "attacks": 4, "scores": 15000, "rewrites": 2000, "matrix_cells": 12, "direct_contrasts": 12}
        for key, value in reg.get("expected", {}).items():
            audit._require(key in dimensions and value == dimensions[key], f"RAID registered expected dimension differs: {key}")
        record.update(status="completed", gate={"gate_passed": True, "n": 1000, "n_pairs": 500, "n_detectors": 3, "n_attacks": 4, "score_rows": 15000, "rewrite_rows": 2000, "contrasts": 12},
                      config=config, pairing=pairing, p3_reference=reg["p3_reference"], source_provenance=source["provenance"], analysis_provenance=analyzed["provenance"],
                      authorization=authorization, limitations=authorization["limitations"], registered_analysis=spec)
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
