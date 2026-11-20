"""Classifier labels and complete-input policy are explicit, independently of weights."""

from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from humanizer_bench.detectors.hc3_roberta import HC3RobertaDetector


def fake_detector(length=8):
    detector = HC3RobertaDetector(revision="fixed")
    calls = []

    class Probabilities:
        def __getitem__(self, index):
            # Deliberately use ChatGPT=0: the adapter must read the label map.
            return SimpleNamespace(item=lambda: [0.8, 0.2][index[1]])

    class Logits:
        def softmax(self, dim):
            assert dim == -1
            return Probabilities()

        def tolist(self):
            return [[2.0, 0.0]]

    def model(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(logits=Logits())

    def tokenize(text, **kwargs):
        assert kwargs["truncation"] is False
        return {"input_ids": SimpleNamespace(shape=(1, length))}

    detector._model = model
    detector._tokenizer = tokenize
    detector._torch = SimpleNamespace(no_grad=nullcontext)
    detector._ai_index = 0
    return detector, calls


def test_ai_score_follows_label_identity_not_assumed_column_one():
    detector, calls = fake_detector()
    assert detector.score("Some complete example.") == 0.8
    assert len(calls) == 1


def test_overlong_input_stops_before_forward_instead_of_truncating():
    detector, calls = fake_detector(length=513)
    with pytest.raises(ValueError, match="without truncation"):
        detector.score("An overlong passage.")
    assert not calls
    assert detector.last_details["input_tokens"] == 513


def test_blank_input_is_neutral_without_loading_models():
    detector = HC3RobertaDetector(revision="fixed")
    assert detector.score(" \n") == 0.5
    assert detector._model is None


def test_tokenizer_and_weights_share_revision_and_labels_are_validated(monkeypatch):
    calls = []

    def tokenizer(name, **kwargs):
        calls.append((name, kwargs))
        return object()

    def model(name, **kwargs):
        calls.append((name, kwargs))
        return SimpleNamespace(eval=lambda: None, config=SimpleNamespace(id2label={0: "LABEL_0", 1: "LABEL_1"}))

    deps = SimpleNamespace(AutoTokenizer=SimpleNamespace(from_pretrained=tokenizer),
                           AutoModelForSequenceClassification=SimpleNamespace(from_pretrained=model))
    monkeypatch.setattr("humanizer_bench.detectors.hc3_roberta.require", lambda name: deps)
    detector = HC3RobertaDetector(revision="fixed")
    with pytest.raises(ValueError, match="Human.*ChatGPT"):
        detector._load()
    assert len(calls) == 2
    assert all(opts["revision"] == "fixed" and opts["trust_remote_code"] is False for _, opts in calls)
    assert detector._model is None
