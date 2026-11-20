"""Run one registered local model through the task-generation Python API."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import time
import traceback

from humanizer_bench.generation import WritingTask, generate_to_archive, load_generations
from humanizer_bench.mlx_generation import MlxTaskGenerator

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_one(key, config_path=None):
    config_path = ROOT / (config_path or "scripts/configs/essay_demo_pilot.json")
    config = json.loads(config_path.read_text())
    registration_path = ROOT / config["registration"]
    registration = json.loads(registration_path.read_text())
    for name, expected in registration["files"].items():
        if sha(ROOT / name) != expected:
            raise ValueError(f"Registered input/code differs: {name}")
    if not registration["preflight_passed"]:
        raise ValueError("Tokenizer/source preflight not passed")
    task_data = (ROOT / config["tasks_path"]).read_bytes()
    if hashlib.sha256(task_data).hexdigest() != config["tasks_sha256"]:
        raise ValueError("Task archive differs")
    tasks = [WritingTask(**json.loads(line)) for line in task_data.decode().split("\n") if line]
    task_id = config.get("task_id", config.get("development_task_id"))
    split = config.get("split", "development")
    tasks = [task for task in tasks if task.task_id == task_id]
    if len(tasks) != 1 or tasks[0].provenance["split"] != split:
        raise ValueError("Generation must contain the one registered task and split")
    expected = len(config["seeds"])
    tag = config.get("archive_tag", "generation-pilot-v1")
    now = datetime.now(timezone.utc)
    started = time.perf_counter()
    archive = ROOT / f"results/asap2-text_{key}_{tag}.generations.jsonl"
    summary = ROOT / f"results/asap2-text_{key}_{tag.rsplit('-v', 1)[0]}_{now.strftime('%Y%m%d-%H%M%S-%f')}.json"
    report = {"kind": "registered_" + split + "_generation", "status": "running", "utc_timestamp": now.isoformat(),
              "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "source_registration": str(registration_path.relative_to(ROOT)), "registration_sha256": sha(registration_path),
              "model": config["models"][key], "dataset": "ASAP 2.0 text-only", "split": split,
              "task_ids": [task.task_id for task in tasks], "seeds": config["seeds"], "expected_corpus_size": expected,
              "actual_corpus_size": 0, "detectors": [], "attacks": [], "threshold": None,
              "library_versions": {k: importlib.metadata.version(k) for k in ("torch", "transformers", "datasets", "mlx", "mlx-lm")},
              "archive": str(archive.relative_to(ROOT))}
    summary.write_text(json.dumps(report, indent=2)+"\n")
    try:
        generate_to_archive(tasks, MlxTaskGenerator(config["models"][key]), archive,
                            model=config["models"][key], seeds=config["seeds"])
        rows = load_generations(archive)
        if len(rows) != expected or any(row["status"] != "completed" for row in rows):
            raise ValueError("Generation archive is incomplete")
        report.update(status="completed", actual_corpus_size=len(rows),
                      unique_outputs=len({hashlib.sha256(r["output"]["text"].encode()).hexdigest() for r in rows}),
                      generated_tokens=[len(r["output"]["details"]["generated_token_ids"]) for r in rows])
    except BaseException as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
    finally:
        if archive.exists():
            report.update(archive_sha256=sha(archive), archive_bytes=archive.stat().st_size)
        report["wall_clock_seconds"] = time.perf_counter()-started
        summary.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
        print(json.dumps({"summary": str(summary), "status": report["status"]}), flush=True)
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=["qwen", "mistral"])
    parser.add_argument("--config")
    args = parser.parse_args()
    raise SystemExit(run_one(args.model, config_path=args.config))
