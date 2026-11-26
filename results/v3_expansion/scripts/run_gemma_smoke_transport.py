"""Same frozen single Gemma request after a download-transport-only amendment."""
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_v2b_small import LocalGenerator, NETWORK, verify
from expansion_common import OUT, provenance, read_json, ref, safe_error, sha_bytes, canonical, write_json


def main():
    started = time.perf_counter()
    original = verify(OUT / 'registrations/gemma_smoke_registration.json')
    amendment_path = OUT / 'registrations/gemma_smoke_transport_amendment.json'
    verify(amendment_path)
    receipt_path = OUT / 'gemma_smoke/download_receipt_parallel.json'
    receipt = read_json(receipt_path)
    if receipt['status'] != 'completed' or receipt['files'][0]['sha256'] != original['expected_weight_sha256']:
        raise ValueError('Approved revision weight must be fully verified before smoke')
    request = read_json(OUT / 'gemma_smoke/request.json')
    summary = OUT / 'gemma_smoke/smoke_summary.json'
    report = {**provenance('registered_single_gemma_smoke_after_transport_amendment'),
              'status': 'running', 'task_id': 'asap2:23337', 'split': 'development',
              'seed': request['seed'], 'model': request['model'], 'actual_corpus_size': 0,
              'detectors': [], 'attacks': [], 'registration': ref(OUT / 'registrations/gemma_smoke_registration.json'),
              'transport_amendment': ref(amendment_path), 'download_receipt': ref(receipt_path),
              'memory_scope': original['memory_scope'], 'output_policy': 'One original frozen request. No retry or quality-based selection.'}
    write_json(summary, report)
    generate = LocalGenerator(request['model'], 'third_generator')
    row = {'request': request, 'request_id': sha_bytes(canonical(request)), 'status': 'running'}
    try:
        output = generate(request)
        row.update(status='completed', output=output, output_sha256=sha_bytes(canonical(output)),
                   text_sha256=sha_bytes(output['text'].encode()))
        d = output['details']
        report.update(status='completed', actual_corpus_size=1, generation_tps=d['generation_tps'],
                      peak_mlx_memory_gb=d['peak_memory_gb'], generated_tokens=len(d['generated_token_ids']),
                      input_tokens=d['input_tokens'], single_essay_seconds=d['wall_clock_seconds'])
    except BaseException as error:
        row.update(status='failed', error=safe_error(error), partial_output=generate.last_details)
        report.update(status='failed', error=safe_error(error))
        raise
    finally:
        row['wall_clock_seconds'] = time.perf_counter() - started
        write_json(OUT / 'gemma_smoke/generation.json', row)
        report.update(archive=ref(OUT / 'gemma_smoke/generation.json'), network_guard=NETWORK,
                      wall_clock_seconds=time.perf_counter() - started)
        write_json(summary, report, exclusive=False)


if __name__ == '__main__':
    main()
