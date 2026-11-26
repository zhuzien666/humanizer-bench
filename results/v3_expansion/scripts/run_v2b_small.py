"""Only three preregistered paragraph rewrites, their audit, or one Gemma smoke."""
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
    raise RuntimeError('Registered small trials are local only')


socket.socket.connect = reject_network
socket.socket.connect_ex = reject_network
socket.create_connection = reject_network


class LocalGenerator(MlxTaskGenerator):
    def __init__(self, model, role):
        super().__init__(model)
        self.role = role

    def _load(self):
        if self._model is not None:
            return
        identity = self.settings['model_id']
        try:
            self.settings['model_id'] = f'results/v3_expansion/models/{self.role}'
            super()._load()
        finally:
            self.settings['model_id'] = identity

    @staticmethod
    def messages(request):
        if 'rewrite_protocol' not in request:
            return MlxTaskGenerator.messages(request)
        protocol = request['rewrite_protocol']
        return [{'role': 'system', 'content': protocol['system_prompt']},
                {'role': 'user', 'content': protocol['user_prefix'] + request['paragraph'] + protocol['user_suffix']}]


def verify(path):
    registration = read_json(path)
    for item in registration['frozen_files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Frozen binding differs: ' + item['path'])
    return registration


def append(stream, row):
    stream.write(canonical(row) + b'\n')
    stream.flush()


def rewrite_three(report, registration):
    directory = OUT / 'pilot_v2b'
    sources = jsonl(directory / 'inputs3.jsonl')
    schedule = read_json(directory / 'paragraph_schedule.json')
    model = registration['model']
    generate = LocalGenerator(model, 'strong_rewriter')
    with (directory / 'rewrites3.jsonl').open('xb') as essays, (directory / 'paragraph_calls.jsonl').open('xb') as calls:
        for source in sources:
            started = time.perf_counter()
            row = {'pilot_id': source['pilot_id'], 'request': {'input': source, 'model': model},
                   'input_text_sha256': source['text_sha256'], 'status': 'running'}
            pieces, details = [], []
            try:
                for part in schedule[source['pilot_id']]:
                    if part['action'] == 'preserve':
                        pieces.append(part['text'])
                        continue
                    request = {'paragraph': part['text'], 'model': model, 'seed': part['seed'],
                               'rewrite_protocol': registration['rewrite_protocol']}
                    call = {'pilot_id': source['pilot_id'], 'part_index': part['part_index'],
                            'request': request, 'request_sha256': sha_bytes(canonical(request)), 'status': 'running'}
                    try:
                        output = generate(request)
                        call.update(status='completed', output=output, output_sha256=sha_bytes(canonical(output)))
                        pieces.append(output['text'])
                        details.append(output['details'])
                        print(source['pilot_id'], 'part', part['part_index'], 'completed', flush=True)
                    except BaseException as error:
                        call.update(status='failed', error=safe_error(error), partial_output=generate.last_details)
                        raise
                    finally:
                        append(calls, call)
                text = ''.join(pieces)
                output = {'text': text, 'details': {'paragraph_calls': len(details),
                          'generated_tokens': sum(len(d['generated_token_ids']) for d in details),
                          'peak_mlx_memory_gb': max(d['peak_memory_gb'] for d in details),
                          'call_wall_clock_seconds': sum(d['wall_clock_seconds'] for d in details)}}
                row.update(status='completed', output=output, output_sha256=sha_bytes(canonical(output)),
                           text_sha256=sha_bytes(text.encode()))
                report['actual_corpus_size'] += 1
            except BaseException as error:
                row.update(status='failed', error=safe_error(error), completed_raw_parts=pieces)
                raise
            finally:
                row['wall_clock_seconds'] = time.perf_counter() - started
                append(essays, row)
    report['archive'] = ref(directory / 'rewrites3.jsonl')
    report['paragraph_archive'] = ref(directory / 'paragraph_calls.jsonl')


def audit_three(report, registration):
    import torch
    from transformers import AutoTokenizer, AutoModel, AutoModelForCausalLM
    from pilot_quality import edit_metrics, perplexity, text_surface
    from pilot_quality_compat import embedding, bert_input_ids
    torch.set_num_threads(4)
    directory = OUT / 'pilot_v2b'
    records = jsonl(directory / 'rewrites3.jsonl')
    if len(records) != 3 or any(r['status'] != 'completed' for r in records):
        raise ValueError('Audit all three completed essays, never a selected subset')
    settings = registration['quality']
    sem_dir, flu_dir = OUT / 'models/semantic_encoder', OUT / 'models/fluency_reference'
    sem_tok = AutoTokenizer.from_pretrained(sem_dir, local_files_only=True, trust_remote_code=False)
    fixture = 'An API compatibility fixture.'
    if bert_input_ids(sem_tok.encode(fixture, add_special_tokens=False), sem_tok) != sem_tok.encode(fixture, add_special_tokens=True):
        raise ValueError('Explicit BERT packaging differs from native special tokens')
    sem_model = AutoModel.from_pretrained(sem_dir, local_files_only=True, trust_remote_code=False,
                                         use_safetensors=True, dtype=torch.float32).eval().to('cpu')
    flu_tok = AutoTokenizer.from_pretrained(flu_dir, local_files_only=True, trust_remote_code=False)
    flu_model = AutoModelForCausalLM.from_pretrained(flu_dir, local_files_only=True, trust_remote_code=False,
                                                   use_safetensors=True, dtype=torch.float32).eval().to('cpu')
    results = []
    with (directory / 'quality3.jsonl').open('xb') as stream:
        for row in records:
            started = time.perf_counter()
            before, after = row['request']['input']['text'], row['output']['text']
            va, da = embedding(before, sem_tok, sem_model, torch, settings['semantic'])
            vb, db = embedding(after, sem_tok, sem_model, torch, settings['semantic'])
            pa = perplexity(before, flu_tok, flu_model, torch, settings['fluency'])
            pb = perplexity(after, flu_tok, flu_model, torch, settings['fluency'])
            item = {'pilot_id': row['pilot_id'], 'input_text_sha256': row['input_text_sha256'],
                    'text_sha256': row['text_sha256'], 'edit': edit_metrics(before, after),
                    'semantic': {'cosine': max(-1., min(1., float(torch.dot(va, vb).item()))), 'before': da, 'after': db},
                    'fluency': {'before': pa, 'after': pb, 'delta_ppl': pb['ppl'] - pa['ppl'],
                                'delta_nll': pb['mean_nll'] - pa['mean_nll']},
                    'surface': {'before': text_surface(before), 'after': text_surface(after)},
                    'wall_clock_seconds': time.perf_counter() - started}
            append(stream, item)
            results.append(item)
            report['actual_corpus_size'] += 1
            print(row['pilot_id'], item['edit'], 'cosine', item['semantic']['cosine'], flush=True)
    report.update(archive=ref(directory / 'quality3.jsonl'), rewrite_archive=ref(directory / 'rewrites3.jsonl'),
                  engineering_gate_passed=all(r['edit']['effective_edit'] for r in results),
                  effective_edits=sum(r['edit']['effective_edit'] for r in results))


def smoke_one(report, registration):
    receipt = read_json(OUT / 'gemma_smoke/download_receipt.json')
    if receipt['status'] != 'completed':
        raise ValueError('Pinned Gemma download must complete first')
    for item in receipt['files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Gemma downloaded asset differs')
    if receipt['files'][0]['sha256'] != registration['expected_weight_sha256']:
        raise ValueError('Gemma weight is not the registered revision')
    request = read_json(OUT / 'gemma_smoke/request.json')
    generate = LocalGenerator(request['model'], 'third_generator')
    row = {'request': request, 'request_id': sha_bytes(canonical(request)), 'status': 'running'}
    started = time.perf_counter()
    try:
        output = generate(request)
        row.update(status='completed', output=output, output_sha256=sha_bytes(canonical(output)),
                   text_sha256=sha_bytes(output['text'].encode()))
        report.update(actual_corpus_size=1, generation_tps=output['details']['generation_tps'],
                      peak_mlx_memory_gb=output['details']['peak_memory_gb'],
                      generated_tokens=len(output['details']['generated_token_ids']),
                      single_essay_seconds=output['details']['wall_clock_seconds'],
                      download_receipt=ref(OUT / 'gemma_smoke/download_receipt.json'))
    except BaseException as error:
        row.update(status='failed', error=safe_error(error), partial_output=generate.last_details)
        raise
    finally:
        row['wall_clock_seconds'] = time.perf_counter() - started
        write_json(OUT / 'gemma_smoke/generation.json', row)
    report['archive'] = ref(OUT / 'gemma_smoke/generation.json')


def main(mode):
    paths = {'rewrite': ('pilot_v2b', 'registrations/pilot_v2b_registration.json', rewrite_three),
             'quality': ('pilot_v2b', 'registrations/pilot_v2b_registration.json', audit_three),
             'smoke': ('gemma_smoke', 'registrations/gemma_smoke_registration.json', smoke_one)}
    directory, registration_name, action = paths[mode]
    started = time.perf_counter()
    path = OUT / registration_name
    registration = verify(path)
    if not registration['small_trial_authorized']:
        raise ValueError('Small trial is not authorized')
    target = OUT / directory / f'{mode}_summary.json'
    report = {**provenance('registered_v2b_small_' + mode), 'status': 'running', 'split': 'development',
              'task_id': 'asap2:23337', 'actual_corpus_size': 0, 'registration': ref(path),
              'model': registration['model'], 'quality': registration.get('quality'),
              'detectors': [], 'attacks': ['instruct_paraphrase_v2b'] if mode != 'smoke' else [],
              'output_policy': 'Raw outputs and failures retained; no postprocessing, retries, filtering or test scoring.'}
    write_json(target, report)  # Exclusive, also the single-use run marker.
    try:
        action(report, registration)
        report['status'] = 'completed'
    except BaseException as error:
        report.update(status='failed', error=safe_error(error))
        raise
    finally:
        report.update(network_guard=NETWORK, wall_clock_seconds=time.perf_counter() - started)
        write_json(target, report, exclusive=False)


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in ('rewrite', 'quality', 'smoke'):
        raise SystemExit('Choose only rewrite, quality, or smoke; there is no full-batch mode.')
    main(sys.argv[1])
