"""RAID must resample source pairs independently within each fixed domain."""

from collections import Counter

import pytest

from humanizer_bench.metrics import accuracy, bootstrap_ci, bootstrap_ci_diff


def test_stratum_constant_accuracy_has_no_allocation_uncertainty():
    truth, predictions = [0] * 6, [0, 0, 1, 1, 1, 1]
    strata = ["news"] * 2 + ["reviews"] * 4
    assert bootstrap_ci(accuracy, truth, predictions, strata=strata,
                        n_bootstrap=80, seed=3) == (2 / 6, 2 / 6)
    assert bootstrap_ci_diff(accuracy, truth, predictions, [1] * 6,
                             strata=strata, n_bootstrap=80, seed=3) == (2 / 6, 2 / 6)
    ordinary = bootstrap_ci(accuracy, truth, predictions, n_bootstrap=80, seed=3)
    assert ordinary[0] < ordinary[1]


def test_strata_preserve_sizes_but_do_not_form_fixed_cross_domain_superblocks():
    draws = []

    def observe(truth, _):
        draws.append(truth)
        return 0.0

    domains = ["news", "news", "reviews", "reviews"]
    bootstrap_ci(observe, [0, 1, 2, 3], [0] * 4, strata=domains,
                 n_bootstrap=64, seed=4)
    assert all(Counter(domains[i] for i in draw) == Counter(domains) for draw in draws)
    assert any(Counter(i for i in draw if i < 2)
               != Counter(i - 2 for i in draw if i >= 2) for draw in draws)


def test_paired_stratified_difference_cancels_shared_uncertainty():
    truth = [0] * 8
    a = [0, 1, 0, 1, 0, 0, 1, 1]
    strata = ["news"] * 4 + ["reviews"] * 4
    marginal = bootstrap_ci(accuracy, truth, a, strata=strata, n_bootstrap=80, seed=1)
    assert marginal[0] < marginal[1]
    assert bootstrap_ci_diff(accuracy, truth, a, a, strata=strata,
                             n_bootstrap=80, seed=1) == (0.0, 0.0)


def test_stratified_drop_is_not_subtracted_marginal_endpoints():
    truth, b = [0] * 8, [0, 1, 2, 3, 0, 1, 2, 3]
    a, strata = [value + 2 for value in b], ["news"] * 4 + ["reviews"] * 4
    mean = lambda _, values: sum(values) / len(values)
    paired = bootstrap_ci_diff(mean, truth, a, b, strata=strata, n_bootstrap=80, seed=1)
    first = bootstrap_ci(mean, truth, a, strata=strata, n_bootstrap=80, seed=1)
    second = bootstrap_ci(mean, truth, b, strata=strata, n_bootstrap=80, seed=1)
    assert paired == (2.0, 2.0)
    assert (first[0] - second[1], first[1] - second[0]) != paired


@pytest.mark.parametrize("function,extra", [(bootstrap_ci, ()), (bootstrap_ci_diff, ([0, 1],))])
def test_optional_strata_validate_unit_alignment(function, extra):
    with pytest.raises(ValueError, match="strata.*length"):
        function(accuracy, [0, 1], [0, 1], *extra, strata=["news"])
    with pytest.raises(ValueError, match="strata.*hashable"):
        function(accuracy, [0, 1], [0, 1], *extra, strata=[["news"], ["reviews"]])


def test_explicit_none_matches_default_and_mixed_hashable_strata_are_supported():
    truth, pred = [0, 0, 1, 1], [0, 1, 0, 1]
    assert bootstrap_ci(accuracy, truth, pred, seed=7) == bootstrap_ci(
        accuracy, truth, pred, seed=7, strata=None)
    assert bootstrap_ci_diff(accuracy, truth, pred, truth, seed=7) == bootstrap_ci_diff(
        accuracy, truth, pred, truth, seed=7, strata=None)
    result = bootstrap_ci(accuracy, truth, pred, strata=[("news", 1)] * 2 + [None] * 2,
                          n_bootstrap=80, seed=2)
    assert result[0] <= result[1]
