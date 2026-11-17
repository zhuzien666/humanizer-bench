"""Separate same-logit formula equivalence from float32 sensitivity.

The predeclared numerical probes are independent of the frozen P1/test corpus.
Original-case logits and any nondeterministic repeats are saved losslessly.
"""

from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import itertools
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
MODEL_PARAMS = dict(model_name="distilbert/distilgpt2", revision=MODEL_REVISION,
                    max_length=512, criterion_threshold=0.0, precision_audit=True)
SANITY_TEXTS = (
    "The brass key rested beside an unopened notebook on the kitchen table. At noon, Mira moved both objects into the drawer.",
    "To test the small pump, fill the tank with clean water, open the inlet valve, and record the pressure every ten seconds.",
    "A triangle has three sides. If each side has the same length, all three interior angles have the same size.",
)
REPEAT_COUNTS = (1, 2, 4, 8, 16)


def numerical_cases():
    cases = [{"case_id": f"text{index}_repeat{count}", "base_text_index": index, "repeat_count": count,
              "text": " ".join([text] * count)} for index, text in enumerate(SANITY_TEXTS) for count in REPEAT_COUNTS]
    return [{**case, "text_sha256": hashlib.sha256(case["text"].encode()).hexdigest()} for case in cases]


def _hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _close64(actual, expected):
    return actual is not None and math.isfinite(actual) and math.isfinite(expected) and abs(actual - expected) <= 1e-10 + 1e-10 * abs(expected)


def _load_author_function(path, expected_sha256, torch_module):
    _require(_hash(path) == expected_sha256, f"Reference SHA256 mismatch: {path}")
    functions = [node for node in ast.parse(Path(path).read_text()).body
                 if isinstance(node, ast.FunctionDef) and node.name == "get_sampling_discrepancy_analytic"]
    _require(len(functions) == 1, "Expected exactly one author analytic function")
    namespace = {"torch": torch_module}
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(path), "exec"), namespace)
    return namespace[functions[0].name], ast.dump(functions[0], include_attributes=False)


def _load_references(torch):
    manifest_path = REFERENCES / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    metadata = {"reference_manifest": {"path": str(manifest_path.relative_to(ROOT)), "sha256": _hash(manifest_path)}, "reference_files": []}
    for entry in manifest["files"]:
        actual = _hash(REFERENCES / entry["path"])
        metadata["reference_files"].append({**entry, "actual_sha256": actual})
        _require(actual == entry["sha256"], f"Reference SHA256 mismatch: {entry['path']}")
    functions, trees = [], []
    for folder in ("paper_era_author_repository", "author_repository"):
        relative = f"{folder}/scripts/fast_detect_gpt.py"
        entry = next(e for e in manifest["files"] if e["path"] == relative)
        function, tree = _load_author_function(REFERENCES / relative, entry["sha256"], torch)
        functions.append((folder, function))
        trees.append(tree)
    metadata["author_functions_identical_ast"] = trees[0] == trees[1]
    _require(metadata["author_functions_identical_ast"], "Pinned author analytic definitions disagree")
    return functions, metadata


def _provenance(script):
    git = lambda *args: subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()
    return {"git_commit": git("rev-parse", "HEAD"), "git_branch": git("branch", "--show-current"),
            "git_status": git("status", "--porcelain"), "script_sha256": _hash(script),
            "detector_source_sha256": _hash(ROOT / "humanizer_bench/detectors/fast_detect_gpt.py"),
            "python": platform.python_version(), "platform": platform.platform(),
            "versions": {p: version(p) for p in ("torch", "transformers", "datasets", "numpy", "tokenizers")}}


def _capture_once(detector, text):
    """Capture the one actual scoring forward, never a substitute second pass."""
    import torch

    detector._load()
    captured = []

    def hook(module, args, kwargs, output):
        captured.append({"inputs": {k: v.detach().clone() for k, v in kwargs.items() if torch.is_tensor(v)},
                         "logits": output.logits.detach().clone()})

    handle = detector._model.register_forward_hook(hook, with_kwargs=True)
    try:
        score = detector.score(text)
        details = dict(detector.last_details)
    finally:
        handle.remove()
    _require(len(captured) == 1, "Scoring must execute exactly one captured model forward")
    _require("input_ids" in captured[0]["inputs"], "Scoring forward did not expose input IDs")
    return {**captured[0], "score": score, "details": details}


def _same_tensor_checks(logits, labels, details, functions):
    from humanizer_bench.detectors.fast_detect_gpt import analytic_self_discrepancy
    import torch

    recomputed = analytic_self_discrepancy(logits, labels)["raw_discrepancy"]
    result = {"production64": details["raw_discrepancy"], "recomputed_local64": recomputed,
              "production_matches_captured": _close64(details["raw_discrepancy"], recomputed), "references": []}
    _require(result["production_matches_captured"], "Production criterion differs from its captured forward")
    promoted = logits.to(torch.float64)
    for name, function in functions:
        expected64 = function(promoted, promoted, labels)
        expected32 = function(logits.to(torch.float32), logits.to(torch.float32), labels)
        _require(math.isfinite(expected64), f"Nonfinite same-float64 author criterion: {name}")
        passed = _close64(recomputed, expected64)
        result["references"].append({"reference": name, "author64": expected64,
                                     "author32": expected32 if math.isfinite(expected32) else None,
                                     "author32_finite": math.isfinite(expected32),
                                     "cross_precision_absolute_difference": abs(recomputed - expected32) if math.isfinite(expected32) else None,
                                     "same_dtype_absolute_difference": abs(recomputed - expected64), "passed": passed})
        _require(passed, f"Same-float64 formula mismatch: {name}")
    result["passed"] = True
    return result


def _moment_components(logits, labels, dtype, *, centered):
    import torch

    values = logits.to(dtype)
    ell, q = torch.log_softmax(values, -1), torch.softmax(values, -1)
    observed = ell.gather(-1, labels.unsqueeze(-1)).squeeze(-1)
    if centered:
        anchor = ell[..., :1]
        relative = ell - anchor
        mu_relative = (q * relative).sum(-1)
        residual = relative - mu_relative.unsqueeze(-1)
        means = anchor.squeeze(-1) + mu_relative
        variances = (q * residual.square()).sum(-1)
        numerator = residual.gather(-1, labels.unsqueeze(-1)).squeeze(-1).sum(-1)
    else:
        means = (q * ell).sum(-1)
        variances = (q * ell.square()).sum(-1) - means.square()
        numerator = observed.sum(-1) - means.sum(-1)
    variance = variances.sum(-1)
    raw = (numerator / variance.sqrt()).mean().item() if variance.item() > 0 else None
    mass = q.sum(-1)
    mass64 = q.sum(-1, dtype=torch.float64)
    result = {"dtype": str(dtype), "centered": centered,
            "observed_log_likelihood": observed.sum(-1).item(),
            "conditional_mean": means.sum(-1).item(), "conditional_variance": variance.item(),
            "numerator": numerator.item(), "raw_discrepancy": raw,
            "per_position": {"observed_log_likelihood": observed.tolist()[0], "conditional_mean": means.tolist()[0],
                             "conditional_variance": variances.tolist()[0], "probability_mass": mass.tolist()[0]},
            "qsum_mass": {"min": mass.min().item(), "max": mass.max().item(),
                          "max_absolute_error": (mass - 1).abs().max().item(),
                          "total_absolute_error": (mass - 1).abs().sum().item()},
            "qsum_in_float64": {"min": mass64.min().item(), "max": mass64.max().item(),
                                "max_absolute_error": (mass64 - 1).abs().max().item()}}
    nonfinite = []

    def json_safe(value, path=""):
        if isinstance(value, float) and not math.isfinite(value):
            nonfinite.append(path)
            return None
        if isinstance(value, list):
            return [json_safe(item, f"{path}[{i}]") for i, item in enumerate(value)]
        if isinstance(value, dict):
            return {key: json_safe(item, f"{path}.{key}") for key, item in value.items()}
        return value

    result = json_safe(result)
    _require(dtype != torch.float64 or not nonfinite, "Nonfinite float64 diagnostic components")
    result["nonfinite_count"] = len(nonfinite)
    result["nonfinite_fields"] = nonfinite
    result["status"] = "nonfinite_components" if nonfinite else "nonpositive_variance" if result["conditional_variance"] <= 0 else "valid"
    if nonfinite:
        result["raw_discrepancy"] = None
    return result


def _precision_impact(rows):
    valid = [r for r in rows if r["production64"] is not None and r["author32"] is not None]
    thresholds = {str(cutoff): {"flipped_case_ids": [r["case_id"] for r in valid if (r["production64"] > cutoff) != (r["author32"] > cutoff)]} for cutoff in (-2, -1, 0, 1, 2)}
    reversals, ties = [], []
    sign = lambda value: (value > 0) - (value < 0)
    for a, b in itertools.combinations(valid, 2):
        before, after = sign(a["production64"] - b["production64"]), sign(a["author32"] - b["author32"])
        if before * after < 0:
            reversals.append([a["case_id"], b["case_id"]])
        elif (before == 0) != (after == 0):
            ties.append([a["case_id"], b["case_id"]])
    pairs = len(valid) * (len(valid) - 1) // 2
    return {"jointly_finite_cases": len(valid), "invalid_author32_case_ids": [r["case_id"] for r in rows if r["author32"] is None],
            "thresholds": thresholds, "rank_pair_count": pairs, "rank_reversals": reversals, "rank_tie_changes": ties,
            "weighted_rank_discordance": (len(reversals) + 0.5 * len(ties)) / pairs if pairs else None}


def diagnose(*, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("hf-matched_fast_detect_gpt_precision-diagnosis_%Y%m%d-%H%M.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    planned = numerical_cases()
    record = {"schema_version": 1, "status": "running", "validation_passed": False,
              "started_at_utc": started.isoformat().replace("+00:00", "Z"), "provenance": {},
              "config": {"dataset": "fixed independent numerical probes", "split": "implementation-validation",
                         "n": len(planned), "seed": 17, "detector": "fast_detect_gpt", "attacks": [],
                         "threshold": 0.5, "model": MODEL_PARAMS, "torch_num_threads": 4,
                         "same_dtype_tolerance": {"atol": 1e-10, "rtol": 1e-10},
                         "cross_precision_rule": "report only; no absolute-error, flip-count, or rank criterion",
                         "archive_scope": "all input tensors; full logits for repeat=1 and any nondeterministic cases; hashes and per-position moments for remaining length-stress cases",
                         "input_construction": "three original sanity passages repeated 1,2,4,8,16 times with single-space separators"},
              "planned_inputs": planned, "cases": [],
              "scope": "Numerical diagnosis only; no corpus-label classification or threshold fitting."}
    arrays = {}
    try:
        record["provenance"] = _provenance(__file__)
        record["detector_source_sha256"] = record["provenance"]["detector_source_sha256"]
        import numpy as np
        import torch
        from humanizer_bench.detectors.fast_detect_gpt import FastDetectGPTDetector

        torch.set_num_threads(4)
        functions, metadata = _load_references(torch)
        record.update(metadata)
        detector = FastDetectGPTDetector(**MODEL_PARAMS)
        impact_rows = []
        for index, plan in enumerate(planned):
            print(f"Capturing {plan['case_id']}", flush=True)
            captured = _capture_once(detector, plan["text"])
            inputs, full = captured["inputs"], captured["logits"]
            labels, logits = inputs["input_ids"][:, 1:], full[:, :-1]
            aligned = captured["details"]["scored_tokens"] == labels.shape[1] == logits.shape[1]
            case = {**plan, "score": captured["score"], "production_details": captured["details"],
                    "token_alignment_passed": aligned, "logits_shape": list(full.shape), "arrays": {}}
            record["cases"].append(case)
            for name, tensor in {**inputs, "labels": labels}.items():
                key = f"case{index:02d}_{name}"
                arrays[key] = tensor.cpu().numpy()
                case["arrays"][name] = key
            if plan["repeat_count"] == 1:
                key = f"case{index:02d}_logits"
                arrays[key] = full.cpu().numpy()
                case["arrays"]["logits"] = key
            _require(aligned, "Captured next-token alignment differs from production")
            case["same_tensor_checks"] = _same_tensor_checks(logits, labels, captured["details"], functions)
            case["components"] = {
                "production64_centered": _moment_components(logits, labels, torch.float64, centered=True),
                "author64_uncentered": _moment_components(logits, labels, torch.float64, centered=False),
                "author32_uncentered": _moment_components(logits, labels, torch.float32, centered=False),
                "centered32": _moment_components(logits, labels, torch.float32, centered=True),
            }
            local, ref32 = case["components"]["production64_centered"], case["components"]["author32_uncentered"]
            z64, z32 = local["raw_discrepancy"], ref32["raw_discrepancy"]
            if z32 is not None:
                _require(_close64(z32, case["same_tensor_checks"]["references"][0]["author32"]), "Diagnostic components differ from author float32 arithmetic")
                n64, n32 = local["numerator"], ref32["numerator"]
                v64, v32 = local["conditional_variance"], ref32["conditional_variance"]
                numerator_effect = (n32 - n64) / math.sqrt(v64)
                denominator_effect = n32 * (1 / math.sqrt(v32) - 1 / math.sqrt(v64))
                case["error_decomposition"] = {"author32_minus_production64": z32 - z64,
                                               "numerator_contribution": numerator_effect, "denominator_contribution": denominator_effect,
                                               "arithmetic_rounding_residual": z32 - z64 - numerator_effect - denominator_effect,
                                               "residual_scope": "square root, division, summation and decomposition rounding"}
            repeat_inputs = {k: v.clone() for k, v in inputs.items()}
            with torch.no_grad():
                repeated = detector._model(**repeat_inputs).logits.detach()
            equal = torch.equal(full, repeated)
            repeat_key = case["arrays"].get("logits") if equal else f"case{index:02d}_repeat_logits"
            if not equal:
                if "logits" not in case["arrays"]:
                    captured_key = f"case{index:02d}_logits"
                    arrays[captured_key] = full.cpu().numpy()
                    case["arrays"]["logits"] = captured_key
                arrays[repeat_key] = repeated.cpu().numpy()
            if repeat_key is not None:
                case["arrays"]["repeat_logits"] = repeat_key
            case["repeat_forward"] = {"input_tensors_equal": all(torch.equal(inputs[k], repeat_inputs[k]) for k in inputs),
                                      "logits_bitwise_equal": equal, "logits_max_absolute_difference": (full - repeated).abs().max().item(),
                                      "captured_logits_sha256": hashlib.sha256(full.cpu().numpy().tobytes()).hexdigest(),
                                      "repeat_logits_sha256": hashlib.sha256(repeated.cpu().numpy().tobytes()).hexdigest()}
            _require(case["repeat_forward"]["input_tensors_equal"], "Repeat-forward input tensors changed")
            impact_rows.append({"case_id": plan["case_id"], "production64": z64, "author32": z32})
        record["cross_precision_impact"] = _precision_impact(impact_rows)
        old_path = ROOT / "results/hf-matched_fast_detect_gpt_author-validation_20261117-2120.json"
        if old_path.exists():
            old = json.loads(old_path.read_text())["text_checks"][0]
            first = record["cases"][0]
            old64, old32 = old["details"]["raw_discrepancy"], old["references"][0]["expected"]
            new64 = first["same_tensor_checks"]["production64"]
            new32 = first["same_tensor_checks"]["references"][0]["author32"]
            record["original_failure_reconstruction"] = {"path": str(old_path.relative_to(ROOT)), "sha256": _hash(old_path),
                "old_production64": old64, "old_author32_second_forward": old32,
                "new_production64": new64, "new_author32_same_forward": new32,
                "current_repeat_forward_bitwise_equal": first["repeat_forward"]["logits_bitwise_equal"],
                "old_values_reproduced": _close64(new64, old64) and _close64(new32, old32),
                "limitation": "The original run did not archive logits; historical forward equality cannot be proved retrospectively."}
        record.update(status="completed", validation_passed=True)
    except BaseException as error:
        record.update(status="failed", validation_passed=False,
                      error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        raise
    finally:
        if arrays:
            import numpy as np
            archive = output.with_suffix(".npz")
            np.savez_compressed(archive, **arrays)
            record["tensor_artifact"] = {"path": archive.name, "sha256": _hash(archive), "bytes": archive.stat().st_size,
                "array_count": len(arrays), "complete": record["status"] == "completed",
                "format": "lossless numpy savez_compressed; readers must use numpy.load(..., allow_pickle=False)",
                "repeat_storage": "bitwise-identical repeat logits share the captured array key; differing repeats are stored separately"}
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    diagnose()
