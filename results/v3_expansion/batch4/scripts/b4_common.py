"""Batch4 evidence stays separate from accepted Batch3 artifacts."""
from pathlib import Path
import os
import sys
import uuid
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts'))
from expansion_common import ROOT, OUT, canonical, jsonl, provenance, read_json, ref, safe_error, sha, sha_bytes, write_json, write_jsonl

AREA = OUT / 'batch4'


def atomic_json(path, value, *, replace=False):
    path = Path(path)
    if not path.resolve().is_relative_to(AREA):
        raise ValueError('Batch4 writes cannot alter another batch')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('xb') as stream:
            stream.write(canonical(value) + b'\n')
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def saved_json(path, value):
    if Path(path).exists():
        if read_json(path) != value:
            raise ValueError('Existing immutable evidence differs')
    else:
        write_json(path, value)
