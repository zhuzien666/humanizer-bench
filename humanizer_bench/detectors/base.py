"""Abstract base class for AI-text detectors."""

from __future__ import annotations

from abc import ABC, abstractmethod
import math
import re
from typing import Iterable, List


class UnscorableInputError(ValueError):
    """The detector cannot produce a valid score for this input."""

    def __init__(self, reason: str, explanation: str = ""):
        self.reason = reason
        super().__init__(f"Cannot judge input: {reason}" + (f" ({explanation})" if explanation else ""))


class BaseDetector(ABC):
    """Common interface that every detector must implement.

    A detector maps text to a bounded machine-oriented score in ``[0, 1]``.
    The score need not be a calibrated probability. Subclasses implement :meth:`score`;
    :meth:`predict` and :meth:`score_batch` are provided for convenience.
    """

    #: Short identifier used in result tables. Override in subclasses.
    name: str = "base"
    min_input_words: int = 5

    @abstractmethod
    def score(self, text: str) -> float:
        """Return a bounded score; retained as the legacy scoring entry point."""
        raise NotImplementedError

    def validate_input(self, text: str) -> None:
        """Check English-text admissibility before loading model weights.

        This minimum is an input policy, not a guarantee of detection accuracy.
        Detectors with additional requirements should extend this method.
        """
        if not isinstance(text, str):
            raise TypeError("Detector input must be a string")
        if not text.strip():
            raise UnscorableInputError("blank_input")
        count = len(re.findall(r"[A-Za-z']+", text))
        if count < self.min_input_words:
            raise UnscorableInputError("too_few_words", f"requires {self.min_input_words}, found {count}")

    def score_checked(self, text: str) -> float:
        """Return a valid score or raise, without inferring status from its value."""
        self.validate_input(text)
        score = self.score(text)
        details = getattr(self, "last_details", None) or {}
        reason = details.get("abstention_reason")
        if reason:
            raise UnscorableInputError(reason)
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Detector score must be finite and within [0, 1]")
        return score

    def score_batch(self, texts: Iterable[str]) -> List[float]:
        """Score many texts. Override for a faster batched implementation."""
        return [self.score(t) for t in texts]

    def predict(self, text: str, threshold: float = 0.5) -> int:
        """Return ``1`` if ``score(text) > threshold`` else ``0``.

        A score equal to the threshold is a negative boundary tie. Use a
        ValidatedDetector to raise explicit input errors instead of relying
        on legacy adapters' fallback scores.
        """
        return int(self.score(text) > threshold)
