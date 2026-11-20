"""Build a local, offline, immutable-evidence essay replay bundle (no inference)."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "results/asap2-text_two-generators_two-detectors_analyzed_20261120-065606-193867.json"
ACCEPTANCE = "results/asap2-text_two-generators_acceptance_20261120-065815.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build():
    now, clock = datetime.now(timezone.utc), time.perf_counter()
    stamp = now.strftime("%Y%m%d-%H%M%S-%f")
    report_path = ROOT/f"results/software_portable-bundle-build_{stamp}.json"
    target = ROOT/"results/portable"/stamp
    bundle = target/"humanizer-essay-demo"
    record = {"kind": "local_portable_essay_bundle_build", "status": "running",
              "utc_timestamp": now.isoformat(), "python": sys.version,
              "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "builder_sha256": sha(__file__), "actual_corpus_size": 90,
              "seed": 0, "threshold": .5, "n_bootstrap": 4000,
              "scope": "Offline archived-score replay; not new inference, a release, or independent human use"}
    try:
        bundle.mkdir(parents=True)
        source_refs = {}
        def copy(source, relative, expected=None):
            source = Path(source)
            if not source.is_absolute():
                source = ROOT/source
            digest = sha(source)
            if expected is not None and digest != expected:
                raise ValueError("Original source hash differs: "+str(source))
            dest = bundle/relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
            source_refs[relative] = {"path": str(source.relative_to(ROOT)), "sha256": digest}
        acceptance = json.loads((ROOT/ACCEPTANCE).read_text(encoding="utf-8"))
        copy(REFERENCE, "reference/analysis.json", acceptance["sources"]["analysis"]["sha256"])
        copy(ACCEPTANCE, "reference/acceptance.json")
        reference = json.loads((ROOT/REFERENCE).read_text(encoding="utf-8"))
        cases = {}
        for name, ref in reference["sources"].items():
            source = Path(ref["path"])
            if not source.is_absolute():
                source = ROOT/source
            summary = json.loads(source.read_text(encoding="utf-8"))
            roles = {"summary": f"data/{name}/summary.json", "scores": f"data/{name}/scores.jsonl",
                     "rewrites": f"data/{name}/rewrites.jsonl", "input": f"data/{name}/input.jsonl"}
            copy(source, roles["summary"], ref["sha256"])
            for role, descriptor in (("scores", summary["score_artifact"]), ("rewrites", summary["rewrite_artifact"])):
                copy(source.parent/descriptor["path"], roles[role], descriptor["sha256"])
            descriptor = summary["corpus"]["input_artifact"]
            copy(descriptor["path"], roles["input"], descriptor["sha256"])
            cases[name] = roles
        for source, relative in (
            ("scripts/analyze_essay.py", "scripts/analyze_essay.py"),
            ("scripts/verify_essay_matrix.py", "scripts/verify_essay_matrix.py"),
            ("LICENSE", "LICENSE"),
            ("docs/python_workflow.md", "reference/python_workflow.md"),
            ("docs/essay_matrix_report.md", "reference/report.md"),
            ("results/datasets/asap2_text_main_cases_v1/manifest.json", "reference/corpus_preparation.json"),
            ("results/registrations/essay_matrix_offline_v2.json", "reference/registration.json"),
            ("results/asap2-text_two-generators_matrix-validation_20261120-065609-783648.json", "reference/validation.json"),
            ("results/asap2-text_two-generators_main-rewrite-quality_20261120.json", "reference/rewrite_quality.json"),
            ("results/asap2-text_main-rewrites-v1.quality-review.jsonl", "reference/rewrite_reviews.jsonl"),
            ("results/asap2-text_two-generators_rewrite-change-profile_20261120-065815.json", "reference/rewrite_profile.json"),
            ("references/essay_sources/20261119-202221/asap2_README.md", "reference/asap2_README.md"),
            ("paper/figures/essay_rates_20261120-065858-563404.png", "figures/rates.png"),
            ("paper/figures/essay_lengths_20261120-065858-563404.png", "figures/lengths.png"),
        ):
            copy(source, relative)
        for name in ("trial.py", "START_HERE.md", "TRYOUT.md", "SOURCE_NOTICE.md", "feedback.template.json"):
            copy("examples/portable_essay/"+name, name)
        # Build without dependency resolution, network, or modifications to the model environment.
        with tempfile.TemporaryDirectory(prefix="humanizer-wheel-") as temporary:
            staging = Path(temporary)/"source"
            staging.mkdir()
            for name in ("pyproject.toml", "README.md", "LICENSE"):
                shutil.copyfile(ROOT/name, staging/name)
            shutil.copytree(ROOT/"humanizer_bench", staging/"humanizer_bench",
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            wheel_dir = bundle/"wheels"
            wheel_dir.mkdir()
            command = [sys.executable, "-m", "pip", "wheel", "--no-index", "--no-deps",
                       "--no-build-isolation", "--disable-pip-version-check", "--no-cache-dir",
                       "--wheel-dir", str(wheel_dir), str(staging)]
            process = subprocess.run(command, capture_output=True, text=True, check=False)
            record["wheel_build"] = {"command": command, "exit_code": process.returncode,
                                     "stdout": process.stdout, "stderr": process.stderr}
            if process.returncode:
                raise RuntimeError("Offline wheel build failed; see build record")
        wheels = list(wheel_dir.glob("*.whl"))
        if len(wheels) != 1:
            raise ValueError("Exactly one core wheel is required")
        core = {str(p.relative_to(ROOT)): sha(p) for p in sorted((ROOT/"humanizer_bench").rglob("*"))
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
        manifest = {"kind": "portable_essay_archive_bundle", "format_version": 1,
                    "utc_timestamp": now.isoformat(), "producer_commit": record["git_commit"],
                    "builder_sha256": record["builder_sha256"], "cases": cases,
                    "reference_analysis": "reference/analysis.json", "wheel": str(wheels[0].relative_to(bundle)),
                    "actual_corpus_size": 90, "score_rows": 720, "rewrite_rows": 120,
                    "seed": 0, "threshold": .5, "n_bootstrap": 4000,
                    "source_files": source_refs, "core_source_sha256": core,
                    "files": {p.relative_to(bundle).as_posix(): sha(p) for p in sorted(bundle.rglob("*")) if p.is_file()},
                    "scope": record["scope"], "human_trial_status": "not_started"}
        (bundle/"bundle.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        archive = target/"humanizer-essay-demo.zip"
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as stream:
            for path in sorted(bundle.rglob("*")):
                if path.is_file():
                    stream.write(path, path.relative_to(target).as_posix())
        (target/"humanizer-essay-demo.zip.sha256").write_text(sha(archive)+"  "+archive.name+"\n", encoding="ascii")
        record.update(status="completed", bundle=str(bundle.relative_to(ROOT)),
                      manifest_sha256=sha(bundle/"bundle.json"), files=len(manifest["files"]),
                      wheel={"path": str(wheels[0].relative_to(ROOT)), "sha256": sha(wheels[0])},
                      archive={"path": str(archive.relative_to(ROOT)), "sha256": sha(archive), "bytes": archive.stat().st_size},
                      source_files=source_refs, core_source_sha256=core)
    except Exception as error:
        record.update(status="failed", error={"type": type(error).__name__, "message": str(error),
                                               "traceback": traceback.format_exc()})
    record["wall_clock_seconds"] = time.perf_counter()-clock
    report_path.write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(report_path)
    if record["status"] != "completed":
        raise RuntimeError(record["error"]["message"])
    return report_path


if __name__ == "__main__":
    build()
