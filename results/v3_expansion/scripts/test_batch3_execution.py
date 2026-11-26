"""Resume and Gemma decoding are evidence contracts, not model-score tests."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from batch3_runtime import atomic_json, load_checkpoint, checkpoint, gemma_decode


class ExecutionContracts(unittest.TestCase):
    def test_completed_checkpoint_is_reused_without_calling_model(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'case.json'
            # Tests use an explicit temporary evidence root, never production paths.
            calls = []
            run = lambda: calls.append(1) or {'text': 'The actual raw output.  '}
            first = checkpoint(path, {'seed': 4}, run, root=Path(directory), registration={'test': True})
            second = checkpoint(path, {'seed': 4}, lambda: self.fail('must not regenerate'),
                                root=Path(directory), registration={'test': True})
            self.assertEqual(calls, [1])
            self.assertEqual(first, second)
            self.assertEqual(first['payload']['text'], 'The actual raw output.  ')

    def test_changed_identity_and_tampering_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'case.json'
            checkpoint(path, {'seed': 1}, lambda: {'text': 'unchanged bytes'}, root=root, registration={})
            with self.assertRaises(ValueError):
                load_checkpoint(path, {'seed': 2})
            data = path.read_text().replace('unchanged bytes', 'tampered bytes')
            path.write_text(data)
            with self.assertRaises(ValueError):
                load_checkpoint(path, {'seed': 1})

    def test_gemma_decode_removes_only_control_tokens_and_keeps_raw_terminal(self):
        calls = []
        def decode(ids, **options):
            calls.append((ids, options))
            return 'Essay text.  ' if options['skip_special_tokens'] else 'Essay text.  <end_of_turn>'
        tokenizer = SimpleNamespace(decode=decode, convert_ids_to_tokens=lambda i: '<end_of_turn>')
        result = gemma_decode([12, 44, 107], tokenizer)
        self.assertEqual(result['text'], 'Essay text.  ')
        self.assertEqual(result['terminal_token_id'], 107)
        self.assertIn('<end_of_turn>', result['raw_decoded_with_controls'])
        self.assertTrue(calls[0][1]['skip_special_tokens'])
        self.assertFalse(calls[0][1]['clean_up_tokenization_spaces'])

    def test_atomic_exclusive_write_cannot_overwrite_existing_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'data.json'
            atomic_json(path, {'original': 1}, root=root)
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                atomic_json(path, {'replacement': 2}, root=root)
            self.assertEqual(path.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
