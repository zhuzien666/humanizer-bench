"""Hash-checked study inputs and exclusive, resumable runtime output."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'results/flagship'
CONFIG = Path(__file__).resolve().parent
KEYS = ('fast', 'hc3', 'radar', 'desklib')
CONDITIONS = ('clean', 'sentence_merge', 'instruct_paraphrase_v2b')


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_bytes().split(b'\n') if line.strip()]


def safe_error(error):
    return {'type': type(error).__name__, 'message': str(error)[:600]}


def provenance():
    versions = {}
    for package in ('numpy', 'torch', 'transformers', 'datasets', 'mlx', 'mlx-lm'):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            pass
    process = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True)
    return {'utc_timestamp': datetime.now(timezone.utc).isoformat(),
            'git_commit': process.stdout.strip() if process.returncode == 0 else None,
            'library_versions': versions}


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(canonical(value) + b'\n')
        stream.flush()
        os.fsync(stream.fileno())


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        for row in rows:
            stream.write(canonical(row) + b'\n')
        stream.flush()
        os.fsync(stream.fileno())


def output_directory(path):
    path = Path(path).resolve()
    if path.is_relative_to(ROOT):
        raise ValueError('Write runtime output outside the source checkout; frozen results must not be overwritten')
    path.mkdir(parents=True, exist_ok=True)
    return path


def checkpoint(path, identity, action):
    path = Path(path)
    if path.exists():
        row = read_json(path)
        expected = dict(row)
        digest = expected.pop('record_sha256')
        if sha_bytes(canonical(expected)) != digest or row['identity'] != identity:
            raise ValueError('Checkpoint hash or configuration differs')
        if row['status'] != 'completed':
            raise ValueError('A failed checkpoint exists; inspect it and choose a new output directory, not an automatic retry')
        return row['payload']
    started = time.perf_counter()
    row = {'identity': identity, **provenance()}
    try:
        payload = action()
    except BaseException as error:
        row.update(status='failed', error=safe_error(error), wall_clock_seconds=time.perf_counter() - started)
        row['record_sha256'] = sha_bytes(canonical(row))
        write_json(path, row)
        raise
    row.update(status='completed', payload=payload, wall_clock_seconds=time.perf_counter() - started)
    row['record_sha256'] = sha_bytes(canonical(row))
    write_json(path, row)
    return payload


def verify_data(directory=DATA):
    directory = Path(directory)
    count = 0
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        target = (directory / name).resolve()
        if not target.is_relative_to(directory.resolve()) or sha_bytes(target.read_bytes()) != digest:
            raise ValueError('Frozen data checksum mismatch: ' + name)
        count += 1
    if count != 10:
        raise ValueError('Expected ten sealed numeric data files')
    return count
