"""New Transformers loading-info sets must not corrupt score serialization."""
from pathlib import Path
import json
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from b4_detectors_metadata import jsonable, SerializablePublishedClassifier
from b4_detectors import PublishedClassifier


class MetadataCompatibility(unittest.TestCase):
    def test_loading_info_sets_become_sorted_lists_without_changing_floats(self):
        score = .12345678901234568
        data = {'score': score, 'loading': {'missing_keys': set(), 'unexpected_keys': {'z', 'a'}}}
        result = jsonable(data)
        self.assertEqual(result['score'].hex(), score.hex())
        self.assertEqual(result['loading']['unexpected_keys'], ['a', 'z'])
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertIsInstance(data['loading']['missing_keys'], set)

    def test_weight_loading_and_score_methods_are_the_same_frozen_methods(self):
        self.assertIs(SerializablePublishedClassifier.score, PublishedClassifier.score)
        self.assertIs(SerializablePublishedClassifier._load, PublishedClassifier._load)


if __name__ == '__main__':
    unittest.main()
