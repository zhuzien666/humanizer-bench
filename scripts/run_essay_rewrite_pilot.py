"""One score-blind development rewrite pilot, using the existing archive API."""

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import time
import traceback

from humanizer_bench.attacks.instruct_paraphrase import MlxInstructParaphraseAttack
from humanizer_bench.attacks.sentence_merge import SentenceMergeAttack
from humanizer_bench.generation import WritingTask, generate_to_archive, load_generations

ROOT = Path(__file__).resolve().parents[1]


class RewriteProvider:
    def __init__(self, attack):
        self.attack = attack

    @property
    def last_details(self):
        return getattr(self.attack, "last_details", None)

    def __call__(self, request):
        text = self.attack(request["task"]["source_text"])
        return {"text": text, "details": self.last_details}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    config_path = ROOT/"scripts/configs/essay_rewrite_pilot.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    registration_path = ROOT/config["registration"]
    registration = json.loads(registration_path.read_text(encoding="utf-8"))
    for name, expected in registration["files"].items():
        if sha(ROOT/name) != expected:
            raise ValueError("Registered rewrite-pilot source differs: "+name)
    now, clock = datetime.now(timezone.utc), time.perf_counter()
    path = ROOT/now.strftime("results/asap2-text_qwen_rewrite-pilot_%Y%m%d-%H%M%S-%f.json")
    report = {"kind": "score_blind_development_rewrite_pilot", "status": "running",
              "utc_timestamp": now.isoformat(), "config": config, "sources": {},
              "registration": {"path": str(registration_path.relative_to(ROOT)), "sha256": sha(registration_path)},
              "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "dataset": "ASAP2 development task23337, eight archived AI outputs", "split": "development",
              "seed": 0, "threshold": None, "detectors": [], "actual_corpus_size": 0, "archives": {}}
    path.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    try:
        tasks = []
        for key in ("qwen", "mistral"):
            source = ROOT/f"results/asap2-text_{key}_generation-pilot-v1.generations.jsonl"
            rows = load_generations(source)
            if len(rows) != 4 or any(r["status"] != "completed" for r in rows):
                raise ValueError("Development source must have four complete outputs per generator")
            report["sources"][key] = {"path": str(source.relative_to(ROOT)), "sha256": sha(source)}
            for row in rows:
                tasks.append(WritingTask(key+":"+row["request_id"], config["rewrite"]["system_prompt"],
                                         row["output"]["text"], {"source_archive": str(source.relative_to(ROOT)),
                                         "source_request_id": row["request_id"], "split": "development"}))
        for name, attack, metadata in (
                ("sentence_merge", SentenceMergeAttack(rate=1.0, seed=0),
                 {"model_id": "sentence_merge", "revision": "local-source", "rate": 1.0, "seed": 0}),
                ("instruct_paraphrase", MlxInstructParaphraseAttack(**config["rewrite"]),
                 {"model_id": config["rewrite"]["model_name"], **config["rewrite"]})):
            archive = ROOT/f"results/asap2-text_{name}_rewrite-pilot-v1.generations.jsonl"
            report["archives"][name] = {"path": str(archive.relative_to(ROOT)), "status": "running"}
            try:
                rows = generate_to_archive(tasks, RewriteProvider(attack), archive, model=metadata, seeds=[0])
                report["archives"][name].update(status="completed", n=len(rows),
                                                 changed=sum(r["output"]["text"] != r["request"]["task"]["source_text"] for r in rows))
            finally:
                if archive.exists():
                    report["archives"][name]["sha256"] = sha(archive)
        report.update(status="completed", actual_corpus_size=len(tasks))
    except BaseException as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
    finally:
        report["wall_clock_seconds"] = time.perf_counter()-clock
        report["library_versions"] = {k: importlib.metadata.version(k) for k in ("torch", "transformers", "datasets", "mlx", "mlx-lm")}
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        print(json.dumps({"path": str(path), "status": report["status"]}), flush=True)
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
