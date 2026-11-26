"""Freeze actual human-only order statistics; never score a held-out text."""
from collections import Counter
import math
from pathlib import Path
from b4_common import ROOT, OUT, AREA, canonical, jsonl, provenance, read_json, ref, sha, sha_bytes, write_json, write_jsonl
from b4_contract import freeze_thresholds, operating_point


def verify_score_record(row, source, key):
    assert row['record_sha256'] == sha_bytes(canonical({k: v for k, v in row.items() if k != 'record_sha256'}))
    assert row['identity']['sample_id'] == source['sample_id'] and row['identity']['input_text_sha256'] == source['text_sha256']
    assert row['identity']['detector_key'] == key and row['identity']['task_id'] == 'asap2:23337'
    assert row['identity']['label'] == 0 and row['identity']['split'] == 'development'
    details, text = row['details'], source['text']
    chunks = details['chunks']
    assert details['status'] == 'completed' and details['covered_characters'] == len(text)
    assert ''.join(c['text'] for c in chunks) == text
    assert chunks[0]['start'] == 0 and chunks[-1]['end'] == len(text)
    assert all(a['end'] == b['start'] for a, b in zip(chunks, chunks[1:]))
    assert all(c['tokens'] <= 512 and c['end'] > c['start'] for c in chunks)
    raw = math.fsum((c['end'] - c['start']) * c['score'] for c in chunks) / len(text)
    neutral = sum(c['end'] - c['start'] for c in chunks if c['score'] == .5)
    expected = math.nextafter(.5, 0.) if raw == .5 and neutral != len(text) else raw
    assert row['score'] == expected and details['neutral_character_fraction'] == neutral / len(text)


def main():
    baseline = read_json(AREA / 'verification/preexisting_research_files.json')
    changed = [f['path'] for f in baseline['files'] if not (ROOT / f['path']).is_file() or sha(ROOT / f['path']) != f['sha256']]
    if changed:
        raise ValueError('Accepted existing research artifact changed: ' + str(changed))
    authority_names = ['v3_batch4_development_registration.json', 'v3_batch4_development_metadata_amendment.json',
                       'v3_batch4_development_v5_api_amendment.json']
    authorities = [read_json(OUT / 'registrations' / name) for name in authority_names]
    for authority in authorities:
        for item in authority['frozen_files']:
            assert sha(ROOT / item['path']) == item['sha256'], item['path']
    base = authorities[0]
    dev = jsonl(AREA / 'dev_humans60.jsonl')
    assert len(dev) == 60 and all(r['label'] == 0 and r['task_id'] == 'asap2:23337' for r in dev)
    cases, thresholds, budgets = [], {}, {}
    for key in ('fast', 'hc3', 'radar', 'desklib'):
        report = read_json(AREA / 'development' / key / 'calibration_compat_v3_summary.json')
        assert report['status'] == 'completed' and report['actual_corpus_size'] == 60
        rows = []
        for source in dev:
            path = AREA / 'development' / key / 'records' / (sha_bytes(source['sample_id'].encode()) + '.json')
            row = read_json(path)
            verify_score_record(row, source, key)
            rows.append(row)
        assert len(rows) == 60
        scores = [r['score'] for r in rows]
        points = {name: operating_point(scores, value) for name, value in freeze_thresholds(scores).items()}
        assert points['cal_fpr_strict']['fpr']['numerator'] == 0 and points['cal_fpr05']['fpr']['numerator'] <= 3
        ordered = sorted(zip(dev, scores), key=lambda item: item[1])
        thresholds[key] = {'detector': base['detectors'][key], 'points': points,
                           'ordered_development_scores': [{'order_1_based': index, 'sample_id': s['sample_id'],
                                                           'input_text_sha256': s['text_sha256'], 'score': value, 'score_hex': value.hex()}
                                                          for index, (s, value) in enumerate(ordered, 1)],
                           'n': 60, 'task_id': 'asap2:23337', 'test_scores_used': 0}
        total = sum(r['wall_clock_seconds'] for r in rows)
        mean = total / 60
        budget = {'development_n': 60, 'mean_document_seconds': mean, 'observed60_score_seconds': total,
                  'model_load_seconds': report['model_load_seconds'],
                  'peak_calibration_process_rss_gib': report['peak_process_rss_bytes'] / 1024 ** 3,
                  'test1200_point_seconds': mean * 1200 + report['model_load_seconds'],
                  'test1200_planning_range_seconds': [mean * 1200 * .5 + report['model_load_seconds'],
                                                      mean * 1200 * 2 + report['model_load_seconds']],
                  'scope': '1200 development-length-equivalent documents, sequential CPUfloat32,4threads. No test scoring or tokenization used to fit timing. Range0.5-2x is planning allowance, not a confidence interval.'}
        if key in ('radar', 'desklib'):
            name = 'smoke_metadata_v2_summary.json' if key == 'radar' else 'smoke_compat_v3_summary.json'
            smoke = read_json(AREA / 'development' / key / name)
            assert smoke['status'] == 'completed' and smoke['actual_corpus_size'] == 3
            budget['smoke'] = {'n': 3, 'document_seconds': smoke['document_seconds'],
                               'model_load_seconds': smoke['model_load_seconds'],
                               'peak_process_rss_gib': smoke['peak_process_rss_bytes'] / 1024 ** 3,
                               'warm_last2_mean_seconds': sum(smoke['document_seconds'][1:]) / 2,
                               'receipt': ref(AREA / 'development' / key / name)}
        budgets[key] = budget
        cases.extend(rows)
    assert len(cases) == 240
    radar_first = next(r for r in cases if r['identity']['detector_key'] == 'radar' and r['identity']['sample_id'] == dev[0]['sample_id'])
    assert radar_first['technical_repeat_comparison']['score_difference'] == 0
    write_jsonl(AREA / 'development_scores240.jsonl', cases)
    write_json(AREA / 'frozen_thresholds.json', {
        **provenance('batch4_development_only_frozen_order_statistics'), 'split': 'development', 'task_id': 'asap2:23337',
        'actual_corpus_size': 60, 'detectors': thresholds, 'score_archive': ref(AREA / 'development_scores240.jsonl'),
        'rule': base['threshold_rule_frozen_before_scores'],
        'display_rounding': 'Reports may round for display; apply full saved float/hex values, never display-rounded thresholds.',
        'test_scores_used': 0, 'population_guarantee': False})
    write_json(AREA / 'time_and_memory_budget.json', {
        **provenance('batch4_development_measured_test1200_time_budget'), 'status': 'estimated_not_test_executed',
        'detectors': budgets, 'sequential_total_point_seconds': sum(b['test1200_point_seconds'] for b in budgets.values()),
        'sequential_total_planning_range_seconds': [sum(b['test1200_planning_range_seconds'][i] for b in budgets.values()) for i in (0, 1)],
        'actual_development_documents_per_detector': 60, 'future_test_documents_per_detector': 1200,
        'future_total_document_scores': 4800, 'future_threshold_views': 3,
        'memory_policy': 'One detector per process, sequential; CPU process peak RSS is not dedicated VRAM or whole-machine consumption.'})
    tests = jsonl(AREA / 'test1200_manifest.jsonl')
    assert len(tests) == 1200
    expected = Counter({('asap2:23349', 'human'): 60, ('asap2:IN3_exploring_venus', 'human'): 60})
    expected.update({(task, condition): 180 for task in ('asap2:23349', 'asap2:IN3_exploring_venus')
                     for condition in ('clean', 'sentence_merge', 'instruct_paraphrase_v2b')})
    assert Counter((r['task_id'], r['condition']) for r in tests) == expected
    assert all(sha_bytes(r['text'].encode()) == r['text_sha256'] for r in tests)
    assert {r['text_sha256'] for r in dev}.isdisjoint(r['text_sha256'] for r in tests)
    assert not (AREA / 'test_scores').exists()
    frozen = {item['path']: item for authority in authorities for item in authority['frozen_files']}
    additional = [AREA / p for p in ('development_scores240.jsonl', 'frozen_thresholds.json', 'time_and_memory_budget.json',
                                     'verification/preexisting_research_files.json', 'scripts/finalize_b4_preflight.py')]
    additional += [OUT / 'registrations' / name for name in authority_names]
    frozen.update({item['path']: item for item in map(ref, additional)})
    registration = {**provenance('batch4_test_preregistration_after_development_only_calibration'),
        'status': 'frozen_awaiting_explicit_full_test_authorization', 'execution_authorized': False,
        'work_packages': ['2.4', '2.2'], 'development_stage_completed': True,
        'development': read_json(AREA / 'input_manifest.json')['development'],
        'detectors': base['detectors'], 'score_contract': base['score_contract'],
        'compatibility_amendments': [ref(OUT / 'registrations' / name) for name in authority_names[1:]],
        'score_implementations': {'entrypoint': ref(AREA / 'scripts/score_development_v5.py'),
                                  'factory': ref(AREA / 'scripts/b4_detectors_v5.py'),
                                  'scope': 'RADAR mathematical/load methods inherited unchanged; Desklib uses same published parameters and forward with v5 post_init lifecycle, strict all-weight loading. Metadata sets converted to lists only.'},
        'detector_selection': {'radar': 'Required adversarially trained RoBERTa-large, class0 AI; non-commercial model-card restriction recorded, local research use only.',
                               'fourth': 'Desklib DeBERTa-v3-large mean-pooling classifier, MIT declared model license.',
                               'binoculars': ref(AREA / 'binoculars_feasibility.json'),
                               'selection_policy': 'Selected by architecture/assets/memory/speed before model quality scores, not tuned against developer or test FPR.'},
        'thresholds': {key: item['points'] for key, item in thresholds.items()},
        'threshold_order_statistics': base['threshold_rule_frozen_before_scores'],
        'threshold_space': 'Post-fulltext-character-mean score. Keep Fast native criterion cutoff unchanged for historical-score parity.',
        'threshold_archive': ref(AREA / 'frozen_thresholds.json'),
        'developer_score_archive': ref(AREA / 'development_scores240.jsonl'),
        'test': read_json(AREA / 'input_manifest.json')['test'], 'test_scores_computed_now': 0,
        'future_test_document_scores': 4800, 'future_threshold_decision_views': 3,
        'original30_hash_overlap_and_replay_plan': ref(AREA / 'legacy_overlap_plan.json'),
        'historical_replay_gate': 'Before new-test analysis, score only the150 fixed historical-overlap inputs under unchanged Fast/HC3 and compare to accepted offline-v2 archives. math.isclose(rel_tol=1e-12,abs_tol=1e-12); exact default0.5 accusation/abstention; identical chunks/token counts and neutral fraction.480 historical clean/merge rows map to300 unique detector scores. Reuse those score checkpoints, do not add independent samples. Stop on mismatch, never rebaseline or overwrite old evidence. No historical numeric score comparison performed in this preflight.',
        'future_execution_code_policy': 'After maintainer authorizes test scoring, bind the actual test runner/analysis code in an append-only execution addendum without changing these thresholds, models, score methods or cohort hashes.',
        'statistics': {'bootstrap_draws': 4000, 'seed': 0, 'rates': 'Numerators/denominators andWilson95%; abstention besideFPR/accuracy.',
                       'paired_changes': 'Same original indices for clean/merge/v2b, class-stratified paired bootstrap; no subtraction of marginal CIs.',
                       'limits': 'Two fixed tasks, no author-population generalization. Human-only fitting fixes empirical FPR working points, not population FPR guarantees or AI recall.'},
        'batch3_preservation': 'All accepted Batch3 texts/manifests, earlier archives and approvedfigures unchanged. No test-driven prompt, threshold or sample change.',
        'remote_ci': False, 'frozen_files': list(frozen.values())}
    write_json(OUT / 'registrations/v3_batch4_registration.json', registration)
    write_json(AREA / 'verification/preflight_checks.json', {
        **provenance('independent_batch4_developer_preflight_integrity_checks'), 'status': 'passed',
        'protected_preexisting_research_files_checked': len(baseline['files']), 'changed': changed,
        'completed_distinct_development_scores': len(cases), 'test_scores_computed': 0,
        'input_test_manifest_count': 1200, 'historical_input_overlap_texts': 150,
        'all_character_means_and_neutral_fractions_recomputed': True,
        'order_statistics': 'max=s_(60),5%point=s_(57),60 humans retained; exact0.5 abstention guarded at every threshold.',
        'compatibility_events': 'One retained RADAR serialization-failure data forward repeated at zero score difference; Desklib init failure before any development forward. All failed evidence immutable.',
        'registration': ref(OUT / 'registrations/v3_batch4_registration.json')})
    print('Frozen four human-only threshold triplets;240 distinct developer scores;0 test scores;execution_authorized=false.')
    for key, item in thresholds.items():
        print(key, {name: (p['threshold'], p['fpr']['numerator'], p['abstention_rate']['numerator']) for name, p in item['points'].items()})


if __name__ == '__main__':
    main()
