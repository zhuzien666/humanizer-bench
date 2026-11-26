"""Focused, user-selected figure revisions. Inputs and previous rounds are frozen."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RECORDS = ROOT / 'results/figure_redesign/20261123_selected_v2'
ROUND2 = ROOT / 'paper/figure_candidates/20261123_round2'
os.environ['MPLCONFIGDIR'] = str(RECORDS / 'matplotlib_cache')
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROUND2))
import generate_candidates as p
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

# Reuse the source-aware interval renderer and layout checks, redirecting only
# their newly generated outputs. No producer in the old directory is executed.
p.HERE = HERE
p.RECORDS = RECORDS
THRESHOLD_STYLES = [(0, (6, 3)), (0, (2, 2)), (0, (7, 2, 2, 2))]


def reuse(name, source):
    folder = HERE / name
    folder.mkdir(exist_ok=True)
    for path in (ROUND2 / source).iterdir():
        if path.is_file():
            shutil.copyfile(path, folder / path.name)
    assert (folder / 'fig.png').read_bytes() == (ROUND2 / source / 'fig.png').read_bytes()
    p.FIGURES[name] = {'source_layout': source, 'artwork': 'byte-identical selected candidate',
                      'audit': json.loads((folder / 'audit.json').read_text())}
    previous = json.loads((ROOT / 'results/figure_redesign/20261123_round2/artist_data_audit.json').read_text())['artists']
    p.ARTISTS.extend([{**a, 'figure': name} for a in previous if a['figure'] == source])


def old_fig2():
    p.CURRENT = 'old_fig2'
    fig, axes = plt.subplots(2, 4, figsize=(7, 3.65), sharex=True, sharey=True)
    fig.subplots_adjust(left=.092, right=.986, top=.86, bottom=.14, hspace=.24, wspace=.10)
    for i, (view, title) in enumerate(p.TASKS):
        for j, detector in enumerate(p.DETECTORS):
            ax = axes[i, j]
            color = p.DETECTOR_COLORS[detector]
            for k, point in enumerate(p.POINTS[:2]):
                row = p.cell(view, detector, point, 'instruct_paraphrase_v2b')
                x, y = row['human_fpr'], row['ai_recall']
                e = ax.errorbar(x['estimate'], y['estimate'],
                     xerr=[[x['estimate']-x['wilson95'][0]], [x['wilson95'][1]-x['estimate']]],
                     yerr=[[y['estimate']-y['wilson95'][0]], [y['wilson95'][1]-y['estimate']]],
                     color=color, marker=p.MARKERS[k], ms=5, markeredgewidth=1,
                     markerfacecolor='white' if k == 1 else color,
                     lw=1, capsize=2.4, capthick=.95, zorder=3+k)
                assert list(e.lines[0].get_xdata()) == [x['estimate']]
                assert list(e.lines[0].get_ydata()) == [y['estimate']]
                for segment, values, dimension in [(e.lines[2][0].get_segments()[0], x['wilson95'], 0),
                                                    (e.lines[2][1].get_segments()[0], y['wilson95'], 1)]:
                    assert np.allclose(segment[:, dimension], values, atol=1e-15, rtol=0)
                p.ARTISTS.append({'figure': p.CURRENT, 'view': view, 'detector': detector,
                                  'point': point, 'xy': [x['estimate'], y['estimate']],
                                  'wilson_xy': [x['wilson95'], y['wilson95']]})
            ax.set(xlim=(-.025, .45), ylim=(-.04, 1.06), xticks=[0, .2, .4], yticks=[0, .5, 1])
            ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            if i == 0:
                p.detector_title(ax, detector)
        fig.text(.092, .957 if i == 0 else axes[i, 0].get_position().y1+.025,
                 f'({chr(97+i)})  {title}', fontsize=9, fontweight='bold')
    fig.legend(handles=p.point_handles()[:2], loc='upper right', bbox_to_anchor=(.995, .995),
               ncol=2, frameon=False, handletextpad=.4, columnspacing=1.0)
    fig.supxlabel('Human false-positive rate', y=.018, fontsize=9)
    fig.supylabel('AI recall after v2b rewriting', x=.006, fontsize=9)
    fig.canvas.draw()
    for ax in axes.flat:
        safe = ax.get_window_extent().padded(-fig.dpi/72)
        for line in ax.lines:
            box = line.get_window_extent()
            assert safe.contains(box.x0, box.y0) and safe.contains(box.x1, box.y1)
    p.finish(fig, p.CURRENT, 'Default versus Strict only; FPR05 removed from display by user request', 'Main')


def old_fig3():
    p.CURRENT = 'old_fig3'
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.65), sharey=True)
    fig.subplots_adjust(left=.085, right=.985, bottom=.17, top=.77, wspace=.12)
    markers = ['o', 's', '^', 'D']
    for ax, (view, title) in zip(axes, p.TASKS):
        for j, detector in enumerate(p.DETECTORS):
            for k, condition in enumerate(p.CONDITIONS):
                metric = p.cell(view, detector, condition=condition)['auroc']
                assert min(p.ci(metric)) > .5, 'The requested viewport must not omit an interval'
                p.interval(ax, k+(j-1.5)*.14, metric, p.DETECTOR_COLORS[detector], marker=markers[j],
                           tag=[view, detector, condition, 'auroc'])
        ax.set(ylim=(.5, 1.045), yticks=[.5, .75, 1], xticks=range(3),
               xticklabels=p.CONDITION_LABELS, xlim=(-.45, 2.45))
        ax.set_title(title, loc='left', fontweight='bold', pad=6)
    axes[0].set_ylabel('AUROC')
    handles = p.detector_handles()
    for handle, marker in zip(handles, markers):
        handle.set_marker(marker)
    p.legend(fig, handles, 4)
    p.finish(fig, p.CURRENT, 'Selected A; y-axis starts at chance AUROC 0.5, no interval omitted', 'Main')


def old_fig4():
    p.CURRENT = 'old_fig4'
    fig, axes = plt.subplots(2, 2, figsize=(7, 3.85), sharex='row', sharey=True)
    fig.subplots_adjust(left=.095, right=.985, bottom=.14, top=.80, hspace=.38, wspace=.12)
    dot_audit, line_audit = [], []
    for d, detector in enumerate(p.DETECTORS[:2]):
        for g, generator in enumerate(p.GENERATORS):
            ax = axes[d, g]
            if d == 1:
                ax.set_xscale('symlog', linthresh=.01)
                ax.set_xticks([0, .01, .1, .5, 1], ['0', '.01', '.1', '.5', '1'])
            else:
                ax.set_xticks([0, .5, 1])
            ax.set(xlim=(-.018, 1.055) if d == 0 else (-.0007, 1.25),
                   ylim=(-.85, 1.85), yticks=[1, 0], yticklabels=['Human', 'AI'])
            for k, point in enumerate(p.POINTS):
                threshold = p.REG['thresholds'][detector][point]['threshold']
                line = ax.axvline(threshold, color=p.INK, ls=THRESHOLD_STYLES[k],
                                 lw=1.05, alpha=.88, zorder=1)
                assert list(line.get_xdata()) == [threshold, threshold]
                line_audit.append({'detector':detector, 'generator':generator, 'point':point,
                                   'threshold':threshold})
            for label, origin, y in [(0, 'human', 1), (1, 'ai', 0)]:
                rows = [r for r in p.RAW['groups'][generator][d, None] if r['label'] == label]
                values = [r['score'] for r in rows]
                dots = ax.scatter(values, y+np.array(p.stacked_positions(values, ax)),
                                  s=12, facecolor=p.ORIGIN_COLORS[origin], edgecolor='white',
                                  linewidth=.25, marker='o' if label == 0 else p.GEN_MARKERS[generator], zorder=4)
                assert np.array_equal(dots.get_offsets()[:, 0], values)
                dot_audit.append({'detector':detector, 'generator':generator, 'origin':origin, 'scores':values})
            p.detector_title(ax, detector, generator.title()+' · ')
            if d == 1:
                ax.set_title(generator.title()+' · HC3 (symlog)', loc='left',
                             color=p.DETECTOR_COLORS[detector], weight='bold', pad=6)
    handles = [Line2D([], [], color=p.INK, ls=style, lw=1.05, label=label)
               for style, label in zip(THRESHOLD_STYLES, p.POINT_LABELS)]
    p.legend(fig, handles, 3)
    fig.supxlabel('Archived score', y=.018)
    p.write_json(RECORDS/'old_fig4_scores_and_thresholds.json', {
        'scores':dot_audit, 'threshold_lines':line_audit, 'boxplot_artists':0,
        'scope':'Historical clean scores; registered development thresholds overlaid as post-hoc references',
        'compatibility':json.loads((RECORDS/'first_fulltext_audit.json').read_text())['historical_calibration_line_compatibility']})
    p.finish(fig, p.CURRENT, 'Exact-score dots, no boxes; three unchanged registered threshold references', 'Appendix')


def old_fig5(mode):
    if mode == 'both':
        reuse('old_fig5', 'old_fig5_A')
        return
    p.CURRENT = 'old_fig5'
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.9), sharex=True, sharey=True)
    fig.subplots_adjust(left=.175, right=.985, bottom=.18, top=.80, wspace=.12)
    for d, (ax, detector) in enumerate(zip(axes.flat, p.DETECTORS[:2])):
        values, _ = p.sensitivity_rows(d)
        values = [(row, metric) for row, metric in values if row['generator'] == 'qwen']
        assert len(values) == 4
        for i, (row, metric) in enumerate(values):
            for k, strategy in enumerate(['first_chunk_only', 'char_weighted_mean']):
                p.interval(ax, i+(k-.5)*.26, row['strategies'][strategy][metric], p.DETECTOR_COLORS[detector],
                           'o' if k == 0 else 's', horizontal=True, open_marker=k == 0,
                           tag=[detector, 'qwen', row['condition'], strategy, metric])
        p.rate_axis(ax, horizontal=True)
        ax.set(ylim=(3.6, -.6), yticks=range(4), yticklabels=['Human FPR', 'Clean recall', 'Merge recall', 'Instruction recall'])
        p.detector_title(ax, detector, 'Qwen · ')
    handles = [Line2D([], [], color=p.INK, marker=m, markerfacecolor='white' if k == 0 else p.INK,
                       ls='', label=label, ms=4.6) for k, (m, label) in enumerate([('o', 'First chunk'), ('s', 'Full text')])]
    p.legend(fig, handles, 2)
    fig.supxlabel('Human FPR / AI recall', y=.025)
    p.finish(fig, p.CURRENT, 'Historical Qwen-only worked example; not a generator-wide claim', 'Appendix')


def fig_a1():
    p.CURRENT = 'figA1'
    views = ['cars_legacy30', 'cars_qm_full60']
    conditions = ['clean', 'instruct_paraphrase_v2b']
    fig, axes = plt.subplots(2, 4, figsize=(7, 3.65), sharex=True, sharey=True)
    fig.subplots_adjust(left=.09, right=.985, bottom=.15, top=.84, wspace=.10, hspace=.26)
    for i, view in enumerate(views):
        for k, detector in enumerate(p.DETECTORS):
            ax = axes[i, k]
            for x, condition in enumerate(conditions):
                for j, metric in enumerate(['ai_recall', 'auroc']):
                    p.interval(ax, x+(j-.5)*.20, p.cell(view, detector, 'cal_fpr05', condition)[metric],
                               p.DETECTOR_COLORS[detector], marker='o' if j == 0 else 's', open_marker=j == 0,
                               tag=[view, detector, condition, metric])
            p.rate_axis(ax, percent=False)
            ax.set(xlim=(-.4, 1.4), xticks=[0, 1], xticklabels=['Clean', 'v2b'])
            if i == 0:
                p.detector_title(ax, detector)
        fig.text(.09, .956 if i == 0 else axes[i, 0].get_position().y1+.025,
                 '30 per source' if i == 0 else '60 per source', weight='bold')
    handles = [Line2D([], [], color=p.INK, marker=m, markerfacecolor='white' if j == 0 else p.INK,
                      ls='', label=label) for j, (m, label) in enumerate([('o', 'Recall'), ('s', 'AUROC')])]
    fig.legend(handles=handles, loc='upper right', bbox_to_anchor=(.995, .995),
               ncol=2, frameon=False, handletextpad=.4, columnspacing=1)
    fig.supylabel('Recall / AUROC', x=.006)
    p.finish(fig, p.CURRENT, 'Rows are 30/60-source cohorts; each detector panel compares Clean/v2b and Recall/AUROC', 'Appendix')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--fig5-mode', choices=['qwen','both'], default='qwen')
    args = parser.parse_args()
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    try:
        assert (RECORDS/'first_fulltext_audit.json').exists()
        p.apply_style()
        reuse('old_fig1', 'old_fig1_A')
        old_fig2()
        old_fig3()
        old_fig4()
        old_fig5(args.fig5_mode)
        reuse('old_fig6', 'old_fig6_A')
        fig_a1()
        p.write_json(RECORDS/'artist_data_audit.json', {'status':'passed','artists':p.ARTISTS,
                     'source_intervals_unchanged':True,'no_new_resampling':True,'fig5_mode':args.fig5_mode})
        palette = json.loads((ROUND2/'palette.json').read_text())
        palette['threshold_reference_lines'] = dict(zip(p.POINTS, ['long dash','short dash','dash-dot']))
        p.write_json(HERE/'palette.json',palette)
        p.write_json(RECORDS/'manifest.json', {'kind':'selected_focused_figure_refinement',
             'status':'rendered_pending_visual_review','utc_timestamp':started.isoformat(),
             'figures':p.FIGURES,'fig5_mode':args.fig5_mode,'fig5_scope_confirmation':'pending',
             'source_verification':'results/figure_redesign/20261123_selected_v2/first_fulltext_audit.json',
             'data_policy':'Original data, old manuscripts and earlier figure rounds remain unchanged',
             'library_versions':p.runtime_versions(),'wall_clock_seconds':time.perf_counter()-clock})
        print('Rendered seven selected figure revisions; source and layout checks passed. Fig5 scope:',args.fig5_mode)
    except BaseException as error:
        p.write_json(RECORDS/f'render_failure_{started.strftime("%H%M%S%f")}.json',
                     {'status':'failed','utc_timestamp':started.isoformat(),'error_type':type(error).__name__,
                      'error':str(error),'wall_clock_seconds':time.perf_counter()-clock})
        raise


if __name__ == '__main__':
    main()
