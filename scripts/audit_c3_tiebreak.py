"""Archive a current-version JFLEG tie-break audit, not a historical replication."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench.datasets import NonNativeDataset  # noqa: E402
from humanizer_bench.detectors import HeuristicDetector  # noqa: E402
from humanizer_bench.metrics import bootstrap_ci_diff, false_positive_rate  # noqa: E402
from scripts.run_experiment import _corpus_info, _provenance, _write  # noqa: E402


def audit():
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = ROOT / "results" / started.strftime("jfleg_heuristic_tiebreak-audit_%Y%m%d-%H%M.json")
    with output.open("x"):
        pass
    archive = output.with_suffix(".scores.jsonl")
    record = {"status": "running", "started_at_utc": started.isoformat().replace("+00:00", "Z"),
              "provenance": _provenance(),
              "config": {"detector": {"name": "heuristic", "params": {}}, "attacks": [],
                         "dataset": "jhu-clsp/jfleg", "split": "test", "seed": 0,
                         "threshold": 0.5, "rules": ["score > 0.5", "score >= 0.5"],
                         "cohorts": [{"limit": 300, "with_control": False},
                                     {"limit": 600, "with_control": True}],
                         "n_bootstrap": 4000, "bootstrap_seed": 0,
                         "offline_environment": {k: os.environ.get(k) for k in ("HF_HUB_OFFLINE", "HF_DATASETS_OFFLINE")}},
              "models": [], "results": [],
              "scope": "Current implementation audit using the original sentence-level corpus and sample designs; not a replication of a missing historical environment/archive, and not a P4 document-level extension."}
    for name in ("scripts/audit_c3_tiebreak.py", "humanizer_bench/detectors/heuristic.py", "humanizer_bench/datasets/loaders.py"):
        record["provenance"][name + "_sha256"] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    reference = Path.home() / ".cache/huggingface/hub/datasets--jhu-clsp--jfleg/refs/main"
    record["provenance"]["cached_dataset_main_ref"] = reference.read_text().strip() if reference.exists() else None
    record["provenance"]["dataset_ref_scope"] = "Local Hub ref observed before offline API loading; exact emitted examples are frozen in the score archive."
    _write(output, record)
    count = 0
    try:
        detector = HeuristicDetector()
        with archive.open("x", encoding="utf-8", buffering=1) as handle:
            for params in record["config"]["cohorts"]:
                dataset = NonNativeDataset(split="test", **params)
                examples = list(dataset)
                if not examples or list(dataset) != examples or any(e.label != 0 for e in examples):
                    raise ValueError("Empty, nonrepeatable or non-human audit corpus")
                scores = [detector.score(e.text) for e in examples]
                name = "emitted_with_controls_600" if params["with_control"] else "learners_only_300"
                pairs, i = [], 0
                if params["with_control"]:
                    while i < len(examples) - 1:
                        if (not examples[i].source.endswith(":corrections")
                                and examples[i + 1].source.endswith(":corrections")):
                            pairs.append((i, i + 1))
                            i += 2
                        else:
                            i += 1
                pair_membership = {row: {"pair_id": p, "side": side}
                                   for p, pair in enumerate(pairs) for side, row in zip(("learner", "rewrite"), pair)}
                for i, (ex, score) in enumerate(zip(examples, scores)):
                    if not 0 <= score <= 1 or int(score > .5) != detector.predict(ex.text):
                        raise ValueError("Invalid score or prediction disagreement")
                    row = {"cohort": name, "row_id": i, "detector": "heuristic", "condition": "clean",
                           "label": ex.label, "source": ex.source, "text": ex.text, "score": score,
                           "text_sha256": hashlib.sha256(ex.text.encode()).hexdigest(),
                           "prediction_strict": int(score > .5), "prediction_inclusive": int(score >= .5),
                           "abstained": score == .5, "matched_pair": pair_membership.get(i)}
                    handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
                    count += 1
                views = [(name, list(range(len(examples))))]
                if pairs:
                    views.extend((side, [pair[j] for pair in pairs])
                                 for j, side in enumerate(("paired_learners", "paired_rewrites")))
                for view, indices in views:
                    values = [scores[i] for i in indices]
                    strict, inclusive = [int(s > .5) for s in values], [int(s >= .5) for s in values]
                    neutral = sum(s == .5 for s in values)
                    if any(b - a != int(s == .5) for a, b, s in zip(strict, inclusive, values)):
                        raise ValueError("Tie-break difference must equal neutral indicator for every row")
                    record["results"].append({
                        "cohort": view, "n": len(indices), "source_cohort": name,
                        "corpus": _corpus_info([examples[i] for i in indices]),
                        "strict": {"false_positives": sum(strict), "fpr": sum(strict)/len(values),
                                   "accuracy": 1-sum(strict)/len(values), "abstention_rate": neutral/len(values)},
                        "inclusive": {"false_positives": sum(inclusive), "fpr": sum(inclusive)/len(values),
                                      "accuracy": 1-sum(inclusive)/len(values), "abstention_rate": neutral/len(values)},
                        "neutral_count": neutral,
                        "fpr_difference_inclusive_minus_strict": (sum(inclusive)-sum(strict))/len(values),
                        "fpr_difference_paired_ci95": bootstrap_ci_diff(false_positive_rate, [0]*len(values),
                                                                         inclusive, strict, n_bootstrap=4000, seed=0),
                        "interval_scope": "Row-paired percentile bootstrap for this cohort; overlapping views are descriptive, not independent studies.",
                    })
        record["status"] = "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        if archive.exists():
            record["score_artifact"] = {"path": archive.name, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                                        "row_count": count, "complete": record["status"] == "completed"}
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        _write(output, record)
        print(f"{record['status']}: {output}")
    return output


if __name__ == "__main__":
    audit()
