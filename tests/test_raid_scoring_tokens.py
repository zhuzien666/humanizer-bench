"""RAID tokenizer conformance uses its own observations and explicit isolation."""

import hashlib
import json

import pytest

from scripts import audit_raid_scoring_tokens as audit


def test_auto_tokenizer_import_is_allowed_but_rust_framework_import_is_not():
    audit.check_frameworks("auto", ["torch"])
    audit.check_frameworks("rust", [])
    with pytest.raises(ValueError, match="framework"):
        audit.check_frameworks("rust", ["torch"])
    with pytest.raises(ValueError, match="framework"):
        audit.check_frameworks("rust", ["mlx.core"])


def test_token_rows_preserve_unicode_and_pair_identity_and_observed_cap():
    texts = ["human\u0085same\u2028text\u2029", "machine source", "changed\u0085machine"]
    base = [{"row_id": i, "pair_id": "p", "label": i, "domain": "news", "fold": 0,
             "source_id": "source-parent", "source": f"source:{i}", "text": text,
             "text_sha256": hashlib.sha256(text.encode()).hexdigest()}
            for i, text in enumerate(texts[:2])]
    changed = dict(base[1], text=texts[2], text_sha256=hashlib.sha256(texts[2].encode()).hexdigest())
    calls = []
    def encode_pair(text):
        calls.append(text)
        full = [ord(c) for c in text]
        return full, full[:512]
    rows = list(audit.token_rows({"clean": base, "test": [base[0], changed]}, encode_pair, 512))
    assert calls == texts
    assert len(rows) == 4 and rows[0]["text_sha256"] == rows[2]["text_sha256"]
    assert rows[0]["full_input_tokens"] == len(texts[0])
    assert rows[3]["source_id"] == "source-parent" and rows[3]["label"] == 1
    assert rows[3]["full_token_ids_sha256"] == hashlib.sha256(json.dumps([ord(c) for c in texts[2]], separators=(",", ":")).encode()).hexdigest()


def test_token_rows_reject_actual_capped_encoding_that_is_not_full_prefix():
    text = "unchanged original text"
    row = {"row_id": 0, "label": 0, "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest()}
    with pytest.raises(ValueError, match="prefix"):
        list(audit.token_rows({"clean": [row]}, lambda text: ([1, 2, 3], [1, 9, 3]), 512))
