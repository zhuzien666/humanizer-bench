"""Atomic resumable evidence and the authorized Gemma control-token adapter."""
from datetime import datetime, timezone
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import time
import uuid
from expansion_common import ROOT, OUT, canonical, provenance, read_json, ref, safe_error, sha, sha_bytes

BATCH = OUT / 'batch3'
ADDENDUM = OUT / 'registrations/v3_batch3_registration_v2_addendum.json'


@contextmanager
def stage_lock():
    """A surviving child must finish before any resumed worker can execute."""
    BATCH.mkdir(parents=True, exist_ok=True)
    with (BATCH / 'worker.lock').open('a') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        yield


def atomic_json(path, value, *, exclusive=True, root=OUT):
    path, root = Path(path), Path(root).resolve()
    if not path.resolve().is_relative_to(root):
        raise ValueError('Evidence write outside the authorized root')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('xb') as stream:
            stream.write(canonical(value) + b'\n')
            stream.flush()
            os.fsync(stream.fileno())
        if exclusive:
            os.link(temporary, path)
        else:
            os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def load_checkpoint(path, identity=None):
    row = read_json(path)
    digest = row.pop('record_sha256')
    if sha_bytes(canonical(row)) != digest:
        raise ValueError('Checkpoint content hash mismatch')
    row['record_sha256'] = digest
    if identity is not None and row['identity'] != identity:
        raise ValueError('Checkpoint identity differs; never silently replace evidence')
    if row['status'] != 'completed':
        raise ValueError('Only completed immutable checkpoints can be replayed')
    return row


def checkpoint(path, identity, action, *, partial=None, root=OUT, registration=None):
    """Exactly-once reuse; only interrupted, incomplete work may be resumed."""
    path, root = Path(path), Path(root)
    if path.exists():
        return load_checkpoint(path, identity)
    task_key = sha_bytes(str(path.relative_to(root)).encode())[:24]
    attempts = root / 'batch3/attempts' / task_key
    attempts.mkdir(parents=True, exist_ok=True)
    for prior in attempts.glob('*.result.json'):
        result = read_json(prior)
        if result['status'] == 'failed' and not result['retryable_interruption']:
            raise RuntimeError('A retained non-interruption failure requires an explicit amendment: ' + task_key)
    attempt_id = uuid.uuid4().hex
    started = time.perf_counter()
    binding = registration if registration is not None else ref(ADDENDUM)
    header = {**provenance('batch3_atomic_checkpoint'), 'split': identity.get('split', 'test'),
              'seed': identity.get('seed', 0), 'detectors': [], 'threshold': None, 'actual_corpus_size': 1,
              'attacks': [identity['condition']] if 'condition' in identity else [],
              'identity': identity, 'registration': binding,
              'checkpoint': path.relative_to(root).as_posix(), 'attempt_id': attempt_id}
    atomic_json(attempts / (attempt_id + '.start.json'), header, root=root)
    try:
        payload = action()
        row = {**header, 'status': 'completed', 'payload': payload,
               'wall_clock_seconds': time.perf_counter() - started}
        row['record_sha256'] = sha_bytes(canonical(row))
        atomic_json(path, row, root=root)
        atomic_json(attempts / (attempt_id + '.result.json'), {
            'status': 'completed', 'checkpoint_record_sha256': row['record_sha256'],
            'wall_clock_seconds': row['wall_clock_seconds']}, root=root)
        return row
    except BaseException as error:
        failure = {**header, 'status': 'failed', 'error': safe_error(error),
                   'retryable_interruption': isinstance(error, (KeyboardInterrupt, InterruptedError)),
                   'partial_output': partial() if partial is not None else None,
                   'wall_clock_seconds': time.perf_counter() - started}
        atomic_json(attempts / (attempt_id + '.result.json'), failure, root=root)
        raise


def gemma_decode(token_ids, tokenizer):
    if not token_ids or token_ids[-1] not in (1, 107):
        raise ValueError('Gemma must end at the registered native EOS or end-of-turn')
    options = {'clean_up_tokenization_spaces': False}
    text = tokenizer.decode(token_ids, skip_special_tokens=True, **options)
    if '<end_of_turn>' in text or not text.strip():
        raise ValueError('Gemma final decode contains a literal control marker or blank response')
    return {'text': text, 'terminal_token_id': token_ids[-1],
            'terminal_token': tokenizer.convert_ids_to_tokens(token_ids[-1]),
            'raw_decoded_with_controls': tokenizer.decode(token_ids, skip_special_tokens=False, **options),
            'decode_options': {**options, 'skip_special_tokens': True}}


def verify_authorization():
    registration = read_json(ADDENDUM)
    if registration['execution_authorized'] is not True or registration['allow_batch4'] is not False:
        raise ValueError('Only the explicitly authorized Batch3 may execute')
    for item in registration['frozen_files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Registered file changed: ' + item['path'])
    return registration


def status(stage, completed, expected, **extra):
    record = {'utc_timestamp': datetime.now(timezone.utc).isoformat(), 'stage': stage,
              'completed': completed, 'expected': expected, **extra}
    atomic_json(BATCH / 'status.json', record, exclusive=False)
    print(json.dumps(record, ensure_ascii=False), flush=True)


def export_jsonl(path, rows):
    data = b''.join(canonical(row) + b'\n' for row in rows)
    path = Path(path)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError('Existing export differs from immutable checkpoint replay')
        return
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    path.parent.mkdir(parents=True, exist_ok=True)
    with temporary.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
