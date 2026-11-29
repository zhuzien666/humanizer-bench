"""Local MLX generation callback for the frozen writing-task archive API."""

from __future__ import annotations

from importlib.metadata import version
import time

from ._deps import require


class MlxTaskGenerator:
    """One sampled response per request; no conversation cache, truncation or retry."""

    def __init__(self, model):
        self.settings = dict(model)
        for key in ("model_id", "revision", "temperature", "top_p", "max_input_tokens", "max_new_tokens"):
            if key not in model:
                raise ValueError(f"Explicit generation setting required: {key}")
        self._model = self._tokenizer = self._mx = self._lm = self._sampler = None
        self.last_details = None

    @staticmethod
    def messages(request):
        task = request["task"]
        return [{"role": "user", "content": "WRITING TASK\n" + task["instruction"]
                 + "\n\nSOURCE MATERIAL\n" + task["source_text"]
                 + "\n\nWrite your response to the writing task."}]

    def _load(self):
        if self._model is not None:
            return
        mx, lm = require("mlx.core"), require("mlx_lm")
        if not mx.is_available(mx.gpu):
            raise RuntimeError("MLX GPU is unavailable; no CPU fallback")
        mx.set_default_device(mx.gpu)
        model, tokenizer = lm.load(self.settings["model_id"], revision=self.settings["revision"],
                                   trust_remote_code=False, tokenizer_config={"trust_remote_code": False})
        self._sampler = require("mlx_lm.sample_utils").make_sampler(
            temp=self.settings["temperature"], top_p=self.settings["top_p"])
        self._mx, self._lm, self._model, self._tokenizer = mx, lm, model, tokenizer

    def __call__(self, request):
        if request["model"] != self.settings:
            raise ValueError("Request and loaded generation settings differ")
        started = time.perf_counter()
        d = {"status": "running", "messages": self.messages(request), "raw_text": "",
             "generated_token_ids": [], "finish_reason": None}
        self.last_details = d
        try:
            self._load()
            options = {"tokenize": False, "add_generation_prompt": True, "enable_thinking": False}
            prompt = self._tokenizer.apply_chat_template(d["messages"], **options)
            ids = list(self._tokenizer.encode(prompt, add_special_tokens=False))
            d.update(templated_prompt=prompt, prompt_token_ids=ids, input_tokens=len(ids),
                     chat_template_options=options, seed=request["seed"],
                     runtime_versions={name: version(name) for name in ("mlx", "mlx-lm", "transformers")})
            if len(ids) > self.settings["max_input_tokens"]:
                raise ValueError("Generation input exceeds limit without truncation")
            self._mx.random.seed(request["seed"])
            ended = False
            for event in self._lm.stream_generate(
                self._model, self._tokenizer, prompt=ids, sampler=self._sampler,
                max_tokens=self.settings["max_new_tokens"], draft_model=None,
                logits_processors=None, prompt_cache=None, max_kv_size=None,
                kv_bits=None, prefill_step_size=2048,
            ):
                if ended or event.from_draft:
                    raise ValueError("Unexpected generation stream continuation/draft token")
                d["raw_text"] += event.text
                d["generated_token_ids"].append(int(event.token))
                d.update(finish_reason=event.finish_reason, generation_tps=float(event.generation_tps),
                         peak_memory_gb=float(event.peak_memory))
                if event.prompt_tokens != len(ids) or event.generation_tokens != len(d["generated_token_ids"]):
                    raise ValueError("Generation stream token counts differ")
                ended = event.finish_reason is not None
            if not ended or d["finish_reason"] != "stop":
                raise ValueError("Generation did not stop naturally")
            if len(d["generated_token_ids"]) >= self.settings["max_new_tokens"]:
                raise ValueError("Generation output reached token cap")
            if not d["generated_token_ids"] or d["generated_token_ids"][-1] not in self._tokenizer.eos_token_ids:
                raise ValueError("Generation ended without EOS")
            if not d["raw_text"].strip():
                raise ValueError("Generation returned blank text")
            d["status"] = "completed"
            return {"text": d["raw_text"], "details": d}
        except BaseException as error:
            d.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            d["wall_clock_seconds"] = time.perf_counter() - started
