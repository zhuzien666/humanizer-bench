"""Recompute the frozen study from text-free scores, then verify every derived cell."""
import argparse
import csv
import math
from pathlib import Path
import statistics
import time
from .io import CONDITIONS, DATA, KEYS, jsonl, provenance, read_json, verify_data, write_json
from .statistics import auc_summary, cell, paired_effect

POINTS = ('default_0.5', 'cal_fpr_strict', 'cal_fpr05')
TASKS = ('asap2:23349', 'asap2:IN3_exploring_venus')


def load_archive(data):
    verify_data(data)
    with (data / 'sample_index.csv').open(newline='') as stream:
        sources = list(csv.DictReader(stream))
    for source in sources:
        source['label'] = int(source['label'])
        source['generator_key'] = source['generator_key'] or None
        source['nested_reference_subset'] = int(source['nested_reference_subset'])
    with (data / 'document_scores.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    scores = {(r['detector'], r['sample_id']): float(r['score']) for r in rows}
    if len(sources) != 1200 or len({s['sample_id'] for s in sources}) != 1200 or len(scores) != len(rows) or len(rows) != 4800:
        raise ValueError('Incomplete or duplicated frozen inputs/scores')
    if any(not math.isfinite(s) or not 0 <= s <= 1 for s in scores.values()):
        raise ValueError('Non-finite or unbounded archived score')
    for key in KEYS:
        if {sample for detector, sample in scores if detector == key} != {s['sample_id'] for s in sources}:
            raise ValueError('Detector score coverage differs')
    return sources, scores


def views(sources):
    return {
        'cars_full60': [r for r in sources if r['task_id'] == TASKS[0]],
        'venus_full60': [r for r in sources if r['task_id'] == TASKS[1]],
        'cars_legacy30': [r for r in sources if r['task_id'] == TASKS[0] and r['nested_reference_subset']],
        'cars_qm_full60': [r for r in sources if r['task_id'] == TASKS[0] and (r['label'] == 0 or r['generator_key'] in ('qwen', 'mistral'))],
    }


def verify_thresholds(data, registration):
    with (data / 'development_scores.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 240:
        raise ValueError('Development denominator differs')
    for key in KEYS:
        values = sorted(float(r['score']) for r in rows if r['detector'] == key)
        if len(values) != 60:
            raise ValueError('Require 60 development humans per detector')
        expected = {'default_0.5': 0.5, 'cal_fpr_strict': values[59], 'cal_fpr05': values[56]}
        for point, threshold in expected.items():
            frozen = registration['thresholds'][key][point]
            if threshold.hex() != float(frozen['threshold']).hex():
                raise ValueError('Frozen order-statistic threshold differs: ' + key + '/' + point)
            if sum(v != .5 and v > threshold for v in values) != frozen['fpr']['numerator']:
                raise ValueError('Development exceedance count differs')


def recompute(data):
    sources, scores = load_archive(data)
    registration = read_json(data / 'thresholds.json')
    verify_thresholds(data, registration)
    cells, rewrites, transport, threshold_changes, definitions = [], [], [], [], []
    for view, subset in views(sources).items():
            human = sorted((r for r in subset if r['label'] == 0), key=lambda r: r['source_id'])
            generators = sorted({r['generator_key'] for r in subset if r['label'] == 1})
            expected_h, expected_per = (30, 30) if view == 'cars_legacy30' else (60, 60)
            if len(human) != expected_h:
                raise ValueError('Human view count differs')
            definitions.append({'view': view, 'task_id': human[0]['task_id'], 'human_n': len(human),
                                'generators': generators, 'per_generator_per_condition': expected_per,
                                'scope': 'Old Qwen/Mistral source subset with NEW v2b outputs; no legacy Gemma exists' if view == 'cars_legacy30' else 'frozen view'})
            for group in ['pooled'] + generators:
                ai = {}
                for condition in CONDITIONS:
                    rows = sorted((r for r in subset if r['condition'] == condition and (group == 'pooled' or r['generator_key'] == group)), key=lambda r: r['source_id'])
                    if len(rows) != expected_per * (len(generators) if group == 'pooled' else 1):
                        raise ValueError('AI view count differs')
                    ai[condition] = rows
                ids = [[r['source_id'] for r in ai[c]] for c in CONDITIONS]
                if ids[0] != ids[1] or ids[0] != ids[2]:
                    raise ValueError('Rewrites are not paired by source identity')
                for key in KEYS:
                    hs = [scores[key, r['sample_id']] for r in human]
                    ais = {c: [scores[key, r['sample_id']] for r in ai[c]] for c in CONDITIONS}
                    aucs = {c: auc_summary(hs, ais[c]) for c in CONDITIONS}
                    for point in POINTS:
                        frozen = registration['thresholds'][key][point]
                        tau = frozen['threshold']
                        prefix = {'view': view, 'task_id': human[0]['task_id'], 'generator': group,
                                  'detector': key, 'working_point': point, 'threshold': tau}
                        for condition in CONDITIONS:
                            value = {**prefix, 'condition': condition, **cell(hs, ais[condition], tau, aucs[condition])}
                            cells.append(value)
                            if view in ('cars_full60', 'venus_full60') and group == 'pooled':
                                drift = value['human_fpr']['estimate'] - frozen['fpr']['estimate']
                                transport.append({**prefix, 'condition': condition,
                                                  'development_fitted_fpr': frozen['fpr'], 'test_fpr': value['human_fpr'],
                                                  'fpr_drift_percentage_points': 100 * drift,
                                                  'test_recall': value['ai_recall'], 'abstention_rate': value['abstention_rate'],
                                                  'caveat': 'Development FPR is fitted, not a population guarantee; test Wilson interval only.'})
                        for condition in CONDITIONS[1:]:
                            rewrites.append({**prefix, 'before_condition': 'clean', 'after_condition': condition,
                                             **paired_effect(hs, ais['clean'], hs, ais[condition], tau, tau)})
                        if point != 'default_0.5':
                            for condition in CONDITIONS:
                                threshold_changes.append({**prefix, 'condition': condition, 'before_working_point': 'default_0.5',
                                                           **paired_effect(hs, ais[condition], hs, ais[condition], .5, tau)})

    quality = [r for r in jsonl(data / 'quality_metrics.jsonl') if r['condition'] == 'instruct_paraphrase_v2b']
    if len(quality) != 360:
        raise ValueError('All 360 v2b outputs must remain included')
    return {
        'actual_corpus_size': len(sources), 'detector_scores': len(scores), 'views': definitions,
        'cells': cells, 'rewrite_effects': rewrites, 'threshold_effects': threshold_changes,
        'threshold_transport': transport,
        'v2b_quality_context': {
            'n_all_retained': len(quality), 'effective_edit_n': sum(r['edit']['effective_edit'] for r in quality),
            'token_dissimilarity_median': statistics.median(r['edit']['token_dissimilarity'] for r in quality),
            'semantic_cosine_median': statistics.median(r['semantic_cosine'] for r in quality),
            'delta_ppl_median': statistics.median(r['delta_ppl'] for r in quality)}}


def compare(actual, expected, path='result'):
    """Reject schema/count changes and numeric drift, including interval endpoints."""
    if isinstance(actual, dict):
        if not isinstance(expected, dict) or actual.keys() != expected.keys():
            raise ValueError('Result schema differs at ' + path)
        return sum(compare(v, expected[k], path + '.' + k) for k, v in actual.items())
    if isinstance(actual, list):
        if not isinstance(expected, list) or len(actual) != len(expected):
            raise ValueError('Result length differs at ' + path)
        return sum(compare(a, b, path + '[' + str(i) + ']') for i, (a, b) in enumerate(zip(actual, expected)))
    if isinstance(actual, float):
        if not isinstance(expected, (int, float)) or not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError('Numeric result differs at ' + path + ': ' + repr(actual) + ' vs ' + repr(expected))
    elif actual != expected:
        raise ValueError('Result differs at ' + path)
    return int(isinstance(actual, (int, float)) and not isinstance(actual, bool))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DATA)
    parser.add_argument('--verify', action='store_true', help='compare every recomputed scalar with the frozen numerical results')
    parser.add_argument('--out', type=Path, help='optional new JSON output file; never overwrite an existing file')
    args = parser.parse_args()
    started = time.perf_counter()
    result = recompute(args.data)
    count = 0
    if args.verify:
        expected = read_json(args.data / 'expected_results.json')
        count = compare(result, {key: expected[key] for key in result})
    receipt = {'status': 'verified' if args.verify else 'completed', **provenance(),
               'numeric_values_checked': count, 'wall_clock_seconds': time.perf_counter() - started,
               'results': result}
    if args.out:
        target = args.out.resolve()
        if target.is_relative_to(args.data.resolve()):
            raise ValueError('Do not overwrite the frozen data directory')
        write_json(target, receipt)
    print('Recomputed', len(result['cells']), 'cells,', len(result['rewrite_effects']),
          'rewrite contrasts and', len(result['threshold_effects']), 'threshold contrasts;',
          count, 'numeric values checked')


if __name__ == '__main__':
    main()
