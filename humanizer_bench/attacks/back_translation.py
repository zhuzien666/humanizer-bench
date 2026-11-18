"""Back-translation attack via Helsinki-NLP MarianMT.

Round-trips text ``EN -> pivot language -> EN`` to change surface form while
aiming to preserve meaning. Token-limit diagnostics expose possible text loss;
they do not establish semantic fidelity or readability.

Requires the ``models`` extra (``pip install -e '.[models]'``). The heavy
imports are deferred to first use and both translation models are cached on
the instance, per the model-backed component conventions in CONTRIBUTING.md.
"""

from __future__ import annotations

import re

from .._deps import require
from .base import BaseAttack


# Split on sentence-ending punctuation followed by whitespace. opus-mt models
# are trained on single sentences: feeding a whole paragraph lets greedy
# decoding emit EOS early and silently drop trailing sentences, so the attack
# round-trips sentence by sentence and reassembles in order.
_SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+")


def _split_sentences(text: str) -> list[str]:
    """Split ``text`` into sentences on ``.``/``!``/``?`` boundaries."""
    return [s for s in _SENTENCE_END_RE.split(text.strip()) if s]


class BackTranslationAttack(BaseAttack):
    """Paraphrase text with an EN -> pivot -> EN MarianMT round-trip.

    Args:
        pivot: Pivot language code, e.g. ``"fr"``. Determines the default
            ``Helsinki-NLP/opus-mt-en-{pivot}`` and reverse model names.
        max_length: Maximum token length for translation inputs and outputs.
            Longer inputs are truncated.
        forward_revision: Optional immutable EN -> pivot model/tokenizer revision.
        backward_revision: Optional immutable pivot -> EN model/tokenizer revision.
        forward_model_name: Explicit EN -> pivot Marian model/tokenizer ID.
        backward_model_name: Explicit pivot -> EN Marian model/tokenizer ID.
        num_beams: Number of deterministic search beams; one retains greedy decoding.
        model_dtype: Optional ``"float32"`` model precision. None preserves
            the original loading arguments; tokenizer loading is unaffected.
        strict_limits: Fail on input truncation, any output length-limit hit
            (including forced EOS), or blank output for nonblank input.
            False retains the legacy behavior.
    """

    name = "back_translation"

    def __init__(
        self, pivot: str = "fr", max_length: int = 256, *,
        forward_revision: str | None = None, backward_revision: str | None = None,
        strict_limits: bool = False,
        forward_model_name: str | None = None, backward_model_name: str | None = None,
        num_beams: int = 1,
        model_dtype: str | None = None,
    ) -> None:
        if type(num_beams) is not int or num_beams < 1:
            raise ValueError("num_beams must be a positive integer")
        for name in (forward_model_name, backward_model_name):
            if name is not None and (not isinstance(name, str) or not name.strip()):
                raise ValueError("Explicit model names must be nonblank strings")
        if model_dtype not in (None, "float32"):
            raise ValueError("model_dtype must be None or 'float32'")
        self.pivot = pivot
        self.max_length = max_length
        self.forward_revision = forward_revision
        self.backward_revision = backward_revision
        self.strict_limits = strict_limits
        self.forward_model_name = forward_model_name if forward_model_name is not None else f"Helsinki-NLP/opus-mt-en-{pivot}"
        self.backward_model_name = backward_model_name if backward_model_name is not None else f"Helsinki-NLP/opus-mt-{pivot}-en"
        self.num_beams = num_beams
        self.model_dtype = model_dtype
        self.last_details = None
        self._torch = None
        #: (tokenizer, model) for EN -> pivot; loaded lazily by :meth:`_load`.
        self._forward = None
        #: (tokenizer, model) for pivot -> EN; loaded lazily by :meth:`_load`.
        self._backward = None

    def _load(self) -> None:
        """Import torch/transformers and load both MarianMT models, once."""
        if self._forward is not None:
            return

        torch = require("torch")
        transformers = require("transformers")

        self._torch = torch
        forward_options = {"revision": self.forward_revision} if self.forward_revision is not None else {}
        backward_options = {"revision": self.backward_revision} if self.backward_revision is not None else {}
        model_options = {"dtype": self.model_dtype} if self.model_dtype is not None else {}
        self._forward = (
            transformers.MarianTokenizer.from_pretrained(
                self.forward_model_name, **forward_options
            ),
            transformers.MarianMTModel.from_pretrained(
                self.forward_model_name, **forward_options, **model_options
            ),
        )
        self._backward = (
            transformers.MarianTokenizer.from_pretrained(
                self.backward_model_name, **backward_options
            ),
            transformers.MarianMTModel.from_pretrained(
                self.backward_model_name, **backward_options, **model_options
            ),
        )
        self._forward[1].eval()
        self._backward[1].eval()

    def _models(self):
        models = {}
        for leg, model_name, revision, loaded in (
            ("forward", self.forward_model_name, self.forward_revision, self._forward),
            ("backward", self.backward_model_name, self.backward_revision, self._backward),
        ):
            models[leg] = {
                "model_id": model_name, "requested_revision": revision,
                "requested_model_dtype": self.model_dtype,
                "resolved_revision": getattr(getattr(loaded[1], "config", None), "_commit_hash", None) if loaded else None,
            }
        return models

    def _translate(self, text: str, tokenizer, model, *, audit=None) -> str:
        """Translate with deterministic Marian beam search; one beam is greedy."""
        audit = audit if audit is not None else {}
        audit.update(input_text=text, input_tokens_before=None, input_tokens_used=None,
                     input_truncated=None, generated_tokens=None, eos_hit=None,
                     output_limit_hit=None, blank_output=None, output_text=None)
        untruncated = tokenizer(text, return_tensors="pt", truncation=False)
        inputs = tokenizer(
            text, return_tensors="pt", truncation=True, max_length=self.max_length
        )
        before, used = len(untruncated["input_ids"][0]), len(inputs["input_ids"][0])
        audit.update(input_tokens_before=before, input_tokens_used=used, input_truncated=used < before)
        leg = audit.get("leg", "translation")
        if self.strict_limits and audit["input_truncated"]:
            raise ValueError(f"Back translation {leg}: input truncated from {before} to {used} tokens")
        with self._torch.no_grad():
            generated = model.generate(
                **inputs,
                max_length=self.max_length,
                num_beams=self.num_beams,
                do_sample=False,
            )
        sequence = generated[0]
        output = tokenizer.decode(sequence, skip_special_tokens=True)
        eos_ids = getattr(getattr(model, "generation_config", None), "eos_token_id", None)
        if eos_ids is None:
            eos_ids = getattr(getattr(model, "config", None), "eos_token_id", None)
        if eos_ids is None:
            eos_ids = getattr(tokenizer, "eos_token_id", None)
        eos_ids = [] if eos_ids is None else list(eos_ids) if isinstance(eos_ids, (list, tuple)) else [eos_ids]
        forced_eos = getattr(getattr(model, "generation_config", None), "forced_eos_token_id", None)
        if forced_eos is None:
            forced_eos = getattr(getattr(model, "config", None), "forced_eos_token_id", None)
        forced_ids = [] if forced_eos is None else list(forced_eos) if isinstance(forced_eos, (list, tuple)) else [forced_eos]
        # Decoder-start tokens are not generated termination events.
        eos_hit = any(int(token) in eos_ids for token in sequence[1:])
        audit.update(generated_tokens=len(sequence), eos_token_ids=eos_ids, eos_hit=eos_hit,
                     output_limit_hit=len(sequence) >= self.max_length,
                     forced_eos_token_id=forced_eos,
                     possible_forced_eos_at_limit=len(sequence) >= self.max_length and bool(len(sequence)) and int(sequence[-1]) in forced_ids,
                     blank_output=not bool(output.strip()), output_text=output)
        if self.strict_limits and audit["output_limit_hit"]:
            ending = " with EOS (possibly forced)" if eos_hit else " without EOS"
            raise ValueError(f"Back translation {leg}: output reached {self.max_length} tokens{ending}")
        if self.strict_limits and text.strip() and audit["blank_output"]:
            raise ValueError(f"Back translation {leg}: blank output for nonblank input")
        return output

    def _round_trip(self, text: str, *, audit=None) -> str:
        """Translate one sentence ``text`` EN -> pivot -> EN."""
        forward_tokenizer, forward_model = self._forward
        backward_tokenizer, backward_model = self._backward
        audit = audit if audit is not None else {}
        audit["forward"] = {"leg": "forward", **self._models()["forward"]}
        pivoted = self._translate(text, forward_tokenizer, forward_model, audit=audit["forward"])
        audit["backward"] = {"leg": "backward", **self._models()["backward"]}
        return self._translate(pivoted, backward_tokenizer, backward_model, audit=audit["backward"])

    def transform(self, text: str) -> str:
        """Return the EN -> pivot -> EN paraphrase of ``text``.

        The text is split into sentences first: opus-mt is a sentence-level
        model, and greedy-decoding a whole paragraph can emit EOS early and
        drop trailing sentences. Each sentence is round-tripped independently
        and the results are reassembled in the original order.
        """
        sentences = _split_sentences(text)
        self.last_details = {
            "status": "running", "input_text": text, "partial_output_text": "",
            "pivot": self.pivot, "max_length": self.max_length, "strict_limits": self.strict_limits,
            "requested_model_dtype": self.model_dtype,
            "explicit_generation_options": {"max_length": self.max_length, "num_beams": self.num_beams, "do_sample": False},
            "generation_length_convention": "generated_tokens counts the complete returned decoder sequence, including its start and EOS tokens",
            "models": self._models(), "n_source_sentences": len(sentences),
            "n_output_sentences": 0, "sentences": [],
            "scope": "Token-limit diagnostics do not validate readability or preservation of meaning.",
        }
        output = []
        try:
            if text.strip():
                self._load()
                for index, sentence in enumerate(sentences):
                    audit = {"sentence_index": index, "source_text": sentence}
                    self.last_details["sentences"].append(audit)
                    output.append(self._round_trip(sentence, audit=audit))
                    self.last_details["partial_output_text"] = " ".join(output)
                    self.last_details["n_output_sentences"] = len(_split_sentences(self.last_details["partial_output_text"]))
            result = " ".join(output) if text.strip() else text
            self.last_details.update(status="completed", output_text=result)
            return result
        except BaseException as error:
            self.last_details.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            self.last_details["models"] = self._models()
