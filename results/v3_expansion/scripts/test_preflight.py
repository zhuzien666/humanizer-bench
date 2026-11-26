"""Synthetic preflight properties. No model loads and no test-score reads."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import sha_bytes
from prepare_batch3 import sample_humans, seed_plan, assert_cross_family
from pilot_quality import causal_windows, edit_metrics


class PreflightProperties(unittest.TestCase):
    def corpus(self):
        return [{'essay_id': str(i), 'assignment': 'Original task', 'full_text': 'Essay text ' + str(i)} for i in range(12)]

    def test_append_only_sampling_preserves_existing_records(self):
        rows = self.corpus()
        old = [{'row_id': 0, 'source': 'ASAP2:3', 'text': rows[3]['full_text'],
                'label': 0, 'task_id': 'asap2:23349', 'split': 'test',
                'text_sha256': sha_bytes(rows[3]['full_text'].encode()), 'historical_field': 'untouched'}]
        original = copy.deepcopy(old)
        actual = sample_humans(rows, 'asap2:23349', 'test', old, target=6)
        self.assertEqual(actual[:1], original)
        self.assertEqual(old, original)
        self.assertEqual(len({r['source'] for r in actual}), 6)

    def test_sampling_does_not_depend_on_input_row_order(self):
        rows = self.corpus()
        a = sample_humans(rows, 'asap2:IN3_exploring_venus', 'test', [], target=6)
        b = sample_humans(list(reversed(rows)), 'asap2:IN3_exploring_venus', 'test', [], target=6)
        self.assertEqual(a, b)

    def test_sampling_rejects_changed_historical_text(self):
        rows = self.corpus()
        old = [{'row_id': 0, 'source': 'ASAP2:3', 'text': 'Altered old essay', 'label': 0,
                'text_sha256': sha_bytes(b'Altered old essay')}]
        with self.assertRaises(ValueError):
            sample_humans(rows, 'asap2:23349', 'test', old, target=6)

    def test_prespecified_old_seeds_are_not_regenerated(self):
        plan = seed_plan()
        self.assertEqual(plan['asap2:23349']['qwen'], list(range(130, 160)))
        self.assertEqual(plan['asap2:23349']['mistral'], list(range(130, 160)))
        for key in ('qwen', 'mistral', 'gemma'):
            self.assertEqual(len(plan['asap2:23337'][key]), 60)
            self.assertFalse(set(plan['asap2:23337'][key]) & {0, 1, 2, 3})

    def test_same_family_rewriting_is_a_registration_error(self):
        with self.assertRaises(ValueError):
            assert_cross_family({'a': {'family': 'llama'}}, {'family': 'llama'})
        assert_cross_family({'qwen': {'family': 'qwen'}, 'gemma': {'family': 'gemma'}}, {'family': 'llama'})

    def test_sliding_causal_targets_cover_all_nonfirst_tokens_once(self):
        windows = causal_windows(5000, context=2048, stride=512)
        targets = [i for begin, end, target_start in windows for i in range(target_start, end)]
        self.assertEqual(targets, list(range(1, 5000)))
        self.assertTrue(all(end - begin <= 2048 and begin < target_start < end for begin, end, target_start in windows))

    def test_short_causal_input_does_not_invent_likelihood(self):
        self.assertEqual(causal_windows(1), [])

    def test_markdown_only_change_is_not_an_effective_rewrite(self):
        result = edit_metrics('**Title**\nA retained essay.', 'Title\nA retained essay.')
        self.assertTrue(result['format_only'])
        self.assertFalse(result['effective_edit'])


if __name__ == '__main__':
    unittest.main()
