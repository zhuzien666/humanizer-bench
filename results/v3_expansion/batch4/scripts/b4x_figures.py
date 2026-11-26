"""New paper figures, separate from the approved v3_mining figures."""
import os
import sys
from pathlib import Path
from b4x_common import AREA, EXEC, atomic_json, provenance, read_json, ref, verify_authorization
os.environ['MPLCONFIGDIR'] = str(EXEC / 'plot_cache')
os.environ['XDG_CACHE_HOME'] = str(EXEC / 'plot_cache')
sys.path.insert(0, str(EXEC / 'plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

COLORS = {'fast': '#26739B', 'hc3': '#D07422', 'radar': '#368663', 'desklib': '#9457A4'}
LABELS = {'fast': 'Fast', 'hc3': 'HC3', 'radar': 'RADAR', 'desklib': 'Desklib'}
POINTS = ('default_0.5', 'cal_fpr_strict', 'cal_fpr05')
P_LABELS = ('Default 0.5', 'Cal strict (0/60)', 'Cal 5% (3/60)')
MARKERS = ('o', 's', '^')
FIGURES = AREA / 'figures'


def style():
    # Preserve the accepted paper figures' typography rather than introducing a new font.
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.spines.top': False,
                         'axes.spines.right': False, 'pdf.fonttype': 42, 'savefig.dpi': 300})


def bar(ax, x, value, color, marker='o', offset=0., label=None):
    low, high = value.get('bootstrap95', value.get('wilson95'))
    y = value['estimate']
    ax.errorbar(x + offset, y, yerr=[[max(0., y - low)], [max(0., high - y)]],
                color=color, marker=marker, capsize=3, ms=5, lw=1.1, label=label)


def finish(fig, name, outputs):
    for ext in ('png', 'pdf'):
        path = FIGURES / (name + '.' + ext)
        if path.exists():
            raise ValueError('Never overwrite an existing figure')
        fig.savefig(path, bbox_inches='tight', facecolor='white')
        outputs.append(ref(path))
    plt.close(fig)


def main():
    verify_authorization()
    data = read_json(AREA / 'batch4_statistics.json')
    cells = {(r['view'], r['generator'], r['detector'], r['working_point'], r['condition']): r for r in data['cells']}
    def get(view, key, point, condition):
        return cells[view, 'pooled', key, point, condition]
    FIGURES.mkdir(parents=True, exist_ok=True)
    style()
    outputs = []
    from b4x_common import BASE
    registration = read_json(BASE)
    fig, axes = plt.subplots(2, 2, figsize=(10.6, 7), sharey=True)
    for ax, key in zip(axes.flat, COLORS):
        for j, point in enumerate(POINTS):
            values = [registration['thresholds'][key][point]['fpr']] + [get(v, key, point, 'clean')['human_fpr'] for v in ('cars_full60', 'venus_full60')]
            for i, value in enumerate(values):
                bar(ax, i, value, list(COLORS.values())[j], MARKERS[j], (j - 1) * .13, P_LABELS[j] if i == 0 else None)
            ax.plot(np.arange(3) + (j - 1) * .13, [v['estimate'] for v in values], color=list(COLORS.values())[j], alpha=.45, lw=.8)
        ax.set_title(LABELS[key], loc='left')
        ax.set_xticks(range(3), ['Dev 23337\n(fitted)', 'Cars 23349\n(held out)', 'Venus\n(held out)'])
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_ylim(-.02, 1.02)
        ax.grid(axis='y', alpha=.17)
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.supylabel('Human false-positive rate (60 essays per split)')
    fig.suptitle('A development-set false-positive target need not transfer across prompts', x=.04, ha='left')
    fig.tight_layout(rect=(.02, .03, 1, .96))
    fig.text(.5, .006, 'Wilson 95% intervals; calibration is fitted, not an out-of-sample guarantee. Shared humans are counted once.', ha='center', fontsize=8)
    finish(fig, 'b4_fig1_threshold_transport', outputs)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for ax, view, title in zip(axes, ('cars_full60', 'venus_full60'), ('Cars / task23349', 'Exploring Venus')):
        for key, color in COLORS.items():
            for point, marker in zip(POINTS, MARKERS):
                row = get(view, key, point, 'instruct_paraphrase_v2b')
                x, y = row['human_fpr'], row['ai_recall']
                ax.errorbar(x['estimate'], y['estimate'], xerr=[[max(0, x['estimate'] - x['wilson95'][0])], [max(0, x['wilson95'][1] - x['estimate'])]],
                            yerr=[[max(0, y['estimate'] - y['wilson95'][0])], [max(0, y['wilson95'][1] - y['estimate'])]],
                            color=color, marker=marker, capsize=2, lw=.7, ms=6, alpha=.85)
        ax.set_title(title, loc='left')
        ax.set(xlim=(-.025, 1.025), ylim=(-.025, 1.025), xlabel='Human FPR (n=60)', ylabel='v2b AI recall (n=180)')
        ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(alpha=.17)
    handles = [Line2D([], [], color=c, marker='o', lw=0, label=LABELS[k]) for k, c in COLORS.items()]
    handles += [Line2D([], [], color='#555555', marker=m, lw=0, label=p) for m, p in zip(MARKERS, P_LABELS)]
    fig.legend(handles=handles, loc='lower center', ncol=4, frameon=False, fontsize=8, bbox_to_anchor=(.5, -.03))
    fig.suptitle('Strong-rewrite recall must be read alongside human false positives', x=.04, ha='left')
    fig.tight_layout(rect=(0, .12, 1, .96))
    finish(fig, 'b4_fig2_v2b_recall_vs_fpr', outputs)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.9), sharey=True)
    conditions = ('clean', 'sentence_merge', 'instruct_paraphrase_v2b')
    for ax, view, title in zip(axes, ('cars_full60', 'venus_full60'), ('Cars / task23349', 'Exploring Venus')):
        for j, (key, color) in enumerate(COLORS.items()):
            values = [get(view, key, 'default_0.5', c)['auroc'] for c in conditions]
            ax.plot(np.arange(3) + (j - 1.5) * .045, [v['estimate'] for v in values], color=color, lw=1, alpha=.75)
            for i, value in enumerate(values):
                bar(ax, i, value, color, offset=(j - 1.5) * .045, label=LABELS[key] if i == 0 else None)
        ax.set_title(title, loc='left'); ax.set_xticks(range(3), ['Clean', 'Sentence merge', 'v2b paragraphs'])
        ax.set_ylim(-.025, 1.025); ax.axhline(.5, color='#999999', ls=':', lw=1)
        ax.grid(axis='y', alpha=.17)
    axes[0].set_ylabel('AUROC (60 human × 180 AI essays)')
    axes[1].legend(frameon=False, fontsize=8, loc='lower left')
    fig.suptitle('Ranking robustness under matched rewrites', x=.04, ha='left')
    fig.tight_layout(rect=(0, .05, 1, .96))
    fig.text(.5, .012, 'Class-stratified bootstrap 95% intervals (4,000, seed 0). Neutral scores remain included; all v2b outputs retained.', ha='center', fontsize=8)
    finish(fig, 'b4_fig3_auroc_rewrite_robustness', outputs)

    fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
    for i, condition in enumerate(('clean', 'instruct_paraphrase_v2b')):
        for j, metric in enumerate(('ai_recall', 'auroc')):
            ax = axes[i, j]
            for k, (key, color) in enumerate(COLORS.items()):
                values = [get(v, key, 'cal_fpr05', condition)[metric] for v in ('cars_legacy30', 'cars_qm_full60')]
                ax.plot(np.arange(2) + (k - 1.5) * .03, [v['estimate'] for v in values], color=color, lw=1)
                for x, value in enumerate(values):
                    bar(ax, x, value, color, offset=(k - 1.5) * .03, label=LABELS[key] if x == 0 else None)
            ax.set_title(('Clean' if i == 0 else 'v2b') + (' · recall at cal 5%' if j == 0 else ' · AUROC'), loc='left')
            ax.set_ylim(-.025, 1.025); ax.set_xticks([0, 1], ['Original sources\n30 human / 60 AI', 'Expanded Qwen+Mistral\n60 human / 120 AI'])
            ax.grid(axis='y', alpha=.17)
    axes[0, 1].legend(frameon=False, fontsize=8, loc='lower left')
    fig.suptitle('Original 30 vs. expanded 60: keep generator composition matched', x=.04, ha='left')
    fig.tight_layout(rect=(0, .045, 1, .96))
    fig.text(.5, .012, 'Nested samples, descriptive comparison. No legacy Gemma. v2b is new even for old sources; Wilson recall / bootstrap AUROC intervals.', ha='center', fontsize=8)
    finish(fig, 'b4_fig4_legacy30_vs_expanded60', outputs)
    atomic_json(FIGURES / 'manifest.json', {**provenance('batch4_new_figures'), 'figures': outputs,
                'statistics': ref(AREA / 'batch4_statistics.json'), 'matplotlib_version': matplotlib.__version__,
                'approved_mining_figures_modified': False})


if __name__ == '__main__':
    main()
