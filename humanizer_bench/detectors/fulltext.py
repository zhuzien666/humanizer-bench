"""Explicit full-text adaptation of bounded-input detectors; no text is omitted."""

from __future__ import annotations

import math
import re

from .base import BaseDetector, UnscorableInputError


def split_full_text(text, token_length, *, max_tokens=512):
    """Contiguous nonoverlapping spans, preferring whitespace boundaries.

    token_length must include every special token the detector will add. Each
    returned chunk is checked against the budget; BPE lengths need not increase
    strictly for this algorithm to return valid, possibly nonmaximal chunks.
    """
    if type(max_tokens) is not int or max_tokens < 1:
        raise ValueError("max_tokens must be positive")
    chunks, start = [], 0
    while start < len(text):
        low, high, best = start + 1, len(text), start
        while low <= high:
            end = (low + high) // 2
            if token_length(text[start:end]) <= max_tokens:
                best, low = end, end + 1
            else:
                high = end - 1
        if best == start:
            raise ValueError("A single character cannot fit the detector token budget")
        if best < len(text):
            boundaries = list(re.finditer(r"\s+", text[start:best]))
            if boundaries:
                candidate = start + boundaries[-1].end()
                if token_length(text[start:candidate]) <= max_tokens:
                    best = candidate
        count = token_length(text[start:best])
        if count > max_tokens:
            raise ValueError("Chunk exceeds detector token budget")
        chunks.append({"start": start, "end": best, "text": text[start:best], "tokens": count})
        start = best
    return chunks


class FullTextDetector(BaseDetector):
    """Character-weighted mean of bounded-window scores, retaining neutral votes.

    This is a named adaptation, not the underlying detector's native document
    score. A neutral character fraction accompanies the aggregate score.
    """

    def __init__(self, detector, token_length, *, max_tokens=512):
        self.detector, self.token_length, self.max_tokens = detector, token_length, max_tokens
        self.name = detector.name + "_fulltext_charmean"
        self.last_details = None

    def model_metadata(self):
        underlying = dict(getattr(self.detector, "model_metadata", lambda: {"name": self.detector.name})())
        for target, attribute in (("model_id", "model_name"), ("revision", "revision"),
                                  ("criterion_threshold", "criterion_threshold"), ("max_input_tokens", "max_length")):
            if target not in underlying and hasattr(self.detector, attribute):
                underlying[target] = getattr(self.detector, attribute)
        return {"underlying": underlying, "adaptation": "fulltext_charmean_v1",
                "max_tokens": self.max_tokens, "overlap": 0,
                "aggregation": "character-weighted arithmetic mean, neutral scores included",
                "scope": "Adapted ranking score; not a calibrated document authorship probability"}

    def score(self, text):
        return self._score(text, checked=False)

    def score_checked(self, text):
        """Require every chunk to be scorable; never drop or impute a failed tail."""
        self.validate_input(text)
        return self._score(text, checked=True)

    def _score(self, text, *, checked):
        chunks = split_full_text(text, self.token_length, max_tokens=self.max_tokens)
        self.last_details = {"chunks": chunks, "covered_characters": len(text),
                             "neutral_character_fraction": None, "status": "running"}
        try:
            if not chunks:
                score = self.detector.score(text)
                self.last_details.update(status="completed", score=score, neutral_character_fraction=None)
                return score
            weighted, neutral = [], 0
            for chunk in chunks:
                if checked:
                    self.last_details["active_chunk"] = {"start": chunk["start"], "end": chunk["end"]}
                    score = self.detector.score_checked(chunk["text"])
                else:
                    score = self.detector.score(chunk["text"])
                if not math.isfinite(score) or not 0 <= score <= 1:
                    raise ValueError("Chunk score must be finite and within [0, 1]")
                chunk["score"] = score
                chunk["detector_details"] = getattr(self.detector, "last_details", None)
                length = chunk["end"] - chunk["start"]
                weighted.append(length * score)
                neutral += length if not checked and score == 0.5 else 0
            score = math.fsum(weighted) / len(text)
            raw_score = score
            if not checked and score == 0.5 and neutral != len(text):
                # Opposing evidence may average to a decision tie. Keep the
                # strict human tie-break without manufacturing "no evidence".
                score = math.nextafter(0.5, 0.0)
            self.last_details.update(status="completed", score=score,
                                     raw_aggregate_score=raw_score,
                                     neutral_character_fraction=None if checked else neutral / len(text))
            if checked:
                self.last_details.pop("active_chunk")
            return score
        except BaseException as error:
            status = "unable_to_judge" if isinstance(error, UnscorableInputError) else "failed"
            self.last_details.update(status=status, error={"type": type(error).__name__, "message": str(error)})
            raise
