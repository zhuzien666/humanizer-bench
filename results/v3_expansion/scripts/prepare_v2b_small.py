"""Freeze unused development inputs and paragraph calls before any inference."""
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, canonical, jsonl, provenance, read_json, ref, sha_bytes, write_json, write_jsonl
from v2b_protocol import SYSTEM_PROMPT, PREFIX, SUFFIX, paragraph_parts, paragraph_seed, select_test_requests

os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'


def main():
    from transformers import AutoTokenizer
    directory = OUT / 'pilot_v2b'
    directory.mkdir(exist_ok=True)
    settings = read_json(OUT / 'preflight/settings.json')
    model = {k: settings['rewriter_v2'][k] for k in
             ('model_id', 'revision', 'temperature', 'top_p', 'max_input_tokens', 'max_new_tokens')}
    model.update(temperature=0.7, top_p=0.9, max_new_tokens=1024)
    protocol = {'system_prompt': SYSTEM_PROMPT, 'user_prefix': PREFIX, 'user_suffix': SUFFIX,
                'segmentation': 'Natural paragraphs separated by >=2 line breaks, permitting blank-line spaces and CRLF. Exact delimiters preserved. Single newlines remain inside a paragraph.',
                'structural_passthrough': 'Only blank delimiters, Markdown title lines, Dear ... , salutations, Sincerely/Yours sincerely/Respectfully, and bracketed placeholder-only blocks are preserved. No short-prose/quality-based skipping.',
                'context': 'Exactly one prose paragraph per fresh call; no full-essay context or cross-call cache.',
                'reconstruction': 'Concatenate exact raw model output for each prose paragraph and exact untouched structural spans in original order. No stripping, cleanup, repair, or quality selection.',
                'seed_rule': 'uint32 big-endian first4 bytes SHA256(UTF8("v2b"+NUL+source_request_id+NUL+decimal part_index)); includes delimiter/scaffolding indices.',
                'chat_template_options': {'tokenize': False, 'add_generation_prompt': True, 'enable_thinking': False},
                'num_return_sequences': 1, 'retry': False, 'draft_model': None, 'prompt_cache': None,
                'max_kv_size': None, 'kv_bits': None, 'prefill_step_size': 2048}
    previous = jsonl(OUT / 'pilot/inputs3.jsonl')
    consumed = {r['source_request_id'] for r in previous}
    inputs = []
    for generator, seeds in (('qwen', (2, 3)), ('mistral', (1,))):
        archive = ROOT / f'results/asap2-text_{generator}_generation-pilot-v1.generations.jsonl'
        rows = jsonl(archive)
        for seed in seeds:
            row = next(r for r in rows if r['request']['seed'] == seed)
            if row['status'] != 'completed' or row['request_id'] in consumed:
                raise ValueError('Pilot must use three unconsumed successful development originals')
            text = row['output']['text']
            inputs.append({'pilot_id': f'{generator}_dev_seed{seed}', 'generation_seed': seed,
                           'source_generator': generator, 'source_model': row['request']['model'],
                           'source_archive': ref(archive), 'source_request_id': row['request_id'],
                           'split': 'development', 'task_id': row['request']['task']['task_id'],
                           'text': text, 'text_sha256': sha_bytes(text.encode())})
    if len(inputs) != 3 or any(r['task_id'] != 'asap2:23337' for r in inputs):
        raise ValueError('Wrong development cohort')
    write_jsonl(directory / 'inputs3.jsonl', inputs)
    tokenizer = AutoTokenizer.from_pretrained(OUT / 'models/strong_rewriter', local_files_only=True, trust_remote_code=False)
    schedule = {}
    for source in inputs:
        parts = paragraph_parts(source['text'])
        if ''.join(p['text'] for p in parts) != source['text']:
            raise ValueError('Paragraph segmentation lost text')
        for part in parts:
            if part['action'] == 'rewrite':
                part['seed'] = paragraph_seed(source['source_request_id'], part['part_index'])
                messages = [{'role': 'system', 'content': SYSTEM_PROMPT},
                            {'role': 'user', 'content': PREFIX + part['text'] + SUFFIX}]
                prompt = tokenizer.apply_chat_template(messages, **protocol['chat_template_options'])
                part['prompt_token_count'] = len(tokenizer.encode(prompt, add_special_tokens=False))
                if part['prompt_token_count'] > model['max_input_tokens']:
                    raise ValueError('Paragraph input would truncate')
        schedule[source['pilot_id']] = parts
    write_json(directory / 'paragraph_schedule.json', schedule)
    common_files = [OUT / 'scripts' / name for name in
                    ('expansion_common.py', 'v2b_protocol.py', 'prepare_v2b_small.py', 'run_v2b_small.py',
                     'pilot_quality.py', 'pilot_quality_compat.py', 'test_v2b_protocol.py')]
    common_files += [ROOT / 'humanizer_bench' / name for name in ('mlx_generation.py', '_deps.py')]
    assets = read_json(OUT / 'preflight/download_manifest.json')['models']
    frozen_assets = [f for asset in assets if asset['role'] != 'third_generator' for f in asset['files']]
    registration = {**provenance('v2b_unused_development_paragraph_pilot_registration'),
                    'status': 'frozen_before_inference', 'small_trial_authorized': True,
                    'full_batch_authorized': False, 'authorized_new_essay_rewrites': 3,
                    'authorized_prose_paragraph_calls': sum(p['action'] == 'rewrite' for v in schedule.values() for p in v),
                    'split': 'development', 'task_id': 'asap2:23337', 'model': model,
                    'rewrite_protocol': protocol, 'quality': settings['quality'],
                    'gate': 'All3 essays technically complete; token_dissimilarity>=0.15, word_count_ratio in[0.8,1.2], not unchanged or format-only. Semantic cosine and deltaPPL are descriptive, not gates or fidelity certification.',
                    'selection': 'Unconsumed archived Qwen seeds2,3 and Mistral seed1, fixed before new outputs. No detector-score reads.',
                    'failure_policy': 'Stop on first technical generation failure, preserve every partial call; no automatic retry, output repair, resampling or prompt retuning.',
                    'frozen_files': [ref(p) for p in common_files + [directory / 'inputs3.jsonl', directory / 'paragraph_schedule.json']] + frozen_assets,
                    'preservation_baseline': ref(OUT / 'verification/v2b_preexisting_files.json')}
    write_json(OUT / 'registrations/pilot_v2b_registration.json', registration)
    task = next(t for t in jsonl(OUT / 'corpora/tasks_v3.jsonl') if t['task_id'] == 'asap2:23337')
    gemma = settings['models']['gemma']['parameters']
    request = {'task': task, 'model': gemma, 'seed': 8000}
    write_json(OUT / 'gemma_smoke/request.json', request)
    expected = next(s for s in read_json(OUT / 'preflight/model_catalog.json')['candidates'] if s['role'] == 'third_generator')
    smoke = {**provenance('single_development_gemma_smoke_registration'), 'status': 'frozen_before_inference',
             'small_trial_authorized': True, 'full_batch_authorized': False,
             'authorized_generations': 1, 'task_id': 'asap2:23337', 'split': 'development',
             'seed': 8000, 'model': gemma, 'expected_weight_sha256': next(f['lfs_sha256'] for f in expected['files'] if f['filename'] == 'model.safetensors'),
             'frozen_files': [ref(p) for p in common_files + [OUT / 'gemma_smoke/request.json', OUT / 'corpora/tasks_v3.jsonl']] +
                             [f for a in assets if a['role'] == 'third_generator' for f in a['files']],
             'exclusion': 'Smoke is development-only and excluded from all300 planned test generations. Exactly one request; no quality-based retry.',
             'memory_scope': 'MLX peak allocated memory in decimal GB on unified memory; not separate physical VRAM or whole-system memory.'}
    write_json(OUT / 'registrations/gemma_smoke_registration.json', smoke)
    requests = select_test_requests(jsonl(OUT / 'corpora/prospective_generation_requests.jsonl'))
    if len(requests) != 300:
        raise ValueError('Streamlined request count must be300')
    write_jsonl(OUT / 'corpora/prospective_test_requests_v2.jsonl', requests)
    historical = jsonl(OUT / 'corpora/historical_ai_reuse60.jsonl')
    population = [{'generator_key': r['generator_key'], 'request_id': r['request_id'], 'task_id': r['request']['task']['task_id']} for r in requests]
    population += [{k: r[k] for k in ('generator_key', 'request_id', 'task_id')} for r in historical]
    rank = lambda r: sha_bytes(('blind-review-v3\0' + '0\0' + r['request_id']).encode())
    write_json(OUT / 'corpora/blind_review_selection20_v2.json', {
        'selection_rule': 'First20 by SHA256(blind-review-v3,NUL,seed0,NUL,source_request_id); fixed360-test-AI population before outputs or scores.',
        'n': 20, 'population_n': len(population), 'cases': sorted(population, key=rank)[:20],
        'scope': 'Future independent human ratings; no ratings fabricated. Hide detector scores and model/condition identities for review.'})
    print('Frozen3 essays,', registration['authorized_prose_paragraph_calls'], 'paragraph calls; one Gemma smoke;300 test requests prepared but NOT run.')


if __name__ == '__main__':
    main()
