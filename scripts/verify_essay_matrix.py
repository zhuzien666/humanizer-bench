"""Validate archive identities and independently recount the essay point estimates."""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time
import traceback

from humanizer_bench._jsonl import iter_jsonl
from scripts.analyze_essay import _load

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_rewrite_alignment(examples, scores, rewrites, *, n_detectors, n_attacks):
    expected = {(a, r["row_id"]) for a in range(n_attacks) for r in examples if r["label"] == 1}
    cache = {(r["attack_index"], r["row_id"]): r for r in rewrites}
    if set(cache) != expected or len(cache) != len(rewrites):
        raise ValueError("Missing or duplicate rewrite in shared archive")
    original = {r["row_id"]: r for r in examples}
    for (_, i), row in cache.items():
        base = original[i]
        if (row["source"], row["label"], row["clean_text"]) != (base["source"], 1, base["text"]):
            raise ValueError("Rewrite source identity differs")
    expected_scores = {(d, a, r["row_id"]) for d in range(n_detectors)
                       for a in [None, *range(n_attacks)] for r in examples}
    keys = [(r["detector_index"], r["attack_index"], r["row_id"]) for r in scores]
    if set(keys) != expected_scores or len(keys) != len(expected_scores):
        raise ValueError("Missing or duplicate score in matrix")
    for row in scores:
        i, a = row["row_id"], row["attack_index"]
        base = original[i]
        if (row["source"], row["label"]) != (base["source"], base["label"]):
            raise ValueError("Scored source/label differs")
        text = base["text"] if a is None or base["label"] == 0 else cache[a, i]["text"]
        if row["text"] != text:
            raise ValueError("Score text differs from shared archived rewrite or human control")


def verify(cases, analyzed_path, *, review_path=ROOT/"results/asap2-text_main-rewrites-v1.quality-review.jsonl"):
    now, clock = datetime.now(timezone.utc), time.perf_counter()
    out = ROOT/now.strftime("results/asap2-text_two-generators_matrix-validation_%Y%m%d-%H%M%S-%f.json")
    record = {"kind": "archive_only_matrix_validation", "status": "running", "utc_timestamp": now.isoformat(),
              "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "validator_sha256": sha(__file__), "cases": {k: str(v) for k, v in cases.items()},
              "analysis": {"path": str(analyzed_path), "sha256": sha(analyzed_path)},
              "dataset": "ASAP2 task23349", "split": "held-out, one fixed task", "seed": 0,
              "threshold": .5, "actual_corpus_size": None, "recounts": [], "ai_transitions": []}
    try:
        first_summary = json.loads(Path(next(iter(cases.values()))).read_text(encoding="utf-8"))
        reference = first_summary["study"]["registration"]
        regpath = Path(reference["path"])
        if not regpath.is_absolute():
            regpath = ROOT/regpath
        if sha(regpath) != reference["sha256"]:
            raise ValueError("Study registration hash differs")
        registration = json.loads(regpath.read_text(encoding="utf-8"))
        for name, expected in registration["files"].items():
            if sha(ROOT/name) != expected:
                raise ValueError("Registered evidence/source differs: "+name)
        record["registration"] = {"path": str(regpath), "sha256": sha(regpath)}
        analysis = json.loads(Path(analyzed_path).read_text(encoding="utf-8"))
        if (analysis["status"] != "completed" or len(analysis["cells"]) != 12
                or len(analysis["paired_drops"]) != 8 or len(analysis["clean_generator_contrasts"]) != 2
                or analysis["actual_corpus_size"] != 90):
            raise ValueError("Declared analysis dimensions/status differ")
        reviews = list(iter_jsonl(Path(review_path).read_bytes()))
        quality = {(r["generator"], r["generation_seed"]): r for r in reviews}
        if len(reviews) != 8 or set(quality) != {(m, s) for m in cases for s in (100, 109, 118, 127)}:
            raise ValueError("Prespecified main rewrite review is incomplete")
        unique, score_total, rewrite_total = set(), 0, 0
        cells = {(r["generator"], r["detector_index"], r["attack_index"]): r for r in analysis["cells"]}
        max_error = 0.0
        for name, path in cases.items():
            path = Path(path)
            summary, groups = _load(path)  # independent chunk/coverage reconstruction
            if summary["study"]["registration"] != reference:
                raise ValueError("Cases reference different registrations")
            if analysis["sources"][name]["sha256"] != sha(path):
                raise ValueError("Analyzed source summary differs")
            original = list(iter_jsonl(Path(summary["corpus"]["input_artifact"]["path"]).read_bytes()))
            if len(original) != 60 or Counter(r["label"] for r in original) != {0: 30, 1: 30}:
                raise ValueError("Case class counts differ")
            unique.update((r["label"], r["source"]) for r in original)
            artifact = summary["rewrite_artifact"]
            rewrite_path = path.parent/artifact["path"]
            if not artifact["complete"] or sha(rewrite_path) != artifact["sha256"]:
                raise ValueError("Rewrite artifact hash/status differs")
            rewrites = list(iter_jsonl(rewrite_path.read_bytes()))
            if len(rewrites) != artifact["row_count"] or len(rewrites) != 60:
                raise ValueError("Rewrite artifact count differs")
            for row in rewrites:
                for text, digest in ((row["text"], row["text_sha256"]), (row["clean_text"], row["clean_sha256"])):
                    if hashlib.sha256(text.encode()).hexdigest() != digest:
                        raise ValueError("Rewrite content hash differs")
                if row["attack_index"] == 1:
                    details = row["details"]
                    if (details["status"] != "completed" or details["input_limit_hit"] or details["output_limit_hit"]
                            or not details["eos_hit"] or details["raw_generated_text"] != row["text"]
                            or len(details["generated_token_ids"]) != details["generated_new_tokens"]):
                        raise ValueError("Instruction rewrite technical checks differ")
                    base = original[row["row_id"]]
                    q = quality.get((name, base["generation_seed"]))
                    if q and (q["source"], q["input_sha256"], q["output_sha256"]) != (row["source"], row["clean_sha256"], row["text_sha256"]):
                        raise ValueError("Reviewed pair differs from archived rewrite")
            scores = [r for group in groups.values() for r in group]
            check_rewrite_alignment(original, scores, rewrites, n_detectors=2, n_attacks=2)
            score_total += len(scores)
            rewrite_total += len(rewrites)
            for (d, a), rows in groups.items():
                y, s = [r["label"] for r in rows], [r["score"] for r in rows]
                pred = [int(v > .5) for v in s]
                if any(r["prediction"] != p or r["abstained"] != (v == .5) for r, p, v in zip(rows, pred, s)):
                    raise ValueError("Saved discrete decision differs")
                fp = sum(t == 0 and p == 1 for t, p in zip(y, pred))
                tp = sum(t == 1 and p == 1 for t, p in zip(y, pred))
                hs, ais = [v for t, v in zip(y, s) if t == 0], [v for t, v in zip(y, s) if t == 1]
                estimate = {"accuracy": (30-fp+tp)/60, "fpr": fp/30, "tpr": tp/30,
                            "auc": sum(1 if ai > h else .5 if ai == h else 0 for ai in ais for h in hs)/900,
                            "abstention_rate": sum(v == .5 for v in s)/60}
                cell = cells[name, d, a]
                for metric, value in estimate.items():
                    error = abs(value-cell[metric]);max_error = max(max_error, error)
                    if error > 1e-12:
                        raise ValueError("Independent point-estimate recount differs")
                record["recounts"].append({"generator": name, "detector_index": d, "attack_index": a,
                                           "fp": fp, "tp": tp, **estimate})
                if a is not None:
                    state = lambda v: "neutral" if v == .5 else "ai" if v > .5 else "human"
                    counts = Counter(state(before["score"])+"->"+state(after["score"])
                                     for before, after in zip(groups[d, None], rows) if after["label"] == 1)
                    record["ai_transitions"].append({"generator": name, "detector_index": d,
                                                       "attack_index": a, "counts": dict(counts)})
        if len(unique) != 90 or score_total != 720 or rewrite_total != 120:
            raise ValueError("Unique source/score/rewrite totals differ")
        record.update(status="passed", actual_corpus_size=len(unique), score_rows=score_total,
                      rewrite_rows=rewrite_total, max_point_estimate_absolute_difference=max_error,
                      review={"path": str(review_path), "sha256": sha(review_path), "n": len(reviews)},
                      scope="Archive identities, complete shared inputs, chunk reconstruction and independent point counts; no inference, semantic certification or universal validity claim")
    except BaseException as error:
        record.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        raise
    finally:
        record["wall_clock_seconds"] = time.perf_counter()-clock
        out.write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return out
