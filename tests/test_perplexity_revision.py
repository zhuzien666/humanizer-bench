"""A pinned perplexity checkpoint must pin its tokenizer and weights together."""

from types import SimpleNamespace

import pytest

from humanizer_bench.detectors import PerplexityDetector


@pytest.mark.parametrize("revision", [None, "immutable-checkpoint-revision"])
def test_tokenizer_and_model_share_requested_revision_without_changing_default(monkeypatch, revision):
    calls = []

    def factory(kind):
        def load(name, **kwargs):
            calls.append((kind, name, kwargs))
            return SimpleNamespace(eval=lambda: None)
        return SimpleNamespace(from_pretrained=load)

    transformers = SimpleNamespace(AutoTokenizer=factory("tokenizer"), AutoModelForCausalLM=factory("model"))
    monkeypatch.setattr("humanizer_bench.detectors.perplexity.require",
                        lambda name: SimpleNamespace() if name == "torch" else transformers)
    detector = PerplexityDetector(revision=revision) if revision is not None else PerplexityDetector()
    assert not calls
    detector._load()
    assert [kind for kind, _, _ in calls] == ["tokenizer", "model"]
    assert {name for _, name, _ in calls} == {detector.model_name}
    expected = {"revision": revision} if revision is not None else {}
    assert all(kwargs == expected for _, _, kwargs in calls)
    detector._load()
    assert len(calls) == 2
