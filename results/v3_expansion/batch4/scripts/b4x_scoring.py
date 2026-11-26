"""Sequential single-model, offline, individually committed held-out scores."""
import os
for flag in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
    os.environ[flag] = '1'
import math
import resource
import signal
import socket
import sys
import time
from b4x_common import *
from b4x_gate import compare_history, expected_rows, finalize_gate
from b4_detectors_v5 import build_detector
from b4_contract import accuse

NETWORK = {'python_socket_attempts': 0}


def reject_network(*args, **kwargs):
    NETWORK['python_socket_attempts'] += 1
    raise RuntimeError('Network forbidden during frozen test scoring')


socket.socket.connect = socket.socket.connect_ex = socket.create_connection = reject_network


def interrupted(signum, frame):
    raise InterruptedError('Process interrupted; completed checkpoints remain immutable')


signal.signal(signal.SIGTERM, interrupted)


def rss_bytes():
    n = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(n if sys.platform == 'darwin' else n * 1024)


def inputs():
    rows = jsonl(AREA / 'test1200_manifest.jsonl')
    if len(rows) != 1200 or len({r['sample_id'] for r in rows}) != 1200:
        raise ValueError('Frozen manifest cardinality differs')
    for row in rows:
        if sha_bytes(row['text'].encode()) != row['text_sha256']:
            raise ValueError('Frozen input text hash differs')
    return rows


def validate_payload(payload, source):
    score, details = payload['score'], payload['details']
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError('Non-finite or unbounded score')
    chunks = details['chunks']
    if ''.join(c['text'] for c in chunks) != source['text'] or details['covered_characters'] != len(source['text']):
        raise ValueError('Fulltext coverage differs')
    end, neutral = 0, 0
    for c in chunks:
        if c['start'] != end or c['end'] != end + len(c['text']) or c['tokens'] > 512:
            raise ValueError('Noncontiguous or oversized chunk')
        if c['text'] != source['text'][c['start']:c['end']] or not 0 <= c['score'] <= 1:
            raise ValueError('Chunk text/score differs')
        neutral += len(c['text']) if c['score'] == .5 else 0
        end = c['end']
    raw = math.fsum(len(c['text']) * c['score'] for c in chunks) / len(source['text'])
    expected = math.nextafter(.5, 0.) if raw == .5 and neutral != len(source['text']) else raw
    if score != expected or details['raw_aggregate_score'] != raw or details['neutral_character_fraction'] != neutral / len(source['text']):
        raise ValueError('Character-weighted aggregation or neutral contract differs')
    if payload['abstained'] != (score == .5) or payload['prediction'] != int(accuse(score, .5)):
        raise ValueError('Default decision/abstention differs')


def run(key, mode):
    verify_authorization()
    registration = read_json(BASE)
    sources = inputs()
    historical = expected_rows(key) if mode == 'gate' else None
    if mode == 'gate':
        sources = [s for s in sources if s['sample_id'] in historical]
    elif not (EXEC / 'history_gate_passed.json').exists():
        raise RuntimeError('Full scoring requires the complete480-row historical gate')
    import torch
    torch.set_num_threads(4)
    torch.set_default_dtype(torch.float32)
    torch.manual_seed(0)
    detector = build_detector(key, registration['detectors'])
    start = time.perf_counter()
    new_count = 0
    for i, source in enumerate(sources, 1):
        path = score_path(key, source['sample_id'])
        reused = path.exists()
        def action():
            clock = time.perf_counter()
            score = detector.score(source['text'])
            value = {'score': score, 'prediction': int(accuse(score, .5)), 'abstained': score == .5,
                     'details': detector.last_details, 'model_metadata': detector.model_metadata(),
                     'detector': registration['detectors'][key], 'score_seconds': time.perf_counter() - clock,
                     'peak_process_rss_bytes': rss_bytes(), 'torch_threads': torch.get_num_threads(),
                     'network_guard': dict(NETWORK)}
            validate_payload(value, source)
            return value
        row = checkpoint(path, identity(key, source), action, lambda: detector.last_details)
        validate_payload(row['payload'], source)
        new_count += int(not reused)
        if historical:
            try:
                for old in historical[source['sample_id']]:
                    compare_history(row['payload'], old)
            except BaseException as error:
                atomic_json(EXEC / 'history_gate_failed.json', {
                    **provenance('historical_replay_gate_failure_stop'), 'status': 'failed',
                    'detector_key': key, 'sample_id': source['sample_id'], 'input_text_sha256': source['text_sha256'],
                    'checkpoint': ref(path), 'new_score': row['payload']['score'],
                    'historical_scores': [r['score'] for r in historical[source['sample_id']]],
                    'error': safe_error(error), 'completed_in_current_gate': i,
                    'relative_tolerance': 1e-12, 'absolute_tolerance': 1e-12,
                    'further_scoring_and_analysis': 'stopped, explicit new user decision required'})
                raise
        if i == 1 or i % 25 == 0 or i == len(sources):
            status(mode + ':' + key, i, len(sources), new_scores=new_count, peak_process_rss_bytes=rss_bytes())
    name = mode + '_' + key + '_receipt.json'
    if not (EXEC / name).exists():
        atomic_json(EXEC / name, {**provenance('batch4_sequential_model_execution'), 'status': 'completed',
                    'detector_key': key, 'mode': mode, 'actual_corpus_size': len(sources),
                    'new_scores': new_count, 'reused_scores': len(sources) - new_count,
                    'wall_clock_seconds': time.perf_counter() - start, 'peak_process_rss_bytes': rss_bytes(),
                    'network_guard': NETWORK, 'threads': 4})


def export():
    verify_authorization()
    if not (EXEC / 'history_gate_passed.json').exists():
        raise ValueError('Historical gate not passed')
    sources = inputs()
    rows = []
    for key in KEYS:
        paths = list((EXEC / 'scores' / key).glob('*.json'))
        if len(paths) != 1200:
            raise ValueError('Expected exactly1200 checkpoints per detector')
        for s in sources:
            row = checked_record(score_path(key, s['sample_id']), identity(key, s))
            validate_payload(row['payload'], s)
            rows.append(row)
    export_jsonl(EXEC / 'test_scores4800.jsonl', rows)
    p = EXEC / 'scores_integrity.json'
    if not p.exists():
        atomic_json(p, {**provenance('batch4_full_score_integrity'), 'status': 'passed',
                    'actual_corpus_size': 1200, 'detector_scores': len(rows), 'archive': ref(EXEC / 'test_scores4800.jsonl'),
                    'input_manifest': ref(AREA / 'test1200_manifest.jsonl'),
                    'all_checkpoints_content_hashed': True, 'all_chunk_coverage_and_neutral_fractions_checked': True,
                    'all_default_decisions_checked': True, 'history_gate': ref(EXEC / 'history_gate_passed.json')})


if __name__ == '__main__':
    with worker_lock():
        if sys.argv[1:] == ['gate-finalize']:
            verify_authorization()
            finalize_gate()
        elif sys.argv[1:] == ['export']:
            export()
        elif len(sys.argv) == 3 and sys.argv[1] in ('gate', 'full') and sys.argv[2] in KEYS:
            if sys.argv[1] == 'gate' and sys.argv[2] not in ('fast', 'hc3'):
                raise ValueError('Historical gate is only Fast/HC3')
            run(sys.argv[2], sys.argv[1])
        else:
            raise SystemExit('gate fast|hc3 / gate-finalize / full key / export')
