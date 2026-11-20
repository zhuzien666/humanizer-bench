"""Build two frozen balanced views with one shared human reference; no inference."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import time
import traceback

from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.generation import load_generations

ROOT = Path(__file__).resolve().parents[1]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_rows(humans, generated, model_key, *, task_id, model):
    """Preserve the original source IDs; different authors are not content pairs."""
    if not humans or len(humans) != len(generated):
        raise ValueError("This balanced example requires equal nonempty class sizes")
    result = []
    for human in humans:
        if hashlib.sha256(human["text"].encode()).hexdigest() != human["text_sha256"]:
            raise ValueError("Original human text hash differs")
        if human["label"] != 0 or human["task_id"] != task_id or human["split"] != "test":
            raise ValueError("Original human label/task/split differs")
        row = dict(human, human_reference_row_id=human["row_id"], row_id=len(result))
        result.append(row)
    for record in generated:
        request = record["request"]
        if record["status"] != "completed" or request["task"]["task_id"] != task_id or request["model"] != model:
            raise ValueError("Generation task/model/status differs")
        text = record["output"]["text"]
        result.append({"row_id": len(result), "text": text, "label": 1,
                       "source": "generated:"+model_key+":"+record["request_id"],
                       "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                       "task_id": task_id, "split": "test", "generator": model,
                       "generation_request_id": record["request_id"], "generation_seed": request["seed"]})
    if len({r["source"] for r in result}) != len(result):
        raise ValueError("Duplicate source identity in prepared case")
    return result


def main():
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    config_path = ROOT/"scripts/configs/essay_demo_main_generation.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    out = ROOT/"results/datasets/asap2_text_main_cases_v1"
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out/"manifest.json"
    report = {"kind": "frozen_essay_case_preparation", "utc_timestamp": started.isoformat(), "status": "running",
              "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "dataset": "ASAP 2.0 text-only task23349", "split": "held-out test", "seed": 0,
              "threshold": None, "detectors": [], "attacks": [], "cases": {}, "sources": {}}
    with manifest_path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
    try:
        human_path = ROOT/"results/datasets/asap2_text_v1/humans.jsonl"
        humans = [row for row in iter_jsonl(human_path.read_bytes()) if row["split"] == "test"]
        human_manifest = json.loads((human_path.parent/"manifest.json").read_text(encoding="utf-8"))
        if _sha(human_path) != human_manifest["files"]["humans.jsonl"]:
            raise ValueError("Frozen human-reference file differs")
        report["sources"]["humans"] = {"path": str(human_path.relative_to(ROOT)), "sha256": _sha(human_path)}
        prepared = {}
        for key, model in config["models"].items():
            path = ROOT/f"results/asap2-text_{key}_generation-main-v1.generations.jsonl"
            generated = load_generations(path)
            if [r["request"]["seed"] for r in generated] != config["seeds"]:
                raise ValueError("Generation seeds/count differ from registered cohort")
            prepared[key] = build_rows(humans, generated, key, task_id=config["task_id"], model=model)
            report["sources"][key] = {"path": str(path.relative_to(ROOT)), "sha256": _sha(path), "model": model}
        for key, rows in prepared.items():
            path = out/(key+".jsonl")
            with path.open("x", encoding="utf-8") as stream:
                for row in rows:
                    stream.write(json.dumps(row, ensure_ascii=False)+"\n")
            report["cases"][key] = {"path": str(path.relative_to(ROOT)), "sha256": _sha(path), "n": len(rows),
                                    "human_n": len(humans), "ai_n": len(rows)-len(humans)}
        source_ids = {(r["label"], r["source"]) for rows in prepared.values() for r in rows}
        text_hashes = {r["text_sha256"] for rows in prepared.values() for r in rows}
        report.update(status="completed", actual_corpus_size=len(source_ids), unique_text_hashes=len(text_hashes),
                      source_policy="Same humans reused, counted once; no index-pairing of human and generated texts; no quality or length filtering")
    except BaseException as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        raise
    finally:
        report["wall_clock_seconds"] = time.perf_counter()-clock
        report["library_versions"] = {}
        for name in ("torch", "transformers", "datasets"):
            try:
                report["library_versions"][name] = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                report["library_versions"][name] = None
        manifest_path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(str(manifest_path))


if __name__ == "__main__":
    main()
