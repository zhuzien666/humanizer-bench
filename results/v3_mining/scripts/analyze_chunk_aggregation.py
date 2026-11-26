"""WP1.1: recompute four aggregation rules without tokenizer/model inference."""
from collections import defaultdict
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import (OUT, aggregate, cell_metrics, paired_metrics, distribution,
                           execute, rate, bootstrap_ci_diff, accuracy)

STRATEGIES = ('first_chunk_only', 'char_weighted_mean', 'max_chunk', 'min_chunk')


def analyze(data):
    cells, validation = [], []
    reference = {(c['generator'], c['detector_index'], c['attack_index']): c for c in data['reference']['cells']}
    for name, groups in data['groups'].items():
        for (detector, attack), rows in groups.items():
            labels = [r['label'] for r in rows]
            saved = [r['score'] for r in rows]
            weighted = [aggregate(r['details']['chunks'], 'char_weighted_mean') for r in rows]
            cell = {'generator': name, 'detector': rows[0]['detector'], 'detector_index': detector,
                    'condition': rows[0]['condition'], 'attack_index': attack,
                    'n': len(rows), 'human_n': labels.count(0), 'ai_n': labels.count(1), 'strategies': {}}
            for strategy in STRATEGIES:
                scores = [aggregate(r['details']['chunks'], strategy) for r in rows]
                cell['strategies'][strategy] = cell_metrics(labels, scores, weighted)
                if strategy == 'first_chunk_only':
                    cell['first_minus_fulltext'] = paired_metrics(labels, scores, weighted)
                    agreement = [int((s > .5) == (w > .5)) for s, w in zip(scores, weighted)]
                    cell['first_minus_fulltext']['decision_agreement'] = {
                        'estimate': sum(agreement) / len(agreement) - 1,
                        'paired_bootstrap_95': list(bootstrap_ci_diff(accuracy, [1] * len(rows), agreement,
                            [1] * len(rows), strata=labels, n_bootstrap=4000, seed=0))}
            old = reference[name, detector, attack]
            new = cell['strategies']['char_weighted_mean']
            differences = {key: abs(new[key]['estimate'] - old[{'recall': 'tpr'}.get(key, key)])
                           for key in ('accuracy', 'fpr', 'recall', 'auc', 'abstention_rate')}
            for key, original_key, interval in [('accuracy', 'accuracy_bootstrap_95', 'bootstrap_95'),
                                               ('auc', 'auc_bootstrap_95', 'bootstrap_95'),
                                               ('fpr', 'fpr_wilson_95', 'wilson_95'),
                                               ('recall', 'tpr_wilson_95', 'wilson_95')]:
                differences[original_key] = max(abs(a - b) for a, b in zip(new[key][interval], old[original_key]))
            score_error = max(abs(a - b) for a, b in zip(saved, weighted))
            if max([score_error, *differences.values()]) > 1e-12:
                raise ValueError('Weighted analysis differs from accepted analysis')
            validation.append({'generator': name, 'detector_index': detector, 'attack_index': attack,
                               'max_score_abs_error': score_error, 'metric_abs_errors': differences,
                               'prediction_agreement': rate(sum((a > .5) == (b > .5) for a, b in zip(saved, weighted)), len(rows)),
                               'abstention_agreement': rate(sum((a == .5) == (b == .5) for a, b in zip(saved, weighted)), len(rows))})
            cells.append(cell)
    drift = defaultdict(list)
    for name, rows in data['scores'].items():
        for row in rows:
            if row['label'] == 0 and (name != 'qwen' or row['attack_index'] is not None):
                continue  # Shared unchanged human references count once, clean only.
            group = 'Human' if row['label'] == 0 else name.title()
            for index, chunk in enumerate(row['details']['chunks']):
                base = (row['detector'], group, row['condition'])
                drift[(*base, str(index + 1))].append((row['source'], chunk['score']))
                if index > 0:
                    drift[(*base, '2+')].append((row['source'], chunk['score']))
    position = [{'detector': d, 'group': g, 'condition': c, 'chunk_index': i,
                 'unique_documents': len({s for s, _ in values}), 'chunk_scores': distribution([v for _, v in values])}
                for (d, g, c, i), values in sorted(drift.items())]
    result = {'cells': cells, 'weighted_validation': validation, 'chunk_position_drift': position,
              'position_scope': 'Unweighted descriptive chunk-score medians/IQR, not independent observations. Chunk2+ pools later chunks; long essays contribute more chunks. Human clean references deduplicated across generators and conditions.',
              'aggregation_definitions': {'first_chunk_only': 'First saved contiguous chunk, <=512 native tokens including special tokens; not exactly first512 for every essay.',
                  'char_weighted_mean': 'fsum((end-start)*score)/covered characters; mixed-evidence exact0.5 shifted one ULP toward0 to preserve non-abstention tie rule.',
                  'max_chunk': 'Maximum saved chunk score; exact0.5 treated operationally as neutral.',
                  'min_chunk': 'Minimum saved chunk score; exact0.5 treated operationally as neutral.'},
              'difference_direction': 'first_chunk_only minus char_weighted_mean; paired class-stratified bootstrap4000 seed0',
              'scope': 'Posthoc sensitivity only, no preferred rule selected from test scores; fixed0.5 unchanged.'}
    lines = ['# Chunk aggregation sensitivity', '',
             'Frozen threshold0.5, strict `>`. Fractions show counts. Each accuracy/FPR is accompanied by abstention. Human controls are shared, not independent replications.', '',
             '| Generator | Detector | Condition | Rule | Accuracy | Human FPR | AI recall | AUROC | Abstain | Agreement |',
             '|---|---|---|---|---|---|---|---|---|---|']
    def count(m):
        return f"{m['numerator']}/{m['denominator']} ({m['estimate']:.4f})"
    for c in cells:
        for strategy, m in c['strategies'].items():
            lines.append('| ' + ' | '.join([c['generator'], c['detector'], c['condition'], strategy,
                count(m['accuracy']), count(m['fpr']), count(m['recall']), f"{m['auc']['estimate']:.6f}",
                count(m['abstention_rate']), count(m['decision_agreement'])]) + ' |')
    lines += ['', 'All Wilson intervals, bootstrap intervals and paired first-minus-fulltext contrasts are in `chunk_aggregation_sensitivity.json`. Chunk counts are tokenizer-specific.']
    (OUT / 'chunk_aggregation_summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    execute('chunk_aggregation_sensitivity.json', 'offline_chunk_aggregation_sensitivity', analyze)
