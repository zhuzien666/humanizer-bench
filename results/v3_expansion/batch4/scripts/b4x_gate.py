"""Strict accepted-offline-v2 replay. Runtime metadata is not chunk identity."""
import math
from b4x_common import ROOT, AREA, EXEC, KEYS, atomic_json, checked_record, identity, jsonl, provenance, read_json, ref, score_path

NAMES = {'fast': 'fast_detect_gpt_fulltext_charmean', 'hc3': 'hc3_roberta_fulltext_charmean'}


def compare_history(new, old):
    if not math.isclose(new['score'], old['score'], rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError('Document score exceeds frozen1e-12 replay tolerance')
    if new['prediction'] != old['prediction'] or new['abstained'] != old['abstained']:
        raise ValueError('Default decision/abstention differs')
    if new['details']['neutral_character_fraction'] != old['details']['neutral_character_fraction']:
        raise ValueError('Neutral character fraction differs')
    a, b = new['details']['chunks'], old['details']['chunks']
    signature = lambda chunks: [{k: c[k] for k in ('start', 'end', 'text', 'tokens')} for c in chunks]
    if signature(a) != signature(b):
        raise ValueError('Chunk spans/text/token counts differ')
    for new_chunk, old_chunk in zip(a, b):
        if not math.isclose(new_chunk['score'], old_chunk['score'], rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError('Native chunk score exceeds frozen1e-12 tolerance')


def expected_rows(key):
    plan = read_json(AREA / 'legacy_overlap_plan.json')
    archives = {}
    for source in plan['legacy_archives']:
        rows = jsonl(ROOT / source['score_archive']['path'])
        archives[source['generator_view']] = {(r['row_id'], r['condition']): r for r in rows
                                               if r['detector'] == NAMES[key] and r['condition'] in ('clean', 'sentence_merge')}
    result = {}
    for match in plan['mapping']:
        row = archives[match['legacy_generator_view']][(match['legacy_row_id'], match['condition'])]
        if row['text_sha256'] != match['text_sha256'] or row['label'] != match['label']:
            raise ValueError('Registered historical input identity differs')
        result.setdefault(match['new_sample_id'], []).append(row)
    if len(result) != 150 or sum(map(len, result.values())) != 240:
        raise ValueError('Historical overlap count differs')
    return result


def finalize_gate():
    manifest = {r['sample_id']: r for r in jsonl(AREA / 'test1200_manifest.jsonl')}
    matches, maximum = 0, 0.
    for key in ('fast', 'hc3'):
        for sample_id, old_rows in expected_rows(key).items():
            row = checked_record(score_path(key, sample_id), identity(key, manifest[sample_id]))
            for old in old_rows:
                compare_history(row['payload'], old)
                maximum = max(maximum, abs(row['payload']['score'] - old['score']))
                matches += 1
    if matches != 480:
        raise ValueError('Expected480 accepted historical row comparisons')
    path = EXEC / 'history_gate_passed.json'
    if not path.exists():
        atomic_json(path, {**provenance('accepted_historical_overlap_replay_gate'), 'status': 'passed',
                    'unique_texts': 150, 'unique_new_detector_scores': 300, 'historical_rows_compared': matches,
                    'maximum_absolute_score_difference': maximum, 'relative_tolerance': 1e-12, 'absolute_tolerance': 1e-12,
                    'default_decisions_abstention_chunk_identity_neutral_fraction': 'exact',
                    'wall_clock_metadata_compared': False,
                    'scope': 'Only accepted offline-v2 clean/merge rows; no reset, retuning, v1 partial rows or historical instruction rewrite substitution.'})
    print('Historical replay gate passed:',matches,'comparisons; max score difference',maximum, flush=True)
