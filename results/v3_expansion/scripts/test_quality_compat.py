"""The installed tokenizer API lacks prepare_for_model; preserve BERT inputs."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pilot_quality_compat import bert_input_ids


class BertInputCompatibility(unittest.TestCase):
    def test_modern_tokenizer_without_legacy_method_retains_specials_and_tokens(self):
        tokenizer = SimpleNamespace(cls_token_id=101, sep_token_id=102)
        content = [17, 23, 41]
        result = bert_input_ids(content, tokenizer)
        self.assertEqual(result, [101, *content, 102])
        self.assertEqual(content, [17, 23, 41])


if __name__ == '__main__':
    unittest.main()
