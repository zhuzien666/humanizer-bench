"""Whole-text edit coverage, MiniLM cosine, and reference-model likelihood."""
import argparse
from difflib import SequenceMatcher
import math
from pathlib import Path
from .detectors import model_directory
from .io import CONFIG, canonical, checkpoint, jsonl, output_directory, read_json, sha_bytes, write_jsonl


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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clean', type=Path, required=True)
    parser.add_argument('--rewrites', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    import torch
    from transformers import AutoTokenizer, AutoModel, AutoModelForCausalLM
    torch.set_num_threads(4)
    settings = read_json(CONFIG / 'protocol.json')['quality']
    sem, flu = settings['semantic'], settings['fluency']
    sd = model_directory(sem['model_id'], sem['revision'])
    fd = model_directory(flu['model_id'], flu['revision'])
    st = AutoTokenizer.from_pretrained(sd, local_files_only=True, trust_remote_code=False)
    sm = AutoModel.from_pretrained(sd, local_files_only=True, trust_remote_code=False,
                                  use_safetensors=True, dtype=torch.float32).eval().to('cpu')
    ft = AutoTokenizer.from_pretrained(fd, local_files_only=True, trust_remote_code=False)
    fm = AutoModelForCausalLM.from_pretrained(fd, local_files_only=True, trust_remote_code=False,
                                            use_safetensors=True, dtype=torch.float32).eval().to('cpu')
    clean_rows = jsonl(args.clean)
    clean = {row['source_id']: row for row in clean_rows}
    if len(clean) != len(clean_rows):
        raise ValueError('Duplicate clean source identities')
    rewrites = jsonl(args.rewrites)
    out = output_directory(args.out)
    result = []
    for after in rewrites:
        before = clean[after['source_id']]
        for row in (before, after):
            if sha_bytes(row['text'].encode()) != row['text_sha256']:
                raise ValueError('Quality input hash mismatch')
        identity = {'source_id': after['source_id'], 'condition': after['condition'],
                    'input_text_sha256': before['text_sha256'], 'text_sha256': after['text_sha256'], 'settings': settings}

        def measure():
            va, da = embedding(before['text'], st, sm, torch, sem)
            vb, db = embedding(after['text'], st, sm, torch, sem)
            if va is None or vb is None:
                raise ValueError('Cannot discard an empty quality input')
            pa = perplexity(before['text'], ft, fm, torch, flu)
            pb = perplexity(after['text'], ft, fm, torch, flu)
            if pa['mean_nll'] is None or pb['mean_nll'] is None:
                raise ValueError('Insufficient quality input tokens')
            return {'edit': edit_metrics(before['text'], after['text']),
                    'semantic': {'cosine': max(-1., min(1., float(torch.dot(va, vb).item()))), 'before': da, 'after': db},
                    'fluency': {'before': pa, 'after': pb,
                                'delta_nll': pb['mean_nll'] - pa['mean_nll'],
                                'delta_ppl': pb['ppl'] - pa['ppl'] if pa['ppl'] is not None and pb['ppl'] is not None else None}}

        value = checkpoint(out / 'checkpoints' / (sha_bytes(canonical(identity)) + '.json'), identity, measure)
        result.append({'identity': identity, 'payload': value})
    write_jsonl(out / 'quality.jsonl', result)
    print('Measured', len(result), 'pairs; no filtering or regeneration applied')


if __name__ == '__main__':
    main()
