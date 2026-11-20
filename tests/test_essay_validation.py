"""Saved scores must refer to exactly the common, already archived rewrites."""

import hashlib
import pytest
from scripts.verify_essay_matrix import check_rewrite_alignment


def fixture():
    examples = [{"row_id": 0, "label": 0, "source": "h", "text": "Human reference."},
                {"row_id": 1, "label": 1, "source": "a", "text": "Original machine text."}]
    rewrites = [{"row_id": 1, "label": 1, "source": "a", "attack_index": 0,
                 "clean_text": examples[1]["text"], "text": "One shared rewrite."}]
    scores = []
    for d in (0, 1):
        for a in (None, 0):
            for example in examples:
                row = {**example, "detector_index": d, "attack_index": a}
                if a == 0 and example["label"] == 1:
                    row["text"] = rewrites[0]["text"]
                scores.append(row)
    return examples, scores, rewrites


def test_both_detectors_consume_the_same_rewrite_and_unchanged_human():
    examples, scores, rewrites = fixture()
    check_rewrite_alignment(examples, scores, rewrites, n_detectors=2, n_attacks=1)


def test_plausible_hashed_alternative_rewrite_cannot_replace_shared_input():
    examples, scores, rewrites = fixture()
    scores[-1]["text"] = "A different but otherwise valid rewrite."
    scores[-1]["text_sha256"] = hashlib.sha256(scores[-1]["text"].encode()).hexdigest()
    with pytest.raises(ValueError, match="shared archived rewrite"):
        check_rewrite_alignment(examples, scores, rewrites, n_detectors=2, n_attacks=1)


def test_missing_rewrite_is_not_a_complete_matrix():
    examples, scores, rewrites = fixture()
    with pytest.raises(ValueError, match="Missing or duplicate rewrite"):
        check_rewrite_alignment(examples, scores, [], n_detectors=2, n_attacks=1)
