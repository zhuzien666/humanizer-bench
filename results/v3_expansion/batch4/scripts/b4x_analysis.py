"""Archive-only multi-threshold analysis. No detector or model imports."""
import csv
import io
import statistics
from b4x_common import *
from b4x_stats import auc_summary, cell, paired_effect

POINTS = ('default_0.5', 'cal_fpr_strict', 'cal_fpr05')
TASKS = ('asap2:23349', 'asap2:IN3_exploring_venus')


def save_text(path, value):
    if not path.resolve().is_relative_to(AREA):
        raise ValueError('Output must stay in Batch4')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        stream.write(value)


def save_csv(path, rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    save_text(path, stream.getvalue())


def load_archive():
    verify_authorization()
    seal = read_json(EXEC / 'scores_integrity.json')
    if seal['status'] != 'passed' or ref(EXEC / 'test_scores4800.jsonl') != seal['archive']:
        raise ValueError('No complete sealed score archive')
    sources = jsonl(AREA / 'test1200_manifest.jsonl')
    rows = jsonl(EXEC / 'test_scores4800.jsonl')
    scores = {(r['identity']['detector_key'], r['identity']['sample_id']): r['payload']['score'] for r in rows}
    if len(rows) != 4800 or len(scores) != 4800:
        raise ValueError('Incomplete or duplicate score archive')
    return sources, scores


def views(sources):
    plan = read_json(AREA / 'legacy_overlap_plan.json')
    old_ids = {m['new_sample_id'] for m in plan['mapping']}
    old_sources = {r['source_id'] for r in sources if r['sample_id'] in old_ids}
    return {
        'cars_full60': [r for r in sources if r['task_id'] == TASKS[0]],
        'venus_full60': [r for r in sources if r['task_id'] == TASKS[1]],
        'cars_legacy30': [r for r in sources if r['task_id'] == TASKS[0] and r['source_id'] in old_sources],
        'cars_qm_full60': [r for r in sources if r['task_id'] == TASKS[0] and (r['label'] == 0 or r['generator_key'] in ('qwen', 'mistral'))],
    }


def main():
    sources, scores = load_archive()
    registration = read_json(BASE)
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
    quality = [r['payload'] for r in jsonl(OUT / 'rewrites_quality_v3.jsonl') if r['identity']['condition'] == 'instruct_paraphrase_v2b']
    if len(quality) != 360:
        raise ValueError('All360 v2b outputs must remain included')
    report = {**provenance('batch4_frozen_test_offline_statistics'), 'status': 'completed',
              'actual_corpus_size': 1200, 'detector_scores': 4800, 'registration': ref(BASE), 'authorization': ref(AUTH),
              'score_archive': ref(EXEC / 'test_scores4800.jsonl'), 'bootstrap': {'draws': 4000, 'seed': 0,
              'method': 'class-stratified percentile, paired same source; Python Random seed and floor quantiles match project metrics.core',
              'auroc_wilson': 'Not applicable. Shared essay pairs are dependent; use class-stratified bootstrap.'},
              'views': definitions, 'cells': cells, 'rewrite_effects': rewrites,
              'threshold_effects': threshold_changes, 'threshold_transport': transport,
              'v2b_quality_context': {'n_all_retained': 360, 'effective_edit_n': sum(q['edit']['effective_edit'] for q in quality),
              'token_dissimilarity_median': statistics.median(q['edit']['token_dissimilarity'] for q in quality),
              'semantic_cosine_median': statistics.median(q['semantic']['cosine'] for q in quality),
              'delta_ppl_median': statistics.median(q['fluency']['delta_ppl'] for q in quality),
              'human_review_status': 'Not yet supplied. No strict meaning-preservation claim.'},
              'comparison_cautions': ['Do not compare cars_legacy30 Qwen/Mistral pooled directly with cars_full60 three-family pooled as pure sample-size effect. Use cars_qm_full60 and per-generator rows.',
                                      'Cars legacy30 vs full60 are nested, not independent samples; descriptive comparison only.',
                                      'Repeated human rows across generator/condition views do not increase human N.',
                                      'AI families are fixed strata for reporting, not new independent human samples.',
                                      'Intervals are pointwise, not multiplicity-adjusted; no score-based sample exclusions or threshold retuning.']}
    atomic_json(AREA / 'batch4_statistics.json', report)
    flat = []
    for row in cells:
        item = {k: row[k] for k in ('view', 'task_id', 'generator', 'detector', 'working_point', 'threshold', 'condition')}
        for metric in ('human_fpr', 'ai_recall', 'auroc', 'human_abstention', 'ai_abstention', 'abstention_rate', 'accuracy'):
            value = row[metric]
            item.update({metric + '_n': value['numerator'], metric + '_d': value['denominator'], metric: value['estimate']})
            ci = value['bootstrap95'] if metric == 'auroc' else value['wilson95']
            item[metric + '_ci_low'], item[metric + '_ci_high'] = ci
        flat.append(item)
    save_csv(AREA / 'batch4_full_matrix.csv', flat)
    flat_effects = []
    for row in rewrites + threshold_changes:
        item = {k: row.get(k, '') for k in ('view', 'task_id', 'generator', 'detector', 'working_point', 'threshold', 'before_condition', 'after_condition', 'condition', 'before_working_point')}
        for m in ('delta_recall', 'delta_fpr', 'delta_accuracy', 'delta_auroc'):
            item[m] = row[m]['estimate']
            item[m + '_ci_low'], item[m + '_ci_high'] = row[m]['bootstrap95']
        for i in (0, 1):
            for j in (0, 1):
                item['ai_transition_' + str(i) + str(j)] = row['ai_transitions']['counts'][i][j]
        flat_effects.append(item)
    save_csv(AREA / 'batch4_paired_effects.csv', flat_effects)
    print('Offline analysis:', len(cells), 'cells,', len(rewrites), 'rewrite contrasts,', len(threshold_changes), 'threshold contrasts', flush=True)


if __name__ == '__main__':
    main()
