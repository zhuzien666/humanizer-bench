"""Gate semantics, valid AUC uncertainty, pairing, and blind-form validation."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from b4x_gate import compare_history
from b4x_stats import auc_summary, paired_effect
from merge_blind_review import validate_ratings


def fixture(score=.7):
    return {'score': score, 'prediction': int(score > .5), 'abstained': score == .5,
            'details': {'neutral_character_fraction': 0.,
                        'chunks': [{'start': 0, 'end': 4, 'text': 'text', 'tokens': 3, 'score': score,
                                    'detector_details': {'wall_clock_seconds': 1.}}]}}


class ReplayGate(unittest.TestCase):
    def test_timing_differences_do_not_change_text_chunk_identity(self):
        old, new = fixture(), fixture()
        new['details']['chunks'][0]['detector_details']['wall_clock_seconds'] = 99
        compare_history(new, old)

    def test_any_score_tolerance_or_abstention_or_span_failure_stops(self):
        for change in ('score', 'abstained', 'span', 'neutral'):
            new, old = fixture(), fixture()
            if change == 'score':
                new['score'] += 1e-7
            elif change == 'abstained':
                new['abstained'] = True
            elif change == 'span':
                new['details']['chunks'][0]['end'] = 3
            else:
                new['details']['neutral_character_fraction'] = .2
            with self.assertRaises(ValueError):
                compare_history(new, old)


class Statistics(unittest.TestCase):
    def test_count_bootstrap_matches_existing_core_rng_and_quantiles(self):
        from humanizer_bench.metrics.core import roc_auc, bootstrap_ci, bootstrap_ci_diff
        h, a = [.1, .4, .5], [.3, .5, .8, .9]
        ah = [.2, .4, .5]
        aa = [.1, .6, .7, .9]
        truth = [0] * len(h) + [1] * len(a)
        expected = bootstrap_ci(roc_auc, truth, h + a, n_bootstrap=211, seed=0, strata=truth)
        actual = auc_summary(h, a, n_bootstrap=211)['bootstrap95']
        for x, y in zip(expected, actual):
            self.assertAlmostEqual(x, y, places=14)
        expected_delta = bootstrap_ci_diff(roc_auc, truth, ah + aa, h + a, n_bootstrap=211, seed=0, strata=truth)
        actual_delta = paired_effect(h, a, ah, aa, .5, .5, n_bootstrap=211)['delta_auroc']['bootstrap95']
        for x, y in zip(expected_delta, actual_delta):
            self.assertAlmostEqual(x, y, places=14)

    def test_neutral_never_accuses_below_half_and_denominators_remain(self):
        from b4x_stats import cell
        result = cell([.5, .1], [.5, .9], .2, auc_summary([.5, .1], [.5, .9], n_bootstrap=80))
        self.assertEqual(result['human_fpr']['numerator'], 0)
        self.assertEqual(result['ai_recall']['numerator'], 1)
        self.assertEqual(result['ai_recall']['denominator'], 2)
        self.assertEqual(result['abstention_rate']['numerator'], 2)

    def test_auc_half_ties_has_pair_counts_and_not_binomial_wilson(self):
        result = auc_summary([.1, .5], [.5, .9], n_bootstrap=80)
        self.assertEqual(result['numerator'], 3.5)
        self.assertEqual(result['denominator'], 4)
        self.assertEqual(result['ties'], 1)
        self.assertIsNone(result['wilson95'])

    def test_equal_net_change_can_have_both_loss_and_recovery(self):
        result = paired_effect([.1, .2], [.8, .4, .7], [.1, .2], [.3, .9, .6], .5, .5, n_bootstrap=80)
        self.assertEqual(result['delta_recall']['estimate'], 0)
        self.assertEqual(result['ai_transitions']['counts'], [[0, 1], [1, 1]])

    def test_identical_pairs_have_exactly_zero_bootstrap_change(self):
        result = paired_effect([.1, .2], [.3, .9], [.1, .2], [.3, .9], .5, .5, n_bootstrap=80)
        for metric in ('delta_recall', 'delta_fpr', 'delta_accuracy', 'delta_auroc'):
            self.assertEqual(result[metric]['estimate'], 0)
            self.assertEqual(result[metric]['bootstrap95'], [0., 0.])


class BlindForm(unittest.TestCase):
    def test_blank_or_duplicate_or_wrong_ids_are_not_human_ratings(self):
        row = {'case_id': 'case_001', 'meaning_preservation': '', 'fluency_1_to_5': '', 'notes': ''}
        with self.assertRaises(ValueError):
            validate_ratings([row], ['case_001'])
        row.update(meaning_preservation='preserved', fluency_1_to_5='4')
        self.assertEqual(validate_ratings([row], ['case_001'])[0]['fluency_1_to_5'], 4)
        with self.assertRaises(ValueError):
            validate_ratings([row, row], ['case_001', 'case_002'])


if __name__ == '__main__':
    unittest.main()
