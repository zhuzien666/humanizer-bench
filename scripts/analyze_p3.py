"""Rebuild a detector/attack matrix from immutable archives using paired blocks.

No model inference, attack regeneration, threshold fitting or data download occurs.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import re
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench._jsonl import iter_jsonl  # noqa: E402
from humanizer_bench.datasets import SavedCorpusDataset  # noqa: E402
from humanizer_bench.metrics import (  # noqa: E402
    abstention_rate, accuracy, bootstrap_ci, bootstrap_ci_diff, false_positive_rate,
)
from scripts import analyze_p1 as audit  # noqa: E402
from scripts.run_experiment import _corpus_info  # noqa: E402


def _flatten(blocks):
    return [value for block in blocks for value in block]


def block_accuracy(labels, predictions):
    return accuracy(_flatten(labels), _flatten(predictions))


def _block_fpr(labels, predictions):
    return false_positive_rate(_flatten(labels), _flatten(predictions))


def _block_abstention(labels, scores):
    return abstention_rate(_flatten(scores))


def mean_loss(labels, losses):
    return sum(losses) / len(losses)


def contrast_ci(loss_a, loss_b, *, n_bootstrap=4000, family_size=12, seed=0):
    truth = [0] * len(loss_a)
    parameters = dict(n_bootstrap=n_bootstrap, seed=seed)
    return {
        "contrast": mean_loss(truth, loss_a) - mean_loss(truth, loss_b),
        "pointwise_ci_95": list(bootstrap_ci_diff(mean_loss, truth, loss_a, loss_b, ci=0.95, **parameters)),
        "familywise_ci_95": list(bootstrap_ci_diff(mean_loss, truth, loss_a, loss_b, ci=1 - 0.05 / family_size, **parameters)),
        "family_size": family_size, "per_contrast_family_confidence": 1 - 0.05 / family_size,
    }


def _read_artifact(summary_path, manifest, expected):
    path = summary_path.parent / manifest["path"]
    audit._require(manifest["complete"] and manifest["schema_version"] == 1, "Incomplete or unsupported rewrite archive")
    audit._require(audit._hash(path) == manifest["sha256"], "Rewrite archive hash mismatch")
    rows = list(iter_jsonl(path.read_bytes()))
    audit._require(len(rows) == manifest["row_count"] == manifest["expected_rows"] == expected, "Rewrite coverage mismatch")
    return rows


def validate_archives(summary_path):
    summary_path = Path(summary_path)
    summary, groups = audit.validate_experiment(summary_path)
    config = summary["config"]
    params = config["dataset"]["params"]
    corpus_path = Path(params["path"])
    corpus_path = corpus_path if corpus_path.is_absolute() else ROOT / corpus_path
    examples = list(SavedCorpusDataset(str(corpus_path), params["sha256"]))
    for key, value in _corpus_info(examples).items():
        audit._require(summary["corpus"][key] == value, f"Saved input corpus differs: {key}")
    metadata = list(iter_jsonl(corpus_path.read_bytes()))
    paired = defaultdict(list)
    for i, row in enumerate(metadata):
        audit._require(type(row.get("pair_id")) in (str, int) and row["pair_id"] != "", "Missing matched-pair metadata")
        paired[row["pair_id"]].append(i)
        clean = groups[0, None][i]
        audit._require((clean["text"], clean["label"], clean["source"]) == (row["text"], row["label"], row["source"]), "Score/corpus example identity mismatch")
    audit._require(all(len(ids) == 2 and {metadata[i]["label"] for i in ids} == {0, 1} for ids in paired.values()), "Every bootstrap block must contain one human and one AI example")
    pair_indices = [sorted(ids, key=lambda i: metadata[i]["label"]) for ids in paired.values()]
    for (d, a), rows in groups.items():
        for i, row in enumerate(rows):
            if row["label"] == 0:
                audit._require(row["score"] == groups[d, None][i]["score"], "Exact human score invariance failed")
    ai_ids = {i for i, e in enumerate(examples) if e.label == 1}
    rewrites = _read_artifact(summary_path, summary["rewrite_artifact"], len(ai_ids) * len(config["attacks"]))
    indexed = {}
    for row in rewrites:
        a, i = row["attack_index"], row["row_id"]
        audit._require(type(a) is int and 0 <= a < len(config["attacks"]) and type(i) is int and i in ai_ids
                       and type(row["label"]) is int and row["label"] == 1, "Invalid rewrite condition/example")
        audit._require((a, i) not in indexed, "Duplicate rewrite")
        clean, scored = groups[0, None][i], groups[0, a][i]
        audit._require(row["attack"] == config["attacks"][a]["name"] and (row["label"], row["source"]) == (clean["label"], clean["source"]), "Rewrite identity mismatch")
        for text_key, hash_key in (("text", "text_sha256"), ("clean_text", "clean_sha256")):
            audit._require(hashlib.sha256(row[text_key].encode()).hexdigest() == row[hash_key], "Rewrite text hash mismatch")
        audit._require(row["clean_text"] == clean["text"] and row["text"] == scored["text"], "Archived rewrite differs from actual scored text")
        indexed[a, i] = row
    audit._require(set(indexed) == {(a, i) for a in range(len(config["attacks"])) for i in ai_ids}, "Missing rewrite grid entries")
    pairing = {"n_pairs": len(paired), "unit": "saved pair_id; both rows and all detector/attack conditions retained",
               "pair_id_order": list(paired), "row_order_within_pair": "human, AI",
               "equal_word_length_pairs": sum(len(examples[a].text.split()) == len(examples[b].text.split()) for a, b in pair_indices),
               "equal_character_length_pairs": sum(len(examples[a].text) == len(examples[b].text) for a, b in pair_indices),
               "corpus_artifact": {"path": str(corpus_path.resolve()), "sha256": params["sha256"]}}
    if corpus_path.name.endswith(".corpus.jsonl"):
        preparation = corpus_path.with_name(corpus_path.name[:-len(".corpus.jsonl")] + ".json")
        if preparation.exists():
            prepared = json.loads(preparation.read_text())
            audit._require(prepared["status"] == "completed" and prepared["corpus_artifact"]["sha256"] == params["sha256"], "Input preparation manifest differs from frozen corpus")
            pairing["preparation_manifest"] = {"path": str(preparation.resolve()), "sha256": audit._hash(preparation),
                                               "config": prepared["config"], "candidate_pool": prepared.get("candidate_pool")}
    return summary, groups, pair_indices, rewrites, pairing


def _blocks(rows, indices, field):
    return [tuple(rows[i][field] for i in pair) for pair in indices]


def _summary(values):
    return {"min": min(values), "q1": audit._quantile(values, 0.25), "median": audit._quantile(values, 0.5),
            "q3": audit._quantile(values, 0.75), "max": max(values)}


def rewrite_diagnostics(rows, attacks):
    number_tokens = lambda text: Counter(re.findall(r"[-+]?\d+(?:[.,]\d+)*", text))
    negations = lambda text: Counter(re.findall(r"\b(?:no|not|never|neither|nor|without|cannot)\b|n't\b", text.replace("’", "'").casefold()))
    output = []
    for a, attack in enumerate(attacks):
        selected = [row for row in rows if row["attack_index"] == a]
        changed, numbers, negative, empty = [], [], [], []
        words, characters, positions = [], [], []
        for row in selected:
            clean, text, i = row["clean_text"], row["text"], row["row_id"]
            if clean != text:
                changed.append(i)
            if number_tokens(clean) != number_tokens(text):
                numbers.append(i)
            if negations(clean) != negations(text):
                negative.append(i)
            if not text.strip():
                empty.append(i)
            words.append(len(text.split()) / len(clean.split()))
            characters.append(len(text) / len(clean))
            positions.append(sum(x != y for x, y in zip(clean, text)) + abs(len(clean) - len(text)))
        output.append({"attack": attack["name"], "attack_index": a, "n_ai": len(selected),
                       "changed_ai_count": len(changed), "changed_ai_fraction": len(changed) / len(selected), "changed_ai_ids": changed,
                       "word_count_ratio": _summary(words), "character_count_ratio": _summary(characters),
                       "positional_character_difference_count": _summary(positions),
                       "number_multiset_changed_ids": numbers, "negation_multiset_changed_ids": negative, "empty_output_ids": empty,
                       "scope": "Descriptive flags only, not proof of readability or preserved meaning; positional difference is not edit distance."})
    return output


def precision_by_condition(source, groups, reference_path):
    configured = [(d, spec) for d, spec in enumerate(source["config"]["detectors"]) if spec["name"] == "fast_detect_gpt"]
    if not configured:
        return {"status": "not_applicable"}
    audit._require(reference_path is not None, "Fast-DetectGPT precision audit requires its frozen P2 reference")
    reference_path = Path(reference_path)
    reference = json.loads(reference_path.read_text())
    audit._require(reference["status"] == "completed" and reference["gate"]["gate_passed"], "P2 reference did not pass")
    calibration = reference["calibration"]
    audit._require(calibration["reference_float32"]["complete"], "P2 float32 development cutoff unavailable")
    c64, c32 = calibration["criterion_threshold"], calibration["reference_float32"]["criterion_threshold"]
    from scripts.run_p2 import _reference_rows
    from humanizer_bench.detectors.fast_detect_gpt import _score_from_discrepancy
    output = {"status": "completed", "reference": {"path": str(reference_path.resolve()), "sha256": audit._hash(reference_path)},
              "production_cutoff": c64, "development32_cutoff": c32, "conditions": [],
              "scope": "Cutoffs are frozen from P2 development data; no clean/attacked test calibration and no repeated Gate P2 claim."}
    for d, spec in configured:
        audit._close(spec["params"]["criterion_threshold"], c64, "P2 production cutoff")
        for key in ("model_name", "revision", "max_length"):
            audit._require(spec["params"][key] == reference["config"]["model"][key], "P2/P3 model settings differ")
        for a in [None, *range(len(source["config"]["attacks"]))]:
            rows = groups[d, a]
            detailed = [{**row, **row.get("details", {})} for row in rows]
            audit._require(all("raw_discrepancy" in row for row in detailed), "Saved Fast-DetectGPT statistic missing")
            for row in detailed:
                raw = row["raw_discrepancy"]
                audit._require((raw is None) == row["abstained"], "Fast-DetectGPT raw/neutral state mismatch")
                audit._close(row["criterion_threshold"], c64, "Archived Fast-DetectGPT cutoff")
                if raw is not None:
                    audit._require(math.isfinite(raw) and row["prediction"] == int(raw > c64), "Fast-DetectGPT raw decision mismatch")
            converted, invalid = _reference_rows(detailed)
            entry = {"detector_index": d, "attack_index": a, "condition": "clean" if a is None else source["config"]["attacks"][a]["name"],
                     "complete": not invalid, "invalid_reference_rows": invalid, "counterfactuals": {}}
            if not invalid:
                base = audit._metrics(rows)
                for name, cutoff in (("float32_at_production_cutoff", c64), ("float32_at_own_development_cutoff", c32)):
                    variant = [{**row, "score": 0.5 if row["abstained"] else _score_from_discrepancy(row["raw_discrepancy"], cutoff),
                                "prediction": 0 if row["abstained"] else int(row["raw_discrepancy"] > cutoff)} for row in converted]
                    measured = audit._metrics(variant)
                    entry["counterfactuals"][name] = {**measured, "prediction_flip_ids": [r["row_id"] for r, other in zip(rows, variant) if r["prediction"] != other["prediction"]],
                                                       "auc_difference": measured["auc"] - base["auc"], "accuracy_difference": measured["accuracy"] - base["accuracy"],
                                                       "fpr_difference": measured["fpr"] - base["fpr"]}
            entry["review_required"] = bool(invalid) or any(
                len(value["prediction_flip_ids"]) / len(rows) >= 0.001 or any(abs(value[key]) >= 0.001 - 1e-15 for key in ("auc_difference", "accuracy_difference", "fpr_difference"))
                for value in entry["counterfactuals"].values())
            output["conditions"].append(entry)
    output["complete"] = all(row["complete"] for row in output["conditions"])
    output["review_required"] = any(row["review_required"] for row in output["conditions"])
    output["materiality_threshold"] = 0.001
    output["intervals"] = "not computed for this descriptive numerical sensitivity branch"
    return output


def analyze(experiment_path, *, p2_reference=None, results_dir=ROOT / "results", n_bootstrap=1000, contrast_bootstrap=4000, seed=0):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    experiment_path = Path(experiment_path)
    prefix = experiment_path.stem.rsplit("_", 1)[0] if "_" in experiment_path.stem else experiment_path.stem
    output = Path(results_dir) / (prefix + started.strftime("-analyzed_%Y%m%d-%H%M.json"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    record = {"schema_version": 1, "status": "running", "started_at_utc": started.isoformat().replace("+00:00", "Z"), "provenance": {},
              "analysis_config": {"n_bootstrap": n_bootstrap, "contrast_bootstrap": contrast_bootstrap, "seed": seed,
                                  "drop_metric": "bootstrap_ci_diff(block_accuracy), flatten both members inside metric",
                                  "contrast_metric": "bootstrap_ci_diff(mean per-pair correctness loss)",
                                  "family_correction": "Bonferroni familywise 95% intervals in addition to pointwise 95% intervals",
                                  "auc_intervals": "not computed; clean/attacked AUC are point estimates"}}
    try:
        record["provenance"] = audit._provenance()
        record["provenance"]["script_sha256"] = audit._hash(__file__)
        source = json.loads(experiment_path.read_text())
        record.update(config=source["config"], corpus=source["corpus"], models=source["models"], source_provenance=source["provenance"],
                      source={"path": str(experiment_path.resolve()), "sha256": audit._hash(experiment_path),
                              "score_artifact": source["score_artifact"], "rewrite_artifact": source["rewrite_artifact"]})
        source, groups, indices, rewrites, pairing = validate_archives(experiment_path)
        record["pairing"] = pairing
        _write = lambda: output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        _write()
        truth = _blocks(groups[0, None], indices, "label")
        parameters = dict(n_bootstrap=n_bootstrap, seed=seed)
        losses, matrix = {}, []
        for d, detector in enumerate(source["config"]["detectors"]):
            clean = groups[d, None]
            clean_pred, clean_scores = _blocks(clean, indices, "prediction"), _blocks(clean, indices, "score")
            before = audit._metrics(clean)
            base_ci = {"acc_clean": bootstrap_ci(block_accuracy, truth, clean_pred, **parameters),
                       "fpr_clean": bootstrap_ci(_block_fpr, truth, clean_pred, **parameters),
                       "abstention_clean": bootstrap_ci(_block_abstention, truth, clean_scores, **parameters)}
            for a, attack in enumerate(source["config"]["attacks"]):
                attacked = groups[d, a]
                pred, scores = _blocks(attacked, indices, "prediction"), _blocks(attacked, indices, "score")
                after = audit._metrics(attacked)
                drop = before["accuracy"] - after["accuracy"]
                losses[d, a] = [(sum(p == y for p, y in zip(c, labels)) - sum(p == y for p, y in zip(t, labels))) / len(labels) for c, t, labels in zip(clean_pred, pred, truth)]
                audit._close(mean_loss(truth, losses[d, a]), drop, "per-pair drop identity")
                ci = {**base_ci, "acc_attacked": bootstrap_ci(block_accuracy, truth, pred, **parameters), "fpr_attacked": base_ci["fpr_clean"],
                      "abstention_attacked": bootstrap_ci(_block_abstention, truth, scores, **parameters),
                      "drop": bootstrap_ci_diff(block_accuracy, truth, clean_pred, pred, **parameters)}
                matrix.append({"detector": detector["name"], "detector_index": d, "attack": attack["name"], "attack_index": a,
                               "n": len(clean), "n_pairs": len(indices), "acc_clean": before["accuracy"], "acc_attacked": after["accuracy"], "drop": drop,
                               "fpr_clean": before["fpr"], "fpr_attacked": after["fpr"], "auc_clean": before["auc"], "auc_attacked": after["auc"],
                               "abstention_clean": before["abstention_rate"], "abstention_attacked": after["abstention_rate"], "ci_95": ci,
                               "transitions": audit.transition_analysis(clean, attacked, detector["name"])})
        record["matrix"] = matrix
        contrasts = []
        comparisons = list(combinations(range(len(source["config"]["detectors"])), 2))
        family_size = len(comparisons) * len(source["config"]["attacks"])
        record["analysis_config"]["contrast_family_size"] = family_size
        for a, attack in enumerate(source["config"]["attacks"]):
            for first, second in comparisons:
                contrasts.append({"attack": attack["name"], "attack_index": a,
                                  "detector_a": source["config"]["detectors"][first]["name"], "detector_a_index": first,
                                  "detector_b": source["config"]["detectors"][second]["name"], "detector_b_index": second,
                                  "sign": "drop(detector_a) minus drop(detector_b); positive means a loses more accuracy",
                                  **contrast_ci(losses[first, a], losses[second, a], n_bootstrap=contrast_bootstrap, family_size=family_size, seed=seed)})
        record["contrasts"] = contrasts
        record["rewrite_diagnostics"] = rewrite_diagnostics(rewrites, source["config"]["attacks"])
        record["precision_audit"] = precision_by_condition(source, groups, p2_reference)
        record["limitations"] = ["Automated rewrite flags cannot certify preserved meaning or readability; manual review is separate.",
                                  "Noise is a destructive control; readable-attack contrasts are needed for C1's practical humanizer claim.",
                                  "Pair resampling preserves observed matching; genre, topic and generation-model scope remain limitations.",
                                  "Bootstrap intervals condition on frozen scores, models, attacks and development calibration."]
        record["status"] = "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--p2-reference", type=Path)
    parser.add_argument("--n-bootstrap", type=int, default=1000)
    parser.add_argument("--contrast-bootstrap", type=int, default=4000)
    args = parser.parse_args()
    analyze(args.experiment, p2_reference=args.p2_reference, n_bootstrap=args.n_bootstrap, contrast_bootstrap=args.contrast_bootstrap)
