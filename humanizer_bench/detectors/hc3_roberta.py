"""Pinned HC3 RoBERTa weights, with explicit labels and no silent truncation."""

from __future__ import annotations

import time

from .._deps import require
from .base import BaseDetector


class HC3RobertaDetector(BaseDetector):
    """Return the released classifier's ChatGPT score, without retraining.

    The default decision boundary is the base class's strict score > 0.5.
    This is a classifier trained on HC3, not a validated authorship probability
    for arbitrary domains. Inputs exceeding max_tokens raise before inference.
    """

    name = "hc3_roberta"
    model_name = "Hello-SimpleAI/chatgpt-detector-roberta"

    def __init__(self, *, revision: str, max_tokens: int = 512):
        if not isinstance(revision, str) or not revision.strip():
            raise ValueError("An explicit checkpoint revision is required")
        if type(max_tokens) is not int or not 2 <= max_tokens <= 512:
            raise ValueError("max_tokens must be an integer between 2 and 512")
        self.revision, self.max_tokens = revision, max_tokens
        self._model = self._tokenizer = self._torch = self._ai_index = None
        self.last_details = None

    def _load(self):
        if self._model is not None:
            return
        torch, transformers = require("torch"), require("transformers")
        options = {"revision": self.revision, "trust_remote_code": False}
        tokenizer = transformers.AutoTokenizer.from_pretrained(self.model_name, **options)
        model = transformers.AutoModelForSequenceClassification.from_pretrained(self.model_name, **options)
        labels = {int(k): v for k, v in model.config.id2label.items()}
        if len(labels) != 2 or set(labels.values()) != {"Human", "ChatGPT"}:
            raise ValueError("Expected explicit Human and ChatGPT classifier labels")
        model.eval()
        self._torch, self._tokenizer, self._model = torch, tokenizer, model
        self._ai_index = next(k for k, value in labels.items() if value == "ChatGPT")

    def model_metadata(self):
        return {"model_id": self.model_name, "revision": self.revision,
                "tokenizer_revision": self.revision, "trust_remote_code": False,
                "max_tokens": self.max_tokens, "truncation": False,
                "score_class": "ChatGPT", "ai_class_index": self._ai_index,
                "training": "Published HC3 checkpoint; no additional training",
                "device": "cpu", "threshold": 0.5,
                "threshold_rule": "strict >; fixed before test",
                "empty_input_policy": "neutral 0.5 without inference"}

    def score(self, text):
        start = time.perf_counter()
        self.last_details = {"status": "running", "input_tokens": None,
                             "input_limit_hit": False, "blank_input": not bool(text.strip())}
        try:
            if not text.strip():
                self.last_details.update(status="completed", score=0.5)
                return 0.5
            self._load()
            encoded = self._tokenizer(text, return_tensors="pt", truncation=False)
            count = int(encoded["input_ids"].shape[1])
            self.last_details.update(input_tokens=count, input_limit_hit=count > self.max_tokens)
            if count > self.max_tokens:
                raise ValueError(f"HC3 input exceeds {self.max_tokens} tokens without truncation")
            with self._torch.no_grad():
                logits = self._model(**encoded).logits
                score = float(logits.softmax(dim=-1)[0, self._ai_index].item())
            self.last_details.update(status="completed", score=score, logits=logits.tolist())
            return score
        except BaseException as error:
            self.last_details.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            self.last_details["wall_clock_seconds"] = time.perf_counter() - start
