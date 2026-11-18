"""Length-only controls on the unchanged, source-paired RAID transfer cohort."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.datasets import SavedCorpusDataset
from humanizer_bench.metrics import accuracy, bootstrap_ci, roc_auc
from scripts import analyze_p1 as p1
from scripts.run_experiment import _corpus_info, _provenance

PREPARATION = ROOT / "results/raid_source-paired_none_20261118-0549.json"
PREPARATION_SHA = "5073b3fd003701de9f7a34b39c9a0f4c811caa09f22162a3547b1fce1be44b92"
CORPUS_SHA = "849a1e566a7355773d2aeb4e8116c5f299ec540f51cde62298ecf23877fd8071"


def pair_blocks(rows):
    """Return source-pair positions, preserving first occurrence and both labels."""
    grouped = defaultdict(list)
    for index, row in enumerate(rows):
        grouped[row["pair_id"]].append(index)
    for pair_id, indices in grouped.items():
        if len(indices) != 2 or {rows[i]["label"] for i in indices} != {0, 1}:
            raise ValueError(f"Source pair {pair_id} must contain one row per label")
        for field in ("domain", "source_id", "fold"):
            if len({rows[i][field] for i in indices}) != 1:
                raise ValueError(f"Source pair {pair_id} has inconsistent {field}")
        if type(rows[indices[0]]["fold"]) is not int or rows[indices[0]]["fold"] not in range(5):
            raise ValueError("Source-pair fold must be an integer in 0..4")
    if {row["fold"] for row in rows} != set(range(5)):
        raise ValueError("Every subset must retain all five frozen source folds")
    return [tuple(sorted(indices, key=lambda i: rows[i]["label"])) for indices in grouped.values()]


def _flatten(blocks):
    return [value for block in blocks for value in block]


def _block_accuracy(labels, predictions):
    return accuracy(_flatten(labels), _flatten(predictions))


def _block_auc(labels, scores):
    return roc_auc(_flatten(labels), _flatten(scores))


def audit_subset(rows, name, *, n_bootstrap=1000, seed=0):
    """Fit only outside each frozen fold; resample fixed OOF pair predictions."""
    pairs = pair_blocks(rows)
    labels, folds = [r["label"] for r in rows], [r["fold"] for r in rows]
    truth = [tuple(labels[i] for i in pair) for pair in pairs]
    domains = [rows[pair[0]]["domain"] for pair in pairs]
    result = {"subset": name, "n": len(rows), "n_pairs": len(pairs),
              "pair_counts_by_domain": dict(Counter(domains)),
              "pair_id_order": [rows[p[0]]["pair_id"] for p in pairs], "features": {},
              "folds": [{"fold": fold,
                         "train_row_ids": [r["row_id"] for r in rows if r["fold"] != fold],
                         "test_row_ids": [r["row_id"] for r in rows if r["fold"] == fold],
                         "train_pair_ids": [rows[p[0]]["pair_id"] for p in pairs if rows[p[0]]["fold"] != fold],
                         "test_pair_ids": [rows[p[0]]["pair_id"] for p in pairs if rows[p[0]]["fold"] == fold]}
                        for fold in range(5)]}
    predictions = []
    parameters = {"n_bootstrap": n_bootstrap, "seed": seed, "strata": domains}
    for feature, field, width in (("words", "word_count", 10), ("characters", "char_count", 50)):
        values = [r[field] for r in rows]
        computed = [len(r["text"].split()) if feature == "words" else len(r["text"]) for r in rows]
        if values != computed:
            raise ValueError(f"Saved {field} differs from complete source text")
        fitted = p1.length_oof(values, labels, folds)
        measured = {"distributions": p1.distribution_metrics(values, labels, bin_width=width), "fixed_overlap_bin_width": width, "models": {}}
        for model_name, model in fitted.items():
            blocks = {field_name: [tuple(model[field_name][i] for i in pair) for pair in pairs] for field_name in ("predictions", "scores")}
            measured["models"][model_name] = {
                "accuracy": accuracy(labels, model["predictions"]), "auc": roc_auc(labels, model["scores"]),
                "accuracy_ci_95": list(bootstrap_ci(_block_accuracy, truth, blocks["predictions"], **parameters)),
                "auc_ci_95": list(bootstrap_ci(_block_auc, truth, blocks["scores"], **parameters)),
                "class_probability_tie_count": sum(s == 0.5 for s in model["scores"]),
                "class_probability_tie_rate": sum(s == 0.5 for s in model["scores"]) / len(rows),
                "fold_fits": model["fold_fits"],
            }
            for i, row in enumerate(rows):
                predictions.append({key: row[key] for key in ("row_id", "pair_id", "source_id", "source", "domain", "label", "fold", "text_sha256")} |
                                   {"subset": name, "feature": feature, "length": values[i], "model": model_name,
                                    "score": model["scores"][i], "prediction": model["predictions"][i], "class_probability_tie": model["scores"][i] == 0.5})
        result["features"][feature] = measured
    return result, predictions


def audit_lengths(preparation_path=PREPARATION, *, results_dir=ROOT / "results", n_bootstrap=1000, seed=0):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("raid_source-paired_length_none_%Y%m%d-%H%M.json")
    with output.open("x"):
        pass
    record = {"schema_version": 1, "status": "running", "started_at_utc": started.isoformat().replace("+00:00", "Z"),
              "scope": "Length-only diagnostic; no pretrained model/detector/attack inference, cohort changes or detector calibration.",
              "config": {"dataset": "raid-source-paired", "split": "frozen 500 source pairs from clean labeled public train", "seed": seed,
                         "detector_threshold": None, "model_identifiers": [], "attacks": [], "n_bootstrap": n_bootstrap,
                         "features": ["whitespace word count", "Unicode code-point character count"], "fixed_overlap_bins": {"words": 10, "characters": 50},
                         "diagnostic_classifiers": ["training-accuracy-optimal stump", "training-decile-bin frequency classifier"],
                         "classification_rule": "training class-frequency score >0.5 predicts AI; a tie predicts human",
                         "score_semantics": "Classifier score0.5 is a training class-frequency tie, not detector abstention/no evidence. No detector abstention metric is assigned.",
                         "folds": "Five existing source folds, both members together; pooled models train across both domains, domain models train only within that domain.",
                         "bootstrap": "Fixed out-of-fold predictions; complete human/AI source-pair blocks resampled within domain at original domain sizes, seed0; both labels and compared feature/model rows correspond.",
                         "uncertainty": "Pointwise95% percentile intervals, conditional on fixed folds/fits/predictions; no model refit uncertainty, no familywise significance claim."},
              "provenance": {}, "inputs": [], "subsets": []}
    try:
        record["provenance"] = _provenance()
        record["provenance"]["script_sha256"] = p1._hash(__file__)
        path = Path(preparation_path)
        if p1._hash(path) != PREPARATION_SHA:
            raise ValueError("Frozen RAID preparation manifest hash mismatch")
        preparation = json.loads(path.read_bytes())
        if preparation["status"] != "completed":
            raise ValueError("RAID preparation did not complete")
        artifact = preparation["corpus_artifact"]
        corpus_path = path.parent / artifact["path"]
        data = corpus_path.read_bytes()
        if hashlib.sha256(data).hexdigest() != artifact["sha256"] or artifact["sha256"] != CORPUS_SHA or not artifact["complete"]:
            raise ValueError("Frozen RAID corpus hash/completeness mismatch")
        rows = list(iter_jsonl(data))
        examples = list(SavedCorpusDataset(str(corpus_path), CORPUS_SHA))
        if _corpus_info(examples) != preparation["corpus"]:
            raise ValueError("RAID corpus Example metadata mismatch")
        pairs = pair_blocks(rows)
        if len(rows) != 1000 or len(pairs) != 500 or Counter(rows[p[0]]["domain"] for p in pairs) != {"news": 250, "reviews": 250}:
            raise ValueError("Expected frozen1000 rows/500 pairs/250 pairs per domain")
        if Counter((r["domain"], r["fold"], r["label"]) for r in rows) != {(d, f, y): 50 for d in ("news", "reviews") for f in range(5) for y in (0, 1)}:
            raise ValueError("Frozen source folds are not50 pairs/domain/fold")
        for source, role in ((path, "frozen preparation"), (corpus_path, "unchanged complete-text corpus"), (Path(p1.__file__), "frozen P1 distribution/fitting helpers"),
                             (ROOT / "humanizer_bench/metrics/core.py", "frozen pair/domain bootstrap implementation"), (ROOT / "humanizer_bench/_jsonl.py", "physical-LF JSONL reader")):
            record["inputs"].append({"path": str(source.resolve()), "role": role, "sha256": p1._hash(source), "bytes": source.stat().st_size})
        record["corpus"] = preparation["corpus"]
        record["corpus_artifact"] = artifact
        record["source_preparation_provenance"] = preparation["provenance"]
        record["length_rows"] = [{key: r[key] for key in ("row_id", "pair_id", "source_id", "domain", "source", "label", "fold", "text_sha256", "word_count", "char_count")} for r in rows]
        prediction_rows = []
        for name, selected in (("pooled", rows), ("news", [r for r in rows if r["domain"] == "news"]), ("reviews", [r for r in rows if r["domain"] == "reviews"])):
            result, predicted = audit_subset(selected, name, n_bootstrap=n_bootstrap, seed=seed)
            record["subsets"].append(result)
            prediction_rows.extend(predicted)
        archive = output.with_suffix(".predictions.jsonl")
        with archive.open("x", encoding="utf-8") as handle:
            for row in prediction_rows:
                handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        replay = list(iter_jsonl(archive.read_bytes()))
        if replay != prediction_rows or len(replay) != 8000 or len({(r["subset"], r["feature"], r["model"], r["row_id"]) for r in replay}) != 8000:
            raise ValueError("OOF prediction archive replay/coverage mismatch")
        if corpus_path.read_bytes() != data:
            raise ValueError("Input corpus changed during length audit")
        record["prediction_artifact"] = {"path": archive.name, "schema_version": 1, "sha256": p1._hash(archive), "row_count": 8000, "expected_rows": 8000, "complete": True}
        record["limitations"] = ["Source linkage does not match class lengths, topics, semantic content or author; length separability is diagnostic rather than a causal explanation of detector behavior.",
                                 "Both prespecified features and both classifiers are reported for all three subsets, without selecting a favorable model or subset.",
                                 "These intervals hold the OOF predictions fixed and do not include refitting/fold-selection uncertainty.",
                                 "The source-pair/domain bootstrap retains observed dependence; the two distinct news sources sharing one title are not guaranteed topic-independent.",
                                 "All1000 frozen texts remain unchanged; this audit does not crop/reselect/re-pair texts or recalibrate any detector threshold."]
        record["status"] = "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(json.dumps({"status": record["status"], "path": str(output), "prediction_artifact": record.get("prediction_artifact")}), flush=True)
    return output


if __name__ == "__main__":
    audit_lengths()
