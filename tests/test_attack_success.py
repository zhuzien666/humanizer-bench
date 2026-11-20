"""Conditional attack success excludes already missed AI and every human row."""

from humanizer_bench.metrics import attack_success_rate


def test_human_and_already_missed_rows_do_not_inflate_attack_success():
    baseline = attack_success_rate([1, 1], [1, 1], [0, 1])
    extended = attack_success_rate([1, 1, 1, 0], [1, 1, 0, 1], [0, 1, 0, 0])
    assert baseline == extended == 0.5


def test_no_clean_detections_is_undefined_rather_than_success_or_failure():
    assert attack_success_rate([1, 0], [0, 1], [0, 0]) is None
    assert attack_success_rate([], [], []) is None


def test_restoring_detections_cannot_count_as_attack_success():
    assert attack_success_rate([1, 1], [1, 0], [1, 1]) == 0
