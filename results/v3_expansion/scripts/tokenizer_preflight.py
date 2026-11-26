"""Check all task/message budgets without any model forward pass."""
import os
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, jsonl, provenance, read_json, ref, sha, write_json
for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
    os.environ[name] = '1'
sys.path.insert(0, str(ROOT))
from humanizer_bench.mlx_generation import MlxTaskGenerator


def cached_directory(model):
    return Path.home() / '.cache/huggingface/hub' / ('models--' + model['model_id'].replace('/', '--')) / 'snapshots' / model['revision']


def main():
    clock = time.perf_counter()
    from transformers import AutoTokenizer
    settings = read_json(OUT / 'preflight/settings.json')
    tasks = jsonl(OUT / 'corpora/tasks_v3.jsonl')
    generation_budgets, cache_assets = [], {}
    for key, spec in settings['models'].items():
        model = spec['parameters']
        directory = OUT / 'models/third_generator' if key == 'gemma' else cached_directory(model)
        tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True, trust_remote_code=False)
        config = read_json(directory / 'config.json')
        context = config['max_position_embeddings']
        for task in tasks:
            messages = MlxTaskGenerator.messages({'task': task})
            prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
            ids = tokenizer.encode(prompt, add_special_tokens=False, truncation=False)
            if len(ids) > model['max_input_tokens'] or len(ids) + model['max_new_tokens'] > context:
                raise ValueError('Generation context budget failed: ' + key + '/' + task['task_id'])
            generation_budgets.append({'generator': key, 'task_id': task['task_id'], 'input_tokens': len(ids),
                'reserved_output_tokens': model['max_new_tokens'], 'native_context_tokens': context,
                'input_truncation': False, 'tokenizer_revision': model['revision']})
        if key != 'gemma':
            cache_assets[key] = {'model_id': model['model_id'], 'revision': model['revision'],
                'location': 'Existing HuggingFace cache, read only',
                'files': [{'filename': p.relative_to(directory).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)}
                          for p in sorted(directory.rglob('*')) if p.is_file()]}
    rewrite = settings['rewriter_v2']
    tokenizer = AutoTokenizer.from_pretrained(OUT / 'models/strong_rewriter', local_files_only=True, trust_remote_code=False)
    pilot_budgets = []
    for source in jsonl(OUT / 'pilot/inputs3.jsonl'):
        messages = [{'role': 'system', 'content': rewrite['system_prompt']},
                    {'role': 'user', 'content': rewrite['user_prefix'] + source['text'] + rewrite['user_suffix']}]
        prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        ids = tokenizer.encode(prompt, add_special_tokens=False, truncation=False)
        if len(ids) > rewrite['max_input_tokens']:
            raise ValueError('Rewrite input exceeds registered budget')
        pilot_budgets.append({'pilot_id': source['pilot_id'], 'input_tokens': len(ids),
                              'max_input_tokens': rewrite['max_input_tokens'], 'truncation': False,
                              'source_model_family': source['source_generator'], 'rewriter_family': rewrite['family']})
    write_json(OUT / 'preflight/cached_generation_assets.json', cache_assets)
    write_json(OUT / 'preflight/tokenizer_preflight.json', {**provenance('source_and_chat_template_tokenizer_preflight'),
        'status': 'passed', 'actual_corpus_size': 3, 'generation_message_budgets': generation_budgets,
        'pilot_rewrite_budgets': pilot_budgets, 'cached_assets': ref(OUT / 'preflight/cached_generation_assets.json'),
        'models': settings['models'], 'detectors': [], 'model_forward_passes': 0,
        'scope': 'Tokenizers only, all nine generator/task prompts and three development rewrite messages; no new test output or detector score read.',
        'wall_clock_seconds': time.perf_counter() - clock})
    print('All9 task messages and3 rewrite messages fit without truncation')


if __name__ == '__main__':
    main()
