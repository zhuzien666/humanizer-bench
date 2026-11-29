"""Final MLX generation, with explicit tasks and immutable per-input checkpoints."""
import argparse
import csv
from pathlib import Path
from humanizer_bench.mlx_generation import MlxTaskGenerator
from .io import CONFIG, DATA, canonical, checkpoint, output_directory, read_json, sha_bytes, write_jsonl
from .prepare_inputs import checked_tasks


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


class BatchGenerator(MlxTaskGenerator):
    def __init__(self, model, role):
        super().__init__(model)
        self.role = role

    def _load(self):
        if self._model is not None:
            return
        super()._load()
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


def generation_schedule(data=DATA):
    protocol = read_json(CONFIG / 'protocol.json')
    with (Path(data) / 'sample_index.csv').open(newline='') as stream:
        clean = [r for r in csv.DictReader(stream) if r['condition'] == 'clean']
    schedule = []
    for task, families in protocol['original_seeds_in_sample_order'].items():
        for family, seeds in families.items():
            rows = [r for r in clean if r['task_id'] == task and r['generator_key'] == family]
            if len(rows) != len(seeds):
                raise ValueError('Frozen seed schedule and input index differ')
            schedule.extend({**r, 'generation_seed': seed} for r, seed in zip(rows, seeds))
    return schedule


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tasks', type=Path, required=True)
    parser.add_argument('--generator', choices=('qwen', 'mistral', 'gemma'), required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    tasks = checked_tasks(args.tasks)
    protocol = read_json(CONFIG / 'protocol.json')
    settings = protocol['generators'][args.generator]['parameters']
    generator = BatchGenerator(settings, args.generator)
    out = output_directory(args.out)
    rows = []
    for row in generation_schedule():
        if row['generator_key'] != args.generator:
            continue
        request = {'task': tasks[row['task_id']], 'model': settings, 'seed': row['generation_seed']}
        identity = {'source_id': row['source_id'], 'task_id': row['task_id'], 'generator': args.generator,
                    'seed': row['generation_seed'], 'model': settings,
                    'task_hash': sha_bytes(canonical(request['task']))}
        payload = checkpoint(out / 'checkpoints' / (row['source_id'] + '.json'), identity,
                             lambda request=request: generator(request))
        text = payload['text']
        rows.append({**row, 'text': text, 'label': 1, 'text_sha256': sha_bytes(text.encode()),
                     'matches_archived_text': sha_bytes(text.encode()) == row['text_sha256']})
    write_jsonl(out / (args.generator + '_clean.jsonl'), rows)
    print('Generated', len(rows), 'clean texts. These are new runtime outputs, not redistributed frozen AI inputs.')


if __name__ == '__main__':
    main()
