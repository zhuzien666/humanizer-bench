"""Offline replay of immutable essay evidence; no inference or model extras."""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import platform
import sys
import time
import traceback


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def contained_file(root, relative):
    """Manifest paths are short, platform-neutral names inside the extracted zip."""
    name = PurePosixPath(relative)
    root = Path(root).resolve()
    if (not relative or name.is_absolute() or ".." in name.parts
            or "\\" in relative or ":" in relative):
        raise ValueError("Expected a relative bundle path: " + relative)
    path = (root/relative).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError("Expected a relative bundle path: " + relative)
    return path


def verify_files(root, manifest):
    for relative, digest in manifest["files"].items():
        path = contained_file(root, relative)
        if not path.is_file() or sha(path) != digest:
            raise ValueError("Bundle file hash differs or file is missing: " + relative)


def compare_results(actual, reference):
    """Compare every estimate/interval and discrete field, excluding run metadata."""
    checked, max_error = 0, 0.0
    def compare(a, b, path):
        nonlocal checked, max_error
        if isinstance(b, dict):
            if not isinstance(a, dict) or set(a) != set(b):
                raise ValueError("Result fields differ: " + path)
            for key in b:
                compare(a[key], b[key], path+"."+key)
        elif isinstance(b, list):
            if not isinstance(a, list) or len(a) != len(b):
                raise ValueError("Result dimensions differ: " + path)
            for i, (x, y) in enumerate(zip(a, b)):
                compare(x, y, path+f"[{i}]")
        elif type(b) is float:
            if type(a) not in (int, float) or not math.isfinite(a):
                raise ValueError("Nonfinite/nonnumeric estimate: " + path)
            error = abs(a-b)
            max_error = max(max_error, error)
            checked += 1
            if error > 1e-12:
                raise ValueError("Estimate/interval differs: " + path)
        elif type(a) is not type(b) or a != b:
            raise ValueError("Discrete result differs: " + path)
        elif type(b) is int:
            checked += 1
    for key in ("cells", "paired_drops", "clean_generator_contrasts", "actual_corpus_size",
                "threshold", "seed", "n_bootstrap"):
        compare(actual[key], reference[key], key)
    return {"numeric_values_checked": checked, "max_absolute_difference": max_error,
            "float_absolute_tolerance": 1e-12, "discrete_fields": "exact"}


def run(root):
    """Write a receipt on success or failure; no scientific acceptance is inferred."""
    root = Path(root).resolve()
    now, clock = datetime.now(timezone.utc), time.perf_counter()
    output = root/"outputs"/now.strftime("%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True)
    receipt = {"kind": "portable_essay_archive_replay", "status": "running",
               "utc_timestamp": now.isoformat(), "python": sys.version,
               "seed": 0, "threshold": .5, "n_bootstrap": 4000,
               "platform": platform.platform(), "bundle_root": str(root),
               "reviewer": "automated execution; not evidence of independent human use",
               "scope": "Reanalysis of existing scores, not regeneration/rescoring or a new historical Gate"}
    try:
        receipt["manifest_sha256"] = sha(root/"bundle.json")
        manifest = json.loads((root/"bundle.json").read_text(encoding="utf-8"))
        receipt["artifact_sources"] = manifest["source_files"]
        verify_files(root, manifest)
        def bundled(relative):
            if relative not in manifest["files"]:
                raise ValueError("Unhashed bundle role: " + relative)
            return contained_file(root, relative)
        installed = root/"installed"
        if not (installed/"humanizer_bench/__init__.py").is_file():
            raise ValueError("Install the bundled wheel into ./installed first; see START_HERE.md")
        sys.path[:0] = [str(installed), str(root)]
        import humanizer_bench
        if not Path(humanizer_bench.__file__).resolve().is_relative_to(installed.resolve()):
            raise ValueError("Core import did not come from the installed bundled wheel")
        for relative, digest in manifest["core_source_sha256"].items():
            if sha(installed/relative) != digest:
                raise ValueError("Installed core differs from bundled source: " + relative)
        from humanizer_bench._jsonl import iter_jsonl
        from scripts.analyze_essay import _load, analyze
        from scripts.verify_essay_matrix import check_rewrite_alignment
        cases, locations, unique = {}, {}, set()
        score_count, rewrite_count = 0, 0
        for name, roles in manifest["cases"].items():
            paths = {role: bundled(value) for role, value in roles.items()}
            cases[name] = paths["summary"]
            locations[name] = {role: paths[role] for role in ("scores", "input")}
            summary, groups = _load(paths["summary"], artifacts=locations[name])
            if summary["config"]["threshold"] != .5:
                raise ValueError("Original fixed operating threshold differs")
            original = list(iter_jsonl(paths["input"].read_bytes()))
            if len(original) != 60 or Counter(r["label"] for r in original) != {0: 30, 1: 30}:
                raise ValueError("Frozen class counts differ")
            unique.update((r["label"], r["source"]) for r in original)
            rewrites = list(iter_jsonl(paths["rewrites"].read_bytes()))
            declared = summary["rewrite_artifact"]
            if (not declared["complete"] or sha(paths["rewrites"]) != declared["sha256"]
                    or len(rewrites) != declared["row_count"]):
                raise ValueError("Original rewrite digest/count differs")
            for row in rewrites:
                for text, digest in ((row["text"], row["text_sha256"]), (row["clean_text"], row["clean_sha256"])):
                    if hashlib.sha256(text.encode()).hexdigest() != digest:
                        raise ValueError("Archived rewrite text digest differs")
            scores = [row for rows in groups.values() for row in rows]
            check_rewrite_alignment(original, scores, rewrites, n_detectors=2, n_attacks=2)
            for row in scores:
                if row["prediction"] != int(row["score"] > .5) or row["abstained"] != (row["score"] == .5):
                    raise ValueError("Saved prediction/abstention state differs")
            score_count += len(scores)
            rewrite_count += len(rewrites)
        if (len(unique), score_count, rewrite_count) != (90, 720, 120):
            raise ValueError("Unique source/score/rewrite counts differ")
        reference = json.loads(bundled(manifest["reference_analysis"]).read_text(encoding="utf-8"))
        if (len(reference["cells"]), len(reference["paired_drops"]), len(reference["clean_generator_contrasts"])) != (12, 8, 2):
            raise ValueError("Reference analysis dimensions differ")
        analysis_path = analyze(cases, artifacts=locations, results_dir=output,
                                n_bootstrap=4000, seed=0)
        actual = json.loads(analysis_path.read_text(encoding="utf-8"))
        comparison = compare_results(actual, reference)
        receipt.update(status="passed", actual_corpus_size=len(unique), score_rows=score_count,
                       rewrite_rows=rewrite_count, cells=12, paired_differences=8,
                       generator_contrasts=2, comparison=comparison,
                       analysis={"path": str(analysis_path.relative_to(root)), "sha256": sha(analysis_path)},
                       reference_analysis_sha256=sha(bundled(manifest["reference_analysis"])),
                       core_import=str(humanizer_bench.__file__), library_versions=actual["library_versions"],
                       git_commit=actual["git_commit"], analysis_source_sha256=actual["analysis_source_sha256"])
        lines = ["# Offline essay replay", "", "All archived estimates and interval endpoints matched.", "",
                 "90 unique source instances; 720 scores; 120 shared rewrites; 12 cells.", "",
                 "No new model inference. One fixed essay task; quality-limited rewrite controls.", "",
                 "| Generator | Detector | Condition | Accuracy | FPR | TPR | AUROC | Abstention |",
                 "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"]
        for c in actual["cells"]:
            lines.append("| " + " | ".join([c["generator"], c["detector"], c["condition"],
                         *[f"{c[k]:.4f}" for k in ("accuracy", "fpr", "tpr", "auc", "abstention_rate")]]) + " |")
        (output/"summary.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    except Exception as error:
        receipt.update(status="failed", error={"type": type(error).__name__, "message": str(error),
                                               "traceback": traceback.format_exc()})
    receipt["wall_clock_seconds"] = time.perf_counter()-clock
    path = output/"trial_receipt.json"
    path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(receipt["status"].upper()+": "+str(path))
    if receipt["status"] != "passed":
        print(receipt["error"]["message"])
    return path, receipt


if __name__ == "__main__":
    _, result = run(Path(__file__).resolve().parent)
    raise SystemExit(0 if result["status"] == "passed" else 1)
