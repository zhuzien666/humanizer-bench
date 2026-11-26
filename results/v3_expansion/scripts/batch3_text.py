"""Registered generation, immutable corpus freeze, and shared attacks only."""
import os
from pathlib import Path
import signal
import socket
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, canonical, jsonl, read_json, ref, sha_bytes, provenance
from batch3_runtime import ADDENDUM, BATCH, atomic_json, checkpoint, export_jsonl, load_checkpoint, status, verify_authorization, gemma_decode, stage_lock
from v2b_protocol import paragraph_parts, paragraph_seed

for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
    os.environ[name] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
sys.path.insert(0, str(ROOT))
from humanizer_bench.mlx_generation import MlxTaskGenerator


def forbid_network(*args, **kwargs):
    raise RuntimeError('Network is forbidden during Batch3 local inference')


socket.socket.connect = socket.socket.connect_ex = socket.create_connection = forbid_network


def interrupted(signum, frame):
    raise InterruptedError('Local process interrupted by signal ' + str(signum))


signal.signal(signal.SIGTERM, interrupted)


class BatchGenerator(MlxTaskGenerator):
    def __init__(self, model, role):
        super().__init__(model)
        self.role = role

    def _load(self):
        if self._model is not None:
            return
        identity = self.settings['model_id']
        if self.role in ('gemma', 'rewriter'):
            directory = OUT / 'models' / ('third_generator' if self.role == 'gemma' else 'strong_rewriter')
        else:
            directory = Path.home() / '.cache/huggingface/hub' / ('models--' + identity.replace('/', '--')) / 'snapshots' / self.settings['revision']
        try:
            self.settings['model_id'] = str(directory)
            super()._load()
        finally:
            self.settings['model_id'] = identity
        if self.role == 'gemma':
            if self._tokenizer.convert_tokens_to_ids('<end_of_turn>') != 107:
                raise ValueError('Frozen Gemma end-of-turn ID differs')
            self._tokenizer.add_eos_token('<end_of_turn>')
            if self._tokenizer.eos_token_ids != {1, 107}:
                raise ValueError('Gemma stop set must be exactly EOS1 and end-of-turn107')
            if sorted(self._tokenizer.all_special_ids) != [0, 1, 2, 3, 4, 106, 107]:
                raise ValueError('Gemma control-token vocabulary differs from registration')

    @staticmethod
    def messages(request):
        if 'rewrite_protocol' not in request:
            return MlxTaskGenerator.messages(request)
        rules = request['rewrite_protocol']
        return [{'role': 'system', 'content': rules['system_prompt']},
                {'role': 'user', 'content': rules['user_prefix'] + request['paragraph'] + rules['user_suffix']}]

    def __call__(self, request):
        output = super().__call__(request)
        if self.role == 'gemma':
            decoded = gemma_decode(output['details']['generated_token_ids'], self._tokenizer)
            output['text'] = decoded.pop('text')
            output['details']['gemma_native_stop_and_decode'] = {
                **decoded, 'stop_token_ids': sorted(self._tokenizer.eos_token_ids),
                'control_token_ids': sorted(self._tokenizer.all_special_ids),
                'scope': 'Native generation-time stopping and registered special-token decoding only. No prose cleanup.'}
        return output


def generated_payload(generate, request):
    output = generate(request)
    return {'output': output, 'output_sha256': sha_bytes(canonical(output)),
            'text_sha256': sha_bytes(output['text'].encode())}


def generation_identity(item):
    return {'stage': 'new_test_generation', 'generator_key': item['generator_key'],
            'request_id': item['request_id'], 'request': item['request'],
            'seed': item['request']['seed'], 'split': 'test'}


def smoke(registration):
    draft = read_json(OUT / 'registrations/v3_batch3_registration_v2.json')
    task = next(t for t in jsonl(OUT / 'corpora/tasks_v3.jsonl') if t['task_id'] == 'asap2:23337')
    request = {'task': task, 'model': draft['models']['gemma']['parameters'],
               'seed': registration['gemma_stop_validation']['seed']}
    generate = BatchGenerator(request['model'], 'gemma')
    identity = {'stage': 'gemma_stop_validation', 'split': 'development', 'seed': request['seed'], 'request': request}
    row = checkpoint(BATCH / 'gemma_stop_validation.json', identity,
                     lambda: generated_payload(generate, request), partial=lambda: generate.last_details)
    output = row['payload']['output']
    details = output['details']
    assert '<end_of_turn>' not in output['text']
    assert details['finish_reason'] == 'stop'
    assert len(details['generated_token_ids']) < request['model']['max_new_tokens']
    assert details['gemma_native_stop_and_decode']['stop_token_ids'] == [1, 107]
    status('gemma_stop_validation', 1, 1, terminal_token_id=details['generated_token_ids'][-1],
           generated_tokens=len(details['generated_token_ids']), literal_control_marker=False,
           natural_stop=True, seconds=details['wall_clock_seconds'])


def generate_tests(role):
    load_checkpoint(BATCH / 'gemma_stop_validation.json')
    requests = [r for r in jsonl(OUT / 'corpora/prospective_test_requests_v2.jsonl') if r['generator_key'] == role]
    generate = BatchGenerator(requests[0]['request']['model'], role)
    for index, item in enumerate(requests, 1):
        checkpoint(OUT / 'generations/checkpoints' / role / (item['request_id'] + '.json'),
                   generation_identity(item), lambda item=item: generated_payload(generate, item['request']),
                   partial=lambda: generate.last_details)
        status('generation_' + role, index, len(requests))


def freeze_originals():
    requests = jsonl(OUT / 'corpora/prospective_test_requests_v2.jsonl')
    originals, generated = [], []
    for item in requests:
        path = OUT / 'generations/checkpoints' / item['generator_key'] / (item['request_id'] + '.json')
        row = load_checkpoint(path, generation_identity(item))
        generated.append(row)
        payload = row['payload']
        originals.append({'source_request_id': item['request_id'], 'generator_key': item['generator_key'],
                          'task_id': item['request']['task']['task_id'], 'generation_seed': item['request']['seed'],
                          'split': 'test', 'origin': 'new_generation', 'source_archive': ref(path),
                          'output_sha256': payload['output_sha256'], 'text_sha256': payload['text_sha256'],
                          'text': payload['output']['text']})
    archive_by_generator = {g: {r['request_id']: r for r in jsonl(ROOT / f'results/asap2-text_{g}_generation-main-v1.generations.jsonl')}
                            for g in ('qwen', 'mistral')}
    for item in jsonl(OUT / 'corpora/historical_ai_reuse60.jsonl'):
        row = archive_by_generator[item['generator_key']][item['request_id']]
        text = row['output']['text']
        assert row['output_sha256'] == item['output_sha256'] == sha_bytes(canonical(row['output']))
        assert sha_bytes(text.encode()) == item['text_sha256']
        originals.append({'source_request_id': item['request_id'], 'generator_key': item['generator_key'],
                          'task_id': item['task_id'], 'generation_seed': item['seed'], 'split': 'test',
                          'origin': 'historical_reuse', 'output_sha256': item['output_sha256'],
                          'source_archive': ref(ROOT / f'results/asap2-text_{item["generator_key"]}_generation-main-v1.generations.jsonl'),
                          'text_sha256': item['text_sha256'], 'text': text})
    assert len(generated) == 300 and len(originals) == 360
    assert len({r['source_request_id'] for r in originals}) == 360
    originals.sort(key=lambda r: (r['task_id'], r['generator_key'], r['generation_seed']))
    export_jsonl(OUT / 'generations/new_test_generations300.jsonl', generated)
    corpus_path = OUT / 'corpora/test_ai_originals360_v2.jsonl'
    export_jsonl(corpus_path, originals)
    entries = [{k: r[k] for k in ('source_request_id', 'generator_key', 'task_id', 'generation_seed', 'text_sha256', 'origin')} for r in originals]
    manifest_path = OUT / 'corpora/test_ai_originals360_v2_manifest.json'
    if manifest_path.exists():
        existing = read_json(manifest_path)
        assert existing['originals'] == entries and existing['corpus'] == ref(corpus_path)
    else:
        atomic_json(manifest_path, {**provenance('batch3_test_originals_frozen_before_any_main_rewriting'),
                    'split': 'test', 'actual_corpus_size': 360, 'new_generation_n': 300, 'historical_reuse_n': 60,
                    'registration': ref(ADDENDUM), 'corpus': ref(corpus_path),
                    'new_generation_archive': ref(OUT / 'generations/new_test_generations300.jsonl'),
                    'detectors': [], 'attacks': [], 'originals': entries})
    status('originals_frozen', 360, 360, corpus_sha256=ref(corpus_path)['sha256'])


def frozen_originals():
    path = OUT / 'corpora/test_ai_originals360_v2.jsonl'
    manifest = read_json(OUT / 'corpora/test_ai_originals360_v2_manifest.json')
    if ref(path) != manifest['corpus']:
        raise ValueError('Frozen originals changed')
    rows = jsonl(path)
    if len(rows) != 360 or any(sha_bytes(r['text'].encode()) != r['text_sha256'] for r in rows):
        raise ValueError('Original count/text hash mismatch')
    return rows


def rewrite_identity(source, condition):
    return {'stage': 'shared_test_rewrite', 'condition': condition, 'source_request_id': source['source_request_id'],
            'input_text_sha256': source['text_sha256'], 'task_id': source['task_id'],
            'generator_key': source['generator_key'], 'split': 'test', 'seed': 0}


def merge_all():
    from humanizer_bench.attacks.sentence_merge import SentenceMergeAttack
    rows = []
    for index, source in enumerate(frozen_originals(), 1):
        def action():
            text = SentenceMergeAttack(rate=1.0, seed=0).transform(source['text'])
            return {'text': text, 'text_sha256': sha_bytes(text.encode()), 'rate': 1.0, 'seed': 0}
        row = checkpoint(OUT / 'rewrites/sentence_merge' / (source['source_request_id'] + '.json'),
                         rewrite_identity(source, 'sentence_merge'), action)
        rows.append(row)
        status('sentence_merge', index, 360)
    export_jsonl(OUT / 'rewrites/sentence_merge360.jsonl', rows)


def rewrite_all():
    draft = read_json(OUT / 'registrations/v3_batch3_registration_v2.json')
    settings = draft['conditions']['instruct_paraphrase_v2b']
    model, protocol = settings['model'], settings['protocol']
    generate = BatchGenerator(model, 'rewriter')
    rows = []
    for index, source in enumerate(frozen_originals(), 1):
        source_id = source['source_request_id']
        parts = paragraph_parts(source['text'])
        for part in parts:
            if part['action'] == 'rewrite':
                part['seed'] = paragraph_seed(source_id, part['part_index'])
        schedule_path = BATCH / 'paragraph_schedules' / (source_id + '.json')
        schedule = {'source_request_id': source_id, 'input_text_sha256': source['text_sha256'], 'parts': parts}
        if schedule_path.exists():
            assert read_json(schedule_path) == schedule
        else:
            atomic_json(schedule_path, schedule)

        def action():
            pieces, calls = [], []
            for part in parts:
                if part['action'] == 'preserve':
                    pieces.append(part['text'])
                    continue
                request = {'paragraph': part['text'], 'model': model, 'seed': part['seed'], 'rewrite_protocol': protocol}
                identity = {'stage': 'v2b_paragraph', 'source_request_id': source_id, 'part_index': part['part_index'],
                            'input_text_sha256': source['text_sha256'], 'request': request, 'seed': part['seed'], 'split': 'test'}
                path = OUT / 'rewrites/v2b_paragraphs' / source_id / f'{part["part_index"]:04d}.json'
                call = checkpoint(path, identity, lambda request=request: generated_payload(generate, request),
                                  partial=lambda: generate.last_details)
                pieces.append(call['payload']['output']['text'])
                calls.append(ref(path))
            text = ''.join(pieces)
            return {'text': text, 'text_sha256': sha_bytes(text.encode()), 'paragraph_calls': len(calls),
                    'paragraph_checkpoints': calls, 'paragraph_schedule': ref(schedule_path),
                    'no_postprocessing': True, 'preserve_only': not calls}

        row = checkpoint(OUT / 'rewrites/v2b' / (source_id + '.json'), rewrite_identity(source, 'instruct_paraphrase_v2b'),
                         action, partial=lambda: generate.last_details)
        rows.append(row)
        status('instruct_paraphrase_v2b', index, 360)
    export_jsonl(OUT / 'rewrites/v2b360.jsonl', rows)


def main():
    registration = verify_authorization()
    mode = sys.argv[1]
    if mode == 'smoke':
        smoke(registration)
    elif mode == 'generate':
        generate_tests(sys.argv[2])
    elif mode == 'freeze':
        freeze_originals()
    elif mode == 'merge':
        merge_all()
    elif mode == 'rewrite':
        rewrite_all()
    else:
        raise ValueError('Unknown Batch3 text stage')


if __name__ == '__main__':
    with stage_lock():
        main()
