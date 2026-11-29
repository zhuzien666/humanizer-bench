"""Fast-DetectGPT's analytic criterion with one self-sampling scoring model.

The analytic criterion follows https://github.com/baoguangsheng/fast-detect-gpt.
This small-model surrogate implements its statistic, not the paper's model
configuration. The sigmoid is an uncalibrated ranking wrapper; its cutoff is
explicit and may be fitted on a separate development corpus.
"""

from __future__ import annotations

import math
import re

from .._deps import require
from .base import BaseDetector

_WORD = re.compile(r"[A-Za-z']+")
_REVISION = "2290a62682d06624634c1f46a6ad5be0f47f38aa"


def analytic_self_discrepancy(logits, labels):
    """Conditional discrepancy for already shifted [1, tokens, vocab] logits.

    The reference distribution is the scoring model itself. Float64 centered
    moments avoid subtracting nearly equal second moments. Centering first on
    a vocabulary entry also makes a uniform distribution's variance exactly
    zero rather than a positive rounding artifact.
    """
    torch = require("torch")
    if logits.ndim != 3 or labels.ndim != 2 or logits.shape[0] != 1:
        raise ValueError("Expected one example with logits [1, tokens, vocab] and labels [1, tokens]")
    if tuple(logits.shape[:2]) != tuple(labels.shape) or logits.shape[-1] == 0:
        raise ValueError("Logit and next-token label shapes do not match")
    tokens = labels.shape[1]
    if tokens == 0:
        return {
            "raw_discrepancy": None, "observed_log_likelihood": None,
            "conditional_mean": None, "conditional_variance": None,
            "centered_log_likelihood": None, "scored_tokens": 0,
            "abstention_reason": "too_few_tokens",
        }
    values = logits.to(dtype=torch.float64)
    log_probs = torch.log_softmax(values, dim=-1)
    probabilities = torch.softmax(values, dim=-1)
    anchor = log_probs[..., :1]
    relative = log_probs - anchor
    relative_mean = (probabilities * relative).sum(dim=-1)
    centered = relative - relative_mean.unsqueeze(-1)
    observed = log_probs.gather(-1, labels.unsqueeze(-1)).sum().item()
    conditional_mean = (anchor.squeeze(-1) + relative_mean).sum().item()
    variance = (probabilities * centered.square()).sum().item()
    numerator = centered.gather(-1, labels.unsqueeze(-1)).sum().item()
    if not all(math.isfinite(v) for v in (observed, conditional_mean, variance, numerator)):
        raise ValueError("Conditional-discrepancy moments must be finite")
    if variance < 0:
        raise ValueError("Conditional variance must be non-negative")
    raw = numerator / math.sqrt(variance) if variance else None
    if raw is not None and not math.isfinite(raw):
        raise ValueError("Conditional discrepancy must be finite")
    return {
        "raw_discrepancy": raw, "observed_log_likelihood": observed,
        "conditional_mean": conditional_mean, "conditional_variance": variance,
        "centered_log_likelihood": numerator, "scored_tokens": tokens,
        "abstention_reason": "zero_conditional_variance" if variance == 0 else None,
    }


def author32_self_discrepancy(logits, labels):
    """Audit the pinned author's float32 arithmetic on the same shifted logits.

    This diagnostic deliberately retains E[L**2] - E[L]**2 and the author's
    reduction order. Numerical failures here are recorded, not substituted
    for the production float64 statistic or its abstention decision.
    """
    torch = require("torch")
    if logits.ndim != 3 or labels.ndim != 2 or logits.shape[0] != 1:
        raise ValueError("Expected one example with shifted logits and next-token labels")
    if tuple(logits.shape[:2]) != tuple(labels.shape) or logits.shape[-1] == 0:
        raise ValueError("Logit and next-token label shapes do not match")
    result = {
        "raw_discrepancy32": None, "status": "too_few_tokens",
        "observed_log_likelihood32": None, "conditional_mean32": None,
        "conditional_variance32": None, "centered_log_likelihood32": None,
        "scored_tokens": labels.shape[1],
    }
    if labels.shape[1] == 0:
        return result
    values = logits.to(dtype=torch.float32)
    log_probs = torch.log_softmax(values, dim=-1)
    probabilities = torch.softmax(values, dim=-1)
    observed = log_probs.gather(dim=-1, index=labels.unsqueeze(-1)).squeeze(-1)
    mean = (probabilities * log_probs).sum(dim=-1)
    variance = (probabilities * torch.square(log_probs)).sum(dim=-1) - torch.square(mean)
    observed_total, mean_total = observed.sum(dim=-1), mean.sum(dim=-1)
    variance_total = variance.sum(dim=-1)
    numerator = observed_total - mean_total
    components = {
        "observed_log_likelihood32": observed_total.item(),
        "conditional_mean32": mean_total.item(),
        "conditional_variance32": variance_total.item(),
        "centered_log_likelihood32": numerator.item(),
    }
    result.update({key: value if math.isfinite(value) else None for key, value in components.items()})
    if not all(math.isfinite(value) for value in components.values()):
        result["status"] = "nonfinite_moments"
    elif components["conditional_variance32"] <= 0:
        result["status"] = "nonpositive_variance"
    else:
        raw = (numerator / variance_total.sqrt()).mean().item()
        result["status"] = "valid" if math.isfinite(raw) else "nonfinite_discrepancy"
        if math.isfinite(raw):
            result["raw_discrepancy32"] = raw
    return result


def _score_from_discrepancy(value, threshold):
    """Stable sigmoid while reserving exactly 0.5 for missing evidence."""
    if not math.isfinite(value) or not math.isfinite(threshold):
        raise ValueError("Discrepancy and criterion threshold must be finite")
    margin = value - threshold
    if margin >= 0:
        score = 1 / (1 + math.exp(-margin))
    else:
        odds = math.exp(margin)
        score = odds / (1 + odds)
    if score == 0.5:
        score = math.nextafter(0.5, 1.0 if margin > 0 else 0.0)
    return score


class FastDetectGPTDetector(BaseDetector):
    """One-model analytic Fast-DetectGPT surrogate; higher criterion means AI."""

    name = "fast_detect_gpt"

    def __init__(
        self, model_name: str = "distilbert/distilgpt2", revision: str = _REVISION,
        max_length: int = 512, criterion_threshold: float = 0.0,
        precision_audit: bool = False,
    ) -> None:
        if type(max_length) is not int or max_length < 2:
            raise ValueError("max_length must be an integer of at least two tokens")
        if not math.isfinite(criterion_threshold):
            raise ValueError("criterion_threshold must be finite")
        if type(precision_audit) is not bool:
            raise ValueError("precision_audit must be boolean")
        self.model_name = model_name
        self.revision = revision
        self.max_length = max_length
        self.criterion_threshold = float(criterion_threshold)
        self.precision_audit = precision_audit
        self._torch = None
        self._tokenizer = None
        self._model = None
        self.last_details = None

    def _load(self):
        if self._model is not None:
            return
        self._torch = require("torch")
        transformers = require("transformers")
        self._tokenizer = transformers.AutoTokenizer.from_pretrained(self.model_name, revision=self.revision)
        self._model = transformers.AutoModelForCausalLM.from_pretrained(self.model_name, revision=self.revision)
        self._model.eval()

    def score(self, text: str) -> float:
        self.last_details = {
            "raw_discrepancy": None, "observed_log_likelihood": None,
            "conditional_mean": None, "conditional_variance": None,
            "centered_log_likelihood": None, "scored_tokens": 0,
            "abstention_reason": None, "criterion_threshold": self.criterion_threshold,
        }
        if len(_WORD.findall(text)) < 5:
            self.last_details["abstention_reason"] = "too_few_words"
            return 0.5
        self._load()
        encodings = self._tokenizer(
            text, return_tensors="pt", truncation=True, max_length=self.max_length,
            return_token_type_ids=False,
        )
        input_ids = encodings["input_ids"]
        if input_ids.shape[1] < 2:
            self.last_details["abstention_reason"] = "too_few_tokens"
            return 0.5
        with self._torch.no_grad():
            logits = self._model(**encodings).logits[:, :-1, :]
            statistics = analytic_self_discrepancy(logits, input_ids[:, 1:])
            if self.precision_audit:
                # The float64 helper has returned and released its temporary
                # arrays; reuse this forward's logits without another model pass.
                self.last_details["reference_float32"] = author32_self_discrepancy(logits, input_ids[:, 1:])
        self.last_details.update(statistics)
        if statistics["raw_discrepancy"] is None:
            return 0.5
        return _score_from_discrepancy(statistics["raw_discrepancy"], self.criterion_threshold)
