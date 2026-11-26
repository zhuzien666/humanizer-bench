"""Acceptance-only recomputation, not a new experiment or selectable analysis."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from b4x_common import *
from b4x_analysis import views
from humanizer_bench.metrics.core import roc_auc, bootstrap_ci, bootstrap_ci_diff
sys.path.insert(0, str(ROOT / 'scripts'))
from analyze_essay import wilson_interval


def near(a, b):
    if abs(a - b) > 1e-12:
        raise ValueError('Independent statistical recomputation differs')


def positive(score, tau):
    return int(score != .5 and score > tau)


def main():
    data = read_json(AREA / 'batch4_statistics.json')
    sources = jsonl(AREA / 'test1200_manifest.jsonl')
    score_map = {(r['identity']['detector_key'], r['identity']['sample_id']): r['payload']['score'] for r in jsonl(EXEC / 'test_scores4800.jsonl')}
    groups = views(sources)
    cell_map = {}
    auc_checks, paired_auc_checks, paired_recall_checks = 0, 0, 0
    for cell in data['cells']:
        view, gen, key, point, condition = [cell[k] for k in ('view', 'generator', 'detector', 'working_point', 'condition')]
        h = sorted((r for r in groups[view] if r['label'] == 0), key=lambda r: r['source_id'])
        a = sorted((r for r in groups[view] if r['condition'] == condition and (gen == 'pooled' or r['generator_key'] == gen)), key=lambda r: r['source_id'])
        hs, ais = [[score_map[key, r['sample_id']] for r in x] for x in (h, a)]
        tau = cell['threshold']
        hp, ap = [positive(s, tau) for s in hs], [positive(s, tau) for s in ais]
        hn, an = hs.count(.5), ais.count(.5)
        expected = {'human_fpr': (sum(hp), len(h)), 'ai_recall': (sum(ap), len(a)),
                    'human_abstention': (hn, len(h)), 'ai_abstention': (an, len(a)),
                    'abstention_rate': (hn + an, len(h) + len(a)),
                    'accuracy': (len(h) - sum(hp) + sum(ap), len(h) + len(a))}
        for name, (k, n) in expected.items():
            metric = cell[name]
            assert (metric['numerator'], metric['denominator']) == (k, n)
            near(metric['estimate'], k / n)
            for x, y in zip(metric['wilson95'], wilson_interval(k, n)):
                near(x, y)
        truth = [0] * len(h) + [1] * len(a)
        near(cell['auroc']['estimate'], roc_auc(truth, hs + ais))
        assert cell['auroc']['denominator'] == len(h) * len(a)
        near(cell['auroc']['numerator'], cell['auroc']['wins'] + .5 * cell['auroc']['ties'])
        near(cell['auroc']['numerator'] / cell['auroc']['denominator'], cell['auroc']['estimate'])
        cell_map[view, gen, key, point, condition] = (cell, hs, ais, truth)
        if view in ('cars_full60', 'venus_full60') and gen == 'pooled' and point == 'default_0.5':
            ci = bootstrap_ci(roc_auc, truth, hs + ais, n_bootstrap=4000, seed=0, strata=truth)
            for x, y in zip(ci, cell['auroc']['bootstrap95']):
                near(x, y)
            auc_checks += 1
    for effect in data['rewrite_effects'] + data['threshold_effects']:
        view, gen, key, point = [effect[k] for k in ('view', 'generator', 'detector', 'working_point')]
        if 'after_condition' in effect:
            before = cell_map[view, gen, key, point, 'clean']
            after = cell_map[view, gen, key, point, effect['after_condition']]
        else:
            before = cell_map[view, gen, key, 'default_0.5', effect['condition']]
            after = cell_map[view, gen, key, point, effect['condition']]
        for metric, field in [('human_fpr', 'delta_fpr'), ('ai_recall', 'delta_recall'), ('accuracy', 'delta_accuracy'), ('auroc', 'delta_auroc')]:
            near(effect[field]['estimate'], after[0][metric]['estimate'] - before[0][metric]['estimate'])
        for name, index in [('human_transitions', 1), ('ai_transitions', 2)]:
            pp = [positive(s, before[0]['threshold']) for s in before[index]]
            qq = [positive(s, after[0]['threshold']) for s in after[index]]
            matrix = [[sum(x == i and y == j for x, y in zip(pp, qq)) for j in (0, 1)] for i in (0, 1)]
            assert matrix == effect[name]['counts']
        if view in ('cars_full60', 'venus_full60') and gen == 'pooled' and point == 'cal_fpr05' and effect.get('after_condition') == 'instruct_paraphrase_v2b':
            truth = before[3]
            ci = bootstrap_ci_diff(roc_auc, truth, after[1] + after[2], before[1] + before[2], n_bootstrap=4000, seed=0, strata=truth)
            for x, y in zip(ci, effect['delta_auroc']['bootstrap95']):
                near(x, y)
            paired_auc_checks += 1
            tau = before[0]['threshold']
            def recall(labels, scores):
                values = [positive(s, tau) for y, s in zip(labels, scores) if y == 1]
                return sum(values) / len(values)
            ci = bootstrap_ci_diff(recall, truth, after[1] + after[2], before[1] + before[2], n_bootstrap=4000, seed=0, strata=truth)
            for x, y in zip(ci, effect['delta_recall']['bootstrap95']):
                near(x, y)
            paired_recall_checks += 1
    atomic_json(EXEC / 'verification/independent_statistics.json', {
        **provenance('independent_batch4_statistics_acceptance'), 'status': 'passed',
        'actual_corpus_size': 1200, 'point_cells_checked': len(data['cells']),
        'all_rate_counts_and_wilson_intervals_checked': True,
        'all_auroc_points_checked_with_project_rank_sum': True,
        'all_paired_point_effects_and_bidirectional_matrices_checked': len(data['rewrite_effects']) + len(data['threshold_effects']),
        'project_core_reference_bootstrap_4000_seed0': {'auroc_intervals': auc_checks, 'paired_auroc_intervals': paired_auc_checks, 'paired_cal05_v2b_recall_intervals': paired_recall_checks},
        'tolerance': 1e-12, 'checker': ref(Path(__file__)),
        'statistics': ref(AREA / 'batch4_statistics.json'), 'no_model_forwards': True})
    print('Independent checks passed:', len(data['cells']), 'cells;', auc_checks + paired_auc_checks + paired_recall_checks, 'core4000-bootstrap intervals.', flush=True)


if __name__ == '__main__':
    main()
