"""One pinned, greedy MLX instruction-model rewrite of a complete passage.

The raw stream is retained, including failures. No output cleanup, retry,
candidate selection, context truncation or shared conversation cache is used.
"""

from __future__ import annotations

import hashlib
from importlib.metadata import PackageNotFoundError, version
import time

from .._deps import require
from .base import BaseAttack


class MlxInstructParaphraseAttack(BaseAttack):
    """A single complete-input rewrite using an explicitly pinned local model."""

    name = "instruct_paraphrase"

    def __init__(
        self, *, model_name: str, revision: str, system_prompt: str, user_prefix: str,
        max_input_tokens: int = 4096, max_new_tokens: int = 512,
    ) -> None:
        for name, value in (("model_name", model_name), ("revision", revision), ("system_prompt", system_prompt)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be an explicit nonblank string")
        if not isinstance(user_prefix, str):
            raise ValueError("user_prefix must be an explicit string")
        for name, value in (("max_input_tokens", max_input_tokens), ("max_new_tokens", max_new_tokens)):
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        self.model_name, self.revision = model_name, revision
        self.system_prompt, self.user_prefix = system_prompt, user_prefix
        self.max_input_tokens, self.max_new_tokens = max_input_tokens, max_new_tokens
        self._mx = self._mlx_lm = self._sampler = None
        self._model = self._tokenizer = self._model_config = None
        self._device_info = self._device = self._runtime_versions = None
        self.last_details = None

    def _load(self):
        if self._model is not None:
            return
        self._mx = require("mlx.core")
        if not self._mx.is_available(self._mx.gpu):
            raise RuntimeError("The MLX GPU backend is unavailable; no CPU fallback is configured")
        self._mx.set_default_device(self._mx.gpu)
        if self._mx.default_device().type != self._mx.gpu:
            raise RuntimeError("MLX did not select the requested GPU device")
        self._device = str(self._mx.default_device())
        self._device_info = self._mx.device_info(self._mx.gpu)
        self._mlx_lm = require("mlx_lm")
        sample_utils = require("mlx_lm.sample_utils")
        model, tokenizer, config = self._mlx_lm.load(
            self.model_name, revision=self.revision, return_config=True,
            trust_remote_code=False, tokenizer_config={"trust_remote_code": False},
        )
        if not isinstance(tokenizer.chat_template, str) or not tokenizer.chat_template:
            raise ValueError("The pinned instruction model must provide one explicit chat template")
        self._sampler = sample_utils.make_sampler(temp=0.0)
        self._model, self._tokenizer, self._model_config = model, tokenizer, config
        self._runtime_versions = {}
        for package in ("mlx", "mlx-lm", "mlx-metal", "transformers", "tokenizers"):
            try:
                self._runtime_versions[package] = version(package)
            except PackageNotFoundError:
                self._runtime_versions[package] = None

    @staticmethod
    def _chat_template_options():
        return {"tokenize": False, "add_generation_prompt": True, "enable_thinking": False}

    def _generation_settings(self):
        return {
            "temperature": 0.0, "sampler": "argmax", "seed": 0,
            "max_tokens": self.max_new_tokens, "num_return_sequences": 1,
            "draft_model": None, "logits_processors": None, "prompt_cache": None,
            "max_kv_size": None, "kv_bits": None, "prefill_step_size": 2048,
        }

    def model_metadata(self):
        template = self._tokenizer.chat_template if self._tokenizer is not None else None
        return {
            "model_id": self.model_name, "revision": self.revision,
            "requested_revision": self.revision, "tokenizer_revision": self.revision,
            "trust_remote_code": False, "system_prompt": self.system_prompt,
            "user_prefix": self.user_prefix, "max_input_tokens": self.max_input_tokens,
            "tokenization": {"add_special_tokens": False, "truncation": False},
            "chat_template_options": self._chat_template_options(),
            "chat_template_sha256": hashlib.sha256(template.encode("utf-8")).hexdigest() if template is not None else None,
            "generation_settings": self._generation_settings(),
            "model_config": self._model_config,
            "quantization": self._model_config.get("quantization", self._model_config.get("quantization_config")) if self._model_config is not None else None,
            "device": self._device, "device_info": self._device_info,
            "runtime_versions": self._runtime_versions,
            "peak_memory_scope": "MLX process-wide high-water mark; not reset per passage",
            "loaded_in_current_run": self._model is not None,
        }

    def transform(self, text):
        started = time.perf_counter()
        details = {
            "status": "running", "input_text": text, "messages": None,
            "templated_prompt": None, "prompt_token_ids": None, "input_tokens": None,
            "input_limit_hit": False, "generated_token_ids": [], "generated_new_tokens": 0,
            "reported_generation_tokens": None, "event_count": 0, "finish_reason": None,
            "final_token_id": None, "eos_token_ids": None, "eos_hit": False,
            "output_limit_hit": False, "blank_output": None,
            "raw_generated_text": "", "output_text": "", "blank_input_passthrough": False,
            "load_seconds": 0.0, "generation_seconds": 0.0,
            "prompt_tps": None, "generation_tps": None, "peak_memory_gb": None,
            "length_convention": "prompt IDs contain the complete chat template; generated IDs and counts include any terminal EOS",
            "scope": "One raw complete-input generation; technical checks do not establish semantic preservation.",
        }
        self.last_details = details
        try:
            if not text.strip():
                details.update(status="completed", output_text=text, blank_input_passthrough=True)
                return text
            load_started = time.perf_counter()
            try:
                self._load()
            finally:
                details["load_seconds"] = time.perf_counter() - load_started
            messages = [{"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": self.user_prefix + text}]
            details["messages"] = messages
            prompt = self._tokenizer.apply_chat_template(messages, **self._chat_template_options())
            details["templated_prompt"] = prompt
            prompt_ids = list(self._tokenizer.encode(prompt, add_special_tokens=False))
            details.update(prompt_token_ids=prompt_ids, input_tokens=len(prompt_ids),
                           input_limit_hit=len(prompt_ids) > self.max_input_tokens)
            if details["input_limit_hit"]:
                raise ValueError(f"Instruction paraphrase input exceeds {self.max_input_tokens}-token limit without truncation")
            details["eos_token_ids"] = sorted(int(token) for token in self._tokenizer.eos_token_ids)
            self._mx.random.seed(0)
            terminal_seen = False
            generation_started = time.perf_counter()
            try:
                for response in self._mlx_lm.stream_generate(
                    self._model, self._tokenizer, prompt=prompt_ids, max_tokens=self.max_new_tokens,
                    sampler=self._sampler, draft_model=None, logits_processors=None,
                    prompt_cache=None, max_kv_size=None, kv_bits=None, prefill_step_size=2048,
                ):
                    # MLX-LM 0.32.2 emits one event per generated token, including
                    # the final EOS/cap event. Retain its raw text flush as well.
                    details["raw_generated_text"] += response.text
                    details["output_text"] = details["raw_generated_text"]
                    details["generated_token_ids"].append(int(response.token))
                    details.update(
                        event_count=details["event_count"] + 1,
                        generated_new_tokens=len(details["generated_token_ids"]),
                        reported_generation_tokens=int(response.generation_tokens),
                        finish_reason=response.finish_reason, final_token_id=int(response.token),
                        prompt_tps=float(response.prompt_tps), generation_tps=float(response.generation_tps),
                        peak_memory_gb=float(response.peak_memory),
                    )
                    if terminal_seen:
                        raise ValueError("Instruction paraphrase stream continued after termination")
                    if response.from_draft:
                        raise ValueError("Instruction paraphrase stream unexpectedly used a draft model")
                    if response.generation_tokens != len(details["generated_token_ids"]) or response.prompt_tokens != len(prompt_ids):
                        raise ValueError("Instruction paraphrase stream token count mismatch")
                    if response.finish_reason not in (None, "stop", "length"):
                        raise ValueError("Instruction paraphrase stream has an unknown termination reason")
                    terminal_seen = response.finish_reason is not None
            finally:
                details["generation_seconds"] = time.perf_counter() - generation_started
            if not terminal_seen:
                raise ValueError("Instruction paraphrase stream ended without a termination reason")
            details.update(
                eos_hit=details["final_token_id"] in details["eos_token_ids"],
                output_limit_hit=details["finish_reason"] == "length" or details["generated_new_tokens"] >= self.max_new_tokens,
                blank_output=not bool(details["raw_generated_text"].strip()),
            )
            if details["output_limit_hit"]:
                raise ValueError(f"Instruction paraphrase output reached the {self.max_new_tokens}-token limit, including any EOS")
            if not details["eos_hit"]:
                raise ValueError("Instruction paraphrase stop termination is missing a terminal EOS")
            if details["blank_output"]:
                raise ValueError("Instruction paraphrase produced blank output for nonblank input")
            details["status"] = "completed"
            return details["output_text"]
        except BaseException as error:
            details.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            details["model"] = self.model_metadata()
            details["wall_seconds"] = time.perf_counter() - started
