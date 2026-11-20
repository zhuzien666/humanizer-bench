"""Case preparation preserves provenance without inventing human/AI pairs."""

import hashlib
import pytest
from scripts.prepare_essay_cases import build_rows


def inputs():
    human = {"row_id": 9, "text": "Human\u0085essay", "label": 0, "source": "original:9",
             "text_sha256": hashlib.sha256("Human\u0085essay".encode()).hexdigest(), "task_id": "test-task", "split": "test"}
    generated = {"request_id": "request-fixed", "status": "completed",
                 "request": {"task": {"task_id": "test-task"}, "seed": 100,
                             "model": {"model_id": "fixture/model", "revision": "fixed"}},
                 "output": {"text": "AI\nresponse"}}
    return [human], [generated]


def test_source_labels_and_text_are_preserved_without_fake_pairing():
    humans, generated = inputs()
    rows = build_rows(humans, generated, "model-a", task_id="test-task", model=generated[0]["request"]["model"])
    assert [r["label"] for r in rows] == [0, 1]
    assert rows[0]["source"] == "original:9" and rows[0]["human_reference_row_id"] == 9
    assert rows[0]["text"] == humans[0]["text"] and rows[1]["text"] == generated[0]["output"]["text"]
    assert rows[1]["generation_request_id"] == "request-fixed"
    assert [r["row_id"] for r in rows] == [0, 1]
    assert not any("pair_id" in r for r in rows)


def test_changed_human_content_is_not_silently_rehashed():
    humans, generated = inputs()
    humans[0]["text"] = "Changed"
    with pytest.raises(ValueError, match="human.*hash"):
        build_rows(humans, generated, "model-a", task_id="test-task", model=generated[0]["request"]["model"])


def test_other_task_output_is_not_mixed_into_the_test_case():
    humans, generated = inputs()
    generated[0]["request"]["task"]["task_id"] = "development"
    with pytest.raises(ValueError, match="task/model"):
        build_rows(humans, generated, "model-a", task_id="test-task", model=generated[0]["request"]["model"])
