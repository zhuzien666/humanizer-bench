"""Requested presentation-only revisions; no model inference or method selection."""
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import sys

ROOT = Path(__file__).resolve().parents[3]
EXPANSION = ROOT / 'results/v3_expansion'
sys.dont_write_bytecode = True
os.environ['MPLCONFIGDIR'] = str(EXPANSION / 'verification/mplcache')
os.environ['XDG_CACHE_HOME'] = str(EXPANSION / 'verification/render_cache')
sys.path.insert(0, str(ROOT / 'results/v3_mining/scripts'))
import plot_diagnostic_figures as prior
from mining_common import load_archive, ref, sha, write_json
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, PercentFormatter
import matplotlib.pyplot as plt


def truncation_with_auc(sensitivity, save):
    fig, axes = plt.subplots(2, 3, figsize=(11.8, 6.9), layout='constrained',
                             gridspec_kw={'width_ratios': [.75, 1.6, 1.6]})
    rules = prior.RULES
    all_auc_lowers = [c['strategies'][s]['auc']['bootstrap_95'][0] for c in sensitivity['cells'] for s, *_ in rules]
    auc_min = max(0., math.floor((min(all_auc_lowers) - .015) * 10) / 10)
    for d in (0, 1):
        human = next(c for c in sensitivity['cells'] if (c['generator'], c['detector_index'], c['attack_index']) == ('qwen', d, None))
        ai = sorted([c for c in sensitivity['cells'] if c['detector_index'] == d],
                    key=lambda c: (0 if c['generator'] == 'qwen' else 1, -1 if c['attack_index'] is None else c['attack_index']))
        for column, metric, cells in [(0, 'fpr', [human]), (1, 'recall', ai), (2, 'auc', ai)]:
            ax = axes[d, column]
            for i, cell in enumerate(cells):
                values = [cell['strategies'][s][metric]['estimate'] for s, *_ in rules]
                ax.plot(values, [i - .105, i + .105], color='#B3BCC4', lw=1, zorder=1)
                for offset, (strategy, color, marker, _) in zip((-.105, .105), rules):
                    m = cell['strategies'][strategy][metric]
                    lo, hi = m['bootstrap_95' if metric == 'auc' else 'wilson_95']
                    value = m['estimate']
                    ax.errorbar(value, i + offset, xerr=[[max(0., value - lo)], [max(0., hi - value)]],
                                color=color, marker=marker, ms=4, capsize=2, lw=.8, linestyle='none')
                    label = f"{value:.4f}" if metric == 'auc' else f"{m['numerator']}/{m['denominator']}"
                    ax.text(1.025 if metric == 'auc' else 1.06, i + offset, label, fontsize=7, va='center')
            if metric == 'auc':
                ax.set_xlim(auc_min, 1.16)
                ax.set_xticks([v / 10 for v in range(round(auc_min * 10), 11)])
                ax.set_xlabel('AUROC · ranking across thresholds')
            else:
                ax.set_xlim(-.04, 1.3)
                ax.set_xticks([0, .5, 1] if metric == 'fpr' else [0, .25, .5, .75, 1])
                ax.xaxis.set_major_formatter(PercentFormatter(1))
                ax.set_xlabel('Human FPR' if metric == 'fpr' else 'AI recall')
            labels = ['Shared humans'] if metric == 'fpr' else [c['generator'].title() + ' · ' +
                {'clean': 'clean', 'sentence_merge': 'merge', 'instruct_paraphrase': 'instruction'}[c['condition']] for c in cells]
            ax.set(yticks=range(len(cells)), yticklabels=labels, ylim=(len(cells) - .45, -.55))
            ax.tick_params(axis='y', labelsize=7.7)
            ax.grid(axis='x', color='#E2E5E8', lw=.5)
            ax.set_title(prior.DETECTORS[d] + '\n' + ('Frozen-threshold decisions' if metric != 'auc' else 'Threshold-independent ranking'), loc='left', fontsize=8.8)
    fig.legend(handles=[Line2D([], [], color=c, marker=m, ls='', label=label) for _, c, m, label in rules],
               loc='outside upper right', ncol=2, frameon=False, fontsize=8)
    fig.suptitle('Truncation can preserve decisions while degrading ranking', fontsize=12, x=.015, ha='left')
    abstentions = sorted({(c['strategies'][s]['abstention_rate']['numerator'], c['strategies'][s]['abstention_rate']['denominator'])
                          for c in sensitivity['cells'] for s, *_ in rules})
    text = ', '.join(f'{a}/{n}' for a, n in abstentions)
    fig.supxlabel('FPR/recall: Wilson 95% intervals at frozen0.5. AUROC: class-stratified bootstrap 95% intervals (4000, seed0).\n'
                  f'Abstention {text} per cell. Shared human controls count once; boundary bootstrap intervals are not population certainty.', fontsize=7.8)
    return save(fig, 'fig4_truncation_vs_fulltext')


def main():
    data = load_archive()  # Accepted archive only; isolated from prospective pilot.
    sensitivity_path = ROOT / 'results/v3_mining/chunk_aggregation_sensitivity.json'
    transition_path = ROOT / 'results/v3_mining/transition_anatomy.json'
    sensitivity, transitions = [json.loads(p.read_text()) for p in (sensitivity_path, transition_path)]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.spines.top': False,
                         'axes.spines.right': False, 'pdf.fonttype': 42, 'savefig.dpi': 300})
    before = json.loads((EXPANSION / 'verification/preexisting_files.json').read_text())
    allowed = set(before['only_authorized_existing_file_updates'])
    inputs = [ref(sensitivity_path), ref(transition_path), ref(Path(__file__)),
              ref(ROOT / 'results/v3_mining/scripts/plot_diagnostic_figures.py'),
              ref(ROOT / 'results/v3_mining/figure_manifest.json')]
    figures = {}

    def save_revision(fig, stem):
        if stem == 'fig2_score_distributions':
            for index, ax in enumerate(fig.axes):
                d, g = index // 2, ('qwen', 'mistral')[index % 2]
                rows = data['groups'][g][d, None]
                nh = sum(r['label'] == 0 for r in rows)
                na = sum(r['label'] == 1 for r in rows)
                fp = sum(r['label'] == 0 and r['score'] > data['reference']['threshold'] for r in rows)
                tp = sum(r['label'] == 1 and r['score'] > data['reference']['threshold'] for r in rows)
                c = next(c for c in data['reference']['cells'] if (c['generator'], c['detector_index'], c['attack_index']) == (g, d, None))
                ax.set_title(f"{prior.DETECTORS[d]} · {g.title()}\nFPR {fp}/{nh} | AI recall {tp}/{na} | AUROC {c['auc']:.4f}", loc='left', fontsize=8.9)
            neutral = sorted({(c['abstention_rate'], c['n']) for c in data['reference']['cells'] if c['attack_index'] is None})
            summary = ', '.join(f'{round(a * n)}/{n}' for a, n in neutral)
            fig.supxlabel(f"Dashed line: frozen score > {data['reference']['threshold']:g}. HC3 uses symlog. Shared humans appear twice. Abstention {summary} per cell.", fontsize=7.8)
        if stem == 'fig3_transitions_and_edit_intensity':
            for d, ax in enumerate((fig.axes[0], fig.axes[2])):
                selected = [c for c in transitions['cells'] if c['detector_index'] == d]
                maximum = max(c['matrix'][state]['rate_of_all_ai']['numerator'] for c in selected for state in ('TP->FN', 'FN->TP'))
                extent = max(2, 2 * math.ceil(maximum / 2))
                ax.set_xlim(-extent - .6, extent + .6)
                ax.set_xticks(range(-extent, extent + 1, 2))
                ax.xaxis.set_major_formatter(FuncFormatter(lambda value, pos: f'{abs(value):.0f}'))
            merge_values = [r['token_dissimilarity'] for r in transitions['edit_score_rows'] if r['attack_index'] == 0 and r['detector_index'] == 0]
            band = statistics.median(merge_values)
            for text in fig.texts:
                if text.get_text().startswith('All AI outputs retained'):
                    text.set_text(text.get_text() + f'\nThe orange band near x≈{band:.2f} includes sentence_merge, not instruction rewrites alone.')
                    text.set_position((.5, .004))
                    text.set_verticalalignment('bottom')
                    text.set_fontsize(7.5)
        outputs = []
        for extension in ('png', 'pdf'):
            path = ROOT / 'results/v3_mining/figures' / (stem + '.' + extension)
            if path.relative_to(ROOT).as_posix() not in allowed:
                raise ValueError('Unauthorized existing file update')
            fig.savefig(path, dpi=300, facecolor='white', metadata={'Creator': 'humanizer-bench requested diagnostic revision'})
            outputs.append(ref(path))
        plt.close(fig)
        figures[stem] = {'inputs': inputs, 'outputs': outputs,
                         'previous_outputs': [{'path': 'results/v3_expansion/figure_revision/before/' + Path(p['path']).name,
                                               'sha256': before['files'][p['path']]} for p in outputs]}
        return outputs

    prior.save = save_revision
    prior.fig2(data)
    prior.fig3(transitions)
    truncation_with_auc(sensitivity, save_revision)
    report = {'kind': 'requested_presentation_only_figure_revision', 'utc_timestamp': datetime.now(timezone.utc).isoformat(),
              'figures': figures, 'numeric_source_policy': 'All plotted counts, rates and intervals read from accepted archive/JSON; no resampling, scoring, retuning or sample changes.',
              'supersession_note': 'Original mining figure manifests and review ZIP remain unchanged records of the previous revision. This manifest describes only the six explicitly authorized updated figure files.',
              'scope_boundary': 'Accepted test-score files are used here only for requested presentation. This process is separate from corpus/model/prompt preflight and supplies no choices to the new rewrite protocol.'}
    write_json(EXPANSION / 'figure_revision/figure_manifest.json', report)
    shutil.rmtree(EXPANSION / 'verification/mplcache', ignore_errors=True)
    shutil.rmtree(EXPANSION / 'verification/render_cache', ignore_errors=True)
    print('Updated six authorized figure files; prior figures and manifests retained')


if __name__ == '__main__':
    main()
