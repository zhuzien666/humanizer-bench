"""The ONLY authorized new rewrite run: three frozen development essays, once."""
import os
from pathlib import Path
import socket
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, canonical, jsonl, provenance, read_json, ref, safe_error, sha, sha_bytes, write_json

for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
    os.environ[name] = '1'
sys.path.insert(0, str(ROOT))
from humanizer_bench.mlx_generation import MlxTaskGenerator

NETWORK = {'python_socket_attempts': 0}


def reject_network(*args, **kwargs):
    NETWORK['python_socket_attempts'] += 1
    raise RuntimeError('Network forbidden during the registered local pilot')


socket.socket.connect = reject_network
socket.socket.connect_ex = reject_network
socket.create_connection = reject_network


class LocalRewriteGenerator(MlxTaskGenerator):
    """Reuse the existing checked EOS/token stream with a rewrite message."""
    def _load(self):
        if self._model is not None:
            return
        identity = self.settings['model_id']
        try:
            self.settings['model_id'] = 'results/v3_expansion/models/strong_rewriter'
            super()._load()
        finally:
            self.settings['model_id'] = identity

    @staticmethod
    def messages(request):
        rules = request['rewrite_protocol']
        return [{'role': 'system', 'content': rules['system_prompt']},
                {'role': 'user', 'content': rules['user_prefix'] + request['input']['text'] + rules['user_suffix']}]


def verify_registration():
    path = OUT / 'registrations/pilot3_registration.json'
    registration = read_json(path)
    if registration['authorized_new_rewrites'] != 3 or registration['split'] != 'development' or registration['task_id'] != 'asap2:23337':
        raise ValueError('Only the three registered development rewrites are authorized')
    for item in registration['frozen_files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Registered file differs: ' + item['path'])
    inputs = jsonl(OUT / 'pilot/inputs3.jsonl')
    if len(inputs) != 3 or any(r['task_id'] != 'asap2:23337' or r['split'] != 'development' for r in inputs):
        raise ValueError('Pilot input task/count differs')
    return registration, inputs


def main():
    clock = time.perf_counter()
    registration, inputs = verify_registration()
    marker = OUT / 'pilot/rewrite_run_started.json'
    write_json(marker, {'registration': ref(OUT / 'registrations/pilot3_registration.json'),
                        'scope': 'One-shot marker. Never retry or rerun a consumed pilot, even after a failure.'})
    rewrite = read_json(OUT / 'preflight/settings.json')['rewriter_v2']
    model = {k: rewrite[k] for k in ('model_id', 'revision', 'temperature', 'top_p', 'max_input_tokens', 'max_new_tokens')}
    generate = LocalRewriteGenerator(model)
    report = {**provenance('registered_development_rewrite_pilot3'), 'status': 'running',
              'source_registration': ref(OUT / 'registrations/pilot3_registration.json'),
              'actual_corpus_size': 0, 'expected_corpus_size': 3, 'task_id': 'asap2:23337', 'split': 'development',
              'model': model, 'rewrite_protocol': rewrite, 'detectors': [], 'attacks': ['instruct_paraphrase_v2'],
              'threshold': None, 'output_policy': 'Raw outputs/partial failures retained; no cleanup, repair, quality filtering or retries.'}
    summary = OUT / 'pilot/rewrite_run.json'
    archive = OUT / 'pilot/rewrites3.jsonl'
    write_json(summary, report)
    try:
        with archive.open('xb') as stream:
            for source in inputs:
                request = {'input': source, 'model': model, 'seed': rewrite['seed'], 'rewrite_protocol': rewrite}
                record = {'pilot_id': source['pilot_id'], 'request': request, 'request_sha256': sha_bytes(canonical(request)),
                          'input_text_sha256': source['text_sha256'], 'status': 'running'}
                started = time.perf_counter()
                try:
                    output = generate(request)
                    record.update(status='completed', output=output, output_sha256=sha_bytes(canonical(output)),
                                  text_sha256=sha_bytes(output['text'].encode()))
                    report['actual_corpus_size'] += 1
                    print(source['pilot_id'], 'completed', len(output['details']['generated_token_ids']), 'tokens', flush=True)
                except BaseException as error:
                    record.update(status='failed', error=safe_error(error), partial_output=generate.last_details)
                    raise
                finally:
                    record['wall_clock_seconds'] = time.perf_counter() - started
                    stream.write(canonical(record) + b'\n')
                    stream.flush()
        report['status'] = 'completed'
    except BaseException as error:
        report.update(status='failed', error=safe_error(error))
        raise
    finally:
        if archive.exists():
            report['archive'] = ref(archive)
        report['network_guard'] = NETWORK
        report['wall_clock_seconds'] = time.perf_counter() - clock
        write_json(summary, report, exclusive=False)


if __name__ == '__main__':
    main()
