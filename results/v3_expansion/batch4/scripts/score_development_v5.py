"""Metadata-only API amendment; same frozen developer inputs and score methods."""
import os
for flag in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
    os.environ[flag] = '1'
import math
from pathlib import Path
import resource
import socket
import sys
import time
from b4_common import ROOT, OUT, AREA, atomic_json, canonical, jsonl, provenance, read_json, ref, safe_error, sha, sha_bytes
from b4_detectors_v5 import build_detector

NETWORK = {'python_socket_attempts': 0}


def reject_network(*args, **kwargs):
    NETWORK['python_socket_attempts'] += 1
    raise RuntimeError('Network forbidden during developer-only scoring')


socket.socket.connect = socket.socket.connect_ex = socket.create_connection = reject_network


def rss_bytes():
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(value if sys.platform == 'darwin' else value * 1024)


def main(key, mode):
    started = time.perf_counter()
    registration_path = OUT / 'registrations/v3_batch4_development_registration.json'
    registration = read_json(registration_path)
    amendment_path = OUT / 'registrations/v3_batch4_development_metadata_amendment.json'
    amendment = read_json(amendment_path)
    for binding in amendment['frozen_files']:
        if sha(ROOT / binding['path']) != binding['sha256']:
            raise ValueError('Metadata-amendment binding differs: ' + binding['path'])
    head_amendment_path = OUT / 'registrations/v3_batch4_development_v5_api_amendment.json'
    head_amendment = read_json(head_amendment_path)
    for binding in head_amendment['frozen_files']:
        if sha(ROOT / binding['path']) != binding['sha256']:
            raise ValueError('v5 API-amendment binding differs: ' + binding['path'])
    if key == 'desklib':
        amendment_path = head_amendment_path
    if not registration['development_scoring_authorized'] or registration['test_scoring_authorized']:
        raise ValueError('Only developer preflight/calibration is authorized')
    for item in registration['frozen_files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Frozen input/code/asset differs: ' + item['path'])
    sources = jsonl(AREA / 'dev_humans60.jsonl')
    if len(sources) != 60 or any(r['task_id'] != 'asap2:23337' or r['label'] != 0 for r in sources):
        raise ValueError('Refuse any input outside the fixed60 development humans')
    if mode == 'smoke':
        if key not in ('radar', 'desklib'):
            raise ValueError('Three-case smoke is registered only for the two new detectors')
        sources = sources[:3]
    elif key in ('radar', 'desklib'):
        smoke_name = 'smoke_compat_v3_summary.json' if key == 'desklib' else 'smoke_metadata_v2_summary.json'
        smoke = read_json(AREA / 'development' / key / smoke_name)
        if not smoke['technical_gate_passed']:
            raise ValueError('New-detector technical smoke must pass before60-case calibration')
    specification = registration['detectors'][key]
    detector = build_detector(key, registration['detectors'])
    target = AREA / 'development' / key / (mode + '_compat_v3_summary.json')
    report = {**provenance('batch4_development_' + mode), 'status': 'running',
              'split': 'development', 'task_id': 'asap2:23337', 'actual_corpus_size': 0,
              'detector_key': key, 'detector': specification, 'models': specification,
              'attacks': [], 'registration': ref(registration_path), 'technical_amendment': ref(amendment_path), 'expected_n': len(sources),
              'memory_metric': 'Process lifetime peak RSS, bytes; CPU unified memory, not dedicated VRAM.',
              'new_model_forwards_as_documents': 0, 'reused_document_scores': 0}
    atomic_json(target, report)
    try:
        import torch
        torch.set_num_threads(4)
        torch.set_default_dtype(torch.float32)
        torch.manual_seed(0)
        assert detector.score('') == .5
        report['blank_neutral_contract_checked'] = True
        load_clock = time.perf_counter()
        detector.detector._load()
        report['model_load_seconds'] = time.perf_counter() - load_clock
        report['torch_threads'] = torch.get_num_threads()
        report['torch_interop_threads'] = torch.get_num_interop_threads()
        rows = []
        for source in sources:
            assert source['text_sha256'] == sha_bytes(source['text'].encode())
            identity = {'detector_key': key, 'sample_id': source['sample_id'], 'input_text_sha256': source['text_sha256'],
                        'task_id': 'asap2:23337', 'label': 0, 'split': 'development',
                        'registration': ref(registration_path), 'technical_amendment': ref(amendment_path)}
            path = AREA / 'development' / key / 'records' / (sha_bytes(source['sample_id'].encode()) + '.json')
            if path.exists():
                row = read_json(path)
                assert row['identity'] == identity
                assert row['record_sha256'] == sha_bytes(canonical({k: v for k, v in row.items() if k != 'record_sha256'}))
                report['reused_document_scores'] += 1
            else:
                clock = time.perf_counter()
                score = detector.score(source['text'])
                seconds = time.perf_counter() - clock
                if not math.isfinite(score) or not 0 <= score <= 1:
                    raise ValueError('Detector score is not finite/bounded')
                details = detector.last_details
                assert details['covered_characters'] == len(source['text'])
                assert ''.join(c['text'] for c in details['chunks']) == source['text']
                assert all(c['tokens'] <= 512 for c in details['chunks'])
                row = {**provenance('batch4_single_development_human_score'), 'split': 'development',
                       'task_id': 'asap2:23337', 'identity': identity, 'actual_corpus_size': 1,
                       'detector': specification, 'score': score, 'details': details,
                       'model_metadata': detector.model_metadata(), 'peak_process_rss_bytes': rss_bytes(),
                       'wall_clock_seconds': seconds, 'attacks': [], 'status': 'completed'}
                if key == 'radar' and source['sample_id'] == registration['development']['smoke_sample_ids'][0]:
                    prior = read_json(ROOT / amendment['failed_smoke']['path'])['partial_detector_details']
                    difference = score - prior['score']
                    if not math.isclose(score, prior['score'], rel_tol=1e-12, abs_tol=1e-12) or (score == .5) != (prior['score'] == .5):
                        raise ValueError('Metadata-only first-input repeat changed the retained score')
                    row['technical_repeat_comparison'] = {'prior_score': prior['score'], 'score_difference': difference, 'same_abstention': True, 'scope': 'Retained serialization-failure partial versus identical-input technical repeat, not output selection.'}
                row['record_sha256'] = sha_bytes(canonical(row))
                atomic_json(path, row)
                report['new_model_forwards_as_documents'] += 1
            rows.append(row)
            report['actual_corpus_size'] += 1
            print(key, mode, report['actual_corpus_size'], '/', len(sources), flush=True)
        report.update(status='completed', total_score_seconds=sum(r['wall_clock_seconds'] for r in rows),
                      document_seconds=[r['wall_clock_seconds'] for r in rows],
                      chunk_counts=[len(r['details']['chunks']) for r in rows],
                      peak_process_rss_bytes=rss_bytes(), records=[ref(AREA / 'development' / key / 'records' / (sha_bytes(s['sample_id'].encode()) + '.json')) for s in sources])
        report['technical_gate_passed'] = rss_bytes() <= 12 * 1024 ** 3 and report['total_score_seconds'] / len(rows) <= 15
        if not report['technical_gate_passed']:
            report['status'] = 'technical_gate_failed'
            raise RuntimeError('Fixed12GiB RSS or15s per-document technical gate failed; no score-based model choice')
    except BaseException as error:
        report.update(status='failed', error=safe_error(error), partial_detector_details=detector.last_details)
        raise
    finally:
        report.update(wall_clock_seconds=time.perf_counter() - started, network_guard=NETWORK,
                      peak_process_rss_bytes=rss_bytes())
        atomic_json(target, report, replace=True)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('radar', 'desklib', 'fast', 'hc3') or sys.argv[2] not in ('smoke', 'calibration'):
        raise SystemExit('Only registered detector-key and smoke/calibration modes are accepted; never test scoring.')
    main(sys.argv[1], sys.argv[2])
