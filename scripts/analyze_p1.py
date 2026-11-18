"""Audit saved experiment scores for length confounding and failure transitions.

Run with --experiment results/<run>.json [--reference results/<original-p0>.json].
This script never downloads data, invokes a detector, or regenerates an attack.
"""

from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import math
from pathlib import Path
import platform
import random
import re
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench._jsonl import iter_jsonl  # noqa: E402
from humanizer_bench.metrics import (  # noqa: E402
    accuracy, bootstrap_ci, bootstrap_ci_diff, false_positive_rate, roc_auc,
)

SEED = 0
N_SPLITS = 5
N_BOOTSTRAP = 1000


def _hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _close(a, b, name):
    _require(math.isclose(a, b, rel_tol=0, abs_tol=1e-12), f"Metric mismatch: {name}: {a} versus {b}")


def _metrics(rows):
    labels = [r["label"] for r in rows]
    return {
        "n": len(rows),
        "accuracy": accuracy(labels, [r["prediction"] for r in rows]) if rows else None,
        "fpr": false_positive_rate(labels, [r["prediction"] for r in rows]) if 0 in labels else None,
        "auc": roc_auc(labels, [r["score"] for r in rows]) if len(set(labels)) == 2 else None,
        "auc_defined": len(set(labels)) == 2,
        "abstention_rate": sum(r["abstained"] for r in rows) / len(rows) if rows else None,
    }


def validate_experiment(experiment_path, reference_path=None):
    """Validate the immutable archive and reconstruct all published point metrics."""
    experiment_path = Path(experiment_path)
    summary = json.loads(experiment_path.read_text())
    _require(summary["status"] == "completed", "Experiment is not completed")
    artifact = summary["score_artifact"]
    _require(artifact["complete"] and artifact["schema_version"] == 1, "Score archive is incomplete or unsupported")
    archive = experiment_path.parent / artifact["path"]
    _require(_hash(archive) == artifact["sha256"], "Score archive hash mismatch")
    rows = list(iter_jsonl(archive.read_bytes()))
    n = summary["corpus"]["n"]
    config = summary["config"]
    _require(config["threshold"] == 0.5, "P1 H/U/A mechanism analysis requires threshold 0.5")
    detectors, attacks = config["detectors"], config["attacks"]
    expected = n * len(detectors) * (1 + len(attacks))
    _require(len(rows) == artifact["row_count"] == artifact["expected_rows"] == expected, "Score archive row-count mismatch")
    groups = defaultdict(dict)
    for row in rows:
        d, a, i = row["detector_index"], row["attack_index"], row["row_id"]
        _require(type(d) is int and 0 <= d < len(detectors), "Invalid detector index")
        _require(a is None or type(a) is int and 0 <= a < len(attacks), "Invalid attack index")
        _require(type(i) is int and 0 <= i < n, "Invalid row ID")
        _require(row["detector"] == detectors[d]["name"], "Detector name/index mismatch")
        condition = "clean" if a is None else attacks[a]["name"]
        _require(row["condition"] == condition, "Condition name/index mismatch")
        _require(row["label"] in (0, 1), "Non-binary label")
        score = row["score"]
        _require(math.isfinite(score) and 0 <= score <= 1, "Invalid saved score")
        _require(row["prediction"] == int(score > config["threshold"]), "Saved prediction mismatch")
        _require(row["abstained"] == (score == 0.5), "Saved abstention mismatch")
        _require(hashlib.sha256(row["text"].encode()).hexdigest() == row["text_sha256"], "Text hash mismatch")
        _require(i not in groups[d, a], "Duplicate score row ID")
        groups[d, a][i] = row
    ordered = {}
    for d in range(len(detectors)):
        for a in [None, *range(len(attacks))]:
            _require(set(groups[d, a]) == set(range(n)), "Missing condition/example score")
            ordered[d, a] = [groups[d, a][i] for i in range(n)]
    clean = ordered[0, None]
    digest = hashlib.sha256()
    for base in clean:
        example = {key: base[key] for key in ("text", "label", "source")}
        digest.update((json.dumps(example, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode())
    _require(digest.hexdigest() == summary["corpus"]["sha256"], "Clean corpus hash mismatch")
    _require(dict(Counter(str(r["label"]) for r in clean)) == summary["corpus"]["counts_by_label"], "Class counts mismatch")
    _require(dict(Counter(r["source"] for r in clean)) == summary["corpus"]["counts_by_source"], "Source counts mismatch")
    for (d, a), condition_rows in ordered.items():
        for i, row in enumerate(condition_rows):
            base = clean[i]
            _require((row["label"], row["source"]) == (base["label"], base["source"]), "Example identity changed")
            _require(row["text_sha256"] == ordered[0, a][i]["text_sha256"], "Detectors saw different attack texts")
            if a is None or row["label"] == 0:
                _require(row["text_sha256"] == base["text_sha256"], "Clean/human text changed")
            if row["label"] == 0:
                _close(row["score"], ordered[d, None][i]["score"], "human score invariance")
    _require(len(summary["results"]) == len(detectors) * len(attacks), "Matrix result count mismatch")
    for k, result in enumerate(summary["results"]):
        d, a = divmod(k, len(attacks))
        _require(result["detector"] == detectors[d]["name"] and result["attack"] == attacks[a]["name"], "Result ordering mismatch")
        _require(result.get("detector_index", d) == d and result.get("attack_index", a) == a, "Result component indices mismatch")
        _require(result["n"] == n, "Result sample-size mismatch")
        before, after = _metrics(ordered[d, None]), _metrics(ordered[d, a])
        for key, value in {
            "acc_clean": before["accuracy"], "acc_attacked": after["accuracy"],
            "drop": before["accuracy"] - after["accuracy"],
            "fpr_clean": before["fpr"], "fpr_attacked": after["fpr"],
            "auc_clean": before["auc"], "abstention_clean": before["abstention_rate"],
            "abstention_attacked": after["abstention_rate"],
        }.items():
            _close(value, result[key], key)
    if reference_path is not None:
        reference = json.loads(Path(reference_path).read_text())
        _require(reference["status"] == "completed", "Reference experiment is not completed")
        _require(reference["config"] == config, "Reference experiment configuration differs")
        _require(reference["corpus"] == summary["corpus"], "Reference corpus differs")
        _require(len(reference["results"]) == len(summary["results"]), "Reference matrix size differs")
        for old, new in zip(reference["results"], summary["results"]):
            for key, value in old.items():
                if isinstance(value, (int, float)):
                    _close(value, new[key], f"reference {key}")
                else:
                    _require(value == new[key], f"Reference mismatch: {key}")
    return summary, ordered


def _quantile(values, probability):
    values = sorted(values)
    position = (len(values) - 1) * probability
    left = int(position)
    right = min(left + 1, len(values) - 1)
    return values[left] + (values[right] - values[left]) * (position - left)


def distribution_metrics(values, labels, *, bin_width):
    classes = {label: [v for v, y in zip(values, labels) if y == label] for label in (0, 1)}
    _require(all(classes.values()), "Both classes are required for length distributions")
    probabilities = {label: {v: count / len(classes[label]) for v, count in Counter(classes[label]).items()} for label in classes}
    support = sorted(set(values))
    cdf = {0: 0.0, 1: 0.0}
    ks = 0.0
    for value in support:
        for label in cdf:
            cdf[label] += probabilities[label].get(value, 0.0)
        ks = max(ks, abs(cdf[0] - cdf[1]))
    edge_max = (max(values) // bin_width + 1) * bin_width
    edges = list(range(0, edge_max + 1, bin_width))
    bins = {label: Counter(v // bin_width for v in classes[label]) for label in classes}
    return {
        "by_label": {str(label): {
            "n": len(v), "min": min(v), "q1": _quantile(v, 0.25),
            "median": _quantile(v, 0.5), "q3": _quantile(v, 0.75), "max": max(v),
        } for label, v in classes.items()},
        "quantile_convention": "Hyndman-Fan type 7: linear interpolation at (n-1)*p",
        "exact_overlap": min(1.0, sum(min(probabilities[0].get(v, 0), probabilities[1].get(v, 0)) for v in support)),
        "histogram_overlap": min(1.0, sum(min(bins[0][b] / len(classes[0]), bins[1][b] / len(classes[1])) for b in set(bins[0]) | set(bins[1]))),
        "histogram_edges": edges,
        "histogram_interval_rule": "left closed, right open",
        "histogram_counts": {str(label): [bins[label][b] for b in range(len(edges) - 1)] for label in bins},
        "ks_distance": min(1.0, ks),
    }


def stratified_folds(labels, *, n_splits=N_SPLITS, seed=SEED):
    rng = random.Random(seed)
    folds = [None] * len(labels)
    for label in (0, 1):
        ids = [i for i, y in enumerate(labels) if y == label]
        _require(len(ids) >= n_splits, "Too few examples per class for fixed folds")
        rng.shuffle(ids)
        for position, i in enumerate(ids):
            folds[i] = position % n_splits
    return folds


def fit_length_models(train_values, train_labels, test_values):
    """Train both preselected models; no held-out labels enter this function."""
    counts = defaultdict(lambda: [0, 0])
    for value, label in zip(train_values, train_labels):
        counts[value][label] += 1
    support = sorted(counts)
    totals = Counter(train_labels)
    left = [0, 0]
    best = None
    for position in range(len(support) + 1):
        threshold = support[0] - 0.5 if position == 0 else support[-1] + 0.5 if position == len(support) else (support[position - 1] + support[position]) / 2
        right = [totals[label] - left[label] for label in (0, 1)]
        candidate = (max(left) + max(right), -position)
        if best is None or candidate > best[0]:
            probability = lambda c: c[1] / sum(c) if sum(c) else totals[1] / len(train_labels)
            best = candidate, {"threshold": threshold, "leaf_scores": [probability(left), probability(right)]}
        if position < len(support):
            for label in (0, 1):
                left[label] += counts[support[position]][label]
    stump_fit = best[1]
    stump_scores = [stump_fit["leaf_scores"][int(v > stump_fit["threshold"])] for v in test_values]
    edges = sorted(set(_quantile(train_values, p / 10) for p in range(1, 10)))
    bin_counts = [[0, 0] for _ in range(len(edges) + 1)]
    for value, label in zip(train_values, train_labels):
        bin_counts[bisect_right(edges, value)][label] += 1
    prior = totals[1] / len(train_labels)
    bin_scores = [c[1] / sum(c) if sum(c) else prior for c in bin_counts]
    histogram_fit = {"edges": edges, "bin_scores": bin_scores, "bin_counts": bin_counts}
    histogram_scores = [bin_scores[bisect_right(edges, v)] for v in test_values]
    return {
        name: {"scores": scores, "predictions": [int(s > 0.5) for s in scores], "fit": fitted}
        for name, scores, fitted in (("stump", stump_scores, stump_fit), ("histogram", histogram_scores, histogram_fit))
    }


def length_oof(values, labels, folds):
    outputs = {name: {"scores": [None] * len(values), "predictions": [None] * len(values), "fold_fits": []} for name in ("stump", "histogram")}
    for fold in range(max(folds) + 1):
        train = [i for i, f in enumerate(folds) if f != fold]
        test = [i for i, f in enumerate(folds) if f == fold]
        fitted = fit_length_models([values[i] for i in train], [labels[i] for i in train], [values[i] for i in test])
        for name, result in fitted.items():
            outputs[name]["fold_fits"].append(result["fit"])
            for position, i in enumerate(test):
                outputs[name]["scores"][i] = result["scores"][position]
                outputs[name]["predictions"][i] = result["predictions"][position]
    return outputs


def _state(row):
    return "U" if row["abstained"] else "A" if row["prediction"] else "H"


def _guard(text, detector):
    if detector == "heuristic":
        lengths = [len(re.findall(r"[A-Za-z']+", s)) for s in re.split(r"[.!?]+", text) if s.strip()]
        return len(lengths) < 2 or sum(lengths) < 5
    if detector == "perplexity":
        return len(re.findall(r"[A-Za-z']+", text)) < 5
    return None


def transition_analysis(clean, attacked, detector):
    """Decompose accuracy and neutral-state changes on the same saved examples."""
    _require(len(clean) == len(attacked), "Transition vectors have different lengths")
    _require(all((a["row_id"], a["label"]) == (b["row_id"], b["label"]) for a, b in zip(clean, attacked)), "Transition examples are misaligned")
    by_label = {}
    for label in (0, 1):
        pairs = [(a, b) for a, b in zip(clean, attacked) if a["label"] == label]
        table = {a: {b: 0 for b in "HUA"} for a in "HUA"}
        for a, b in pairs:
            table[_state(a)][_state(b)] += 1
        entered = [a["row_id"] for a, b in pairs if not a["abstained"] and b["abstained"]]
        left = [a["row_id"] for a, b in pairs if a["abstained"] and not b["abstained"]]
        lost = sum(a["prediction"] == label and b["prediction"] != label for a, b in pairs)
        gained = sum(a["prediction"] != label and b["prediction"] == label for a, b in pairs)
        lost_into_u = [a["row_id"] for a, b in pairs if a["prediction"] == label and b["prediction"] != label and b["abstained"]]
        active_losses = [a["row_id"] for a, b in pairs if a["prediction"] == label and b["prediction"] != label and not a["abstained"] and not b["abstained"]]
        entry = {
            "n": len(pairs), "state_transitions": table,
            "lost_correct": lost, "gained_correct": gained, "net_lost_correct": lost - gained,
            "lost_correct_into_abstention": len(lost_into_u), "lost_correct_into_abstention_ids": lost_into_u,
            "active_to_active_lost_correct": len(active_losses), "active_to_active_lost_correct_ids": active_losses,
            "entered_abstention_ids": entered, "left_abstention_ids": left,
            "net_abstention_change": len(entered) - len(left), "abstaining_ids_unchanged": not entered and not left,
            "entered_abstention_guard_triggered_ids": [b["row_id"] for a, b in pairs if b["row_id"] in entered and _guard(b["text"], detector) is True],
            "entered_abstention_without_word_sentence_guard_ids": [b["row_id"] for a, b in pairs if b["row_id"] in entered and _guard(b["text"], detector) is False],
        }
        _require(lost - gained == sum(a["prediction"] == label for a, b in pairs) - sum(b["prediction"] == label for a, b in pairs), "Integer accuracy transition identity failed")
        _require(entry["net_abstention_change"] == sum(b["abstained"] for a, b in pairs) - sum(a["abstained"] for a, b in pairs), "Integer abstention transition identity failed")
        if label == 1:
            _require(lost == table["A"]["U"] + table["A"]["H"], "AI loss transition identity failed")
            _require(gained == table["U"]["A"] + table["H"]["A"], "AI gain transition identity failed")
        by_label[str(label)] = entry
    ai = by_label["1"]
    if ai["lost_correct"] == 0:
        verdict = "No newly incorrect AI decisions to attribute."
    elif ai["lost_correct_into_abstention"] == ai["lost_correct"]:
        verdict = "All newly incorrect AI decisions enter operational abstention; gains are reported separately."
    elif ai["lost_correct_into_abstention"] == 0 and ai["abstaining_ids_unchanged"]:
        verdict = "All newly incorrect AI decisions occur among judged examples; the abstaining example set is unchanged."
    else:
        verdict = "Mixed mechanism: neutral-state transitions and/or errors among judged examples coexist."
    return {"by_label": by_label, "interpretation": verdict,
            "scope": "Operational transition accounting; it does not establish a causal linguistic mechanism."}


def _ranks(values):
    output = [None] * len(values)
    ordered = sorted(range(len(values)), key=values.__getitem__)
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and values[ordered[end]] == values[ordered[start]]:
            end += 1
        for position in range(start, end):
            output[ordered[position]] = (start + end - 1) / 2
        start = end
    return output


def _spearman(x, y):
    x, y = _ranks(x), _ranks(y)
    mx, my = sum(x) / len(x), sum(y) / len(y)
    dx, dy = [v - mx for v in x], [v - my for v in y]
    denominator = math.sqrt(sum(v * v for v in dx) * sum(v * v for v in dy))
    return sum(a * b for a, b in zip(dx, dy)) / denominator if denominator else None


def _model_metrics(model, labels):
    return {
        "accuracy": accuracy(labels, model["predictions"]),
        "accuracy_ci_95": bootstrap_ci(accuracy, labels, model["predictions"], n_bootstrap=N_BOOTSTRAP, seed=SEED),
        "fpr": false_positive_rate(labels, model["predictions"]),
        "auc": roc_auc(labels, model["scores"]),
        "abstention_rate": 0.0,
        "score_semantics": "training leaf/bin AI proportion; 0.5 is a class tie, not detector abstention",
        "fold_fits": model["fold_fits"],
    }


def matched_indices(lengths, labels, *, seed=SEED):
    """Return exact-length matched row indices and the corresponding row pairs."""
    rng = random.Random(seed)
    bins = defaultdict(lambda: {0: [], 1: []})
    for i, (length, label) in enumerate(zip(lengths, labels)):
        bins[length][label].append(i)
    pairs = []
    for length in sorted(bins):
        groups = bins[length]
        for ids in groups.values():
            rng.shuffle(ids)
        pairs.extend(zip(groups[0], groups[1]))
    rng.shuffle(pairs)
    return sorted(i for pair in pairs for i in pair), pairs


def _provenance():
    versions = {}
    for package in ("torch", "transformers", "datasets", "numpy"):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = None
    git = lambda *args: subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()
    return {"git_commit": git("rev-parse", "HEAD"), "git_branch": git("branch", "--show-current"),
            "git_status": git("status", "--porcelain"), "script_sha256": _hash(__file__),
            "python": platform.python_version(), "platform": platform.platform(), "versions": versions}


def analyze(experiment_path, reference_path=None, *, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    path = Path(results_dir) / started.strftime("hf-mixed_length+mechanisms_clean+attacks_%Y%m%d-%H%M.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x"):
        pass
    record = {
        "schema_version": 1, "status": "running", "started_at_utc": started.isoformat().replace("+00:00", "Z"),
        "provenance": {},
        "config": {"experiment_path": str(Path(experiment_path).resolve()), "experiment_sha256": None,
                   "reference_path": str(Path(reference_path).resolve()) if reference_path else None,
                   "reference_sha256": None,
                   "seed": SEED, "folds": N_SPLITS, "n_bootstrap": N_BOOTSTRAP,
                   "features": {"words": "len(text.split())", "characters": "len(text), Unicode code points"},
                   "models": ["train-accuracy-optimal decision stump", "fixed ten-quantile-bin training-frequency classifier"],
                   "decision_threshold": 0.5, "bin_widths": {"words": 10, "characters": 50}},
        "noise_limitation": "Character deletion, duplication and case swaps deliberately damage writing. Noise is a destructive control, not a realistic readable humanizer. C1's practical robustness claim needs readable attacks such as back-translation and synonym substitution.",
    }
    sidecar = path.with_suffix(".analysis.jsonl")
    try:
        record["provenance"] = _provenance()
        record["config"]["experiment_sha256"] = _hash(experiment_path)
        record["config"]["reference_sha256"] = _hash(reference_path) if reference_path else None
        summary, groups = validate_experiment(experiment_path, reference_path)
        record["validated_experiment"] = {"config": summary["config"], "corpus": summary["corpus"], "models": summary["models"],
                                          "provenance": summary.get("provenance", {}),
                                          "score_artifact": summary["score_artifact"], "reference_point_metrics_match": bool(reference_path)}
        if reference_path:
            record["validated_experiment"]["reference_provenance"] = json.loads(Path(reference_path).read_text()).get("provenance", {})
        clean = groups[0, None]
        labels = [r["label"] for r in clean]
        folds = stratified_folds(labels)
        features = {"words": [len(r["text"].split()) for r in clean], "characters": [len(r["text"]) for r in clean]}
        record["length_distributions"] = {name: distribution_metrics(values, labels, bin_width=10 if name == "words" else 50) for name, values in features.items()}
        record["length_classifiers"] = {}
        record["perplexity_length_relationship"] = {}
        predictions = []
        perplexity = next((i for i, d in enumerate(summary["config"]["detectors"]) if d["name"] == "perplexity"), None)
        for name, values in features.items():
            outputs = length_oof(values, labels, folds)
            record["length_classifiers"][name] = {}
            for model_name, model in outputs.items():
                measured = _model_metrics(model, labels)
                if perplexity is not None:
                    pred = [r["prediction"] for r in groups[perplexity, None]]
                    measured["accuracy_minus_perplexity"] = measured["accuracy"] - accuracy(labels, pred)
                    measured["accuracy_difference_paired_ci_95"] = bootstrap_ci_diff(accuracy, labels, model["predictions"], pred, n_bootstrap=N_BOOTSTRAP, seed=SEED)
                record["length_classifiers"][name][model_name] = measured
                predictions.extend({"row_id": row["row_id"], "label": row["label"], "source": row["source"], "feature": name,
                                    "value": values[i], "model": model_name, "fold": folds[i],
                                    "score": model["scores"][i], "prediction": model["predictions"][i], "subset": "full"} for i, row in enumerate(clean))
            if perplexity is not None:
                rows = groups[perplexity, None]
                record["perplexity_length_relationship"][name] = {"within_class_spearman": {str(label): _spearman([v for v, y in zip(values, labels) if y == label], [r["score"] for r in rows if r["label"] == label]) for label in (0, 1)}}
        if perplexity is not None:
            edges = [0, 10, 20, 40, 80, 160, 320, 640]
            record["perplexity_length_relationship"]["word_strata"] = [
                {"lower_inclusive": lo, "upper_exclusive": hi,
                 **_metrics([r for r, v in zip(groups[perplexity, None], features["words"]) if v >= lo and (hi is None or v < hi)])}
                for lo, hi in zip(edges, edges[1:] + [None])
            ]
        record["mechanisms"] = []
        for d, detector in enumerate(summary["config"]["detectors"]):
            for a, attack in enumerate(summary["config"]["attacks"]):
                transitions = transition_analysis(groups[d, None], groups[d, a], detector["name"])
                result = summary["results"][d * len(summary["config"]["attacks"]) + a]
                _close(sum(e["net_lost_correct"] for e in transitions["by_label"].values()), len(clean) * result["drop"], "n*drop identity")
                _close(sum(e["net_abstention_change"] for e in transitions["by_label"].values()), len(clean) * (result["abstention_attacked"] - result["abstention_clean"]), "n*neutral-change identity")
                record["mechanisms"].append({"detector": detector["name"], "detector_index": d, "attack": attack["name"], "attack_index": a, **transitions})
        selected, matched_pairs = matched_indices(features["words"], labels)
        matched_folds = {i: position % N_SPLITS for position, pair in enumerate(matched_pairs) for i in pair}
        matched_labels = [labels[i] for i in selected]
        matched = {"method": "seeded exact whitespace-word-count matching; equal class counts at each length; matched pairs assigned to same held-out fold",
                   "row_ids": selected, "n": len(selected), "coverage": len(selected) / len(clean),
                   "common_support_available": bool(selected),
                   "counts_by_label": dict(Counter(str(y) for y in matched_labels)),
                   "matched_pair_row_ids": matched_pairs,
                   "word_distributions": distribution_metrics([features["words"][i] for i in selected], matched_labels, bin_width=10) if selected else None, "detectors": []}
        for d, detector in enumerate(summary["config"]["detectors"]):
            for a in [None, *range(len(summary["config"]["attacks"]))]:
                matched["detectors"].append({"detector": detector["name"], "detector_index": d,
                                             "attack_index": a, "condition": "clean" if a is None else summary["config"]["attacks"][a]["name"],
                                             **_metrics([groups[d, a][i] for i in selected])})
        if len(selected) >= 2 * N_SPLITS:
            values = [features["words"][i] for i in selected]
            local_folds = [matched_folds[i] for i in selected]
            outputs = length_oof(values, matched_labels, local_folds)
            matched["length_classifiers"] = {name: _model_metrics(model, matched_labels) for name, model in outputs.items()}
            for name, model in outputs.items():
                predictions.extend({"row_id": i, "label": labels[i], "source": clean[i]["source"], "feature": "words", "value": features["words"][i],
                                    "model": name, "fold": local_folds[k], "score": model["scores"][k], "prediction": model["predictions"][k], "subset": "exact_length_matched"} for k, i in enumerate(selected))
        record["exact_length_matched_subset"] = matched
        sidecar.write_text("".join(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n" for row in predictions))
        record["heldout_predictions_artifact"] = {"path": sidecar.name, "row_count": len(predictions), "sha256": _hash(sidecar)}
        record["interpretation_limits"] = [
            "The length model predicts source/corpus label, not authorship independently of genre.",
            "Similar length and perplexity accuracy does not establish that all detector separation is caused by length.",
            "Matching controls observed word count only; topic, genre, BPE length and editing effects can remain.",
            "The matched subset changes the target population; its metrics are not a causal full-versus-matched effect.",
            "Fixed-fold bootstrap intervals describe these held-out predictions and do not include model-refitting uncertainty.",
        ]
        record["status"] = "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        path.write_text(json.dumps(record, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
        print(f"{record['status']}: {path}", flush=True)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    analyze(args.experiment, args.reference)
