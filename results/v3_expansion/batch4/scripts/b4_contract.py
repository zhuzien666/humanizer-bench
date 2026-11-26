"""Order statistics on exactly60 development humans, with neutral guards."""
import math


def accuse(score, threshold):
    return score != 0.5 and score > threshold


def freeze_thresholds(scores):
    if len(scores) != 60 or any(not math.isfinite(s) or not 0 <= s <= 1 for s in scores):
        raise ValueError('Require exactly60 finite bounded development scores')
    ordered = sorted(scores)
    return {'default_0.5': 0.5, 'cal_fpr_strict': ordered[59], 'cal_fpr05': ordered[56]}


def proportion(k, n):
    z, p = 1.959963984540054, k / n
    center = (p + z*z/(2*n)) / (1+z*z/n)
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)) / (1+z*z/n)
    return {'numerator': k, 'denominator': n, 'estimate': p,
            'wilson95': [max(0., center-half), min(1., center+half)]}


def operating_point(scores, threshold):
    return {'threshold': threshold, 'threshold_hex': threshold.hex(),
            'fpr': proportion(sum(accuse(score, threshold) for score in scores), len(scores)),
            'abstention_rate': proportion(sum(score == .5 for score in scores), len(scores)),
            'decision_rule': 'score !=0.5 AND score>threshold; neutral remains in denominator'}
