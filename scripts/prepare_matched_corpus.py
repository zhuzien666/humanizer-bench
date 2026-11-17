"""Freeze a corpus jointly matched on whitespace words and character count.

The complete available training splits form the candidate pool. Each selected
pair contains one human and one AI text with exactly the same two lengths.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench.datasets import load_hf_dataset  # noqa: E402
from scripts import analyze_p1 as analysis  # noqa: E402
from scripts.run_experiment import _corpus_info  # noqa: E402


def joint_length(text):
    return len(text.split()), len(text)


def select_pairs(examples, *, target_pairs=2000, seed=0):
    lengths = [joint_length(example.text) for example in examples]
    _, pairs = analysis.matched_indices(lengths, [e.label for e in examples], seed=seed)
    return pairs[:target_pairs], len(pairs)


def prepare_corpus(*, target_pairs=2000, seed=0, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("hf-matched_length_none_%Y%m%d-%H%M.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    loader_config = {
        "ai_dataset": "tatsu-lab/alpaca", "human_dataset": "fancyzhx/ag_news",
        "split": "train", "limit": None,
        "ai_text_field": "output", "human_text_field": "text",
    }
    record = {
        "schema_version": 1, "status": "running",
        "started_at_utc": started.isoformat().replace("+00:00", "Z"),
        "config": {
            "dataset": "hf-matched", "candidate_loader": "load_hf_dataset",
            "candidate_loader_params": loader_config, "target_pairs": target_pairs,
            "seed": seed, "folds": 5, "classification_threshold": 0.5,
            "model_identifiers": [], "attacks": [],
            "matching_features": ["len(text.split())", "len(text), Unicode code points"],
            "selection": "shuffle within sorted joint-length cells, pair without replacement, shuffle all available pairs, take requested pair count",
            "diagnostic_models": ["train-accuracy-optimal decision stump", "fixed ten-quantile-bin training-frequency classifier"],
            "histogram_widths": {"words": 10, "characters": 50},
            "n_bootstrap": analysis.N_BOOTSTRAP, "bootstrap_seed": analysis.SEED,
            "fold_assignment": "selected shuffled pair_id modulo 5; both members stay together",
        },
        "provenance": {}, "candidate_pool": None, "matching": None,
        "corpus": None, "corpus_artifact": None,
        "limitations": [
            "Exact observed length matching does not match topic, genre, BPE length or writing task.",
            "Pairs match lengths, not semantic content; they are not native rewrites or causal fluency controls.",
            "The selected overlap population differs from the original complete corpora and the first-1000 P0 sample.",
            "A training class proportion of 0.5 is a classifier tie, not detector abstention.",
            "Chance length diagnostics follow from the matching and paired folds by construction; they verify the frozen control rather than provide independent authorship evidence.",
        ],
    }
    try:
        record["provenance"] = analysis._provenance()
        record["provenance"]["script_sha256"] = analysis._hash(__file__)
        record["provenance"]["analysis_helpers_sha256"] = analysis._hash(analysis.__file__)
        analysis._require(type(target_pairs) is int and target_pairs >= 5, "At least five matched pairs are required for fixed five-fold diagnostics")
        print("Loading full training candidate pool", flush=True)
        candidates = list(load_hf_dataset(**loader_config))
        record["candidate_pool"] = _corpus_info(candidates)
        sources = sorted({e.source for e in candidates})
        record["candidate_pool"]["sources"] = {
            source: _corpus_info([e for e in candidates if e.source == source]) for source in sources
        }
        selected_pairs, available = select_pairs(candidates, target_pairs=target_pairs, seed=seed)
        counts = Counter(e.label for e in candidates)
        record["matching"] = {
            "available_pairs": available, "requested_pairs": target_pairs,
            "unmatched_candidate_counts_by_label": {str(label): counts[label] - available for label in (0, 1)},
        }
        analysis._require(available >= target_pairs, f"Insufficient common support: available {available} pairs, requested {target_pairs}")
        record["matching"].update(
            selected_pairs=len(selected_pairs),
            unselected_available_pairs=available - len(selected_pairs),
            dropped_candidate_counts_by_label={str(label): counts[label] - target_pairs for label in (0, 1)},
        )
        rows, examples = [], []
        for pair_id, pair in enumerate(selected_pairs):
            for candidate_id in pair:
                example = candidates[candidate_id]
                words, characters = joint_length(example.text)
                rows.append({
                    "row_id": len(rows), "label": example.label, "source": example.source,
                    "text": example.text, "text_sha256": hashlib.sha256(example.text.encode()).hexdigest(),
                    "candidate_row_id": candidate_id, "pair_id": pair_id,
                    "fold": pair_id % 5, "word_count": words, "char_count": characters,
                })
                examples.append(example)
        record["corpus"] = _corpus_info(examples)
        labels, folds = [r["label"] for r in rows], [r["fold"] for r in rows]
        record["distributions"], record["length_classifiers"] = {}, {}
        prediction_rows = []
        for feature, field, width in (("words", "word_count", 10), ("characters", "char_count", 50)):
            values = [r[field] for r in rows]
            analysis._require(Counter(v for v, y in zip(values, labels) if y == 0) == Counter(v for v, y in zip(values, labels) if y == 1), "Matched length distributions differ")
            distribution = analysis.distribution_metrics(values, labels, bin_width=width)
            analysis._close(distribution["exact_overlap"], 1, "matched length overlap")
            analysis._close(distribution["ks_distance"], 0, "matched length KS")
            record["distributions"][feature] = distribution
            outputs = analysis.length_oof(values, labels, folds)
            record["length_classifiers"][feature] = {}
            for name, model in outputs.items():
                measured = analysis._model_metrics(model, labels)
                analysis._close(measured["accuracy"], 0.5, "matched length classifier accuracy")
                analysis._close(measured["auc"], 0.5, "matched length classifier AUC")
                record["length_classifiers"][feature][name] = measured
                prediction_rows.extend({
                    "row_id": row["row_id"], "pair_id": row["pair_id"], "label": row["label"],
                    "feature": feature, "value": values[i], "model": name, "fold": folds[i],
                    "score": model["scores"][i], "prediction": model["predictions"][i],
                } for i, row in enumerate(rows))
        archive = output.with_suffix(".corpus.jsonl")
        with archive.open("x") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        record["corpus_artifact"] = {
            "schema_version": 1, "path": archive.name, "row_count": len(rows),
            "complete": True, "sha256": analysis._hash(archive),
        }
        predictions_path = output.with_suffix(".length_predictions.jsonl")
        with predictions_path.open("x") as handle:
            for row in prediction_rows:
                handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        record["heldout_predictions_artifact"] = {
            "path": predictions_path.name, "row_count": len(prediction_rows), "sha256": analysis._hash(predictions_path),
        }
        record["status"] = "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        output.write_text(json.dumps(record, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-pairs", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    prepare_corpus(target_pairs=args.target_pairs, seed=args.seed)
