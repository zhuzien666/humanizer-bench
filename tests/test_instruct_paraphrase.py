"""The instruction-model attack is one complete, auditable generation."""

import ast
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace

import pytest
from packaging.requirements import Requirement

from humanizer_bench.attacks.instruct_paraphrase import MlxInstructParaphraseAttack


class Tokenizer:
    chat_template = "fixture chat template with an explicit thinking switch"
    eos_token_ids = {1, 2}

    def __init__(self):
        self.template_calls, self.encode_calls = [], []

    def apply_chat_template(self, messages, **kwargs):
        self.template_calls.append((messages, kwargs))
        return "<system>" + messages[0]["content"] + "<user>" + messages[1]["content"] + "<assistant><think>\n\n</think>\n\n"

    def encode(self, text, **kwargs):
        self.encode_calls.append((text, kwargs))
        return list(range(len(text.split())))


@pytest.fixture
def runtime(monkeypatch):
    from humanizer_bench.attacks import instruct_paraphrase as module

    state = SimpleNamespace(load_calls=[], stream_calls=[], seed_calls=[], sampler_calls=[],
                            available=True, device="cpu", events=None, fail_after=None)
    tokenizer = Tokenizer()
    model, sampler = object(), object()

    def set_device(device):
        state.device = device

    mx = SimpleNamespace(
        gpu="gpu", is_available=lambda device: state.available,
        set_default_device=set_device, default_device=lambda: SimpleNamespace(type=state.device),
        device_info=lambda device: {"device_name": "fixture GPU", "total_memory": 16 * 2**30},
        random=SimpleNamespace(seed=state.seed_calls.append),
    )

    def load(name, **kwargs):
        state.load_calls.append((name, kwargs))
        return model, tokenizer, {"quantization": {"bits": 4, "group_size": 64}, "max_position_embeddings": 32768}

    def stream_generate(loaded, tok, **kwargs):
        state.stream_calls.append((loaded, tok, kwargs))
        events = state.events or [(7, "  A rewritten ", None), (8, "<think>literal content</think>", None), (1, "\n", "stop")]
        for i, (token, text, finish) in enumerate(events, 1):
            yield SimpleNamespace(
                token=token, text=text, finish_reason=finish, generation_tokens=i,
                prompt_tokens=len(kwargs["prompt"]), prompt_tps=10.0,
                generation_tps=20.0, peak_memory=4.5, from_draft=False,
            )
            if state.fail_after == i:
                raise RuntimeError("fixture stream interrupted")

    def make_sampler(**kwargs):
        state.sampler_calls.append(kwargs)
        return sampler

    modules = {"mlx.core": mx, "mlx_lm": SimpleNamespace(load=load, stream_generate=stream_generate),
               "mlx_lm.sample_utils": SimpleNamespace(make_sampler=make_sampler)}
    monkeypatch.setattr(module, "require", lambda name: modules[name])
    state.attack = MlxInstructParaphraseAttack(
        model_name="fixture/qwen-4bit", revision="immutable-model-revision",
        system_prompt="Preserve every fact, entity and comparison. Return only the rewritten passage.",
        user_prefix="Rewrite this complete passage:\n",
    )
    state.tokenizer, state.model, state.sampler = tokenizer, model, sampler
    return state


def test_complete_chat_prompt_greedy_single_stream_and_raw_output(runtime):
    text = "1. Keep 17 units.\n2. Alice is taller than Bob.\n```x = 2```"
    attack = runtime.attack
    output = attack(text)
    assert output == "  A rewritten <think>literal content</think>\n"
    assert len(runtime.load_calls) == len(runtime.stream_calls) == 1
    assert runtime.device == "gpu" and runtime.seed_calls == [0]
    assert runtime.sampler_calls == [{"temp": 0.0}]
    messages, template_options = runtime.tokenizer.template_calls[0]
    assert messages == [{"role": "system", "content": attack.system_prompt},
                        {"role": "user", "content": attack.user_prefix + text}]
    assert template_options == {"tokenize": False, "add_generation_prompt": True, "enable_thinking": False}
    prompt, encode_options = runtime.tokenizer.encode_calls[0]
    assert text in prompt and encode_options == {"add_special_tokens": False}
    loaded, tokenizer, options = runtime.stream_calls[0]
    assert loaded is runtime.model and tokenizer is runtime.tokenizer
    assert options["prompt"] == list(range(len(prompt.split())))
    assert options["sampler"] is runtime.sampler and options["max_tokens"] == attack.max_new_tokens
    assert options["draft_model"] is options["logits_processors"] is options["prompt_cache"] is None
    assert options["max_kv_size"] is options["kv_bits"] is None
    details = attack.last_details
    assert details["messages"] == messages and details["templated_prompt"] == prompt
    assert details["prompt_token_ids"] == options["prompt"]
    assert details["generated_token_ids"] == [7, 8, 1]
    assert details["generated_new_tokens"] == len(details["generated_token_ids"])
    assert details["raw_generated_text"] == details["output_text"] == output
    assert details["finish_reason"] == "stop" and details["eos_hit"]
    assert details["final_token_id"] == 1 and details["peak_memory_gb"] == 4.5
    assert details["wall_seconds"] >= details["generation_seconds"] >= 0
    assert details["model"]["chat_template_sha256"] == hashlib.sha256(runtime.tokenizer.chat_template.encode()).hexdigest()
    assert details["model"]["model_config"]["quantization"] == {"bits": 4, "group_size": 64}


def test_loader_pins_model_and_tokenizer_and_reuses_loaded_model(runtime):
    runtime.attack("First complete passage.")
    runtime.attack("Second complete passage.")
    assert runtime.load_calls == [("fixture/qwen-4bit", {
        "revision": "immutable-model-revision", "return_config": True,
        "trust_remote_code": False, "tokenizer_config": {"trust_remote_code": False},
    })]
    assert len(runtime.stream_calls) == 2 and runtime.seed_calls == [0, 0]
    assert runtime.stream_calls[0][2]["prompt_cache"] is runtime.stream_calls[1][2]["prompt_cache"] is None


def test_gpu_unavailable_fails_before_model_loading(runtime):
    runtime.available = False
    with pytest.raises(RuntimeError, match="GPU"):
        runtime.attack("A complete source passage.")
    assert not runtime.load_calls and not runtime.stream_calls
    assert runtime.attack.last_details["status"] == "failed"


def test_input_cap_uses_whole_templated_prompt_and_fails_before_generation(runtime):
    runtime.attack.max_input_tokens = 1
    with pytest.raises(ValueError, match="input.*limit"):
        runtime.attack("The entire source is retained without truncation.")
    assert not runtime.stream_calls
    details = runtime.attack.last_details
    assert details["input_tokens"] > 1 and details["input_limit_hit"]
    assert details["templated_prompt"].endswith("<think>\n\n</think>\n\n")
    assert "without truncation" in details["messages"][1]["content"]


@pytest.mark.parametrize("finish,token", [("stop", 1), ("length", 9)])
def test_cap_is_failure_even_if_terminal_token_is_eos(runtime, finish, token):
    runtime.attack.max_new_tokens = 2
    runtime.events = [(7, "Retained ", None), (token, "output", finish)]
    with pytest.raises(ValueError, match="output.*limit"):
        runtime.attack("A complete passage.")
    details = runtime.attack.last_details
    assert details["output_limit_hit"] and details["generated_token_ids"] == [7, token]
    assert details["raw_generated_text"] == details["output_text"] == "Retained output"


def test_blank_output_is_not_repaired(runtime):
    runtime.events = [(1, " \n", "stop")]
    with pytest.raises(ValueError, match="blank output"):
        runtime.attack("A complete source passage.")
    assert runtime.attack.last_details["raw_generated_text"] == " \n"


@pytest.mark.parametrize("events", [
    [(7, "unfinished", None)], [(1, "text", "unknown")], [(9, "text", "stop")],
    [(1, "text", "stop"), (1, "unexpected", "stop")],
])
def test_missing_or_inconsistent_termination_fails_closed(runtime, events):
    runtime.events = events
    with pytest.raises(ValueError, match="stream|termination|EOS"):
        runtime.attack("A complete source passage.")
    assert runtime.attack.last_details["status"] == "failed"
    assert runtime.attack.last_details["raw_generated_text"]


def test_token_count_mismatch_is_failure_and_raw_event_is_retained(runtime, monkeypatch):
    original = runtime.attack
    original._load()
    stream = original._mlx_lm.stream_generate

    def incorrect(*args, **kwargs):
        for event in stream(*args, **kwargs):
            event.generation_tokens += 1
            yield event

    monkeypatch.setattr(original._mlx_lm, "stream_generate", incorrect)
    with pytest.raises(ValueError, match="token count"):
        original("A complete source passage.")
    assert original.last_details["generated_token_ids"] == [7]
    assert original.last_details["raw_generated_text"] == "  A rewritten "


def test_stream_exception_retains_partial_output_without_retry(runtime):
    runtime.fail_after = 1
    with pytest.raises(RuntimeError, match="stream interrupted"):
        runtime.attack("A complete source passage.")
    details = runtime.attack.last_details
    assert len(runtime.stream_calls) == 1
    assert details["raw_generated_text"] == details["output_text"] == "  A rewritten "
    assert details["generated_token_ids"] == [7] and details["status"] == "failed"
    assert details["error"]["type"] == "RuntimeError" and details["generation_seconds"] >= 0


def test_blank_input_identity_does_not_load_optional_dependencies(monkeypatch):
    from humanizer_bench.attacks import instruct_paraphrase as module

    monkeypatch.setattr(module, "require", lambda *args: pytest.fail("blank input loaded runtime"))
    attack = MlxInstructParaphraseAttack(model_name="fixture/model", revision="pin", system_prompt="Preserve facts.", user_prefix="")
    assert attack(" \n ") == " \n "
    assert attack.last_details["blank_input_passthrough"]


@pytest.mark.parametrize("kwargs", [{"max_new_tokens": True}, {"max_input_tokens": 0}, {"revision": ""}, {"system_prompt": " "}])
def test_invalid_fixed_settings_are_rejected(kwargs):
    options = dict(model_name="fixture/model", revision="pin", system_prompt="Preserve facts.", user_prefix="") | kwargs
    with pytest.raises(ValueError):
        MlxInstructParaphraseAttack(**options)


def test_core_import_and_construction_do_not_import_optional_runtimes():
    root = Path(__file__).resolve().parents[1]
    code = f'''
import builtins, sys
sys.path.insert(0, {str(root)!r})
original=builtins.__import__
def guard(name,*args,**kwargs):
    if name.split('.')[0] in {{'torch','transformers','nltk','mlx','mlx_lm'}}:
        raise AssertionError('eager optional dependency '+name)
    return original(name,*args,**kwargs)
builtins.__import__=guard
from humanizer_bench.attacks import MlxInstructParaphraseAttack
MlxInstructParaphraseAttack(model_name='fixture/model',revision='pin',system_prompt='Preserve facts.',user_prefix='')
'''
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_mlx_extra_preserves_python310_and_non_apple_installation():
    project = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text()
    extras = ast.literal_eval(re.search(r"(?m)^models\s*=\s*(\[[\s\S]*?\])", project).group(1))
    requirements = [Requirement(item) for item in extras if item.startswith(("mlx==", "mlx-lm=="))]
    assert {item.name for item in requirements} == {"mlx", "mlx-lm"}
    apple = {"sys_platform": "darwin", "platform_machine": "arm64"}
    for requirement in requirements:
        assert not requirement.marker.evaluate(apple | {"python_version": "3.10"})
        assert requirement.marker.evaluate(apple | {"python_version": "3.12"})
        assert not requirement.marker.evaluate({"sys_platform": "linux", "platform_machine": "aarch64", "python_version": "3.12"})
