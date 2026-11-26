"""Join a completed anonymous20-case form with frozen quality and detector flips."""
import argparse
import csv
from pathlib import Path
import statistics
from b4x_common import *
from b4x_analysis import load_archive, save_csv
from b4x_stats import decisions


def validate_ratings(rows, expected_case_ids):
    expected = set(expected_case_ids)
    ids = [r.get('case_id', '') for r in rows]
    if len(ids) != len(expected) or len(set(ids)) != len(ids) or set(ids) != expected:
        raise ValueError('Exactly one rating for each registered anonymous case is required')
    result = []
    for row in rows:
        meaning = row.get('meaning_preservation', '').strip()
        if meaning not in ('preserved', 'minor_drift', 'major_drift'):
            raise ValueError('Meaning ratings must be completed, using the prescribed three categories')
        fluency = str(row.get('fluency_1_to_5', '')).strip()
        if fluency not in ('1', '2', '3', '4', '5'):
            raise ValueError('Fluency must be an integer1–5, not a blank or inferred value')
        result.append({'case_id': row['case_id'], 'meaning_preservation': meaning,
                       'fluency_1_to_5': int(fluency), 'notes': row.get('notes', '')})
    return result


def main(ratings_path, output):
    if not output.resolve().is_relative_to(AREA) or output.exists():
        raise ValueError('Use a NEW output directory within Batch4; never overwrite evidence')
    mapping_path = OUT / 'batch3/blind_review_mapping20.json'
    mapping = read_json(mapping_path)['cases']
    with ratings_path.open(newline='', encoding='utf-8-sig') as stream:
        ratings = validate_ratings(list(csv.DictReader(stream)), [r['case_id'] for r in mapping])
    sources, scores = load_archive()
    sources = {r['sample_id']: r for r in sources}
    quality = {r['identity']['source_request_id']: r for r in jsonl(OUT / 'rewrites_quality_v3.jsonl') if r['identity']['condition'] == 'instruct_paraphrase_v2b'}
    thresholds = read_json(BASE)['thresholds']
    form = {r['case_id']: r for r in ratings}
    rows = []
    for case in mapping:
        source_id = case['source_request_id']
        before, after = 'ai:' + source_id + ':clean', 'ai:' + source_id + ':instruct_paraphrase_v2b'
        q = quality[source_id]
        if sources[before]['text_sha256'] != case['original_text_sha256'] or sources[after]['text_sha256'] != case['rewrite_text_sha256']:
            raise ValueError('Blind case is not the frozen source/rewrite pair')
        if q['identity']['input_text_sha256'] != case['original_text_sha256'] or q['identity']['text_sha256'] != case['rewrite_text_sha256']:
            raise ValueError('Automatic quality audit source/rewrite hash differs')
        p = q['payload']
        row = {**case, **form[case['case_id']], 'token_dissimilarity': p['edit']['token_dissimilarity'],
               'word_count_ratio': p['edit']['word_count_ratio'], 'effective_edit': p['edit']['effective_edit'],
               'semantic_cosine': p['semantic']['cosine'], 'delta_ppl': p['fluency']['delta_ppl'], 'delta_nll': p['fluency']['delta_nll']}
        for key in KEYS:
            old, new = scores[key, before], scores[key, after]
            row[key + '_clean_score'], row[key + '_v2b_score'] = old, new
            row[key + '_clean_abstained'], row[key + '_v2b_abstained'] = old == .5, new == .5
            for point, value in thresholds[key].items():
                a, b = int(decisions([old], value['threshold'])[0]), int(decisions([new], value['threshold'])[0])
                prefix = key + '_' + point
                row[prefix + '_clean_prediction'], row[prefix + '_v2b_prediction'] = a, b
                row[prefix + '_transition'] = str(a) + '->' + str(b)
        rows.append(row)
    output.mkdir(parents=True)
    save_csv(output / 'blind_review_joined20.csv', rows)
    summaries = {}
    for meaning in ('preserved', 'minor_drift', 'major_drift'):
        group = [r for r in rows if r['meaning_preservation'] == meaning]
        summaries[meaning] = {'n': len(group), 'median_fluency': statistics.median(r['fluency_1_to_5'] for r in group) if group else None,
                              'quality_medians': {m: statistics.median(r[m] for r in group) if group else None for m in ('token_dissimilarity', 'semantic_cosine', 'delta_ppl')},
                              'flips': {k + ':' + p: {t: sum(r[k + '_' + p + '_transition'] == t for r in group) for t in ('0->0', '0->1', '1->0', '1->1')} for k in KEYS for p in thresholds[k]}}
    atomic_json(output / 'blind_review_joined20.json', {**provenance('batch4_human_blind_review_join'), 'status': 'completed',
                'actual_corpus_size': len(rows), 'ratings': {'filename': ratings_path.name, 'sha256': sha(ratings_path)}, 'mapping': ref(mapping_path),
                'quality_audit': ref(OUT / 'rewrites_quality_v3.jsonl'), 'score_archive': ref(EXEC / 'test_scores4800.jsonl'),
                'rows': rows, 'descriptive_by_meaning': summaries,
                'limitation': 'Fixed20-case audit, descriptive only; no inferential claim for population fidelity and no retroactive filtering.'})
    print('Joined all20 completed blind ratings:', output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ratings', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    main(args.ratings, args.output_dir)
