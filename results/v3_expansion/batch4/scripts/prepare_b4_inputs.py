"""Copy frozen inputs and build score-blind1200-text/legacy-hash plans."""
from collections import Counter
from b4_common import ROOT, OUT, AREA, canonical, jsonl, provenance, read_json, ref, sha_bytes, write_json, write_jsonl


def main():
    dev_path = OUT / 'corpora/dev23337_humans60.jsonl'
    dev = [{'sample_id': r['source'], 'task_id': r['task_id'], 'label': r['label'],
            'text': r['text'], 'text_sha256': r['text_sha256']} for r in jsonl(dev_path)]
    assert len(dev) == 60 and all(r['label'] == 0 and r['task_id'] == 'asap2:23337' for r in dev)
    assert all(sha_bytes(r['text'].encode()) == r['text_sha256'] for r in dev)
    write_jsonl(AREA / 'dev_humans60.jsonl', dev)
    tests = []
    for filename in ('test23349_humans60.jsonl', 'test_venus_humans60.jsonl'):
        for row in jsonl(OUT / 'corpora' / filename):
            tests.append({'sample_id': 'human:' + row['task_id'] + ':' + row['source'],
                          'task_id': row['task_id'], 'label': 0, 'condition': 'human',
                          'source_id': row['source'], 'generator_key': None,
                          'text': row['text'], 'text_sha256': row['text_sha256']})
    originals = jsonl(OUT / 'corpora/test_ai_originals360_v2.jsonl')
    rewrites = {condition: {r['identity']['source_request_id']: r for r in jsonl(OUT / 'rewrites' / filename)}
                for condition, filename in (('sentence_merge', 'sentence_merge360.jsonl'),
                                             ('instruct_paraphrase_v2b', 'v2b360.jsonl'))}
    for source in originals:
        for condition in ('clean', 'sentence_merge', 'instruct_paraphrase_v2b'):
            if condition == 'clean':
                text, digest = source['text'], source['text_sha256']
            else:
                record = rewrites[condition][source['source_request_id']]
                assert record['record_sha256'] == sha_bytes(canonical({k: v for k, v in record.items() if k != 'record_sha256'}))
                assert record['identity']['input_text_sha256'] == source['text_sha256']
                text, digest = record['payload']['text'], record['payload']['text_sha256']
            tests.append({'sample_id': 'ai:' + source['source_request_id'] + ':' + condition,
                          'task_id': source['task_id'], 'label': 1, 'condition': condition,
                          'source_id': source['source_request_id'], 'generator_key': source['generator_key'],
                          'text': text, 'text_sha256': digest})
    assert len(tests) == len({r['sample_id'] for r in tests}) == 1200
    assert all(sha_bytes(r['text'].encode()) == r['text_sha256'] for r in tests)
    assert {r['text_sha256'] for r in dev}.isdisjoint(r['text_sha256'] for r in tests)
    assert Counter(r['task_id'] for r in tests) == {'asap2:23349': 600, 'asap2:IN3_exploring_venus': 600}
    write_jsonl(AREA / 'test1200_manifest.jsonl', tests)
    by_hash = {}
    for row in tests:
        by_hash.setdefault(row['text_sha256'], []).append(row['sample_id'])
    legacy_map, legacy_archives = [], []
    for generator in ('qwen', 'mistral'):
        old_dataset = ROOT / f'results/datasets/asap2_text_main_cases_v1/{generator}.jsonl'
        old_rows = jsonl(old_dataset)
        folder = ROOT / 'results/essay-demo-offline-v2' / generator
        old_summary_path = next(folder.glob('*.json'))
        summary = read_json(old_summary_path)
        rewrite_path = folder / summary['rewrite_artifact']['path']
        score_path = folder / summary['score_artifact']['path']
        merges = {r['row_id']: r for r in jsonl(rewrite_path) if r['attack'] == 'sentence_merge'}
        for index, row in enumerate(old_rows):
            for condition in ('clean', 'sentence_merge'):
                text = row['text'] if condition == 'clean' or row['label'] == 0 else merges[index]['text']
                digest = sha_bytes(text.encode())
                assert len(by_hash[digest]) == 1
                legacy_map.append({'legacy_generator_view': generator, 'legacy_row_id': index,
                                   'condition': condition, 'label': row['label'], 'text_sha256': digest,
                                   'new_sample_id': by_hash[digest][0]})
        legacy_archives.append({'generator_view': generator, 'input_dataset': ref(old_dataset),
                                'rewrite_archive': ref(rewrite_path), 'summary': ref(old_summary_path),
                                'score_archive': ref(score_path),
                                'score_values_inspected_or_used_in_preflight': False})
    assert len(legacy_map) == 240 and len({r['text_sha256'] for r in legacy_map}) == 150
    overlap = {**provenance('batch4_legacy_input_hash_overlap_plan_no_test_scoring'), 'status': 'input_hashes_match',
               'legacy_archives': legacy_archives, 'input_view_condition_rows': 240,
               'unique_overlapping_test_texts': 150, 'expected_unique_detector_scores': 300,
               'expected_legacy_score_rows_clean_merge_only': 480, 'mapping': legacy_map,
               'deferred_check': 'After explicit test authorization, score these150 inputs with unchanged Fast/HC3 first. Compare score abs+rel1e-12 and exact default>0.5 decision/abstention, chunk spans/token counts and neutral fraction. Reuse those checkpoints for remaining1050 inputs. Stop on mismatch; no retuning, re-baselining or overwriting historical archives.',
               'scope': 'Only clean/merge historical conditions; old instruction-rewrite AI is not relabeled v2b. Duplicate human appearances across views/conditions are not independent cases. No legacy score values read for threshold/model selection.'}
    write_json(AREA / 'legacy_overlap_plan.json', overlap)
    write_json(AREA / 'input_manifest.json', {
        **provenance('batch4_frozen_dev_and_test_input_identity_manifest'),
        'development': {'n': 60, 'source': ref(dev_path), 'minimal_copy': ref(AREA / 'dev_humans60.jsonl'),
                        'task_id': 'asap2:23337', 'smoke_sample_ids': [r['sample_id'] for r in dev[:3]],
                        'smoke_rule': 'First3 in preexisting frozen developer cohort file order, before any new score.'},
        'test': {'n': 1200, 'manifest': ref(AREA / 'test1200_manifest.jsonl'), 'scores_computed': 0,
                 'unique_text_hashes': len(by_hash), 'instances_not_filtered_or_deduplicated': True,
                 'per_task': {'human': 60, 'clean_ai': 180, 'merge_ai': 180, 'v2b_ai': 180},
                 'tasks': ['asap2:23349', 'asap2:IN3_exploring_venus']},
        'legacy_overlap_plan': ref(AREA / 'legacy_overlap_plan.json'),
        'source_hashes': [ref(OUT / p) for p in (
            'corpora/test_ai_originals360_v2.jsonl', 'corpora/test_ai_originals360_v2_manifest.json',
            'corpora/test23349_humans60.jsonl', 'corpora/test_venus_humans60.jsonl',
            'rewrites/sentence_merge360.jsonl', 'rewrites/v2b360.jsonl', 'batch3_completion_summary.json')],
        'privacy': 'Do not copy student protected-demographic or writing-grade metadata into detector score records.'})
    print('Frozen developer60/test1200; verified150 unique historical input overlaps, no detector scores computed.')


if __name__ == '__main__':
    main()
