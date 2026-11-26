"""Discrete calibration, abstention, and published classifier orientations."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from b4_contract import accuse, freeze_thresholds, operating_point
from b4_detectors import radar_ai_score, masked_mean


class ThresholdContract(unittest.TestCase):
    def test_maximum_and_57th_order_statistic_bound_development_false_positives(self):
        scores = [i / 100 for i in range(60)]
        thresholds = freeze_thresholds(list(reversed(scores)))
        self.assertEqual(thresholds['cal_fpr_strict'], max(scores))
        self.assertEqual(thresholds['cal_fpr05'], sorted(scores)[56])
        self.assertEqual(sum(accuse(s, thresholds['cal_fpr_strict']) for s in scores), 0)
        self.assertLessEqual(sum(accuse(s, thresholds['cal_fpr05']) for s in scores), 3)

    def test_ties_are_not_broken_to_force_three_accusations(self):
        scores = [.1] * 56 + [.9] * 4
        threshold = freeze_thresholds(scores)['cal_fpr05']
        self.assertEqual(sum(accuse(s, threshold) for s in scores), 0)

    def test_neutral_score_never_accuses_even_below_half_threshold(self):
        self.assertFalse(accuse(.5, .01))
        self.assertTrue(accuse(.51, .01))
        report = operating_point([.5] * 60, .01)
        self.assertEqual(report['fpr']['denominator'], 60)
        self.assertEqual(report['fpr']['numerator'], 0)
        self.assertEqual(report['abstention_rate']['numerator'], 60)

    def test_invalid_or_incomplete_development_scores_cannot_freeze(self):
        for scores in ([.1] * 59, [.1] * 59 + [float('nan')], [.1] * 59 + [1.1]):
            with self.assertRaises(ValueError):
                freeze_thresholds(scores)


class PublishedHeadContract(unittest.TestCase):
    def test_radar_ai_is_class_zero_not_class_one(self):
        import torch
        self.assertGreater(radar_ai_score(torch.tensor([[8., -8.]])), .9)
        self.assertLess(radar_ai_score(torch.tensor([[-8., 8.]])), .1)

    def test_desklib_mean_pooling_excludes_masked_tokens(self):
        import torch
        hidden = torch.tensor([[[1., 3.], [5., 7.], [100., 100.]]])
        pooled = masked_mean(hidden, torch.tensor([[1, 1, 0]]))
        self.assertTrue(torch.equal(pooled, torch.tensor([[3., 5.]])))


if __name__ == '__main__':
    unittest.main()
