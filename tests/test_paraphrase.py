"""A dedicated paraphraser must receive complete input and expose failures."""

from contextlib import nullcontext
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

from humanizer_bench.attacks.paraphrase import Seq2SeqParaphraseAttack


class Tokenizer:
    eos_token_id = 1

    def __init__(self):
        self.calls, self.decode_calls = [], []
        self.output = "  A complete rewritten passage.\n"
        self.forced_length = None

    def __call__(self, text, **kwargs):
        self.calls.append((text, kwargs))
        n = self.forced_length or len(text.split()) + 1
        return {"input_ids": [list(range(n))], "attention_mask": [[1] * n]}

    def decode(self, sequence, **kwargs):
        self.decode_calls.append((list(sequence), kwargs))
        return self.output


class Model:
    def __init__(self):
        self.calls = []
        self.output = [[0, 7, 1]]
        self.config = SimpleNamespace(_commit_hash=None, decoder_start_token_id=0, eos_token_id=1)
        self.generation_config = SimpleNamespace(
            eos_token_id=1, forced_eos_token_id=1, decoder_start_token_id=0,
            to_dict=lambda: {"max_length": 128, "num_beams": 8, "eos_token_id": 1},
        )
        self.device, self.dtype = "cpu", "torch.float32"

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        return self.output

    def to(self, device):
        self.device = device
        return self

    def eval(self):
        return self


@pytest.fixture
def attack():
    result = Seq2SeqParaphraseAttack(model_name="fixture/paraphraser", revision="frozen-revision", input_prefix="paraphrase: ")
    result._torch = SimpleNamespace(no_grad=nullcontext, get_num_threads=lambda: 4)
    result._tokenizer, result._model = Tokenizer(), Model()
    return result


def test_full_numbered_multiline_input_is_generated_once_and_decode_is_unmodified(attack):
    text = "1.\nKeep the first specific fact.\n2. Keep the second fact exactly."
    output = attack(text)
    assert output == attack._tokenizer.output
    assert len(attack._model.calls) == len(attack._tokenizer.calls) == 1
    tokenized_text, options = attack._tokenizer.calls[0]
    assert tokenized_text == attack.input_prefix + text
    assert options["truncation"] is False
    assert "max_length" not in options
    generated = attack._model.calls[0]
    assert generated["num_beams"] == 4 and generated["num_return_sequences"] == 1
    assert generated["do_sample"] is False and generated["early_stopping"] is True
    assert generated["min_new_tokens"] == 0 and generated["repetition_penalty"] == 1.0
    assert generated["no_repeat_ngram_size"] == 0
    assert attack._tokenizer.decode_calls[0][1] == {"skip_special_tokens": True, "clean_up_tokenization_spaces": False}
    assert attack.last_details["raw_decoded_text"] == attack.last_details["output_text"] == output
    assert attack.last_details["input_text"] == text
    assert attack.last_details["generated_new_tokens"] == len(attack._model.output[0]) - 1
    assert attack.last_details["wall_seconds"] >= attack.last_details["generation_seconds"] >= 0


def test_input_limit_fails_before_generation_without_truncation(attack):
    attack.max_input_tokens = 4
    attack._tokenizer.forced_length = 8
    with pytest.raises(ValueError, match="input.*limit"):
        attack("A complete passage that exceeds the fixed input token limit.")
    assert not attack._model.calls
    assert attack.last_details["input_tokens"] == 8
    assert attack.last_details["input_limit_hit"]
    assert attack.last_details["status"] == "failed"


def test_new_token_cap_with_forced_eos_is_still_failure_and_output_is_saved(attack):
    attack.max_new_tokens = 3
    attack._model.output = [[0, 4, 5, 1]]
    with pytest.raises(ValueError, match="output.*limit"):
        attack("An entire source passage.")
    details = attack.last_details
    assert details["generated_new_tokens"] == 3 and details["output_limit_hit"]
    assert details["eos_hit"] and details["possible_forced_eos_at_limit"]
    assert details["raw_decoded_text"] == attack._tokenizer.output
    assert details["output_text"] == details["raw_decoded_text"]


def test_blank_output_is_failure_without_rewriting_it(attack):
    attack._tokenizer.output = "  \n"
    with pytest.raises(ValueError, match="blank output"):
        attack("A nonblank complete source passage.")
    assert attack.last_details["blank_output"]
    assert attack.last_details["raw_decoded_text"] == "  \n"


def test_multiple_generated_sequences_are_not_silently_selected(attack):
    attack._model.output = [[0, 1], [0, 2, 1]]
    with pytest.raises(ValueError, match="one.*sequence"):
        attack("The complete input.")
    assert len(attack._model.calls) == 1


def test_blank_input_is_identity_without_loading(monkeypatch):
    from humanizer_bench.attacks import paraphrase as module

    monkeypatch.setattr(module, "require", lambda *args: pytest.fail("blank input loaded dependencies"))
    result = Seq2SeqParaphraseAttack(model_name="fixture/model", revision="frozen", input_prefix="paraphrase: ")
    assert result(" \n ") == " \n "
    assert result.last_details["blank_input_passthrough"]


def test_loader_pins_both_components_and_sets_only_model_cpu_float32(monkeypatch):
    from humanizer_bench.attacks import paraphrase as module

    calls = []

    def factory(kind, value):
        def load(name, **kwargs):
            calls.append((kind, name, kwargs))
            return value
        return SimpleNamespace(from_pretrained=load)

    model = Model()
    transformers = SimpleNamespace(AutoTokenizer=factory("tokenizer", Tokenizer()), AutoModelForSeq2SeqLM=factory("model", model))
    monkeypatch.setattr(module, "require", lambda name: SimpleNamespace(no_grad=nullcontext) if name == "torch" else transformers)
    result = Seq2SeqParaphraseAttack(model_name="fixture/model", revision="immutable", input_prefix="prefix ")
    result._load()
    assert calls == [
        ("tokenizer", "fixture/model", {"revision": "immutable", "trust_remote_code": False}),
        ("model", "fixture/model", {"revision": "immutable", "dtype": "float32", "trust_remote_code": False}),
    ]
    assert model.device == "cpu"


def test_module_import_and_construction_use_only_standard_library():
    root = Path(__file__).resolve().parents[1]
    code = f'''
import builtins, sys
sys.path.insert(0, {str(root)!r})
original=builtins.__import__
def guard(name,*args,**kwargs):
    if name.split('.')[0] in {{'torch','transformers','nltk'}}:
        raise AssertionError('eager optional dependency '+name)
    return original(name,*args,**kwargs)
builtins.__import__=guard
from humanizer_bench.attacks import Seq2SeqParaphraseAttack
Seq2SeqParaphraseAttack(model_name='fixture/model',revision='frozen',input_prefix='')
'''
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
