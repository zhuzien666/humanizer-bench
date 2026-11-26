"""720 whole-text quality pairs, never a study detector or quality filter."""
import os
from pathlib import Path
import socket
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
    os.environ[name] = '1'
from expansion_common import OUT, read_json, sha_bytes
from batch3_runtime import BATCH, checkpoint, export_jsonl, load_checkpoint, status, verify_authorization, stage_lock
from batch3_text import frozen_originals, rewrite_identity
from pilot_quality import edit_metrics, perplexity, text_surface
from pilot_quality_compat import bert_input_ids, embedding


def main():
    verify_authorization()
    import torch
    from transformers import AutoTokenizer, AutoModel, AutoModelForCausalLM
    torch.set_num_threads(4)
    settings = read_json(OUT / 'registrations/v3_batch3_registration_v2.json')['quality']
    sem_dir, flu_dir = OUT / 'models/semantic_encoder', OUT / 'models/fluency_reference'
    sem_tok = AutoTokenizer.from_pretrained(sem_dir, local_files_only=True, trust_remote_code=False)
    fixture = 'Whole-text special-token compatibility check.'
    assert bert_input_ids(sem_tok.encode(fixture, add_special_tokens=False), sem_tok) == sem_tok.encode(fixture, add_special_tokens=True)
    sem_model = AutoModel.from_pretrained(sem_dir, local_files_only=True, trust_remote_code=False,
                                         use_safetensors=True, dtype=torch.float32).eval().to('cpu')
    flu_tok = AutoTokenizer.from_pretrained(flu_dir, local_files_only=True, trust_remote_code=False)
    flu_model = AutoModelForCausalLM.from_pretrained(flu_dir, local_files_only=True, trust_remote_code=False,
                                                   use_safetensors=True, dtype=torch.float32).eval().to('cpu')

    def measure(text):
        vector, details = embedding(text, sem_tok, sem_model, torch, settings['semantic'])
        if vector is None:
            raise ValueError('Cannot silently discard an empty quality input')
        return {'embedding_vector': vector.tolist(), 'semantic': details,
                'fluency': perplexity(text, flu_tok, flu_model, torch, settings['fluency']),
                'surface': text_surface(text)}

    all_rows = []
    for index, source in enumerate(frozen_originals(), 1):
        source_id = source['source_request_id']
        baseline_identity = {'stage': 'whole_text_quality_reference', 'source_request_id': source_id,
                             'text_sha256': source['text_sha256'], 'models_and_methods': settings, 'split': 'test'}
        baseline = checkpoint(OUT / 'audit/clean_reference' / (source_id + '.json'), baseline_identity,
                              lambda: measure(source['text']))['payload']
        va = torch.tensor(baseline['embedding_vector'], dtype=torch.float32)
        assert sha_bytes(va.numpy().tobytes()) == baseline['semantic']['document_embedding_sha256']
        for folder, condition in (('sentence_merge', 'sentence_merge'), ('v2b', 'instruct_paraphrase_v2b')):
            rewrite = load_checkpoint(OUT / 'rewrites' / folder / (source_id + '.json'), rewrite_identity(source, condition))
            after = rewrite['payload']['text']
            identity = {'stage': 'three_axis_quality', 'source_request_id': source_id, 'task_id': source['task_id'],
                        'generator_key': source['generator_key'], 'condition': condition, 'split': 'test',
                        'input_text_sha256': source['text_sha256'], 'text_sha256': rewrite['payload']['text_sha256'],
                        'models_and_methods': settings}

            def action():
                measured = measure(after)
                vb = torch.tensor(measured['embedding_vector'], dtype=torch.float32)
                before_ppl, after_ppl = baseline['fluency'], measured['fluency']
                if before_ppl['ppl'] is None or after_ppl['ppl'] is None:
                    raise ValueError('Reference PPL must be finite; retain failure instead of dropping the pair')
                return {'edit': edit_metrics(source['text'], after),
                        'semantic': {'cosine': max(-1., min(1., float(torch.dot(va, vb).item()))),
                                     'before': baseline['semantic'], 'after': measured['semantic']},
                        'fluency': {'before': before_ppl, 'after': after_ppl,
                                    'delta_ppl': after_ppl['ppl'] - before_ppl['ppl'],
                                    'delta_nll': after_ppl['mean_nll'] - before_ppl['mean_nll']},
                        'surface': {'before': baseline['surface'], 'after': measured['surface']}}

            row = checkpoint(OUT / 'audit/checkpoints' / folder / (source_id + '.json'), identity, action)
            all_rows.append(row)
        status('three_axis_quality', index * 2, 720)
    export_jsonl(OUT / 'rewrites_quality_v3.jsonl', all_rows)


if __name__ == '__main__':
    with stage_lock():
        main()
