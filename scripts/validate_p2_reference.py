"""Validate the P2 statistic against hash-pinned author code before its gate."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
REFERENCES = ROOT / "references/fast_detect_gpt"
MODEL_REVISION = "2290a62682d06624634c1f46a6ad5be0f47f38aa"
SANITY_TEXTS = (
    "The brass key rested beside an unopened notebook on the kitchen table. At noon, Mira moved both objects into the drawer.",
    "To test the small pump, fill the tank with clean water, open the inlet valve, and record the pressure every ten seconds.",
    "A triangle has three sides. If each side has the same length, all three interior angles have the same size.",
)


def _hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _load_author_function(path, expected_sha256, torch_module):
    _require(_hash(path) == expected_sha256, f"Reference SHA256 mismatch: {path}")
    functions = [node for node in ast.parse(Path(path).read_text()).body
                 if isinstance(node, ast.FunctionDef) and node.name == "get_sampling_discrepancy_analytic"]
    _require(len(functions) == 1, "Expected exactly one author analytic function")
    namespace = {"torch": torch_module}
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(path), "exec"), namespace)
    return namespace[functions[0].name], ast.dump(functions[0], include_attributes=False)


def validate(*, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("hf-matched_fast_detect_gpt_author-validation_%Y%m%d-%H%M.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    record = {
        "schema_version": 1, "status": "running", "validation_passed": False,
        "started_at_utc": started.isoformat().replace("+00:00", "Z"),
        "config": {"dataset": "independent fixed sanity passages; no P1/calibration texts",
                   "n": len(SANITY_TEXTS), "split": "implementation-validation", "seed": 17,
                   "detector": "fast_detect_gpt", "attacks": [], "threshold": 0.5,
                   "model_name": "distilbert/distilgpt2", "revision": MODEL_REVISION,
                   "device": "cpu", "model_dtype": "torch.float32",
                   "moment_dtype": "torch.float64", "torch_num_threads": 4,
                   "max_length": 512, "criterion_threshold": 0.0,
                   "toy_shape": [1, 7, 11], "toy_dtype": "float64",
                   "absolute_tolerances": {"toy": 1e-10, "real_float32_logits": 1e-4}},
        "provenance": {}, "reference_files": [], "toy_checks": [], "text_checks": [],
        "notes": ["Numerical implementation validation, not a detection-performance experiment.",
                  "The implementation uses stable float64 centered moments; author real-logit arithmetic is float32.",
                  "Threshold/probability calibration and the held-out performance gate are separate."],
    }
    try:
        git = lambda *args: subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()
        detector_source = ROOT / "humanizer_bench/detectors/fast_detect_gpt.py"
        record["detector_source_sha256"] = _hash(detector_source)
        record["provenance"] = {
            "git_commit": git("rev-parse", "HEAD"), "git_branch": git("branch", "--show-current"),
            "git_status": git("status", "--porcelain"), "script_sha256": _hash(__file__),
            "python": platform.python_version(), "platform": platform.platform(),
            "versions": {p: version(p) for p in ("torch", "transformers", "datasets", "tokenizers")},
        }
        manifest_path = REFERENCES / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        record["reference_manifest"] = {"path": str(manifest_path.relative_to(ROOT)), "sha256": _hash(manifest_path)}
        for entry in manifest["files"]:
            path = REFERENCES / entry["path"]
            actual = _hash(path)
            record["reference_files"].append({**entry, "actual_sha256": actual})
            _require(actual == entry["sha256"], f"Reference SHA256 mismatch: {path}")
        from humanizer_bench.detectors.fast_detect_gpt import FastDetectGPTDetector, analytic_self_discrepancy
        import torch

        torch.set_num_threads(4)

        functions, trees = [], []
        for folder in ("paper_era_author_repository", "author_repository"):
            relative = f"{folder}/scripts/fast_detect_gpt.py"
            entry = next(e for e in manifest["files"] if e["path"] == relative)
            function, tree = _load_author_function(REFERENCES / relative, entry["sha256"], torch)
            functions.append((folder, function))
            trees.append(tree)
        record["author_functions_identical_ast"] = trees[0] == trees[1]
        _require(record["author_functions_identical_ast"], "Pinned author analytic definitions disagree")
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
        detector = FastDetectGPTDetector(model_name="distilbert/distilgpt2", revision=MODEL_REVISION,
                                        max_length=512, criterion_threshold=0.0)
        for text in SANITY_TEXTS:
            score = detector.score(text)
            details = dict(detector.last_details)
            encoded = detector._tokenizer(text, return_tensors="pt", truncation=True, max_length=512,
                                         return_token_type_ids=False)
            labels = encoded["input_ids"][:, 1:]
            with torch.no_grad():
                logits = detector._model(**encoded).logits[:, :-1]
            aligned = details["scored_tokens"] == labels.shape[1] == logits.shape[1]
            actual = details["raw_discrepancy"]
            check = {"text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                     "input_token_ids": encoded["input_ids"].tolist()[0], "score": score,
                     "details": details, "logits_dtype": str(logits.dtype),
                     "token_alignment_passed": aligned, "references": []}
            record["text_checks"].append(check)
            _require(aligned and actual is not None and math.isfinite(actual), "Invalid real-text token alignment or criterion")
            for name, function in functions:
                expected = function(logits, logits, labels)
                _require(math.isfinite(expected), f"Nonfinite real-text author criterion: {name}")
                difference = abs(actual - expected)
                check["references"].append({"reference": name, "expected": expected,
                                            "absolute_difference": difference, "passed": difference <= 1e-4})
                _require(difference <= 1e-4, f"Real-text discrepancy differs from {name}")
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
