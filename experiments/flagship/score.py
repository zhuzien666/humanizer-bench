"""Score explicit local inputs with the frozen full-document study contract."""
import argparse
import math
import os
from pathlib import Path
from .io import CONFIG, KEYS, canonical, checkpoint, jsonl, output_directory, read_json, sha_bytes, write_jsonl
from .detectors import build_detector


def accuse(score, threshold):
    # Historical decision semantics for this frozen study, not an input-status API.
    return score != 0.5 and score > threshold


def validate_payload(payload, source):
    score, details = payload['score'], payload['details']
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError('Non-finite or unbounded score')
    chunks = details['chunks']
    if ''.join(c['text'] for c in chunks) != source['text'] or details['covered_characters'] != len(source['text']):
        raise ValueError('Fulltext coverage differs')
    end, neutral = 0, 0
    for c in chunks:
        if c['start'] != end or c['end'] != end + len(c['text']) or c['tokens'] > 512:
            raise ValueError('Noncontiguous or oversized chunk')
        if c['text'] != source['text'][c['start']:c['end']] or not 0 <= c['score'] <= 1:
            raise ValueError('Chunk text/score differs')
        neutral += len(c['text']) if c['score'] == .5 else 0
        end = c['end']
    raw = math.fsum(len(c['text']) * c['score'] for c in chunks) / len(source['text'])
    expected = math.nextafter(.5, 0.) if raw == .5 and neutral != len(source['text']) else raw
    if score != expected or details['raw_aggregate_score'] != raw or details['neutral_character_fraction'] != neutral / len(source['text']):
        raise ValueError('Character-weighted aggregation or neutral contract differs')
    if payload['abstained'] != (score == .5) or payload['prediction'] != int(accuse(score, .5)):
        raise ValueError('Default decision/abstention differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, action='append', required=True, help='repeat for human/clean/rewrite JSONL inputs')
    parser.add_argument('--detector', choices=KEYS, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    for flag in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY'):
        os.environ[flag] = '1'
    import torch
    torch.set_num_threads(4)
    torch.set_default_dtype(torch.float32)
    torch.manual_seed(0)
    specifications = read_json(CONFIG / 'protocol.json')['detectors']
    sources = [row for path in args.input for row in jsonl(path)]
    if not sources or len({row['sample_id'] for row in sources}) != len(sources):
        raise ValueError('Require nonempty, uniquely identified sample rows')
    for row in sources:
        if sha_bytes(row['text'].encode()) != row['text_sha256']:
            raise ValueError('Local text hash mismatch')
    detector = build_detector(args.detector, specifications)
    out = output_directory(args.out)
    rows = []
    for source in sources:
        identity = {'detector': args.detector, 'sample_id': source['sample_id'],
                    'text_sha256': source['text_sha256'], 'specification': specifications[args.detector]}

        def action():
            score = detector.score(source['text'])
            payload = {'score': score, 'prediction': int(accuse(score, 0.5)), 'abstained': score == 0.5,
                       'details': detector.last_details, 'model_metadata': detector.model_metadata()}
            validate_payload(payload, source)
            return payload

        payload = checkpoint(out / 'checkpoints' / (sha_bytes(canonical(identity)) + '.json'), identity, action)
        validate_payload(payload, source)
        rows.append({'identity': identity, 'payload': payload})
    write_jsonl(out / (args.detector + '_scores.jsonl'), rows)
    print('Scored', len(rows), 'inputs; new outputs were not substituted into frozen published results')


if __name__ == '__main__':
    main()
