"""A registered run must follow its declared split and seed count, not pilot constants."""

import hashlib
import json

from scripts import run_essay_pilot as driver


def test_registered_test_generation_uses_declared_task_and_seeds(tmp_path, monkeypatch):
    monkeypatch.setattr(driver, "ROOT", tmp_path)
    monkeypatch.setattr(driver.importlib.metadata, "version", lambda name: "fixture")
    monkeypatch.setattr(driver.subprocess, "check_output", lambda *a, **kw: "fixture-commit")
    (tmp_path / "results").mkdir()
    task = {"task_id": "held-out", "instruction": "Write.", "source_text": "Full source.",
            "provenance": {"split": "test"}}
    data = (json.dumps(task) + "\n").encode()
    (tmp_path / "tasks.jsonl").write_bytes(data)
    config = {"tasks_path": "tasks.jsonl", "tasks_sha256": hashlib.sha256(data).hexdigest(),
              "task_id": "held-out", "split": "test", "seeds": [100, 101, 102],
              "models": {"qwen": {"model_id": "fake", "revision": "fixed"}},
              "archive_tag": "generation-main-v1", "registration": "registration.json"}
    (tmp_path / "config.json").write_text(json.dumps(config))
    (tmp_path / "registration.json").write_text(json.dumps({"files": {}, "preflight_passed": True}))
    seen = []

    class Generator:
        def __init__(self, model):
            pass

        def __call__(self, request):
            seen.append(request)
            return {"text": str(request["seed"]), "details": {"generated_token_ids": [5, 1]}}

    monkeypatch.setattr(driver, "MlxTaskGenerator", Generator)
    assert driver.run_one("qwen", config_path="config.json") == 0
    assert [request["seed"] for request in seen] == [100, 101, 102]
    assert all(request["task"]["task_id"] == "held-out" for request in seen)
    summaries = list((tmp_path / "results").glob("*generation-main*.json"))
    assert len(summaries) == 1
    result = json.loads(summaries[0].read_text())
    assert result["actual_corpus_size"] == result["expected_corpus_size"] == 3
    assert result["split"] == "test"
