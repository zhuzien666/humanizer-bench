"""Validate the P2 statistic against hash-pinned author code before its gate."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.diagnose_p2_precision import (  # noqa: E402
    MODEL_PARAMS, MODEL_REVISION, REPEAT_COUNTS, SANITY_TEXTS, numerical_cases, _capture_once, _hash,
    _load_author_function, _load_references, _provenance, _require, _same_tensor_checks,
)


def validate(*, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("hf-matched_fast_detect_gpt_author-validation_%Y%m%d-%H%M.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    planned = numerical_cases()
    record = {
        "schema_version": 2, "status": "running", "validation_passed": False,
        "started_at_utc": started.isoformat().replace("+00:00", "Z"),
        "config": {"dataset": "independent fixed sanity passages; no P1/calibration texts",
                   "validation_policy_version": 2, "comparison": "author64_same_captured_logits",
                   "same_precision_absolute_tolerance": 1e-10,
                   "same_precision_relative_tolerance": 1e-10,
                   "n": len(planned), "base_passages": len(SANITY_TEXTS), "repeat_counts": list(REPEAT_COUNTS),
                   "split": "implementation-validation", "seed": 17,
                   "detector": "fast_detect_gpt", "attacks": [], "threshold": 0.5,
                   "model_name": "distilbert/distilgpt2", "revision": MODEL_REVISION,
                   "device": "cpu", "model_dtype": "torch.float32",
                   "moment_dtype": "torch.float64", "torch_num_threads": 4,
                   "max_length": 512, "criterion_threshold": 0.0, "precision_audit": True,
                   "toy_shape": [1, 7, 11], "toy_dtype": "float64",
                   "absolute_tolerances": {"toy": 1e-10, "real_same_float64": 1e-10},
                   "real_same_float64_relative_tolerance": 1e-10,
                   "cross_precision_float32": "diagnostic only; no 1e-4 acceptance criterion"},
        "provenance": {}, "reference_files": [], "toy_checks": [], "text_checks": [],
        "notes": ["Numerical implementation validation, not a detection-performance experiment.",
                  "Real comparisons use the actual production forward captured by a hook, not a second forward.",
                  "Formula equivalence compares float64 moments on identical captured float32 logits promoted to float64.",
                  "Author float32 outputs are separate sensitivity diagnostics and do not determine formula conformance.",
                  "Threshold/probability calibration and the held-out performance gate are separate."],
    }
    try:
        record["provenance"] = _provenance(__file__)
        record["provenance"]["precision_helper_sha256"] = _hash(ROOT / "scripts/diagnose_p2_precision.py")
        record["detector_source_sha256"] = record["provenance"]["detector_source_sha256"]
        from humanizer_bench.detectors.fast_detect_gpt import FastDetectGPTDetector, analytic_self_discrepancy
        import torch

        torch.set_num_threads(4)

        functions, metadata = _load_references(torch)
        record.update(metadata)
        generator = torch.Generator().manual_seed(17)
        logits = torch.randn((1, 7, 11), generator=generator, dtype=torch.float64)
        labels = torch.randint(11, (1, 7), generator=generator)
        actual = analytic_self_discrepancy(logits, labels)["raw_discrepancy"]
        _require(actual is not None and math.isfinite(actual), "Invalid toy criterion")
        for name, function in functions:
            expected = function(logits, logits, labels)
            _require(math.isfinite(expected), f"Nonfinite toy author criterion: {name}")
            difference = abs(actual - expected)
            record["toy_checks"].append({"reference": name, "actual": actual, "expected": expected,
                                         "absolute_difference": difference, "passed": difference <= 1e-10})
            _require(difference <= 1e-10, f"Toy discrepancy differs from {name}")
        detector = FastDetectGPTDetector(**MODEL_PARAMS)
        for plan in planned:
            text = plan["text"]
            captured = _capture_once(detector, text)
            details, encoded = captured["details"], captured["inputs"]
            labels = encoded["input_ids"][:, 1:]
            logits = captured["logits"][:, :-1]
            aligned = details["scored_tokens"] == labels.shape[1] == logits.shape[1]
            actual = details["raw_discrepancy"]
            check = {**plan,
                     "input_token_ids": encoded["input_ids"].tolist()[0], "score": captured["score"],
                     "details": details, "logits_dtype": str(logits.dtype),
                     "captured_full_logits_sha256": hashlib.sha256(captured["logits"].cpu().numpy().tobytes()).hexdigest(),
                     "token_alignment_passed": aligned}
            record["text_checks"].append(check)
            _require(aligned and actual is not None and math.isfinite(actual), "Invalid real-text token alignment or criterion")
            check["same_tensor_checks"] = _same_tensor_checks(logits, labels, details, functions)
        _require([check["case_id"] for check in record["text_checks"]] == [plan["case_id"] for plan in planned],
                 "Author validation did not cover every predeclared numerical case")
        record["model"] = {"model_id": detector.model_name, "revision": detector.revision,
                           "device": str(detector._model.device), "dtype": str(detector._model.dtype),
                           "torch_num_threads": torch.get_num_threads()}
        record.update(status="completed", validation_passed=True)
    except BaseException as error:
        record.update(status="failed", validation_passed=False,
                      error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    validate()
