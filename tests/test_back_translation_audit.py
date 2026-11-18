"""Translation limits must be observable without silently losing input text."""

from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from humanizer_bench.attacks import BackTranslationAttack


class FakeTokenizer:
    eos_token_id = 2

    def __init__(self, output="Texte traduit."):
        self.output = output
        self.token_count = None
        self.calls = []

    def __call__(self, text, **kwargs):
        self.calls.append((text, kwargs))
        n = self.token_count if self.token_count is not None else len(text.split()) + 1
        if kwargs.get("truncation"):
            n = min(n, kwargs["max_length"])
        return {"input_ids": [list(range(n))]}

    def decode(self, sequence, skip_special_tokens=True):
        return self.output


class FakeModel:
    def __init__(self):
        self.config = SimpleNamespace(_commit_hash="resolved-model-revision", eos_token_id=2)
        self.generation_config = SimpleNamespace(eos_token_id=2)
        self.generated = [0, 7, 2]
        self.calls = []

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        return [self.generated]

    def eval(self):
        return self


@pytest.fixture
def attack():
    result = BackTranslationAttack(max_length=8, strict_limits=True,
                                   forward_revision="forward-pin", backward_revision="backward-pin")
    result._torch = SimpleNamespace(no_grad=nullcontext)
    result._forward = (FakeTokenizer(), FakeModel())
    result._backward = (FakeTokenizer("Rewritten sentence."), FakeModel())
    return result


def test_both_translation_legs_are_audited_sentence_by_sentence(attack):
    original = "First sentence has four words. Second sentence also has four words."
    assert attack.transform(original) == "Rewritten sentence. Rewritten sentence."
    details = attack.last_details
    assert details["status"] == "completed"
    assert details["input_text"] == original
    assert details["n_source_sentences"] == details["n_output_sentences"] == 2
    assert len(details["sentences"]) == 2
    for sentence in details["sentences"]:
        for leg in ("forward", "backward"):
            measured = sentence[leg]
            assert measured["input_tokens_before"] == measured["input_tokens_used"]
            assert measured["generated_tokens"] == 3
            assert measured["eos_hit"]
            assert not measured["input_truncated"]
            assert not measured["output_limit_hit"]
            assert not measured["blank_output"]
    for _, model in (attack._forward, attack._backward):
        assert len(model.calls) == 2
        assert all(call["num_beams"] == 1 and call["do_sample"] is False for call in model.calls)


@pytest.mark.parametrize("leg", ["forward", "backward"])
def test_strict_input_truncation_is_recorded_before_generating(attack, leg):
    tokenizer, model = getattr(attack, "_" + leg)
    tokenizer.token_count = 12
    original = "This sentence contains several original words."
    with pytest.raises(ValueError, match="truncated"):
        attack.transform(original)
    assert not model.calls
    assert attack.last_details["status"] == "failed"
    assert attack.last_details["input_text"] == original
    measured = attack.last_details["sentences"][0][leg]
    assert measured["input_tokens_before"] == 12 and measured["input_tokens_used"] == 8
    assert measured["input_truncated"]


@pytest.mark.parametrize("leg", ["forward", "backward"])
def test_output_limit_without_eos_is_a_recorded_failure(attack, leg):
    _, model = getattr(attack, "_" + leg)
    model.generated = [0] + [7] * 7
    with pytest.raises(ValueError, match="without EOS"):
        attack.transform("This sentence contains several original words.")
    measured = attack.last_details["sentences"][0][leg]
    assert attack.last_details["status"] == "failed"
    assert measured["generated_tokens"] == 8 and measured["output_limit_hit"]
    assert not measured["eos_hit"]
    assert measured["output_text"].strip()


def test_forced_eos_at_the_output_limit_cannot_hide_truncation(attack):
    attack._forward[1].generated = [0] + [7] * 6 + [2]
    attack._forward[1].generation_config.forced_eos_token_id = 2
    with pytest.raises(ValueError, match="output reached"):
        attack.transform("This sentence contains several original words.")
    measured = attack.last_details["sentences"][0]["forward"]
    assert measured["output_limit_hit"] and measured["eos_hit"]
    assert measured["forced_eos_token_id"] == 2 and measured["possible_forced_eos_at_limit"]
    assert attack.last_details["status"] == "failed"


@pytest.mark.parametrize("leg", ["forward", "backward"])
def test_blank_translation_of_nonblank_text_is_a_recorded_failure(attack, leg):
    getattr(attack, "_" + leg)[0].output = "   "
    with pytest.raises(ValueError, match="blank output"):
        attack.transform("This sentence contains several original words.")
    assert attack.last_details["status"] == "failed"
    assert attack.last_details["sentences"][0][leg]["blank_output"]


def test_legacy_mode_reports_limits_without_changing_its_result(attack):
    attack.strict_limits = False
    attack._forward[0].token_count = 12
    attack._forward[1].generated = [0] + [7] * 7
    assert attack.transform("This sentence contains several original words.") == "Rewritten sentence."
    measured = attack.last_details["sentences"][0]["forward"]
    assert measured["input_truncated"] and measured["output_limit_hit"] and not measured["eos_hit"]


@pytest.mark.parametrize("pinned", [False, True])
def test_revision_arguments_are_applied_only_when_requested(monkeypatch, pinned):
    calls = []

    def factory(kind):
        def load(name, **kwargs):
            calls.append((kind, name, kwargs))
            return FakeTokenizer() if kind == "tokenizer" else FakeModel()
        return SimpleNamespace(from_pretrained=load)

    transformers = SimpleNamespace(MarianTokenizer=factory("tokenizer"), MarianMTModel=factory("model"))
    monkeypatch.setattr("humanizer_bench.attacks.back_translation.require",
                        lambda name: SimpleNamespace(no_grad=nullcontext) if name == "torch" else transformers)
    kwargs = dict(forward_revision="fwd", backward_revision="back") if pinned else {}
    result = BackTranslationAttack(**kwargs)
    result._load()
    assert len(calls) == 4
    for _, name, options in calls:
        assert options == ({"revision": "fwd" if "en-fr" in name else "back"} if pinned else {})


def test_explicit_model_names_and_revisions_reach_both_loaders(monkeypatch):
    calls = []

    def factory(kind):
        def load(name, **kwargs):
            calls.append((kind, name, kwargs))
            return FakeTokenizer() if kind == "tokenizer" else FakeModel()
        return SimpleNamespace(from_pretrained=load)

    transformers = SimpleNamespace(MarianTokenizer=factory("tokenizer"), MarianMTModel=factory("model"))
    monkeypatch.setattr("humanizer_bench.attacks.back_translation.require",
                        lambda name: SimpleNamespace(no_grad=nullcontext) if name == "torch" else transformers)
    result = BackTranslationAttack(
        forward_model_name="publisher/forward-model", backward_model_name="publisher/backward-model",
        forward_revision="forward-pin", backward_revision="backward-pin", num_beams=4,
    )
    result._load()
    assert calls == [
        ("tokenizer", "publisher/forward-model", {"revision": "forward-pin"}),
        ("model", "publisher/forward-model", {"revision": "forward-pin"}),
        ("tokenizer", "publisher/backward-model", {"revision": "backward-pin"}),
        ("model", "publisher/backward-model", {"revision": "backward-pin"}),
    ]
    assert result._models()["forward"]["model_id"] == "publisher/forward-model"
    assert result._models()["backward"]["model_id"] == "publisher/backward-model"


def test_beam_search_setting_is_deterministic_and_audited(attack):
    attack.num_beams = 4
    attack.transform("This sentence contains several original words.")
    assert attack.last_details["explicit_generation_options"]["num_beams"] == 4
    for _, model in (attack._forward, attack._backward):
        assert all(call["num_beams"] == 4 and call["do_sample"] is False for call in model.calls)


@pytest.mark.parametrize("beams", [0, -1, True, 1.5])
def test_invalid_num_beams_fails_without_loading(beams):
    with pytest.raises(ValueError, match="num_beams"):
        BackTranslationAttack(num_beams=beams)


@pytest.mark.parametrize("model_dtype", [None, "float32"])
def test_explicit_model_dtype_does_not_reach_tokenizer(monkeypatch, model_dtype):
    calls = []

    def factory(kind):
        def load(name, **kwargs):
            calls.append((kind, name, kwargs))
            return FakeTokenizer() if kind == "tokenizer" else FakeModel()
        return SimpleNamespace(from_pretrained=load)

    transformers = SimpleNamespace(MarianTokenizer=factory("tokenizer"), MarianMTModel=factory("model"))
    monkeypatch.setattr("humanizer_bench.attacks.back_translation.require",
                        lambda name: SimpleNamespace(no_grad=nullcontext) if name == "torch" else transformers)
    result = BackTranslationAttack(forward_revision="fwd", backward_revision="back", model_dtype=model_dtype)
    result.transform("This sentence contains several original words.")
    assert len(calls) == 4
    for kind, name, options in calls:
        expected = {"revision": "fwd" if "en-fr" in name else "back"}
        if kind == "model" and model_dtype is not None:
            expected["dtype"] = "float32"
        assert options == expected
    assert result.last_details["requested_model_dtype"] == model_dtype
    assert all(value["requested_model_dtype"] == model_dtype for value in result.last_details["models"].values())


@pytest.mark.parametrize("model_dtype", ["float16", "auto"])
def test_unimplemented_model_dtype_fails_early(model_dtype):
    with pytest.raises(ValueError, match="model_dtype"):
        BackTranslationAttack(model_dtype=model_dtype)
