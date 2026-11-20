"""Run one registered frozen generator view through the evaluation Python API."""

import os

# Process-local policy before any optional model/hub import. All study files
# must already be cached; no model conversion service or telemetry is allowed.
OFFLINE_FLAGS = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "DISABLE_SAFETENSORS_CONVERSION", "HF_HUB_DISABLE_TELEMETRY")
for _flag in OFFLINE_FLAGS:
    os.environ[_flag] = "1"

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time
import traceback

from scripts.essay_components import component_factories
from scripts.run_experiment import run_experiment

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def assert_offline_policy():
    from huggingface_hub import constants, is_offline_mode
    if not constants.HF_HUB_OFFLINE or not is_offline_mode():
        raise RuntimeError("Offline policy was not applied before model-library import")


def main(key):
    assert_offline_policy()
    registration_path = ROOT/"results/registrations/essay_matrix_offline_v2.json"
    registration = json.loads(registration_path.read_text(encoding="utf-8"))
    for name, expected in registration["files"].items():
        if sha(ROOT/name) != expected:
            raise ValueError("Registered matrix source differs: "+name)
    if not registration["preflight_passed"]:
        raise ValueError("Matrix preflight is not accepted")
    config_path = ROOT/registration["case_configs"][key]
    config = json.loads(config_path.read_text(encoding="utf-8"))
    now, clock = datetime.now(timezone.utc), time.perf_counter()
    index = ROOT/now.strftime(f"results/asap2-text_{key}_matrix-offline-index_%Y%m%d-%H%M%S-%f.json")
    report = {"kind": "registered_essay_matrix", "status": "running", "utc_timestamp": now.isoformat(),
              "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "registration": {"path": str(registration_path.relative_to(ROOT)), "sha256": sha(registration_path)},
              "generator": key, "config": config, "source_preparation": registration["source_preparation"],
              "rewrite_pilot_review": registration["rewrite_pilot_review"], "actual_corpus_size": 60,
              "split": "held-out test, one fixed task23349", "seed": 0, "threshold": .5,
              "execution_environment": {name: os.environ[name] for name in OFFLINE_FLAGS}}
    index.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    try:
        output = run_experiment(config, results_dir=ROOT/f"results/essay-demo-offline-v2/{key}",
                                component_factories=component_factories(),
                                study_metadata={"generator": key, "registration": report["registration"],
                                                "source_preparation": registration["source_preparation"],
                                                "rewrite_pilot_review": registration["rewrite_pilot_review"],
                                                "execution_environment": report["execution_environment"],
                                                "protocol": "docs/essay_matrix_protocol.md"})
        summary = json.loads(output.read_text(encoding="utf-8"))
        if summary["status"] != "completed" or summary["corpus"]["n"] != 60 or summary["score_artifact"]["row_count"] != 360 or summary["rewrite_artifact"]["row_count"] != 60:
            raise ValueError("Matrix result count/status differs from registered study")
        report.update(status="completed", experiment={"path": str(output.relative_to(ROOT)), "sha256": sha(output)})
    except BaseException as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
    finally:
        report["wall_clock_seconds"] = time.perf_counter()-clock
        index.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        print(json.dumps({"index": str(index), "status": report["status"]}), flush=True)
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("generator", choices=["qwen", "mistral"])
    raise SystemExit(main(parser.parse_args().generator))
