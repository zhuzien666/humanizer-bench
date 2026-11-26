"""Small provenance helpers for the separately authorized Batch3 preflight."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/v3_expansion'
SOURCE_REVISION = '060ab225ca0984c0bf43ff222bf6bb2bc6195b6f'
SOURCE = ROOT / '.cache/corpora/essay_sources' / SOURCE_REVISION


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def ref(path):
    return {'path': Path(path).resolve().relative_to(ROOT).as_posix(), 'sha256': sha(path)}


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_bytes().split(b'\n') if line.strip()]


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode('utf-8')


def write_json(path, value, *, exclusive=True):
    path = Path(path)
    if not path.resolve().is_relative_to(OUT):
        raise ValueError('New evidence must remain inside the expansion directory')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x' if exclusive else 'w', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def write_jsonl(path, values):
    with Path(path).open('xb') as stream:
        for value in values:
            stream.write(canonical(value) + b'\n')


def provenance(kind):
    versions = {}
    for name in ('torch', 'transformers', 'datasets', 'mlx', 'mlx-lm'):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return {'kind': kind, 'utc_timestamp': datetime.now(timezone.utc).isoformat(),
            'git_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'dataset': 'ASAP2 publisher train, fixed revision ' + SOURCE_REVISION,
            'split': 'preflight; no new test scores', 'seed': 0, 'threshold': None,
            'library_versions': versions}


def safe_error(error):
    return {'type': type(error).__name__,
            'message': str(error).replace(str(ROOT), '<repository>').replace(str(Path.home()), '<home>')}
