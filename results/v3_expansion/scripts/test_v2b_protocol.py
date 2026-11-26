"""Paragraph boundaries and seeded requests must not silently lose essay text."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2b_protocol import paragraph_parts, paragraph_seed, select_test_requests


class ParagraphProtocol(unittest.TestCase):
    def test_segmentation_roundtrips_with_structural_spans_and_whitespace(self):
        text = '**A title**\r\n\r\nDear Senator,\n \nA claim.\nA continuation.\n\nSincerely,  \n[Name]\n'
        parts = paragraph_parts(text)
        self.assertEqual(''.join(p['text'] for p in parts), text)
        calls = [p['text'] for p in parts if p['action'] == 'rewrite']
        self.assertEqual(calls, ['A claim.\nA continuation.'])

    def test_short_substantive_paragraphs_are_not_filtered(self):
        self.assertEqual(paragraph_parts('Thank you for considering this.')[0]['action'], 'rewrite')
        self.assertEqual(paragraph_parts('No.')[0]['action'], 'rewrite')

    def test_seeds_are_stable_and_specific_to_source_and_paragraph(self):
        self.assertEqual(paragraph_seed('a', 4), paragraph_seed('a', 4))
        seeds = {paragraph_seed(source, i) for source in ('a', 'b') for i in range(20)}
        self.assertEqual(len(seeds), 40)
        self.assertTrue(all(0 <= seed < 2 ** 32 for seed in seeds))

    def test_streamlined_plan_excludes_all_development_generation(self):
        requests = [{'request': {'task': {'task_id': task}}} for task in
                    ('asap2:23337', 'asap2:23349', 'asap2:IN3_exploring_venus')]
        selected = select_test_requests(requests)
        self.assertEqual(len(selected), 2)
        self.assertNotIn('asap2:23337', str(selected))


if __name__ == '__main__':
    unittest.main()
