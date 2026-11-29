"""One complete-text, deterministic local seq2seq paraphrase attempt.

No chunking, retries, alternative selection or output cleanup is performed.
Length diagnostics are implementation checks, not semantic qualification.
"""

from __future__ import annotations

import time

from .._deps import require
from .base import BaseAttack


class Seq2SeqParaphraseAttack(BaseAttack):
    """A pinned dedicated paraphraser with explicit prompt and strict limits."""

    name = "paraphrase"

    def __init__(
        self, *, model_name: str, revision: str, input_prefix: str,
        max_input_tokens: int = 512, max_new_tokens: int = 512, num_beams: int = 4,
    ) -> None:
        if any(not isinstance(value, str) or not value.strip() for value in (model_name, revision)):
            raise ValueError("model_name and revision must be explicit nonblank strings")
        if not isinstance(input_prefix, str):
            raise ValueError("input_prefix must be an explicit string")
        for name, value in (("max_input_tokens", max_input_tokens), ("max_new_tokens", max_new_tokens), ("num_beams", num_beams)):
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        self.model_name, self.revision, self.input_prefix = model_name, revision, input_prefix
        self.max_input_tokens, self.max_new_tokens, self.num_beams = max_input_tokens, max_new_tokens, num_beams
        self._torch = self._tokenizer = self._model = None
        self.last_details = None

    def _load(self):
        if self._model is not None:
            return
        self._torch = require("torch")
        transformers = require("transformers")
        self._tokenizer = transformers.AutoTokenizer.from_pretrained(
            self.model_name, revision=self.revision, trust_remote_code=False,
        )
        self._model = transformers.AutoModelForSeq2SeqLM.from_pretrained(
            self.model_name, revision=self.revision, dtype="float32", trust_remote_code=False,
        ).to("cpu")
        self._model.eval()

    def _generation_options(self):
        return {
            "max_new_tokens": self.max_new_tokens, "min_new_tokens": 0,
            "num_beams": self.num_beams, "early_stopping": True,
            "do_sample": False, "num_return_sequences": 1,
            "repetition_penalty": 1.0, "no_repeat_ngram_size": 0,
        }

    def model_metadata(self):
        generation = getattr(self._model, "generation_config", None)
        inherited = generation.to_dict() if hasattr(generation, "to_dict") else {}
        resolved = getattr(getattr(self._model, "config", None), "_commit_hash", None)
        result = {
            "model_id": self.model_name, "revision": resolved or self.revision,
            "requested_revision": self.revision, "resolved_revision": resolved,
            "input_prefix": self.input_prefix, "max_input_tokens": self.max_input_tokens,
            "tokenization": {"truncation": False, "add_special_tokens": True},
            "requested_model_dtype": "float32", "trust_remote_code": False,
            "generation_overrides": self._generation_options(),
            "generation_length_precedence": "explicit max_new_tokens governs; inherited max_length is not an additional output limit",
            "effective_generation_config": inherited | self._generation_options() if self._model is not None else None,
            "loaded_in_current_run": self._model is not None,
        }
        if self._model is not None:
            result.update(device=str(self._model.device), dtype=str(self._model.dtype))
            if hasattr(self._torch, "get_num_threads"):
                result["torch_num_threads"] = self._torch.get_num_threads()
        return result

    def _configured_token(self, name):
        for component in (getattr(self._model, "generation_config", None), getattr(self._model, "config", None), self._tokenizer):
            value = getattr(component, name, None)
            if value is not None:
                return value
        return None

    def transform(self, text):
        started = time.perf_counter()
        details = {
            "status": "running", "input_text": text, "model_input_text": None,
            "input_tokens": None, "input_limit_hit": False,
            "returned_sequence_count": None, "returned_sequence_tokens": None,
            "decoder_initial_tokens": 1, "generated_new_tokens": None,
            "output_limit_hit": False, "eos_hit": None, "blank_output": None,
            "raw_decoded_text": None, "output_text": None, "blank_input_passthrough": False,
            "load_seconds": 0.0, "generation_seconds": 0.0,
            "decoding": {"skip_special_tokens": True, "clean_up_tokenization_spaces": False},
            "length_convention": "input includes prefix and special tokens; new output tokens exclude one decoder initial token and include EOS",
            "scope": "One complete-input generation; technical limits do not guarantee semantic or formatting preservation.",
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
            model_input = self.input_prefix + text
            details["model_input_text"] = model_input
            encoded = self._tokenizer(model_input, return_tensors="pt", truncation=False, add_special_tokens=True)
            inputs = {key: value.to("cpu") if hasattr(value, "to") else value for key, value in encoded.items()}
            details["input_tokens"] = len(inputs["input_ids"][0])
            details["input_limit_hit"] = details["input_tokens"] > self.max_input_tokens
            if details["input_limit_hit"]:
                raise ValueError(f"Paraphrase input exceeds {self.max_input_tokens}-token limit without truncation")
            generation_started = time.perf_counter()
            try:
                with self._torch.no_grad():
                    generated = self._model.generate(**inputs, **self._generation_options())
            finally:
                details["generation_seconds"] = time.perf_counter() - generation_started
            sequences = getattr(generated, "sequences", generated)
            details["returned_sequence_count"] = len(sequences)
            if len(sequences) != 1:
                raise ValueError("Paraphrase generation must return exactly one sequence")
            sequence = sequences[0]
            details["returned_sequence_tokens"] = len(sequence)
            if len(sequence) < 1:
                raise ValueError("Paraphrase output is missing its decoder initial token")
            output = self._tokenizer.decode(sequence, skip_special_tokens=True, clean_up_tokenization_spaces=False)
            eos, forced = self._configured_token("eos_token_id"), self._configured_token("forced_eos_token_id")
            eos_ids = [] if eos is None else list(eos) if isinstance(eos, (tuple, list)) else [eos]
            forced_ids = [] if forced is None else list(forced) if isinstance(forced, (tuple, list)) else [forced]
            new_tokens = len(sequence) - 1
            details.update(
                raw_decoded_text=output, output_text=output,
                decoder_start_token_id=self._configured_token("decoder_start_token_id"),
                observed_decoder_initial_token=int(sequence[0]), generated_new_tokens=new_tokens,
                eos_token_ids=eos_ids, eos_hit=any(int(token) in eos_ids for token in sequence[1:]),
                forced_eos_token_id=forced, output_limit_hit=new_tokens >= self.max_new_tokens,
                possible_forced_eos_at_limit=new_tokens >= self.max_new_tokens and int(sequence[-1]) in forced_ids,
                blank_output=not bool(output.strip()),
            )
            if details["output_limit_hit"]:
                raise ValueError(f"Paraphrase output reached the {self.max_new_tokens}-new-token limit, including any EOS")
            if details["blank_output"]:
                raise ValueError("Paraphrase produced blank output for nonblank input")
            details["status"] = "completed"
            return output
        except BaseException as error:
            details.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            details["model"] = self.model_metadata()
            details["wall_seconds"] = time.perf_counter() - started
