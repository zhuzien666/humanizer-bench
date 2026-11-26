"""Technical API amendment only. Re-audit the same three immutable rewrites."""
import math
import os
from pathlib import Path
import socket
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, canonical, jsonl, provenance, read_json, ref, safe_error, sha, write_json, sha_bytes
from pilot_quality import edit_metrics, text_surface, perplexity


def bert_input_ids(content, tokenizer):
    if not isinstance(tokenizer.cls_token_id, int) or not isinstance(tokenizer.sep_token_id, int):
        raise ValueError('The frozen BERT encoder requires explicit CLS and SEP IDs')
    return [tokenizer.cls_token_id, *content, tokenizer.sep_token_id]


def embedding(text, tokenizer, model, torch, settings):
    from torch.nn import functional as F
    ids = tokenizer.encode(text, add_special_tokens=False, truncation=False, verbose=False)
    if not ids:
        return None, {'status': 'empty_tokens'}
    vectors, chunks = [], []
    for begin in range(0, len(ids), settings['content_tokens_per_chunk']):
        end = min(begin + settings['content_tokens_per_chunk'], len(ids))
        input_ids = torch.tensor([bert_input_ids(ids[begin:end], tokenizer)], dtype=torch.long)
        if input_ids.shape[1] > settings['max_total_tokens']:
            raise ValueError('Semantic chunk exceeds frozen budget')
        mask = torch.ones_like(input_ids)
        with torch.inference_mode():
            hidden = model(input_ids=input_ids, attention_mask=mask, token_type_ids=torch.zeros_like(input_ids)).last_hidden_state
            expanded = mask.unsqueeze(-1).to(hidden.dtype)
            vector = F.normalize((hidden * expanded).sum(1) / expanded.sum(1), p=2, dim=1)[0]
        vectors.append(vector * (end - begin))
        chunks.append({'begin_content_token': begin, 'end_content_token': end,
                       'model_tokens_including_special': int(input_ids.shape[1])})
    document = F.normalize(torch.stack(vectors).sum(0) / len(ids), p=2, dim=0)
    return document, {'status': 'completed', 'content_token_count': len(ids), 'chunks': chunks,
                      'covered_content_tokens': sum(c['end_content_token'] - c['begin_content_token'] for c in chunks),
                      'document_embedding_sha256': sha_bytes(document.cpu().numpy().tobytes())}


def main():
    for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
        os.environ[name] = '1'
    network = {'python_socket_attempts': 0}
    def reject_network(*args, **kwargs):
        network['python_socket_attempts'] += 1
        raise RuntimeError('Network forbidden during the same-output audit')
    socket.socket.connect = reject_network
    socket.socket.connect_ex = reject_network
    clock = time.perf_counter()
    amendment_path = OUT / 'registrations/pilot_quality_api_amendment.json'
    amendment = read_json(amendment_path)
    registration_path = OUT / 'registrations/pilot3_registration.json'
    registration = read_json(registration_path)
    for item in registration['frozen_files'] + amendment['frozen_files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Frozen technical-amendment binding differs: ' + item['path'])
    records = jsonl(OUT / 'pilot/rewrites3.jsonl')
    if len(records) != 3 or any(r['status'] != 'completed' for r in records):
        raise ValueError('Exactly the same three complete outputs are required')
    settings = read_json(OUT / 'preflight/settings.json')['quality']
    summary = OUT / 'pilot/quality_summary_compat.json'
    target = OUT / 'pilot/quality3_compat.jsonl'
    report = {**provenance('same_output_three_axis_quality_api_amendment'), 'status': 'running',
              'source_registration': ref(registration_path), 'technical_amendment': ref(amendment_path),
              'previous_failed_audit': ref(OUT / 'pilot/quality_summary.json'),
              'rewrite_archive': ref(OUT / 'pilot/rewrites3.jsonl'), 'split': 'development',
              'task_id': 'asap2:23337', 'actual_corpus_size': 3, 'models': settings,
              'detectors': [], 'attacks': ['instruct_paraphrase_v2'], 'additional_rewrite_generations': 0,
              'scope': 'Original audit failure remains failed. Only BERT input packaging API is adapted; same CLS/content/SEP, masks, chunk budgets, pooling, models, scores and edit thresholds. No new text generation or quality filtering.'}
    write_json(summary, report)
    results = []
    try:
        import torch
        from transformers import AutoTokenizer, AutoModel, AutoModelForCausalLM
        torch.set_num_threads(4)
        sem_dir, flu_dir = OUT / 'models/semantic_encoder', OUT / 'models/fluency_reference'
        sem_tokenizer = AutoTokenizer.from_pretrained(sem_dir, local_files_only=True, trust_remote_code=False)
        fixture = 'A short technical compatibility fixture.'
        plain = sem_tokenizer.encode(fixture, add_special_tokens=False, truncation=False)
        if bert_input_ids(plain, sem_tokenizer) != sem_tokenizer.encode(fixture, add_special_tokens=True, truncation=False):
            raise ValueError('Explicit BERT packaging differs from native single-sequence special tokens')
        report['native_special_token_fixture'] = 'exact match'
        sem_model = AutoModel.from_pretrained(sem_dir, local_files_only=True, trust_remote_code=False,
                                              use_safetensors=True, dtype=torch.float32).eval().to('cpu')
        flu_tokenizer = AutoTokenizer.from_pretrained(flu_dir, local_files_only=True, trust_remote_code=False)
        flu_model = AutoModelForCausalLM.from_pretrained(flu_dir, local_files_only=True, trust_remote_code=False,
                                                        use_safetensors=True, dtype=torch.float32).eval().to('cpu')
        with target.open('xb') as stream:
            for row in records:
                started = time.perf_counter()
                before, after = row['request']['input']['text'], row['output']['text']
                va, da = embedding(before, sem_tokenizer, sem_model, torch, settings['semantic'])
                vb, db = embedding(after, sem_tokenizer, sem_model, torch, settings['semantic'])
                cosine = max(-1., min(1., float(torch.dot(va, vb).item()))) if va is not None and vb is not None else None
                pa = perplexity(before, flu_tokenizer, flu_model, torch, settings['fluency'])
                pb = perplexity(after, flu_tokenizer, flu_model, torch, settings['fluency'])
                item = {'pilot_id': row['pilot_id'], 'input_text_sha256': row['input_text_sha256'], 'text_sha256': row['text_sha256'],
                        'edit': edit_metrics(before, after), 'semantic': {'cosine': cosine, 'before': da, 'after': db},
                        'fluency': {'before': pa, 'after': pb,
                                    'delta_ppl': pb['ppl'] - pa['ppl'] if pa['ppl'] is not None and pb['ppl'] is not None else None,
                                    'delta_nll': pb['mean_nll'] - pa['mean_nll'] if pa['mean_nll'] is not None and pb['mean_nll'] is not None else None},
                        'surface': {'before': text_surface(before), 'after': text_surface(after)},
                        'wall_clock_seconds': time.perf_counter() - started}
                results.append(item)
                stream.write(canonical(item) + b'\n')
                stream.flush()
                print(row['pilot_id'], 'effective_edit', item['edit']['effective_edit'], 'cosine', cosine, flush=True)
        report.update(status='completed', archive=ref(target), effective_edits=sum(r['edit']['effective_edit'] for r in results),
                      unchanged=sum(r['edit']['unchanged'] for r in results), format_only=sum(r['edit']['format_only'] for r in results),
                      engineering_gate_passed=all(r['edit']['effective_edit'] for r in results))
    except Exception as error:
        report.update(status='failed', error=safe_error(error), completed_quality_rows=len(results))
        raise
    finally:
        report.update(network_guard=network, wall_clock_seconds=time.perf_counter() - clock)
        write_json(summary, report, exclusive=False)


if __name__ == '__main__':
    main()
