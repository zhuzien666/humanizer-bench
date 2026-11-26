"""WP1.4: saved-score diagnostics, PNG300dpi and vector PDF, no inference."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import random
import shutil
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import OUT, load_archive, provenance, ref, write_json

os.environ.setdefault('MPLCONFIGDIR', str(OUT / 'verification/matplotlib_cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

COLORS = {'Human': '#5B6573', 'Qwen': '#007C91', 'Mistral': '#A45523'}
CATEGORY = {'format_only': '#147DAD', 'unchanged': '#7D8490', 'substantive_edit': '#C75C2E'}
RULES = [('first_chunk_only', '#CB692D', 'o', 'First chunk'),
         ('char_weighted_mean', '#126780', 's', 'Full-text character mean')]
DETECTORS = ['Fast-DetectGPT variant', 'HC3 RoBERTa']


def save(fig, stem):
    paths = []
    for extension in ('png', 'pdf'):
        path = OUT / 'figures' / (stem + '.' + extension)
        fig.savefig(path, dpi=300, facecolor='white', metadata={'Creator': 'humanizer-bench archive-only diagnostics'})
        paths.append(ref(path))
    plt.close(fig)
    return paths


def fig2(data):
    fig, axes = plt.subplots(2, 2, figsize=(8.4, 6.1), layout='constrained')
    rng = random.Random(0)
    threshold = data['reference']['threshold']
    cells = {(c['generator'], c['detector_index']): c for c in data['reference']['cells'] if c['attack_index'] is None}
    for d in (0, 1):
        for column, name in enumerate(('qwen', 'mistral')):
            ax = axes[d, column]
            rows = data['groups'][name][d, None]
            for y, group, label in [(1, 'Human', 0), (0, name.title(), 1)]:
                values = [r['score'] for r in rows if r['label'] == label]
                ax.boxplot([values], positions=[y], widths=.40, orientation='horizontal', showfliers=False,
                           patch_artist=True, boxprops={'facecolor': 'white', 'edgecolor': COLORS[group]},
                           medianprops={'color': COLORS[group], 'linewidth': 1.6},
                           whiskerprops={'color': COLORS[group]}, capprops={'color': COLORS[group]})
                ax.scatter(values, [y + rng.uniform(-.12, .12) for _ in values], s=17, alpha=.70,
                           color=COLORS[group], edgecolors='white', linewidths=.3, zorder=3)
            ax.axvline(threshold, color='#252B32', linestyle='--', linewidth=1.1)
            c = cells[name, d]
            recall_count = sum(r['score'] > threshold for r in rows if r['label'] == 1)
            ai_n = sum(r['label'] == 1 for r in rows)
            ax.set_title(f"{DETECTORS[d]} · {name.title()}\nAUROC {c['auc']:.4f}  |  AI recall {recall_count}/{ai_n}", loc='left', fontsize=10)
            ax.set(ylim=(-.45, 1.45), yticks=[1, 0], yticklabels=['Human', name.title()], xlabel='Archived clean score')
            if d == 1:
                ax.set_xscale('symlog', linthresh=.01)
                ax.set_xticks([0, .01, .1, .5, 1], ['0', '.01', '.1', '.5', '1'])
            ax.set_xlim(-.012 if d == 0 else 0, 1.04)
            ax.grid(axis='x', color='#E2E5E8', linewidth=.55)
            if d == 1 and name == 'qwen':
                human_max = max(r['score'] for r in rows if r['label'] == 0)
                ai_min = min(r['score'] for r in rows if r['label'] == 1)
                ax.annotate('', xy=(ai_min, .48), xytext=(human_max, .48), arrowprops={'arrowstyle': '<->', 'color': '#276F42', 'lw': 1.3})
                ax.text((human_max + ai_min) / 2, .62, f'Perfect ordering gap\n{human_max:.4f}–{ai_min:.4f}', ha='center', va='bottom', fontsize=8, color='#276F42')
    fig.suptitle('Ranking and a frozen decision threshold answer different questions', fontsize=12, x=.02, ha='left')
    fig.supxlabel(f'Dashed line: frozen score > {threshold:g}. HC3 uses a symlog score axis. Shared human references appear in both columns.', fontsize=8)
    return save(fig, 'fig2_score_distributions')


def fig3(transitions):
    fig, axes = plt.subplots(2, 2, figsize=(9.4, 7.2), gridspec_kw={'width_ratios': [1, 1.1]})
    fig.subplots_adjust(left=.16, right=.98, top=.88, bottom=.18, wspace=.48, hspace=.50)
    ordered = [(g, a) for g in ('qwen', 'mistral') for a in (0, 1)]
    for d in (0, 1):
        ax, scatter = axes[d]
        cells = [next(c for c in transitions['cells'] if c['generator'] == g and c['detector_index'] == d and c['attack_index'] == a) for g, a in ordered]
        lost = [-c['matrix']['TP->FN']['rate_of_all_ai']['numerator'] for c in cells]
        recovered = [c['matrix']['FN->TP']['rate_of_all_ai']['numerator'] for c in cells]
        ax.barh(range(len(cells)), lost, color='#C76035', height=.58, label='Lost (TP→FN)')
        ax.barh(range(len(cells)), recovered, color='#298067', height=.58, label='Recovered (FN→TP)')
        for i, (lo, rec) in enumerate(zip(lost, recovered)):
            ax.text(lo - .18, i, str(abs(lo)), ha='right', va='center', fontsize=8)
            ax.text(rec + .18, i, str(rec), ha='left', va='center', fontsize=8)
        ax.set(yticks=range(len(cells)), yticklabels=[g.title() + (' · merge' if a == 0 else ' · instruction') for g, a in ordered],
               xlabel='Lost ← count of AI essays → recovered')
        bound = max(1, *map(abs, lost), *recovered) + 1.5
        ax.set_xlim(-bound, bound)
        ax.axvline(0, color='#343B44', lw=.8)
        ax.grid(axis='x', color='#E2E5E8', linewidth=.5)
        ax.set_title(DETECTORS[d], loc='left', fontsize=11)
        ax.invert_yaxis()
        rows = [r for r in transitions['edit_score_rows'] if r['detector_index'] == d]
        for group, marker in [('qwen', 'o'), ('mistral', '^')]:
            for category, color in CATEGORY.items():
                selected = [r for r in rows if r['generator'] == group and r['category'] == category]
                scatter.scatter([r['token_dissimilarity'] for r in selected], [r['delta_score'] for r in selected],
                                c=color, marker=marker, s=24, alpha=.7, edgecolors='white', linewidths=.35)
        scatter.axhline(0, color='#343B44', lw=.8)
        scatter.set(xlabel='Whitespace-token dissimilarity', ylabel='Rewrite score − clean score')
        scatter.grid(color='#E2E5E8', linewidth=.5)
    categories = [Line2D([], [], color=color, marker='o', ls='', label=name.replace('_', ' ')) for name, color in CATEGORY.items()]
    generators = [Line2D([], [], color='#343B44', marker=marker, ls='', label=name) for name, marker in [('Qwen', 'o'), ('Mistral', '^')]]
    fig.legend(handles=categories + generators, fontsize=8, ncol=5, frameon=False, loc='lower center', bbox_to_anchor=(.5, .035))
    counts = sorted({c['n'] for c in transitions['cells']})
    fig.suptitle('Bidirectional flips and the actual intensity of retained edits', fontsize=12, x=.02, ha='left')
    fig.text(.5, .012, f'All AI outputs retained (n={",".join(map(str, counts))} per cell). Posthoc edit categories do not certify fidelity. Both rewrite controls shown.', fontsize=8, ha='center')
    return save(fig, 'fig3_transitions_and_edit_intensity')


def fig4(sensitivity):
    fig, axes = plt.subplots(2, 2, figsize=(8.8, 6.6), layout='constrained', gridspec_kw={'width_ratios': [.8, 1.8]})
    for d in (0, 1):
        human = next(c for c in sensitivity['cells'] if c['generator'] == 'qwen' and c['detector_index'] == d and c['attack_index'] is None)
        ai = sorted([c for c in sensitivity['cells'] if c['detector_index'] == d], key=lambda c: (0 if c['generator'] == 'qwen' else 1, -1 if c['attack_index'] is None else c['attack_index']))
        for ax, cells, metric in [(axes[d, 0], [human], 'fpr'), (axes[d, 1], ai, 'recall')]:
            for i, cell in enumerate(cells):
                values = [cell['strategies'][s][metric]['estimate'] for s, *_ in RULES]
                ax.plot(values, [i - .11, i + .11], color='#AEB7BF', lw=1, zorder=1)
                for offset, (strategy, color, marker, _) in zip((-.11, .11), RULES):
                    m = cell['strategies'][strategy][metric]
                    lo, hi = m['wilson_95']
                    p = m['estimate']
                    ax.errorbar(p, i + offset, xerr=[[max(0, p - lo)], [max(0, hi - p)]], color=color, marker=marker,
                                ms=4, capsize=2, lw=.8, linestyle='none')
                    ax.text(1.07, i + offset, f"{m['numerator']}/{m['denominator']}", ha='left', va='center', fontsize=7.5)
            ax.set_xlim(-.04, 1.3)
            ax.set_xticks([0, .25, .5, .75, 1])
            ax.xaxis.set_major_formatter(PercentFormatter(1))
            ax.set_yticks(range(len(cells)))
            labels = ['Shared humans'] if metric == 'fpr' else [c['generator'].title() + ' · ' + {'clean': 'clean', 'sentence_merge': 'merge', 'instruct_paraphrase': 'instruction'}[c['condition']] for c in cells]
            ax.set_yticklabels(labels, fontsize=8)
            ax.set_ylim(len(cells) - .45, -.55)
            ax.set_xlabel('Human FPR' if metric == 'fpr' else 'AI recall')
            ax.grid(axis='x', color='#E2E5E8', lw=.5)
            ax.set_title(DETECTORS[d] + (' · shared human reference' if metric == 'fpr' else ' · all conditions'), loc='left', fontsize=9)
    fig.legend(handles=[Line2D([], [], color=c, marker=m, ls='', label=label) for _, c, m, label in RULES],
               loc='outside upper right', ncol=2, frameon=False, fontsize=8)
    fig.suptitle('First chunk vs. full text at the frozen threshold', fontsize=12, x=.02, ha='left')
    abstentions = sorted({(c['strategies'][s]['abstention_rate']['numerator'], c['strategies'][s]['abstention_rate']['denominator'])
                          for c in sensitivity['cells'] for s, *_ in RULES})
    abstention_text = ', '.join(f'{a}/{n}' for a, n in abstentions)
    fig.supxlabel(f'Wilson 95% intervals; shared humans deduplicated. Abstention {abstention_text} per cell. Paired differences are in the sensitivity JSON.', fontsize=8)
    return save(fig, 'fig4_truncation_vs_fulltext')


def main():
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    data = load_archive()
    sensitivity_path, transitions_path = OUT / 'chunk_aggregation_sensitivity.json', OUT / 'transition_anatomy.json'
    sensitivity, transitions = [json.loads(p.read_text()) for p in (sensitivity_path, transitions_path)]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.spines.top': False,
                         'axes.spines.right': False, 'pdf.fonttype': 42, 'savefig.dpi': 300})
    outputs = {}
    for stem, producer, inputs in [
        ('fig2_score_distributions', lambda: fig2(data), []),
        ('fig3_transitions_and_edit_intensity', lambda: fig3(transitions), [ref(transitions_path)]),
        ('fig4_truncation_vs_fulltext', lambda: fig4(sensitivity), [ref(sensitivity_path)])]:
        outputs[stem] = {'outputs': producer(), 'inputs': [ref(Path(__file__)), ref(OUT / 'scripts/mining_common.py'), ref(__import__('mining_common').BUNDLE)] + inputs,
                         'format': '300dpi PNG and vector PDF; no rasterized plots in PDF'}
    manifest = {'figures': outputs, 'matplotlib_version': matplotlib.__version__,
                'numpy_version': __import__('numpy').__version__,
                'provenance': provenance(data, 'offline_diagnostic_figures', started, clock)}
    write_json(OUT / 'figure_manifest.json', manifest)
    write_json(OUT / 'figure_sources.json', {'figures': outputs, 'archive_members': data['member_refs'],
        'notes': {'fig2': 'Clean saved document scores only; maxima/minima and ranking gap computed from archived rows.',
                  'fig3': 'All8 AI paired cells; category and token dissimilarity follow archived rewrite-profile rule.',
                  'fig4': 'FPR shared once per detector; recall all12 cells; Wilson intervals from WP1.1.'}})
    shutil.rmtree(OUT / 'verification/matplotlib_cache', ignore_errors=True)
    print('Rendered', len(outputs), 'diagnostic figures')


if __name__ == '__main__':
    main()
