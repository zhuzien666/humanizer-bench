"""Generation evidence must survive interruption without silently generating again."""

import json

import pytest

from humanizer_bench.generation import WritingTask, generate_to_archive, load_generations


def task():
    return WritingTask("task-a", "Argue using the passage.", "Shared passage.", {"release": "fixed"})


def test_replay_never_calls_generator_again_and_keeps_exact_inputs(tmp_path):
    path = tmp_path / "generations.jsonl"
    calls = []

    def generate(request):
        calls.append(request)
        return {"text": "One answer.\nSecond line.\u0085Preserved.", "details": {"tokens": 8}}

    kwargs = dict(model={"model_id": "fake", "revision": "immutable"}, seeds=[3, 4])
    generate_to_archive([task()], generate, path, **kwargs)
    before = path.read_bytes()
    generate_to_archive([task()], generate, path, **kwargs)
    assert len(calls) == 2
    assert path.read_bytes() == before
    records = load_generations(path)
    assert [r["request"]["seed"] for r in records] == [3, 4]
    assert all(r["request"]["task"]["source_text"] == "Shared passage." for r in records)
    assert all(r["output"]["text"].endswith("\u0085Preserved.") for r in records)


def test_failure_is_archived_and_blocks_automatic_retry(tmp_path):
    path = tmp_path / "generations.jsonl"
    calls = []

    def broken(request):
        calls.append(request)
        raise ValueError("actual output cap")

    kwargs = dict(model={"model_id": "fake", "revision": "fixed"}, seeds=[0])
    with pytest.raises(ValueError, match="actual output cap"):
        generate_to_archive([task()], broken, path, **kwargs)
    with pytest.raises(ValueError, match="failed request"):
        generate_to_archive([task()], broken, path, **kwargs)
    assert len(calls) == 1
    row = json.loads(path.read_text())
    assert row["status"] == "failed"
    assert row["error"]["message"] == "actual output cap"


def test_modified_text_cannot_be_replayed_as_verified(tmp_path):
    path = tmp_path / "generations.jsonl"
    generate_to_archive([task()], lambda _: {"text": "Original", "details": {}}, path,
                        model={"model_id": "fake", "revision": "fixed"}, seeds=[0])
    row = json.loads(path.read_text())
    row["output"]["text"] = "Edited"
    path.write_text(json.dumps(row) + "\n")
    with pytest.raises(ValueError, match="hash"):
        load_generations(path)


def test_changed_configuration_is_not_silently_appended_to_same_archive(tmp_path):
    path = tmp_path / "generations.jsonl"
    generate_to_archive([task()], lambda _: {"text": "Original", "details": {}}, path,
                        model={"model_id": "fake", "revision": "fixed"}, seeds=[0])
    with pytest.raises(ValueError, match="configuration"):
        generate_to_archive([task()], lambda _: pytest.fail("must not generate"), path,
                            model={"model_id": "fake", "revision": "changed"}, seeds=[0])


def test_blank_generation_is_a_saved_failure(tmp_path):
    path = tmp_path / "generations.jsonl"
    with pytest.raises(ValueError, match="nonblank"):
        generate_to_archive([task()], lambda _: {"text": " ", "details": {}}, path,
                            model={"model_id": "fake", "revision": "fixed"}, seeds=[0])
    assert json.loads(path.read_text())["status"] == "failed"


def test_extending_seed_set_requires_a_separate_archive(tmp_path):
    path = tmp_path / "generations.jsonl"
    generate_to_archive([task()], lambda _: {"text": "Original"}, path,
                        model={"model_id": "fake", "revision": "fixed"}, seeds=[0])
    with pytest.raises(ValueError, match="configuration"):
        generate_to_archive([task()], lambda _: pytest.fail("must not generate"), path,
                            model={"model_id": "fake", "revision": "fixed"}, seeds=[0, 1])


def test_failed_provider_keeps_partial_raw_output(tmp_path):
    class Provider:
        last_details = {"raw_text": "Partial output", "generated_token_ids": [3, 4]}

        def __call__(self, request):
            raise ValueError("cap")

    path = tmp_path / "failed.jsonl"
    with pytest.raises(ValueError, match="cap"):
        generate_to_archive([task()], Provider(), path,
                            model={"model_id": "fake", "revision": "fixed"}, seeds=[0])
    assert json.loads(path.read_text())["failure_details"]["raw_text"] == "Partial output"
