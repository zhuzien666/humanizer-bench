"""Full-text adaptation covers every character and exposes its aggregation."""

import pytest

from humanizer_bench.detectors.fulltext import FullTextDetector, split_full_text


def test_chunk_spans_cover_original_exactly_and_respect_budget():
    text = "First paragraph.\n\nSecond\u0085paragraph. Last sentence."
    chunks = split_full_text(text, len, max_tokens=17)
    assert "".join(chunk["text"] for chunk in chunks) == text
    assert all(len(chunk["text"]) <= 17 for chunk in chunks)
    assert chunks[0]["start"] == 0 and chunks[-1]["end"] == len(text)
    assert all(a["end"] == b["start"] for a, b in zip(chunks, chunks[1:]))


def test_aggregation_is_length_weighted_and_preserves_all_neutral_case():
    class Detector:
        name = "fixed"

        def score(self, text):
            return 1.0 if "A" in text else 0.0

    detector = FullTextDetector(Detector(), len, max_tokens=4)
    assert detector.score("AAAABB") == pytest.approx(4 / 6)
    assert detector.last_details["covered_characters"] == 6
    assert len(detector.last_details["chunks"]) == 2
    Detector.score = lambda self, text: 0.5
    assert detector.score("AAAABB") == 0.5
    assert detector.last_details["neutral_character_fraction"] == 1


def test_invalid_chunk_score_is_an_error_not_a_missing_vote():
    class Detector:
        name = "broken"

        def score(self, text):
            return float("nan")

    with pytest.raises(ValueError, match="finite"):
        FullTextDetector(Detector(), len, max_tokens=4).score("Content")


def test_unrepresentable_character_fails_without_dropping_text():
    with pytest.raises(ValueError, match="single character"):
        split_full_text("X", lambda text: 10 if text else 0, max_tokens=4)


def test_opposing_judged_chunks_do_not_manufacture_an_abstention():
    class Detector:
        name = "opposing"

        def score(self, text):
            return 0.8 if "A" in text else 0.2

    detector = FullTextDetector(Detector(), len, max_tokens=2)
    score = detector.score("AABB")
    assert score != 0.5
    assert not score > 0.5
    assert detector.last_details["neutral_character_fraction"] == 0


def test_metadata_keeps_model_identity_even_without_custom_metadata_method():
    class Detector:
        name = "external"
        model_name = "fixture/model"
        revision = "pinned"
        criterion_threshold = -0.3

    metadata = FullTextDetector(Detector(), len).model_metadata()["underlying"]
    assert metadata["model_id"] == "fixture/model"
    assert metadata["revision"] == "pinned"
    assert metadata["criterion_threshold"] == -0.3
