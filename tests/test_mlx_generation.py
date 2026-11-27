"""Generation template contains the task and all shared text without an answer."""

from humanizer_bench.mlx_generation import MlxTaskGenerator

from types import SimpleNamespace
import pytest


def test_request_contains_full_material_and_generation_is_lazy():
    model = {"model_id": "example", "revision": "fixed", "temperature": 0.7,
             "top_p": 0.9, "max_input_tokens": 8192, "max_new_tokens": 1536}
    generator = MlxTaskGenerator(model)
    messages = generator.messages({"task": {"instruction": "Write a letter.",
                                            "source_text": "First\n\u0085Last"}})
    assert messages == [{"role": "user", "content": "WRITING TASK\nWrite a letter.\n\nSOURCE MATERIAL\nFirst\n\u0085Last\n\nWrite your response to the writing task."}]
    assert generator._model is None


@pytest.mark.parametrize("finish,token,should_pass", [("stop", 1, True), ("length", 8, False), ("stop", 8, False)])
def test_terminal_validation_preserves_raw_stream(finish, token, should_pass, monkeypatch):
    # This test supplies an entirely fake MLX runtime, including its version lookup.
    # Do not require Apple-only distributions for a platform-independent stream test.
    monkeypatch.setattr("humanizer_bench.mlx_generation.version", lambda name: "test-double")
    settings = {"model_id": "fixture", "revision": "fixed", "temperature": 0.7,
                "top_p": 0.9, "max_input_tokens": 8192, "max_new_tokens": 5}
    generator = MlxTaskGenerator(settings)
    generator._load = lambda: None
    generator._model = object()
    generator._tokenizer = SimpleNamespace(apply_chat_template=lambda *a, **kw: "complete prompt",
                                           encode=lambda *a, **kw: [1, 2], eos_token_ids={1})
    generator._mx = SimpleNamespace(random=SimpleNamespace(seed=lambda seed: None))
    generator._lm = SimpleNamespace(stream_generate=lambda *a, **kw: iter([
        SimpleNamespace(text="Raw output", token=token, finish_reason=finish, generation_tokens=1,
                        prompt_tokens=2, from_draft=False, generation_tps=5, peak_memory=1)]))
    request = {"model": settings, "seed": 4, "task": {"instruction": "Write.", "source_text": "Source."}}
    if should_pass:
        assert generator(request)["text"] == "Raw output"
    else:
        with pytest.raises(ValueError, match="naturally" if finish == "length" else "EOS"):
            generator(request)
    assert generator.last_details["raw_text"] == "Raw output"
    assert generator.last_details["generated_token_ids"] == [token]
    assert generator.last_details["status"] == ("completed" if should_pass else "failed")
