"""Prepare the maintainer-approved two-task, text-only ASAP software demonstration."""

from __future__ import annotations

import csv
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import re
import subprocess
import time
import zipfile

from humanizer_bench.generation import WritingTask

ROOT = Path(__file__).resolve().parents[1]
REVISION = "060ab225ca0984c0bf43ff222bf6bb2bc6195b6f"
BASE = ROOT / ".cache/corpora/essay_sources" / REVISION
TASKS = [("23337", "Does the electoral college work?", "FL1_does_the_electoral_college_work"),
         ("23349", "Car-free cities", "FL2_car-free_cities")]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    started = time.perf_counter()
    stamp = datetime.now(timezone.utc)
    out = ROOT / "results/datasets/asap2_text_v1"
    out.mkdir(parents=True, exist_ok=True)
    if (out / "manifest.json").exists():
        raise ValueError("Preparation already exists; do not overwrite a frozen source")
    source = BASE / "asap2_ASAP_2_Final_github_train.zip"
    if digest(source.read_bytes()) != "aec01e98eb16cc3bc3828010ca053a09daecc2821dd2105f8a7333089271beb4":
        raise ValueError("Pinned ASAP source hash differs")
    with zipfile.ZipFile(source) as archive:
        rows = list(csv.DictReader(io.StringIO(archive.read("ASAP_2_Final_github_train.csv").decode("utf-8-sig"))))
    order = sorted(TASKS, key=lambda t: digest(("essay-demo-v1\0asap2:" + t[0]).encode()))
    tasks, humans, pools = [], [], []
    seen = set()
    for rank, (task_id, name, stem) in enumerate(order):
        split = "development" if rank == 0 else "test"
        pdf = BASE / "source_materials" / (stem + ".pdf")
        raw = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"]).decode("utf-8")
        pages = [p for p in raw.split("\f") if p.strip()]
        expected_pages = 7 if task_id == "23337" else 8
        if len(pages) != expected_pages:
            raise ValueError("Unexpected material page count")
        assignment = re.sub(r"^\d+\s*", "", pages[-1].strip()).split("# Words")[0].strip()
        group = [r for r in rows if r["prompt_name"] == name]
        assignments = {r["assignment"] for r in group if r["assignment"].strip().lower() not in ("na", "", "nan")}
        tokens = lambda s: re.findall(r"\w+", s.casefold())
        if len(assignments) != 1 or tokens(assignment) != tokens(next(iter(assignments))):
            raise ValueError("PDF and corpus writing instructions differ")
        images = subprocess.check_output(["pdfimages", "-list", str(pdf)], text=True)
        for line in images.splitlines()[2:]:
            values = line.split()
            if len(values) > 5 and values[0].isdigit() and int(values[3]) >= 100 and int(values[4]) >= 100:
                raise ValueError("Unexpected substantive raster image in text-only material")
        task = WritingTask("asap2:" + task_id, next(iter(assignments)), "\f".join(pages[:-1]),
                           {"dataset": "ASAP 2.0", "revision": REVISION, "source_pdf_sha256": digest(pdf.read_bytes()),
                            "source_pdf": str(pdf.relative_to(ROOT)), "source_pages": len(pages)-1,
                            "split": split, "modality": "text", "transcription": "pdftotext -layout; no OCR",
                            "visual_review": "first material page and task page; complete extracted passages read",
                            "collection_year": None, "author_ids_available": False})
        tasks.append(asdict(task))
        eligible, rejected = [], {"missing_assignment": 0, "anonymization_marker": 0, "blank": 0, "duplicate_text": 0}
        for row in sorted(group, key=lambda r: r["essay_id"]):
            text = row["full_text"]
            reason = ("missing_assignment" if row["assignment"].strip().lower() in ("na", "", "nan")
                      else "anonymization_marker" if "PROPER_NAME" in text
                      else "blank" if not text.strip()
                      else "duplicate_text" if digest(text.encode()) in seen else None)
            if reason:
                rejected[reason] += 1
                continue
            seen.add(digest(text.encode()))
            eligible.append(row)
        eligible.sort(key=lambda r: digest(("0\0" + task.task_id + "\0" + r["essay_id"]).encode()))
        target = 10 if split == "development" else 30
        if len(eligible) < target:
            raise ValueError("Insufficient eligible human essays")
        pools.append({"task_id": task.task_id, "split": split, "original": len(group), "eligible": len(eligible), "rejected": rejected})
        for row in eligible[:target]:
            text = row["full_text"]
            humans.append({"row_id": len(humans), "text": text, "label": 0,
                           "source": "ASAP2:" + row["essay_id"], "text_sha256": digest(text.encode()),
                           "task_id": task.task_id, "split": split, "original_metadata": {k: v for k, v in row.items() if k != "full_text"}})
    for name, records in (("tasks.jsonl", tasks), ("humans.jsonl", humans)):
        with (out / name).open("x", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    report = {"kind": "text_only_essay_preparation", "status": "prepared_not_scored", "utc_timestamp": stamp.isoformat(),
              "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "dataset": "ASAP 2.0", "revision": REVISION, "actual_corpus_size": len(humans), "tasks": len(tasks),
              "seed": 0, "threshold": None, "models": [], "detectors": [], "attacks": [], "split": "one development task / one test task",
              "pools": pools, "selection": "hash rank of seed/task/original essay ID; no score or quality-rating selection",
              "scope": "Excludes explicit missing assignments and publisher anonymization markers; no length filter; author isolation unverified",
              "files": {name: digest((out/name).read_bytes()) for name in ("tasks.jsonl", "humans.jsonl")},
              "library_versions": {k: importlib.metadata.version(k) for k in ("torch", "transformers", "datasets")},
              "wall_clock_seconds": time.perf_counter()-started}
    (out / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
