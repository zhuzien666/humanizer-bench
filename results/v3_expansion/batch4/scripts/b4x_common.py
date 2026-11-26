"""Append-only authorized test execution, isolated from all accepted artifacts."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import time
import uuid
from b4_common import ROOT, OUT, AREA, atomic_json, canonical, jsonl, provenance as original_provenance, read_json, ref, safe_error, sha, sha_bytes

EXEC = AREA / 'execution'
AUTH = OUT / 'registrations/v3_batch4_execution_addendum.json'
BASE = OUT / 'registrations/v3_batch4_registration.json'
KEYS = ('fast', 'hc3', 'radar', 'desklib')
CONDITIONS = ('clean', 'sentence_merge', 'instruct_paraphrase_v2b')


def provenance(kind):
    value = original_provenance(kind)
    value['split'] = 'Batch4 authorized held-out test execution and offline analysis'
    return value


@contextmanager
def worker_lock():
    EXEC.mkdir(parents=True, exist_ok=True)
    with (EXEC / 'worker.lock').open('a') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        yield


def verify_authorization():
    auth = read_json(AUTH)
    if auth['execution_authorized'] is not True or ref(BASE) != auth['base_registration']:
        raise ValueError('No matching immutable full-test authorization')
    for item in auth['frozen_files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Frozen execution binding differs: ' + item['path'])
    if (EXEC / 'history_gate_failed.json').exists():
        raise RuntimeError('Historical replay failed. No further inference or analysis is authorized.')
    return auth


def checked_record(path, identity=None):
    row = read_json(path)
    if row['record_sha256'] != sha_bytes(canonical({k: v for k, v in row.items() if k != 'record_sha256'})):
        raise ValueError('Checkpoint hash mismatch')
    if row['status'] != 'completed' or (identity is not None and row['identity'] != identity):
        raise ValueError('Checkpoint status/identity mismatch; never replace a completed result')
    return row


def checkpoint(path, identity, action, partial):
    if path.exists():
        return checked_record(path, identity)
    folder = EXEC / 'attempts' / sha_bytes(str(path.relative_to(AREA)).encode())[:24]
    folder.mkdir(parents=True, exist_ok=True)
    for previous in folder.glob('*.result.json'):
        item = read_json(previous)
        if item['status'] == 'failed' and not item['retryable_interruption']:
            raise RuntimeError('Retained technical failure requires explicit review, not an automatic retry')
    attempt = uuid.uuid4().hex
    started = time.perf_counter()
    header = {**provenance('batch4_test_score_checkpoint'), 'split': 'held-out tests',
              'actual_corpus_size': 1, 'identity': identity, 'execution_registration': ref(AUTH),
              'attempt_id': attempt}
    atomic_json(folder / (attempt + '.start.json'), header)
    try:
        row = {**header, 'status': 'completed', 'payload': action(),
               'wall_clock_seconds': time.perf_counter() - started}
        row['record_sha256'] = sha_bytes(canonical(row))
        atomic_json(path, row)
        atomic_json(folder / (attempt + '.result.json'), {'status': 'completed', 'record_sha256': row['record_sha256']})
        return row
    except BaseException as error:
        atomic_json(folder / (attempt + '.result.json'), {
            **header, 'status': 'failed', 'retryable_interruption': isinstance(error, (KeyboardInterrupt, InterruptedError)),
            'error': safe_error(error), 'partial_detector_details': partial(),
            'wall_clock_seconds': time.perf_counter() - started})
        raise


def identity(key, source):
    return {'detector_key': key, 'sample_id': source['sample_id'], 'text_sha256': source['text_sha256'],
            'task_id': source['task_id'], 'label': source['label'], 'condition': source['condition'],
            'execution_registration': ref(AUTH), 'base_registration': ref(BASE)}


def score_path(key, sample_id):
    return EXEC / 'scores' / key / (sha_bytes(sample_id.encode()) + '.json')


def status(stage, completed, expected, **extra):
    value = {**provenance('batch4_execution_progress'), 'stage': stage,
             'completed': completed, 'expected': expected, **extra}
    atomic_json(EXEC / 'status.json', value, replace=True)
    print(stage, completed, '/', expected, flush=True)


def export_jsonl(path, rows):
    data = b''.join(canonical(row) + b'\n' for row in rows)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError('Existing immutable export differs')
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('xb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
