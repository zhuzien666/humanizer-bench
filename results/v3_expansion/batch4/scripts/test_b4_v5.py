"""The published pre-v5 custom head needs the v5 post_init lifecycle."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from b4_detectors_v5 import desklib_model_class


class Transformers5Lifecycle(unittest.TestCase):
    def test_custom_head_has_required_loading_lifecycle_and_published_parameter_paths(self):
        import torch
        import transformers
        cls = desklib_model_class(transformers, torch)
        config = transformers.DebertaV2Config(vocab_size=32, hidden_size=8, intermediate_size=16,
                                              num_hidden_layers=1, num_attention_heads=2,
                                              relative_attention=False)
        model = cls(config)
        self.assertIsInstance(model.all_tied_weights_keys, dict)
        self.assertIn('model.embeddings.word_embeddings.weight', model.state_dict())
        self.assertEqual(tuple(model.classifier.weight.shape), (1, 8))


if __name__ == '__main__':
    unittest.main()
