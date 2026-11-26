"""Explicit input failures are separate from valid numerical detector scores."""
import pytest

from humanizer_bench.detectors.base import BaseDetector
from humanizer_bench.detectors.fast_detect_gpt import FastDetectGPTDetector
from humanizer_bench.detectors.fulltext import FullTextDetector
from humanizer_bench.detectors.heuristic import HeuristicDetector
from humanizer_bench.detectors.perplexity import PerplexityDetector

TEXT = "These are five ordinary English words."


class FixedDetector(BaseDetector):
    name = "fixed"

    def __init__(self, value=.5):
        self.value = value
        self.calls = 0

    def score(self, text):
        self.calls += 1
        return self.value


@pytest.mark.parametrize("text", ["", " \n\t", "too short", "123 456 !!!"])
def test_short_input_raises_without_scoring(text):
    detector = FixedDetector()
    with pytest.raises(ValueError, match="Cannot judge") as error:
        detector.score_checked(text)
    assert error.value.reason in {"blank_input", "too_few_words"}
    assert detector.calls == 0


def test_non_text_input_is_a_type_error():
    with pytest.raises(TypeError, match="string"):
        FixedDetector().score_checked(None)


def test_valid_midpoint_is_a_score_not_an_input_failure():
    from humanizer_bench.detectors import ValidatedDetector
    detector = ValidatedDetector(FixedDetector(.5))
    assert detector.score(TEXT) == .5
    assert detector.last_details["status"] == "scored"
    assert detector.predict(TEXT, threshold=.1) == 1
    assert detector.predict(TEXT, threshold=.5) == 0


@pytest.mark.parametrize("detector", [FastDetectGPTDetector(), PerplexityDetector()])
def test_short_input_rejected_before_model_load(detector, monkeypatch):
    monkeypatch.setattr(detector, "_load", lambda: pytest.fail("must not load a model"))
    with pytest.raises(ValueError, match="Cannot judge"):
        detector.score_checked("Only two.")


def test_heuristic_requires_two_sentences():
    with pytest.raises(ValueError, match="Cannot judge") as error:
        HeuristicDetector().score_checked(TEXT)
    assert error.value.reason == "too_few_sentences"
    assert 0 <= HeuristicDetector().score_checked(TEXT + " Another sentence follows.") <= 1


def test_explicit_missing_signal_reason_is_not_returned_as_a_score():
    class UndefinedDetector(FixedDetector):
        def score(self, text):
            self.last_details = {"abstention_reason": "zero_conditional_variance"}
            return .5
    with pytest.raises(ValueError, match="Cannot judge") as error:
        UndefinedDetector().score_checked(TEXT)
    assert error.value.reason == "zero_conditional_variance"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -0.1, 1.1])
def test_invalid_model_scores_raise_instead_of_becoming_unknown(value):
    with pytest.raises(ValueError, match="finite.*\\[0, 1\\]"):
        FixedDetector(value).score_checked(TEXT)


def test_model_failure_propagates_unchanged():
    class BrokenDetector(FixedDetector):
        def score(self, text):
            raise RuntimeError("model failed")
    with pytest.raises(RuntimeError, match="model failed"):
        BrokenDetector().score_checked(TEXT)


def test_checked_fulltext_preserves_real_midpoint_and_every_character():
    detector = FullTextDetector(FixedDetector(), lambda text: len(text.split()), max_tokens=7)
    assert detector.score_checked(TEXT + " " + TEXT) == .5
    assert detector.last_details["neutral_character_fraction"] is None
    assert detector.last_details["covered_characters"] == len(TEXT + " " + TEXT)


def test_checked_fulltext_reports_unscorable_tail_without_imputation():
    detector = FullTextDetector(FixedDetector(.7), lambda text: len(text.split()), max_tokens=6)
    with pytest.raises(ValueError, match="Cannot judge"):
        detector.score_checked(TEXT + " Tiny.")
    assert detector.last_details["status"] == "unable_to_judge"
    assert detector.last_details["active_chunk"]["end"] == len(TEXT + " Tiny.")
    assert "score" not in detector.last_details


def test_validated_midpoint_is_not_counted_as_abstention_in_matrix():
    from humanizer_bench.detectors import ValidatedDetector
    from humanizer_bench.runner import run_matrix
    from humanizer_bench.attacks.sentence_merge import SentenceMergeAttack
    result = run_matrix([ValidatedDetector(FixedDetector())], [SentenceMergeAttack()], threshold=.1)[0]
    assert result.abstention_clean == 0
    assert result.fpr_clean == 1


def test_validated_detector_metadata_and_details_remain_available():
    from humanizer_bench.detectors import ValidatedDetector
    detector = ValidatedDetector(FixedDetector(.6))
    assert detector.score(TEXT) == .6
    metadata = detector.model_metadata()
    assert metadata["input_validation"]["failure"] == "UnscorableInputError"
    assert metadata["underlying"]["name"] == "fixed"


def test_unavailable_result_does_not_reuse_previous_successful_score():
    from humanizer_bench.detectors import ValidatedDetector, UnscorableInputError
    detector = ValidatedDetector(FixedDetector(.9))
    assert detector.score(TEXT) == .9
    with pytest.raises(UnscorableInputError):
        detector.score("short")
    assert detector.last_details["status"] == "unable_to_judge"
    assert detector.last_details["score"] is None


def test_perplexity_token_insufficiency_has_an_explicit_reason(monkeypatch):
    from types import SimpleNamespace
    detector = PerplexityDetector()
    monkeypatch.setattr(detector, "_load", lambda: None)
    detector._tokenizer = lambda *args, **kwargs: {"input_ids": SimpleNamespace(shape=(1, 1))}
    with pytest.raises(ValueError, match="Cannot judge") as error:
        detector.score_checked(TEXT)
    assert error.value.reason == "too_few_tokens"
