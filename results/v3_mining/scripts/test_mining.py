"""Small synthetic properties for offline mining, never model-backed."""
import math
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import aggregate, rate, paired_metrics, spearman, percentile_rank, edit_profile
from audit_surface_confounders import features
from check_public_sanitization import find_issues, scan
from humanizer_bench.metrics import bootstrap_ci_diff, roc_auc


class MiningProperties(unittest.TestCase):
    def test_character_weights_not_chunk_or_token_weights(self):
        chunks = [{'start': 0, 'end': 1, 'score': .9}, {'start': 1, 'end': 10, 'score': .1}]
        self.assertAlmostEqual(aggregate(chunks, 'char_weighted_mean'), .18)
        self.assertEqual(aggregate(chunks, 'first_chunk_only'), .9)
        self.assertEqual(aggregate(chunks, 'min_chunk'), .1)
        self.assertEqual(aggregate(chunks, 'max_chunk'), .9)

    def test_tied_evidence_is_not_manufactured_abstention(self):
        chunks = [{'start': 0, 'end': 1, 'score': .25}, {'start': 1, 'end': 2, 'score': .75}]
        score = aggregate(chunks, 'char_weighted_mean')
        self.assertLess(score, .5)
        self.assertEqual(score, math.nextafter(.5, 0.))
        self.assertEqual(aggregate([{'start': 0, 'end': 2, 'score': .5}], 'char_weighted_mean'), .5)

    def test_wilson_boundary_is_not_population_certainty(self):
        result = rate(0, 30)
        self.assertEqual(result['numerator'], 0)
        self.assertEqual(result['denominator'], 30)
        self.assertEqual(result['estimate'], 0)
        self.assertGreater(result['wilson_95'][1], 0)

    def test_paired_identical_vectors_have_zero_difference(self):
        result = paired_metrics([0, 0, 1, 1], [.1, .5, .6, .8], [.1, .5, .6, .8])
        for metric in result.values():
            self.assertEqual(metric['estimate'], 0)
            self.assertEqual(metric['paired_bootstrap_95'], [0, 0])

    def test_nonzero_paired_auc_interval_matches_existing_core(self):
        labels, first, second = [0, 0, 1, 1], [.1, .8, .7, .9], [.1, .2, .7, .9]
        result = paired_metrics(labels, first, second)['auc']
        interval = bootstrap_ci_diff(roc_auc, labels, first, second, strata=labels, n_bootstrap=4000, seed=0)
        self.assertEqual(result['paired_bootstrap_95'], list(interval))
        self.assertLess(result['estimate'], 0)

    def test_auc_ties_match_pairwise_concordance(self):
        labels, scores = [0, 0, 1, 1], [.1, .5, .5, .9]
        expected = sum((a > h) + .5 * (a == h) for a in scores[2:] for h in scores[:2]) / 4
        self.assertEqual(roc_auc(labels, scores), expected)

    def test_tie_aware_correlation_and_percentile(self):
        self.assertEqual(spearman([1, 1, 3], [2, 2, 5]), 1)
        self.assertIsNone(spearman([1, 1], [2, 3]))
        self.assertEqual(percentile_rank([1, 2, 2, 4], 2), 50)

    def test_format_only_does_not_mean_semantic_quality(self):
        self.assertEqual(edit_profile('**Title**\nText.', 'Title\nText.')['category'], 'format_only')
        self.assertEqual(edit_profile('Text.', 'Text.')['category'], 'unchanged')
        self.assertEqual(edit_profile('Cats run.', 'Dogs run.')['category'], 'substantive_edit')

    def test_features_are_defined_for_empty_or_abnormal_text(self):
        empty = features('', {0: 0, 1: 0})
        self.assertEqual(empty['word_count'], 0)
        actual = features('HELLO!!!\n\n**Title**\nA test.', {0: 2, 1: 3})
        self.assertEqual(actual['paragraph_count'], 2)
        self.assertEqual(actual['chunk_count_hc3'], 3)
        self.assertGreater(actual['punctuation_anomaly_rate'], 0)

    def test_sanitization_blocks_path_and_host_leaks(self):
        for value in ['/Users/alice/file', '/home/bob/file', r'C:\Users\Bob\file', 'alice@workstation.local', '"hostname": "secret-host"']:
            self.assertTrue(find_issues(value), value)
        self.assertFalse(find_issues('results/v3_mining/confounder_audit.json'))

    def test_sanitization_accepts_repository_relative_candidates(self):
        root = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory(dir=root / 'results/v3_mining/verification') as temporary:
            path = Path(temporary) / 'safe.md'
            path.write_text('Public evidence, no local identifiers.')
            result = scan([path.relative_to(root)], root)
            self.assertEqual(result['status'], 'passed')
            self.assertEqual(result['scanned_file_count'], 1)

    def test_sanitization_does_not_mistake_json_newline_for_windows_drive(self):
        import json
        content = json.dumps({'user_prefix': 'Paraphrase this passage:\n\n'})
        self.assertFalse(find_issues(content))


if __name__ == '__main__':
    unittest.main()
