"""Paired class-stratified inference, preserving the project's RNG and quantiles."""
from functools import lru_cache
import random
from statistics import NormalDist
import numpy as np


def decisions(scores, threshold):
    scores = np.asarray(scores, dtype=float)
    return (scores != .5) & (scores > threshold)


def proportion(k, n):
    if not 0 <= k <= n or n == 0:
        raise ValueError('A binomial proportion needs a nonempty denominator')
    p, z = k / n, NormalDist().inv_cdf(.975)
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / (1 + z * z / n)
    return {'numerator': int(k), 'denominator': int(n), 'estimate': p,
            'wilson95': [0. if k == 0 else max(0., center - half),
                         1. if k == n else min(1., center + half)]}


@lru_cache(maxsize=32)
def draws(nh, na, n_bootstrap, seed):
    """Equivalent to metrics.core's human-first stratum indices, encoded as counts."""
    if min(nh, na, n_bootstrap) <= 0:
        raise ValueError('Both classes and bootstrap draws must be nonempty')
    rng = random.Random(seed)
    wh = np.zeros((n_bootstrap, nh), dtype=float)
    wa = np.zeros((n_bootstrap, na), dtype=float)
    for b in range(n_bootstrap):
        for _ in range(nh):
            wh[b, rng.randrange(nh)] += 1
        for _ in range(na):
            wa[b, rng.randrange(na)] += 1
    return wh, wa


def interval(values):
    ordered = np.sort(np.asarray(values, dtype=float))
    return [float(ordered[int((1 - .95) / 2 * len(ordered))]),
            float(ordered[int((1 - (1 - .95) / 2) * len(ordered))])]


def pair_matrix(human, ai):
    human, ai = np.asarray(human), np.asarray(ai)
    return (ai[:, None] > human[None, :]).astype(float) + .5 * (ai[:, None] == human[None, :])


def sampled_auc(matrix, wh, wa):
    return np.sum((wa @ matrix) * wh, axis=1) / (matrix.shape[0] * matrix.shape[1])


def auc_summary(human, ai, n_bootstrap=4000, seed=0):
    matrix = pair_matrix(human, ai)
    wh, wa = draws(len(human), len(ai), n_bootstrap, seed)
    wins, ties = int(np.count_nonzero(matrix == 1)), int(np.count_nonzero(matrix == .5))
    return {'estimate': float(matrix.mean()), 'numerator': wins + .5 * ties,
            'denominator': int(matrix.size), 'wins': wins, 'ties': ties,
            'losses': int(matrix.size) - wins - ties,
            'bootstrap95': interval(sampled_auc(matrix, wh, wa)), 'wilson95': None,
            'uncertainty': 'Class-stratified percentile bootstrap; pair counts share essays, so binomial Wilson is invalid',
            'n_bootstrap': n_bootstrap, 'seed': seed}


def transitions(before, after):
    before, after = np.asarray(before, dtype=bool), np.asarray(after, dtype=bool)
    counts = [[int(np.count_nonzero((before == i) & (after == j))) for j in (0, 1)] for i in (0, 1)]
    return {'counts': counts, 'rows': ['before not accused', 'before accused'],
            'columns': ['after not accused', 'after accused'], 'denominator': len(before),
            'cell_proportions': [[proportion(k, len(before)) for k in row] for row in counts],
            'losses_1_to_0': counts[1][0], 'recoveries_0_to_1': counts[0][1]}


def paired_effect(h_before, a_before, h_after, a_after, tau_before, tau_after,
                  n_bootstrap=4000, seed=0):
    if len(h_before) != len(h_after) or len(a_before) != len(a_after):
        raise ValueError('Pair by frozen source identity before passing arrays')
    wh, wa = draws(len(h_before), len(a_before), n_bootstrap, seed)
    hp, ap = decisions(h_before, tau_before), decisions(a_before, tau_before)
    hq, aq = decisions(h_after, tau_after), decisions(a_after, tau_after)
    dh, da = hq.astype(float) - hp, aq.astype(float) - ap
    ah = wh @ dh / len(h_before)
    aa = wa @ da / len(a_before)
    auc_diff = pair_matrix(h_after, a_after) - pair_matrix(h_before, a_before)
    def result(estimate, samples):
        return {'estimate': float(estimate), 'bootstrap95': interval(samples)}
    return {'direction': 'after minus before', 'n_bootstrap': n_bootstrap, 'seed': seed,
            'delta_recall': result(da.mean(), aa), 'delta_fpr': result(dh.mean(), ah),
            'delta_accuracy': result((da.sum() - dh.sum()) / (len(dh) + len(da)),
                                     (aa * len(da) - ah * len(dh)) / (len(dh) + len(da))),
            'delta_auroc': result(auc_diff.mean(), sampled_auc(auc_diff, wh, wa)),
            'ai_transitions': transitions(ap, aq), 'human_transitions': transitions(hp, hq),
            'ai_losses_ending_neutral': int(np.count_nonzero(ap & ~aq & (np.asarray(a_after) == .5))),
            'conditional_loss_rate': proportion(int(np.count_nonzero(ap & ~aq)), int(ap.sum())) if ap.any() else None}


def cell(human, ai, threshold, auc):
    hp, ap = decisions(human, threshold), decisions(ai, threshold)
    hn, an = int(np.count_nonzero(np.asarray(human) == .5)), int(np.count_nonzero(np.asarray(ai) == .5))
    return {'human_fpr': proportion(int(hp.sum()), len(human)),
            'ai_recall': proportion(int(ap.sum()), len(ai)), 'auroc': auc,
            'human_abstention': proportion(hn, len(human)), 'ai_abstention': proportion(an, len(ai)),
            'abstention_rate': proportion(hn + an, len(human) + len(ai)),
            'accuracy': proportion(int((~hp).sum() + ap.sum()), len(human) + len(ai))}
