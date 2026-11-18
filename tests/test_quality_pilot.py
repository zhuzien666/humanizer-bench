"""Quality confirmation must keep unseen texts and every length stratum."""

import pytest

from humanizer_bench.datasets.base import Example
from scripts.pilot_attack_quality import _select_quality_rows


def test_confirmation_excludes_exploration_without_losing_quartiles():
    examples = [Example("word " * n, label=label, source="fixture")
                for n in range(1, 81) for label in (0, 1)]
    exploration = _select_quality_rows(examples, per_quartile=2, seed=29)
    confirmation = _select_quality_rows(examples, per_quartile=16, seed=73, exclude=exploration)
    assert len(confirmation) == len(set(confirmation)) == 64
    assert not set(confirmation) & set(exploration)
    assert all(examples[i].label == 1 for i in confirmation)
    assert [sum(q * 20 < len(examples[i].text.split()) <= (q + 1) * 20
                for i in confirmation) for q in range(4)] == [16] * 4
    assert confirmation == _select_quality_rows(examples, per_quartile=16, seed=73, exclude=exploration)


def test_confirmation_cannot_silently_borrow_from_another_quartile():
    examples = [Example("word " * n, label=1, source="fixture") for n in range(1, 81)]
    with pytest.raises(ValueError, match="quartile"):
        _select_quality_rows(examples, per_quartile=16, seed=73, exclude=list(range(10)))
