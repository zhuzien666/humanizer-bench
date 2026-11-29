"""Freeze task-based generation before feeding texts to the evaluation API.

The generator is a callable accepting a complete request and returning a JSON
object with ``text`` and optional provider details. This module performs no model
imports or inference itself. Requests contain shared materials, never a human answer.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

from ._jsonl import iter_jsonl


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class WritingTask:
    """Original instructions and source material, with their provenance."""

    task_id: str
    instruction: str
    source_text: str
    provenance: dict

    def __post_init__(self):
        for field in ("task_id", "instruction", "source_text"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a nonblank string")
        if not isinstance(self.provenance, dict) or not self.provenance:
            raise ValueError("task provenance must be an explicit nonempty object")
        _json(asdict(self))


def load_generations(path):
    """Verify complete physical JSONL records and their request/output hashes.

    Failed requests are returned as evidence; they are never treated as outputs.
    A torn or edited record is an error, not a reason to discard the tail.
    """
    records, seen = [], set()
    for row in iter_jsonl(Path(path).read_bytes()):
        request_id = _digest(row["request"])
        if row.get("request_id") != request_id or request_id in seen:
            raise ValueError("Generation request hash mismatch or duplicate request")
        seen.add(request_id)
        if row.get("status") == "completed":
            if row.get("output_sha256") != _digest(row["output"]):
                raise ValueError("Generation output hash mismatch")
            if not isinstance(row["output"].get("text"), str) or not row["output"]["text"].strip():
                raise ValueError("Completed generation must contain nonblank text")
        elif row.get("status") != "failed":
            raise ValueError("Unknown generation status")
        records.append(row)
    return records


def generate_to_archive(tasks, generate, path, *, model, seeds):
    """Generate each frozen task/seed once, flushing completed and failed records.

    Reopening an unchanged partial archive skips verified completed requests.
    Any saved failure blocks automatic retry. A changed request set cannot be
    mixed with the original archive. Callers must explicitly supply all generation
    parameters in model metadata, and enforce provider token/termination checks.
    """
    if not isinstance(model, dict) or any(not isinstance(model.get(k), str) or not model[k].strip()
                                          for k in ("model_id", "revision")):
        raise ValueError("model_id and revision must be explicit nonblank strings")
    tasks, seeds = list(tasks), list(seeds)
    if not tasks or not seeds or any(type(seed) is not int for seed in seeds):
        raise ValueError("Nonempty tasks and integer seeds are required")
    requests = [json.loads(_json({"task": asdict(task), "model": model, "seed": seed}))
                for task in tasks for seed in seeds]
    ids = [_digest(request) for request in requests]
    configuration = _digest(requests)
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate generation requests")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(path.name + ".lock")
    with lock.open("x"):
        pass
    try:
        records = load_generations(path) if path.exists() else []
        if any(row["request_id"] not in ids or row.get("configuration_sha256") != configuration
               for row in records):
            raise ValueError("Archive configuration differs from requested configuration")
        if any(row["status"] == "failed" for row in records):
            raise ValueError("Archive contains a failed request; automatic retry is prohibited")
        completed = {row["request_id"] for row in records}
        with path.open("a", encoding="utf-8", newline="\n") as stream:
            for request_id, request in zip(ids, requests):
                if request_id in completed:
                    continue
                row = {"request_id": request_id, "request": request,
                       "configuration_sha256": configuration,
                       "utc_timestamp": datetime.now(timezone.utc).isoformat()}
                start = time.perf_counter()
                try:
                    output = generate(request)
                    if not isinstance(output, dict) or not isinstance(output.get("text"), str) or not output["text"].strip():
                        raise ValueError("Generator must return an object containing nonblank text")
                    row.update(status="completed", output=output, output_sha256=_digest(output))
                except BaseException as error:
                    row.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
                    details = getattr(generate, "last_details", None)
                    if isinstance(details, dict):
                        row["failure_details"] = json.loads(_json(details))
                    raise
                finally:
                    row["wall_clock_seconds"] = time.perf_counter() - start
                    stream.write(_json(row) + "\n")
                    stream.flush()
        return load_generations(path)
    finally:
        lock.unlink()
