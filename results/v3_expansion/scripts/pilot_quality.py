"""Three-axis audit for the three registered rewrites, with whole-text coverage."""
from collections import Counter
from difflib import SequenceMatcher
import math
import os
from pathlib import Path
import re
import socket
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, canonical, jsonl, provenance, read_json, ref, safe_error, sha, sha_bytes, write_json


def causal_windows(n, context=2048, stride=512):
    if not 1 < context or not 0 < stride < context:
        raise ValueError('Causal context must exceed stride and retain a preceding token')
    if n < 2:
        return []
    windows, previous_end = [], 0
    for begin in range(0, n, stride):
        end = min(begin + context, n)
        target_start = max(previous_end, begin + 1)
        windows.append((begin, end, target_start))
        previous_end = end
        if end == n:
            break
    return windows


def edit_metrics(before, after):
    a, b = before.split(), after.split()
    identical = before == after
    format_only = not identical and before.replace('**', '').split() == after.replace('**', '').split()
    dissimilarity = 1 - SequenceMatcher(None, a, b, autojunk=False).ratio()
    ratio = len(b) / len(a) if a else None
    effective = bool(a and not identical and not format_only and dissimilarity >= .15 and .8 <= ratio <= 1.2)
    return {'unchanged': identical, 'format_only': format_only, 'token_dissimilarity': dissimilarity,
            'word_count_before': len(a), 'word_count_after': len(b), 'word_count_ratio': ratio,
            'effective_edit': effective,
            'category': 'unchanged' if identical else 'format_only' if format_only else 'non_format_edit'}


def text_surface(text):
    tokens = text.split()
    sentences = [s for s in re.split(r'[.!?]+(?:\s+|$)', text.strip()) if s.strip()]
    return {'whitespace_words': len(tokens), 'heuristic_sentences': len(sentences),
            'mean_sentence_words': sum(len(s.split()) for s in sentences) / max(1, len(sentences)),
            'repeated_punctuation_token_count': sum(bool(re.search(r'[!?.,;:]{2,}', w)) for w in tokens),
            'numeral_multiset': dict(Counter(re.findall(r'\b\d+(?:[.,]\d+)*\b', text))),
            'negation_token_count': len(re.findall(r"\b(?:no|not|never|neither|nor|cannot|can't|don't|doesn't|isn't|aren't|wasn't|weren't|won't|wouldn't|shouldn't)\b", text.casefold()))}


def embedding(text, tokenizer, model, torch, settings):
    from torch.nn import functional as F
    ids = tokenizer.encode(text, add_special_tokens=False, truncation=False)
    if not ids:
        return None, {'status': 'empty_tokens'}
    chunk_size = settings['content_tokens_per_chunk']
    vectors, chunks = [], []
    for begin in range(0, len(ids), chunk_size):
        end = min(begin + chunk_size, len(ids))
        encoded = tokenizer.prepare_for_model(ids[begin:end], add_special_tokens=True, truncation=False,
                                              return_attention_mask=True, return_tensors='pt')
        if encoded['input_ids'].shape[1] > settings['max_total_tokens']:
            raise ValueError('Semantic chunk exceeds registered token budget')
        with torch.inference_mode():
            hidden = model(**encoded).last_hidden_state
            mask = encoded['attention_mask'].unsqueeze(-1).to(hidden.dtype)
            vector = F.normalize((hidden * mask).sum(1) / mask.sum(1), p=2, dim=1)[0]
        vectors.append(vector * (end - begin))
        chunks.append({'begin_content_token': begin, 'end_content_token': end,
                       'model_tokens_including_special': int(encoded['input_ids'].shape[1])})
    document = F.normalize(torch.stack(vectors).sum(0) / len(ids), p=2, dim=0)
    return document, {'status': 'completed', 'content_token_count': len(ids), 'chunks': chunks,
                      'covered_content_tokens': sum(c['end_content_token'] - c['begin_content_token'] for c in chunks),
                      'document_embedding_sha256': sha_bytes(document.cpu().numpy().tobytes())}


def perplexity(text, tokenizer, model, torch, settings):
    ids = tokenizer.encode(text, add_special_tokens=False, truncation=False)
    windows, weighted = [], []
    for begin, end, target_start in causal_windows(len(ids), settings['context_tokens'], settings['stride_tokens']):
        inputs = torch.tensor([ids[begin:end]], dtype=torch.long)
        labels = inputs.clone()
        labels[:, :target_start - begin] = -100
        target_count = end - target_start
        with torch.inference_mode():
            loss = float(model(input_ids=inputs, labels=labels, use_cache=False).loss.item())
        if not math.isfinite(loss):
            raise ValueError('Nonfinite reference language-model loss')
        weighted.append(loss * target_count)
        windows.append({'begin_token': begin, 'end_token': end, 'target_start': target_start,
                        'scored_tokens': target_count, 'mean_nll': loss})
    scored = sum(w['scored_tokens'] for w in windows)
    if scored != max(0, len(ids) - 1):
        raise ValueError('Reference likelihood does not cover every eligible token exactly once')
    nll = math.fsum(weighted) / scored if scored else None
    return {'status': 'completed' if scored else 'insufficient_tokens', 'input_tokens': len(ids),
            'scored_tokens': scored, 'mean_nll': nll,
            'ppl': math.exp(nll) if nll is not None and nll < 709 else None, 'windows': windows}


def main():
    for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
        os.environ[name] = '1'
    network = {'python_socket_attempts': 0}
    def reject_network(*args, **kwargs):
        network['python_socket_attempts'] += 1
        raise RuntimeError('Network forbidden during pilot quality audit')
    socket.socket.connect = reject_network
    socket.socket.connect_ex = reject_network
    clock = time.perf_counter()
    registration_path = OUT / 'registrations/pilot3_registration.json'
    registration = read_json(registration_path)
    for item in registration['frozen_files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Quality input/code differs from prospective registration')
    records = jsonl(OUT / 'pilot/rewrites3.jsonl')
    if len(records) != 3 or any(r['status'] != 'completed' for r in records):
        raise ValueError('Quality audit requires all three retained pilot outputs, not a selected subset')
    settings = read_json(OUT / 'preflight/settings.json')['quality']
    report = {**provenance('registered_three_axis_development_pilot_audit'), 'status': 'running',
              'split': 'development', 'task_id': 'asap2:23337', 'actual_corpus_size': len(records),
              'source_registration': ref(registration_path), 'rewrite_archive': ref(OUT / 'pilot/rewrites3.jsonl'),
              'models': settings, 'detectors': [], 'attacks': ['instruct_paraphrase_v2'],
              'scope': 'Edit coverage plus descriptive document cosine and independent-reference likelihood. No automatic metric certifies meaning/fluency; no output filtering, regeneration or test scoring.'}
    summary = OUT / 'pilot/quality_summary.json'
    write_json(summary, report)
    results = []
    try:
        import torch
        from transformers import AutoTokenizer, AutoModel, AutoModelForCausalLM
        torch.set_num_threads(4)
        semantic_dir = OUT / 'models/semantic_encoder'
        fluency_dir = OUT / 'models/fluency_reference'
        sem_tokenizer = AutoTokenizer.from_pretrained(semantic_dir, local_files_only=True, trust_remote_code=False)
        sem_model = AutoModel.from_pretrained(semantic_dir, local_files_only=True, trust_remote_code=False,
                                              use_safetensors=True, dtype=torch.float32).eval().to('cpu')
        flu_tokenizer = AutoTokenizer.from_pretrained(fluency_dir, local_files_only=True, trust_remote_code=False)
        flu_model = AutoModelForCausalLM.from_pretrained(fluency_dir, local_files_only=True, trust_remote_code=False,
                                                        use_safetensors=True, dtype=torch.float32).eval().to('cpu')
        with (OUT / 'pilot/quality3.jsonl').open('xb') as stream:
            for row in records:
                started = time.perf_counter()
                before, after = row['request']['input']['text'], row['output']['text']
                va, detail_a = embedding(before, sem_tokenizer, sem_model, torch, settings['semantic'])
                vb, detail_b = embedding(after, sem_tokenizer, sem_model, torch, settings['semantic'])
                cosine = max(-1., min(1., float(torch.dot(va, vb).item()))) if va is not None and vb is not None else None
                pa = perplexity(before, flu_tokenizer, flu_model, torch, settings['fluency'])
                pb = perplexity(after, flu_tokenizer, flu_model, torch, settings['fluency'])
                item = {'pilot_id': row['pilot_id'], 'input_text_sha256': row['input_text_sha256'], 'text_sha256': row['text_sha256'],
                        'edit': edit_metrics(before, after), 'semantic': {'cosine': cosine, 'before': detail_a, 'after': detail_b},
                        'fluency': {'before': pa, 'after': pb,
                                    'delta_ppl': pb['ppl'] - pa['ppl'] if pa['ppl'] is not None and pb['ppl'] is not None else None,
                                    'delta_nll': pb['mean_nll'] - pa['mean_nll'] if pa['mean_nll'] is not None and pb['mean_nll'] is not None else None},
                        'surface': {'before': text_surface(before), 'after': text_surface(after)},
                        'wall_clock_seconds': time.perf_counter() - started}
                results.append(item)
                stream.write(canonical(item) + b'\n')
                stream.flush()
                print(row['pilot_id'], 'effective_edit', item['edit']['effective_edit'], 'cosine', cosine, flush=True)
        report.update(status='completed', archive=ref(OUT / 'pilot/quality3.jsonl'),
                      effective_edits=sum(r['edit']['effective_edit'] for r in results),
                      unchanged=sum(r['edit']['unchanged'] for r in results),
                      format_only=sum(r['edit']['format_only'] for r in results),
                      engineering_gate_passed=all(r['edit']['effective_edit'] for r in results))
    except Exception as error:
        report.update(status='failed', error=safe_error(error), completed_quality_rows=len(results))
        raise
    finally:
        report['network_guard'] = network
        report['wall_clock_seconds'] = time.perf_counter() - clock
        write_json(summary, report, exclusive=False)


if __name__ == '__main__':
    main()
