"""Load a fixed, hash-verified local corpus without network or model dependencies."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .base import BaseDataset, Example


class SavedCorpusDataset(BaseDataset):
    """Repeatable examples from a JSONL corpus whose complete SHA256 is known.

    Rows retain their original source tags. Additional preparation metadata
    (candidate IDs, matched-pair IDs and folds) remains in the hashed archive;
    the benchmark API consumes only the shared Example fields.
    """

    name = "hf-matched"

    def __init__(self, path: str, sha256: str) -> None:
        if not isinstance(sha256, str) or len(sha256) != 64 or any(
            c not in "0123456789abcdef" for c in sha256
        ):
            raise ValueError("sha256 must be a 64-character lowercase hexadecimal digest")
        self.path = path
        self.sha256 = sha256
        self._examples = None

    def __iter__(self):
        if self._examples is None:
            data = Path(self.path).read_bytes()
            if hashlib.sha256(data).hexdigest() != self.sha256:
                raise ValueError("Saved corpus file hash mismatch")
            examples = []
            for index, line in enumerate(data.decode("utf-8").splitlines()):
                row = json.loads(line)
                if not isinstance(row, dict) or type(row.get("row_id")) is not int or row["row_id"] != index:
                    raise ValueError(f"Saved corpus row IDs must be sequential from zero (row {index})")
                if type(row.get("label")) is not int or row["label"] not in (0, 1):
                    raise ValueError(f"Saved corpus label must be integer 0 or 1 (row {index})")
                text, source = row.get("text"), row.get("source")
                if not isinstance(text, str) or not text.strip():
                    raise ValueError(f"Saved corpus text must be nonblank (row {index})")
                if not isinstance(source, str) or not source.strip():
                    raise ValueError(f"Saved corpus source must be nonblank (row {index})")
                if hashlib.sha256(text.encode("utf-8")).hexdigest() != row.get("text_sha256"):
                    raise ValueError(f"Saved corpus text hash mismatch (row {index})")
                examples.append(Example(text=text, label=row["label"], source=source))
            if not examples:
                raise ValueError("Saved corpus is empty")
            self._examples = examples
        return iter(self._examples)
