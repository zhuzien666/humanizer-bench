"""Archive-only descriptive analysis for the two-generator essay demonstration."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import random
from statistics import NormalDist
import subprocess
import time
import traceback

from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.metrics import (accuracy, attack_success_rate, bootstrap_ci, bootstrap_ci_diff,
                                     f1_score, false_positive_rate, precision, recall, roc_auc, abstention_rate)

ROOT = Path(__file__).resolve().parents[1]


def _versions():
    result = {}
    for name in ("torch", "transformers", "datasets"):
        try:
            result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result[name] = None
    return result


def wilson_interval(successes, n, confidence=0.95):
    """Wilson score interval; boundary observations retain nonzero uncertainty."""
    if n < 1 or not 0 <= successes <= n:
        raise ValueError("A positive denominator and valid count are required")
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    p, z2 = successes / n, z*z
    center = (p + z2/(2*n)) / (1 + z2/n)
    half = z * math.sqrt(p*(1-p)/n + z2/(4*n*n)) / (1 + z2/n)
    return [0.0 if successes == 0 else max(0.0, center-half),
            1.0 if successes == n else min(1.0, center+half)]


def independent_rate_difference(a, b, *, n_bootstrap=4000, seed=0):
    """Do not manufacture content pairs between different model responses."""
    if not a or not b or n_bootstrap < 1:
        raise ValueError("Two nonempty generator samples and positive resamples required")
    rng, values = random.Random(seed), []
    for _ in range(n_bootstrap):
        ra = sum(a[rng.randrange(len(a))] for _ in a) / len(a)
        rb = sum(b[rng.randrange(len(b))] for _ in b) / len(b)
        values.append(ra-rb)
    values.sort()
    return {"difference": sum(a)/len(a)-sum(b)/len(b),
            "ci_95": [values[int(.025*n_bootstrap)], values[min(n_bootstrap-1, int(.975*n_bootstrap))]],
            "bootstrap_unit": "independent AI outputs within each generator; fixed task",
            "n_bootstrap": n_bootstrap, "seed": seed}


def _distribution(values):
    ordered = sorted(values)
    def q(p):
        at = (len(ordered)-1)*p
        low, high = math.floor(at), math.ceil(at)
        return ordered[low] + (at-low)*(ordered[high]-ordered[low])
    return {"n": len(values), "min": ordered[0], "q1": q(.25), "median": q(.5), "q3": q(.75), "max": ordered[-1]}


def length_summary(texts, labels):
    result, histograms = {}, []
    for label, name in ((0, "human"), (1, "ai")):
        selected = [text for text, actual in zip(texts, labels) if actual == label]
        words = [len(text.split()) for text in selected]
        result[name] = {"words": _distribution(words), "characters": _distribution([len(t) for t in selected])}
        histograms.append(Counter(n//100 for n in words))
    result["word_histogram_overlap_width100"] = sum(
        min(histograms[0][k]/sum(histograms[0].values()), histograms[1][k]/sum(histograms[1].values()))
        for k in set(histograms[0]) | set(histograms[1]))
    result["overlap_scope"] = "Fixed 100-whitespace-word bins; bin-dependent overlap, not proof of length equivalence"
    return result


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _artifact_paths(path, summary, artifacts=None):
    overrides = artifacts or {}
    if set(overrides) - {"scores", "input"}:
        raise ValueError("Unknown artifact location role")
    paths = {"scores": Path(overrides.get("scores", Path(path).parent / summary["score_artifact"]["path"]))}
    source = summary["corpus"].get("input_artifact")
    if source:
        original = Path(source["path"])
        paths["input"] = Path(overrides.get("input", original if original.is_absolute() else ROOT/original))
    elif "input" in overrides:
        raise ValueError("Input override requires an original frozen input digest")
    return paths


def _git_commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _load(path, *, artifacts=None):
    path = Path(path)
    summary = json.loads(path.read_text(encoding="utf-8"))
    if summary["status"] != "completed" or not summary["score_artifact"]["complete"]:
        raise ValueError("Only complete experiments can be analyzed")
    locations = _artifact_paths(path, summary, artifacts)
    artifact = locations["scores"]
    if _sha(artifact) != summary["score_artifact"]["sha256"]:
        raise ValueError("Score archive hash differs")
    rows = list(iter_jsonl(artifact.read_bytes()))
    if len(rows) != summary["score_artifact"]["row_count"]:
        raise ValueError("Score archive row count differs")
    groups = defaultdict(list)
    for row in rows:
        if not math.isfinite(row["score"]) or not 0 <= row["score"] <= 1:
            raise ValueError("Invalid saved score")
        if hashlib.sha256(row["text"].encode()).hexdigest() != row["text_sha256"]:
            raise ValueError("Saved text hash differs")
        details = row["details"]
        chunks = details["chunks"]
        if details["covered_characters"] != len(row["text"]) or "".join(c["text"] for c in chunks) != row["text"]:
            raise ValueError("Full-text coverage differs")
        start = 0
        for chunk in chunks:
            if (chunk["start"] != start or chunk["end"]-chunk["start"] != len(chunk["text"])
                    or chunk["tokens"] > 512 or not math.isfinite(chunk["score"]) or not 0 <= chunk["score"] <= 1):
                raise ValueError("Invalid chunk span or token budget")
            native = chunk.get("detector_details") or {}
            if native.get("input_tokens") is not None and native["input_tokens"] != chunk["tokens"]:
                raise ValueError("Native classifier did not receive the complete planned chunk")
            if native.get("scored_tokens", 0) > 0 and native["scored_tokens"]+1 != chunk["tokens"]:
                raise ValueError("Native likelihood scorer did not receive the complete planned chunk")
            start = chunk["end"]
        neutral_characters = sum(len(c["text"]) for c in chunks if c["score"] == .5)
        aggregate = math.fsum(len(c["text"])*c["score"] for c in chunks)/len(row["text"])
        if aggregate == .5 and neutral_characters != len(row["text"]):
            aggregate = math.nextafter(.5, 0.0)
        # Independent reconstruction may differ by one ULP (even n*s/n for
        # a single chunk). Numerical closeness never excuses a decision or
        # abstention-state change.
        if (not math.isclose(aggregate, row["score"], rel_tol=1e-12, abs_tol=1e-12)
                or (aggregate > .5) != (row["score"] > .5)
                or (aggregate == .5) != (row["score"] == .5)
                or details["neutral_character_fraction"] != neutral_characters/len(row["text"])):
            raise ValueError("Saved aggregate or neutral-character fraction differs from reconstructed chunks")
        groups[row["detector_index"], row["attack_index"]].append(row)
    config = summary["config"]
    if "detectors" in config and "attacks" in config:
        expected = {(d, a) for d in range(len(config["detectors"]))
                    for a in [None, *range(len(config["attacks"]))]}
        if set(groups) != expected:
            raise ValueError("Declared detector/condition coverage is incomplete")
    for group in groups.values():
        group.sort(key=lambda row: row["row_id"])
        if [r["row_id"] for r in group] != list(range(summary["corpus"]["n"])):
            raise ValueError("Missing or duplicate scored examples")
    source = summary["corpus"].get("input_artifact")
    if source:
        corpus_path = locations["input"]
        if _sha(corpus_path) != source["sha256"]:
            raise ValueError("Saved frozen input archive hash differs")
        original = list(iter_jsonl(corpus_path.read_bytes()))
        if len(original) != summary["corpus"]["n"]:
            raise ValueError("Saved frozen input archive size differs")
        for (_, attack_index), group in groups.items():
            for row, actual in zip(group, original):
                if ((row["row_id"], row["source"], row["label"])
                        != (actual["row_id"], actual["source"], actual["label"])):
                    raise ValueError("Score identity/label differs from frozen input")
                if (attack_index is None or actual["label"] == 0) and row["text_sha256"] != actual["text_sha256"]:
                    raise ValueError("Clean/human text differs from frozen input")
    return summary, groups


def _human_map(rows):
    humans = [r for r in rows if r["label"] == 0]
    mapping = {r["source"]: (r["text_sha256"], r["score"]) for r in humans}
    if len(mapping) != len(humans):
        raise ValueError("Human source identities must be unique")
    return mapping


def _analyze(cases, *, results_dir=ROOT/"results", n_bootstrap=4000, seed=0, artifacts=None):
    """Analyze two recorded model cases; no detector, tokenizer or model is loaded."""
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    artifacts = artifacts or {}
    if set(artifacts) - set(cases):
        raise ValueError("Artifact locations reference an unknown case")
    loaded = {name: _load(path, artifacts=artifacts.get(name)) for name, path in cases.items()}
    if len(loaded) != 2:
        raise ValueError("The declared example compares exactly two generators")
    cells, drops, source_refs = [], [], {}
    for name, (summary, groups) in loaded.items():
        source_refs[name] = {"path": str(cases[name]), "sha256": _sha(cases[name]), "score_artifact": summary["score_artifact"],
                             "effective_config": summary["config"], "study": summary.get("study"), "models": summary.get("models", [])}
        source_refs[name]["resolved_artifacts"] = {
            role: {"path": str(location.resolve()), "sha256": _sha(location)}
            for role, location in _artifact_paths(cases[name], summary, artifacts.get(name)).items()}
        threshold = summary["config"]["threshold"]
        for (detector_index, attack_index), rows in sorted(groups.items(), key=lambda item: (item[0][0], -1 if item[0][1] is None else item[0][1])):
            clean = groups[detector_index, None]
            if [(r["source"], r["label"]) for r in clean] != [(r["source"], r["label"]) for r in rows]:
                raise ValueError("Condition examples are misaligned")
            if _human_map(rows) != _human_map(clean):
                raise ValueError("Human controls changed under attack")
            labels, scores = [r["label"] for r in rows], [r["score"] for r in rows]
            if set(labels) != {0, 1}:
                raise ValueError("Both classes are required")
            predictions = [int(s > threshold) for s in scores]
            nh, na = labels.count(0), labels.count(1)
            fp = sum(y == 0 and p == 1 for y, p in zip(labels, predictions))
            tp = sum(y == 1 and p == 1 for y, p in zip(labels, predictions))
            cell = {"generator": name, "detector": rows[0]["detector"], "detector_index": detector_index,
                    "condition": rows[0]["condition"], "attack_index": attack_index, "n": len(rows), "human_n": nh, "ai_n": na,
                    "accuracy": accuracy(labels, predictions), "fpr": false_positive_rate(labels, predictions),
                    "tpr": recall(labels, predictions), "precision": precision(labels, predictions), "f1": f1_score(labels, predictions),
                    "auc": roc_auc(labels, scores), "abstention_rate": abstention_rate(scores),
                    "fpr_wilson_95": wilson_interval(fp, nh), "tpr_wilson_95": wilson_interval(tp, na),
                    "accuracy_bootstrap_95": bootstrap_ci(accuracy, labels, predictions, n_bootstrap=n_bootstrap, seed=seed, strata=labels),
                    "auc_bootstrap_95": bootstrap_ci(roc_auc, labels, scores, n_bootstrap=n_bootstrap, seed=seed, strata=labels),
                    "length": length_summary([r["text"] for r in rows], labels),
                    "multi_chunk_fraction": sum(len(r["details"]["chunks"]) > 1 for r in rows)/len(rows),
                    "mean_neutral_character_fraction": sum(r["details"]["neutral_character_fraction"] or 0 for r in rows)/len(rows)}
            cells.append(cell)
            if attack_index is not None:
                clean_pred = [int(r["score"] > threshold) for r in clean]
                eligible = [i for i, (y, p) in enumerate(zip(labels, clean_pred)) if y == 1 and p == 1]
                to_neutral = sum(scores[i] == .5 for i in eligible)
                to_miss = sum(scores[i] < .5 for i in eligible)
                drops.append({"generator": name, "detector": rows[0]["detector"], "attack": rows[0]["condition"],
                              "accuracy_drop": accuracy(labels, clean_pred)-cell["accuracy"],
                              "paired_bootstrap_95": bootstrap_ci_diff(accuracy, labels, clean_pred, predictions, n_bootstrap=n_bootstrap, seed=seed, strata=labels),
                              "conditional_asr": attack_success_rate(labels, clean_pred, predictions),
                              "clean_detected_ai": len(eligible), "to_abstention": to_neutral, "to_judged_human": to_miss})
    names = list(loaded)
    first, second = loaded[names[0]], loaded[names[1]]
    cross = []
    for key, a in first[1].items():
        if key[1] is not None:
            continue
        b = second[1][key]
        if a[0]["detector"] != b[0]["detector"] or _human_map(a) != _human_map(b):
            raise ValueError("Cross-generator detector/control identity differs")
        threshold_a, threshold_b = first[0]["config"]["threshold"], second[0]["config"]["threshold"]
        if threshold_a != threshold_b:
            raise ValueError("Cross-generator decision thresholds differ")
        pa = [int(r["score"] > threshold_a) for r in a if r["label"] == 1]
        pb = [int(r["score"] > threshold_b) for r in b if r["label"] == 1]
        cross.append({"detector": a[0]["detector"], "direction": names[0]+" minus "+names[1],
                      "metric": "clean AI recall", **independent_rate_difference(pa, pb, n_bootstrap=n_bootstrap, seed=seed)})
    sample_ids = {(r["label"], r["source"]) for _, groups in loaded.values() for key, rows in groups.items()
                  if key[1] is None for r in rows}
    report = {"kind": "archive_only_essay_demonstration_analysis", "utc_timestamp": started.isoformat(),
              "git_commit": _git_commit(), "analysis_source_sha256": _sha(__file__),
              "status": "completed", "sources": source_refs, "cells": cells, "paired_drops": drops,
              "actual_corpus_size": len(sample_ids), "dataset": "declared frozen essay corpora in source records",
              "split": "held-out, one fixed task", "threshold": first[0]["config"]["threshold"],
              "clean_generator_contrasts": cross, "seed": seed, "n_bootstrap": n_bootstrap,
              "uncertainty_scope": "One fixed task; exchangeable text rows within class. Label-stratified bootstrap; paired condition differences, independent generator AI draws. Wilson FPR/TPR intervals retain boundary uncertainty. Pointwise95%, not simultaneous or evidence of task-population generalization.",
              "aggregate_validation": "abs+rel tolerance1e-12 for reconstructed bounded score; decision and abstention state must match exactly; neutral character fraction matches exactly",
              "library_versions": _versions(),
              "wall_clock_seconds": time.perf_counter()-clock}
    out = Path(results_dir)/started.strftime("asap2-text_two-generators_two-detectors_analyzed_%Y%m%d-%H%M%S-%f.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return out


def analyze(cases, *, results_dir=ROOT/"results", n_bootstrap=4000, seed=0, artifacts=None):
    """Analyze archived evidence, keeping a self-describing failure on validation errors."""
    start, clock = datetime.now(timezone.utc), time.perf_counter()
    try:
        return _analyze(cases, results_dir=results_dir, n_bootstrap=n_bootstrap, seed=seed, artifacts=artifacts)
    except BaseException as error:
        out = Path(results_dir)/start.strftime("asap2-text_two-generators_analysis-failure_%Y%m%d-%H%M%S-%f.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        record = {"kind": "archive_only_essay_demonstration_analysis", "status": "failed", "utc_timestamp": start.isoformat(),
                  "git_commit": _git_commit(), "analysis_source_sha256": _sha(__file__),
                  "sources": {name: {"path": str(path), "sha256": _sha(path) if Path(path).is_file() else None} for name, path in cases.items()},
                  "n_bootstrap": n_bootstrap, "seed": seed, "library_versions": _versions(),
                  "artifact_locations": {name: {role: str(p) for role, p in locations.items()}
                                         for name, locations in (artifacts or {}).items()},
                  "error": {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()},
                  "wall_clock_seconds": time.perf_counter()-clock}
        out.write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        raise
