"""Archive-only second-round alternatives. Never writes to an input or manuscript."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RECORDS = ROOT / 'results/figure_redesign/20261123_round2'
PRIOR = ROOT / 'paper/figure_refinement/20261123_selected_v1'
os.environ['MPLCONFIGDIR'] = str(RECORDS / 'matplotlib_cache')
sys.dont_write_bytecode = True
sys.path.insert(0, str(PRIOR))
from publication_style import (apply_style, palette_record, DETECTOR_COLORS,
                               DETECTOR_LABELS, POINTS, POINT_LABELS, MARKERS,
                               INK, MUTED, ORIGIN_COLORS)

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter
import numpy as np

STATISTICS = ROOT / 'results/v3_expansion/batch4/batch4_statistics.json'
REGISTRATION = ROOT / 'results/v3_expansion/registrations/v3_batch4_registration.json'
MINING = ROOT / 'results/v3_mining'
BUNDLE = ROOT / 'results/portable/20261121-200424-844356/humanizer-essay-demo.zip'
REVIEW = MINING / 'v3_mining_review_candidate.zip'
TASKS = [('cars_full60', 'Car-Free Cities'), ('venus_full60', 'Exploring Venus')]
CONDITIONS = ['clean', 'sentence_merge', 'instruct_paraphrase_v2b']
CONDITION_LABELS = ['Clean', 'Merge', 'v2b']
DETECTORS = list(DETECTOR_COLORS)
GENERATORS = ['qwen', 'mistral']
GEN_MARKERS = {'qwen': 'o', 'mistral': '^'}
CATEGORIES = ['unchanged', 'format_only', 'substantive_edit']
CATEGORY_FACES = {'unchanged': 'white', 'format_only': '#C6CFD6',
                  'substantive_edit': ORIGIN_COLORS['ai']}
CATEGORY_LABELS = ['Unchanged', 'Format only', 'Substantive edit']
ARTISTS = []
FIGURES = {}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_ref(path):
    return {'path': str(path.relative_to(ROOT)), 'sha256': digest(path)}


def runtime_versions():
    versions = {}
    for name in ['matplotlib', 'numpy', 'torch', 'transformers', 'datasets']:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def load_sources():
    assert digest(STATISTICS) == '7e761089f9b93dfca64ef235a43dc502e699310dccabc637ffc069bfd7c6ede9'
    stats = json.loads(STATISTICS.read_text())
    registration = json.loads(REGISTRATION.read_text())
    manifest = json.loads((MINING / 'figure_manifest.json').read_text())
    with zipfile.ZipFile(REVIEW) as archive:
        # This archive generated the figures actually used in the reviewed paper.
        for spec in manifest['figures'].values():
            for ref in spec['inputs']:
                path = ROOT / ref['path']
                assert digest(path) == ref['sha256'], ref['path']
            for ref in spec['outputs']:
                assert hashlib.sha256(archive.read(ref['path'])).hexdigest() == ref['sha256']
        historical = {}
        for name in ['transition_anatomy', 'chunk_aggregation_sensitivity']:
            member = f'results/v3_mining/{name}.json'
            raw = archive.read(member)
            assert raw == (MINING / f'{name}.json').read_bytes()
            historical[name] = json.loads(raw)
    # Invoke the existing checksum, pairing, chunk reconstruction and shared-human
    # validator without executing the old figure producer.
    sys.path.insert(0, str(MINING / 'scripts'))
    from mining_common import load_archive, GUARD
    raw = load_archive()
    assert GUARD == {'model_import_attempts': 0, 'network_attempts': 0}
    return stats, registration, historical, raw


STATS, REG, HISTORY, RAW = load_sources()
CELLS = {(c['view'], c['detector'], c['working_point'], c['condition']): c
         for c in STATS['cells'] if c['generator'] == 'pooled'}


def cell(view, detector, point='default_0.5', condition='clean'):
    return CELLS[view, detector, point, condition]


def ci(metric):
    for key in ['bootstrap95', 'wilson95', 'wilson_95', 'bootstrap_95']:
        if metric.get(key) is not None:
            return metric[key]
    raise ValueError('Archived uncertainty is required')


def interval(ax, position, metric, color, marker='o', horizontal=False,
             open_marker=False, tag=None, size=4.6):
    estimate = metric['estimate']
    lower, upper = ci(metric)
    error = [[max(0, estimate - lower)], [max(0, upper - estimate)]]
    xy = (estimate, position) if horizontal else (position, estimate)
    container = ax.errorbar(*xy, **{'xerr' if horizontal else 'yerr': error},
                            color=color, marker=marker, ms=size, lw=1.0,
                            markerfacecolor='white' if open_marker else color,
                            markeredgewidth=.95, capsize=2.1, capthick=.9,
                            linestyle='none', zorder=4)
    observed = list(map(float, container.lines[0].get_data()[int(not horizontal)]))
    assert observed == [estimate]
    assert mcolors.to_hex(container.lines[0].get_markeredgecolor()) == color.lower()
    segment = container.lines[2][0].get_segments()[0]
    dimension = int(not horizontal)
    assert np.allclose(segment[:, dimension], [lower, upper], atol=1e-15, rtol=0)
    ARTISTS.append({'figure': CURRENT, 'source': tag, 'estimate': estimate,
                    'interval': [lower, upper], 'color': color, 'marker': marker,
                    'horizontal': horizontal})
    return container


def rate_axis(ax, horizontal=False, percent=True):
    axis = ax.xaxis if horizontal else ax.yaxis
    setter = ax.set_xlim if horizontal else ax.set_ylim
    ticks = ax.set_xticks if horizontal else ax.set_yticks
    setter(-.045, 1.065)
    ticks([0, .5, 1])
    if percent:
        axis.set_major_formatter(PercentFormatter(1, decimals=0))


def detector_title(ax, detector, prefix=''):
    ax.set_title(prefix + DETECTOR_LABELS[detector], loc='left',
                 color=DETECTOR_COLORS[detector], fontweight='bold', pad=6)


def detector_handles():
    return [Line2D([], [], color=color, marker='o', ls='', label=DETECTOR_LABELS[key], ms=4.6)
            for key, color in DETECTOR_COLORS.items()]


def point_handles():
    return [Line2D([], [], color=INK, marker=m, markerfacecolor='white' if i == 1 else INK,
                   ls='', label=label, ms=4.8)
            for i, (m, label) in enumerate(zip(MARKERS, POINT_LABELS))]


def legend(fig, handles, columns, y=.99):
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.54, y),
               ncol=columns, frameon=False, handletextpad=.4, columnspacing=1.2)


def finish(fig, name, description, role):
    folder = HERE / name
    folder.mkdir(exist_ok=True)
    for ax in fig.axes:
        ax.grid(False, which='both')
        ax.tick_params(which='both', direction='in', top=True, right=True,
                       bottom=True, left=True, pad=4)
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(1.1)
        assert not any(line.get_visible() for line in ax.get_xgridlines() + ax.get_ygridlines())
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    from matplotlib.text import Text
    clipping = []
    visible_text = []
    font_sizes = []
    for text in fig.findobj(Text):
        if text.get_visible() and text.get_text():
            font_sizes.append(text.get_fontsize())
            box = text.get_window_extent(renderer)
            visible_text.append((text.get_text(), box))
            if box.x0 < -.8 or box.y0 < -.8 or box.x1 > fig.bbox.x1 + .8 or box.y1 > fig.bbox.y1 + .8:
                clipping.append(text.get_text())
    assert min(font_sizes) >= 8, (name, min(font_sizes))
    assert not clipping, (name, clipping)
    overlaps = []
    for i, (label, box) in enumerate(visible_text):
        for other, other_box in visible_text[i+1:]:
            intersection = box.intersection(box, other_box)
            if intersection is not None and intersection.width > 1 and intersection.height > 1:
                overlaps.append([label, other])
    assert not overlaps, (name, overlaps)
    sys.path.insert(0, '/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')
    from visual_qa import audit_layout
    layout_issues = audit_layout(fig)
    assert not layout_issues, (name, layout_issues)
    # Preserve the requested publication dimensions: no bbox='tight' rescaling.
    for extension in ['png', 'pdf', 'svg']:
        fig.savefig(folder / f'fig.{extension}', dpi=300, facecolor='white')
    from PIL import Image, ImageOps
    with Image.open(folder / 'fig.png') as img:
        ImageOps.grayscale(img).save(folder / 'grayscale.png', dpi=(300, 300))
    audit = {'status': 'passed', 'width_inches': float(fig.get_figwidth()),
             'height_inches': float(fig.get_figheight()), 'minimum_font_pt': min(font_sizes),
             'clipped_text': clipping, 'text_overlaps': overlaps, 'axes': len(fig.axes), 'grid': False,
             'ticks': 'in; top, right, bottom, left', 'spine_width_pt': 1.1,
             'skill_layout_issues': layout_issues,
             'data_artists': sum(a['figure'] == name for a in ARTISTS)}
    write_json(folder / 'audit.json', audit)
    FIGURES[name] = {'description': description, 'placement': role, 'audit': audit}
    plt.close(fig)


def prepare():
    import pandas as pd
    sys.path.insert(0, '/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')
    from profile_data import profile_data, render_report
    def json_profile(value):
        if isinstance(value, dict):
            return {str(k): json_profile(v) for k, v in value.items()}
        if isinstance(value, (list, tuple, np.ndarray)):
            return [json_profile(v) for v in value]
        if isinstance(value, np.generic):
            return json_profile(value.item())
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return value
    rows = [{'task': c['view'], 'detector': c['detector'], 'condition': c['condition'],
             'working_point': c['working_point'], 'fpr': c['human_fpr']['estimate'],
             'recall': c['ai_recall']['estimate'], 'auroc': c['auroc']['estimate']}
            for c in STATS['cells'] if c['generator'] == 'pooled']
    sets = {'expanded_rates': rows, 'historical_edit_rows': HISTORY['transition_anatomy']['edit_score_rows']}
    for name, records in sets.items():
        frame = pd.DataFrame(records)
        if name == 'historical_edit_rows':
            frame = frame[['generator', 'detector', 'attack', 'category', 'clean_score',
                           'rewrite_score', 'delta_score', 'token_dissimilarity',
                           'word_count_ratio', 'exact_unchanged', 'format_only']]
        for column in frame.select_dtypes(include=['object', 'str']).columns:
            frame[column] = frame[column].astype('category')
        frame.to_csv(RECORDS / f'{name}.csv', index=False)
        report = profile_data(frame, group_cols=['detector', 'condition'] if name == 'expanded_rates'
                              else ['detector', 'generator', 'category'])
        write_json(RECORDS / f'{name}_profile.json', json_profile(report))
        (RECORDS / f'{name}_profile.md').write_text(render_report(report))
    palette = palette_record()
    palette['generator_encoding'] = {'qwen': {'marker': 'o'}, 'mistral': {'marker': '^'},
                                     'color': 'AI origin cyan or detector color; no generator color reassignment'}
    palette['edit_class_faces'] = CATEGORY_FACES
    palette['edit_class_alternative_markers'] = dict(zip(CATEGORIES, ['o', 's', 'D']))
    palette['paired_strategy'] = {'first_chunk_only': 'open circle', 'char_weighted_mean': 'filled square'}
    palette['detector_markers_in_grouped_panels'] = dict(zip(DETECTORS, ['o', 's', '^', 'D']))
    palette['marker_scope'] = ('Detector shapes supplement colors where working points are faceted or absent. '
                               'Working-point, cohort, metric and edit-category markers are defined by each '
                               'figure legend. Detector color identity never changes.')
    write_json(HERE / 'palette.json', palette)
    (HERE / 'design_plan.md').write_text('''# Second-round candidate design

All candidates are separate files. The reviewed manuscript, raw scores, text,
registered thresholds, uncertainty intervals, and earlier figure rounds remain frozen.
Final numbering is deferred until the user chooses the layouts.

| Old ID | Placement | A | B | Evidence retained |
|---|---|---|---|---|
| 1 | Main | Detector-faceted vertical intervals | Working-point-faceted horizontal intervals | 4 detectors × 3 working points × 3 splits; Wilson 95% |
| 3 | Main | Task-faceted grouped interval points | Task × condition horizontal forests | 4 detectors × 3 conditions × 2 tasks; archived bootstrap 95% |
| 4 | Appendix candidate | Empirical score CDFs | Box + exact-score stacked dots | All clean human / AI scores; 2 detectors × 2 generators; threshold 0.5 |
| 5 | Appendix candidate | Two detector-faceted horizontal forests | Two stacked detector panels, categorical vertical intervals | Shared-human FPR and all six AI recalls per detector, first and full text; Wilson 95% |
| 6 | Main | Lost / Recovered bars + pooled edit scatter | Complete transition counts + generator-faceted edit scatter | All eight transition cells and 240 per-item edit/score records |
| A1 | Appendix | Condition × metric forests | Condition × detector categorical point intervals | Two overlapping cohorts, both conditions, all detectors; recall and AUROC with their archived CIs |

The chosen old Fig2 C receives a compact-only revision. No point, interval,
scale, color or marker meaning changes. Generous marker-to-frame clearance stays.

Plotting rules: Arimo ≥8 pt, full 1.1 pt frames, inward four-sided ticks, no grid.
Notes and caveats are in captions, not microtext inside panels. All probability
and AUROC displays retain the full 0–1 range plus marker padding, except the
human-FPR-only panels, which share a 0–50% display range covering every archived
estimate and interval. Edit-intensity axes cover the full observed 0–46.5% range
with ticks to 50%. Neither axis truncates the lower bound. HC3 score
distributions use an explicitly labeled symlog axis because scores span orders
of magnitude. Categories are not joined as if they were continuous treatments.

Historical diagnostics use the portable archive and the checksum-verified inputs
that produced the reviewed-paper archive, not the changed loose image files.
All original observations are retained. No KDE, smoothing, model calls,
new significance claims, new confidence intervals, or independent-cohort claims.
''')
    write_json(RECORDS / 'source_validation.json', {
        'status': 'passed', 'inputs': [source_ref(p) for p in [STATISTICS, REGISTRATION,
              REVIEW, BUNDLE, MINING / 'transition_anatomy.json', MINING / 'chunk_aggregation_sensitivity.json']],
        'historical_archive_members_verified': RAW['member_refs'],
        'models': RAW['summaries']['qwen']['models'],
        'generators': {g: next(r['generator'] for r in RAW['inputs'][g] if r['label'] == 1) for g in GENERATORS},
        'expanded_models': STATS['detector_scores'],
        'expanded_views': STATS['views'], 'expanded_bootstrap': STATS['bootstrap'],
        'historical_clean_scores': 240, 'historical_unique_clean_texts': 90,
        'historical_edits_with_detector_repeats': len(HISTORY['transition_anatomy']['edit_score_rows']),
        'no_inference': True, 'no_network': True})


def compact_fig2():
    global CURRENT
    CURRENT = 'old_fig2_compact'
    fig, axes = plt.subplots(2, 4, figsize=(7, 3.65), sharex=True, sharey=True)
    fig.subplots_adjust(left=.092, right=.986, top=.86, bottom=.14, hspace=.24, wspace=.10)
    for i, (view, title) in enumerate(TASKS):
        for j, detector in enumerate(DETECTORS):
            ax = axes[i, j]
            color = DETECTOR_COLORS[detector]
            for k, point in enumerate(POINTS):
                row = cell(view, detector, point, 'instruct_paraphrase_v2b')
                x, y = row['human_fpr'], row['ai_recall']
                e = ax.errorbar(x['estimate'], y['estimate'],
                               xerr=[[x['estimate']-x['wilson95'][0]], [x['wilson95'][1]-x['estimate']]],
                               yerr=[[y['estimate']-y['wilson95'][0]], [y['wilson95'][1]-y['estimate']]],
                               color=color, marker=MARKERS[k], ms=5, markeredgewidth=1,
                               markerfacecolor='white' if k == 1 else color,
                               lw=1, capsize=2.4, capthick=.95, zorder=3+k)
                assert list(e.lines[0].get_xdata()) == [x['estimate']]
                assert list(e.lines[0].get_ydata()) == [y['estimate']]
                for segment, values, dimension in [(e.lines[2][0].get_segments()[0], x['wilson95'], 0),
                                                    (e.lines[2][1].get_segments()[0], y['wilson95'], 1)]:
                    assert np.allclose(segment[:, dimension], values, atol=1e-15, rtol=0)
                ARTISTS.append({'figure': CURRENT, 'view': view, 'detector': detector,
                                'point': point, 'estimate_xy': [x['estimate'], y['estimate']],
                                'intervals_xy': [x['wilson95'], y['wilson95']], 'color': color})
            ax.set(xlim=(-.025, .45), ylim=(-.04, 1.06), xticks=[0, .2, .4], yticks=[0, .5, 1])
            ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            if i == 0:
                detector_title(ax, detector)
        top = axes[i, 0].get_position().y1
        fig.text(.092, .957 if i == 0 else top+.025, f'({chr(97+i)})  {title}',
                 fontsize=9, fontweight='bold')
    fig.legend(handles=point_handles(), loc='upper right', bbox_to_anchor=(.995, .995),
               ncol=3, frameon=False, handletextpad=.4, columnspacing=.9)
    fig.supxlabel('Human false-positive rate', y=.018, fontsize=9)
    fig.supylabel('AI recall after v2b rewriting', x=.006, fontsize=9)
    fig.canvas.draw()
    for ax in axes.flat:
        safe = ax.get_window_extent().padded(-fig.dpi/72)
        for line in ax.lines:
            box = line.get_window_extent()
            assert safe.contains(box.x0, box.y0) and safe.contains(box.x1, box.y1)
    before = {'size_inches': [7, 4.25], 'hspace': .46, 'wspace': .20}
    after = {'size_inches': [7, 3.65], 'hspace': .24, 'wspace': .10}
    write_json(RECORDS / 'compact_fig2_layout.json', {'before': before, 'after': after,
               'unchanged_points': 24, 'unchanged_intervals': 48, 'frame_clearance': 'passed'})
    finish(fig, CURRENT, 'Selected C, tighter panel spacing', 'Main; selected layout')


def old_fig1(version):
    global CURRENT
    CURRENT = f'old_fig1_{version}'
    splits = ['Dev', 'Cars', 'Venus']
    if version == 'A':
        fig, axes = plt.subplots(2, 2, figsize=(7, 3.7), sharex=True, sharey=True)
        fig.subplots_adjust(left=.092, right=.985, bottom=.12, top=.83, hspace=.30, wspace=.12)
        for ax, key in zip(axes.flat, DETECTORS):
            for k, point in enumerate(POINTS):
                values = [REG['thresholds'][key][point]['fpr']] + [cell(v, key, point)['human_fpr'] for v, _ in TASKS]
                for x, metric in enumerate(values):
                    interval(ax, x+(k-1)*.17, metric, DETECTOR_COLORS[key], MARKERS[k],
                             open_marker=k == 1, tag=[key, point, splits[x], 'human_fpr'])
            rate_axis(ax)
            ax.set(ylim=(-.03, .50), yticks=[0, .2, .4])
            ax.set(xlim=(-.43, 2.43), xticks=range(3), xticklabels=splits)
            detector_title(ax, key)
        legend(fig, point_handles(), 3)
        fig.supylabel('Human false-positive rate', x=.006)
    else:
        fig, axes = plt.subplots(1, 3, figsize=(7, 2.85), sharex=True, sharey=True)
        fig.subplots_adjust(left=.092, right=.985, bottom=.20, top=.77, wspace=.12)
        detector_markers = ['o', 's', '^', 'D']
        for k, (ax, point) in enumerate(zip(axes, POINTS)):
            for j, key in enumerate(DETECTORS):
                values = [REG['thresholds'][key][point]['fpr']] + [cell(v, key, point)['human_fpr'] for v, _ in TASKS]
                for y, metric in enumerate(values):
                    interval(ax, y+(j-1.5)*.14, metric, DETECTOR_COLORS[key], detector_markers[j],
                             horizontal=True, open_marker=k == 1, tag=[key, point, splits[y], 'human_fpr'])
            rate_axis(ax, horizontal=True)
            ax.set(xlim=(-.03, .50), xticks=[0, .2, .4])
            ax.set(ylim=(2.43, -.43), yticks=range(3), yticklabels=splits)
            ax.set_title(POINT_LABELS[k], loc='left', fontweight='bold', pad=6)
        handles = detector_handles()
        for handle, marker in zip(handles, detector_markers):
            handle.set_marker(marker)
        legend(fig, handles, 4)
        fig.supxlabel('Human false-positive rate', y=.035)
    finish(fig, CURRENT, 'Detector facets' if version == 'A' else 'Working-point forests', 'Main')


def old_fig3(version):
    global CURRENT
    CURRENT = f'old_fig3_{version}'
    if version == 'A':
        fig, axes = plt.subplots(1, 2, figsize=(7, 2.85), sharey=True)
        fig.subplots_adjust(left=.085, right=.985, bottom=.17, top=.77, wspace=.12)
        for ax, (view, title) in zip(axes, TASKS):
            for j, detector in enumerate(DETECTORS):
                for k, condition in enumerate(CONDITIONS):
                    interval(ax, k+(j-1.5)*.14, cell(view, detector, condition=condition)['auroc'],
                             DETECTOR_COLORS[detector], marker=['o', 's', '^', 'D'][j],
                             tag=[view, detector, condition, 'auroc'])
            rate_axis(ax, percent=False)
            ax.set(xticks=range(3), xticklabels=CONDITION_LABELS, xlim=(-.45, 2.45))
            ax.set_title(title, loc='left', fontweight='bold', pad=6)
            ax.axhline(.5, color=MUTED, lw=.7, ls=(0, (4, 3)), zorder=0)
        axes[0].set_ylabel('AUROC')
        handles = detector_handles()
        for h, marker in zip(handles, ['o', 's', '^', 'D']):
            h.set_marker(marker)
        legend(fig, handles, 4)
    else:
        fig, axes = plt.subplots(2, 3, figsize=(7, 3.5), sharex=True, sharey=True)
        fig.subplots_adjust(left=.15, right=.985, bottom=.14, top=.87, wspace=.10, hspace=.36)
        for i, (view, title) in enumerate(TASKS):
            for k, condition in enumerate(CONDITIONS):
                ax = axes[i, k]
                for j, detector in enumerate(DETECTORS):
                    interval(ax, j, cell(view, detector, condition=condition)['auroc'], DETECTOR_COLORS[detector],
                             horizontal=True, tag=[view, detector, condition, 'auroc'])
                rate_axis(ax, horizontal=True, percent=False)
                ax.set(ylim=(3.5, -.5), yticks=range(4), yticklabels=[DETECTOR_LABELS[d] for d in DETECTORS])
                ax.axvline(.5, color=MUTED, lw=.7, ls=(0, (4, 3)), zorder=0)
                if i == 0:
                    ax.set_title(CONDITION_LABELS[k], loc='left', fontweight='bold', pad=6)
            fig.text(.15, .965 if i == 0 else axes[i, 0].get_position().y1+.022,
                     f'({chr(97+i)})  {title}', weight='bold')
        fig.supxlabel('AUROC', y=.02)
    finish(fig, CURRENT, 'Task-faceted interval points' if version == 'A' else 'Condition-faceted interval forests', 'Main')


def stacked_positions(values, ax):
    """Stack colliding dots vertically; the numeric score coordinate is untouched."""
    transformed = ax.get_xaxis_transform().transform(np.column_stack([values, np.zeros(len(values))]))[:, 0]
    placed = []
    offsets = [0] + [sign * k * .048 for k in range(1, 16) for sign in [-1, 1]]
    for i in np.argsort(transformed, kind='stable'):
        for offset in offsets:
            if all(abs(transformed[i] - x) >= 4.3 or abs(offset - y) >= .047 for x, y, _ in placed):
                placed.append((transformed[i], offset, int(i)))
                break
        else:
            raise ValueError('Insufficient categorical stack space')
    result = [0.] * len(values)
    for _, offset, i in placed:
        result[i] = offset
    return result


def old_fig4(version):
    global CURRENT
    CURRENT = f'old_fig4_{version}'
    fig, axes = plt.subplots(2, 2, figsize=(7, 3.85), sharex='row', sharey=True)
    fig.subplots_adjust(left=.095, right=.985, bottom=.14, top=.80, hspace=.38, wspace=.12)
    score_audit = []
    for d, detector in enumerate(DETECTORS[:2]):
        for g, generator in enumerate(GENERATORS):
            ax = axes[d, g]
            if d == 1:
                ax.set_xscale('symlog', linthresh=.01)
                ax.set_xticks([0, .01, .1, .5, 1], ['0', '.01', '.1', '.5', '1'])
            else:
                ax.set_xticks([0, .5, 1])
            ax.set_xlim(-.018 if d == 0 else -.0007, 1.055 if d == 0 else 1.25)
            ax.axvline(.5, color=INK, ls=(0, (4, 3)), lw=1, zorder=0)
            rows = RAW['groups'][generator][d, None]
            for label, origin, y in [(0, 'human', 1), (1, 'ai', 0)]:
                values = [r['score'] for r in rows if r['label'] == label]
                assert len(values) == 30
                color = ORIGIN_COLORS[origin]
                if version == 'A':
                    x = [ax.get_xlim()[0]] + sorted(values) + [ax.get_xlim()[1]]
                    cumulative = [0] + [i/30 for i in range(1, 31)] + [1]
                    line, = ax.step(x, cumulative, where='post', color=color,
                                    lw=1.5, ls='--' if label == 0 else '-')
                    assert list(line.get_xdata())[1:-1] == sorted(values)
                else:
                    ax.boxplot([values], positions=[y], widths=.43, orientation='horizontal',
                               showfliers=False, patch_artist=True,
                               boxprops={'facecolor': 'white', 'edgecolor': color, 'linewidth': 1},
                               medianprops={'color': color, 'linewidth': 1.4},
                               whiskerprops={'color': color}, capprops={'color': color})
                    dots = ax.scatter(values, y+np.array(stacked_positions(values, ax)),
                                      s=9.5, facecolor=color, edgecolor='white', linewidth=.25,
                                      marker='o' if label == 0 else GEN_MARKERS[generator], zorder=4)
                    assert np.array_equal(dots.get_offsets()[:, 0], values)
                score_audit.append({'detector': detector, 'generator': generator,
                                    'origin': origin, 'scores': values, 'n': len(values)})
            if version == 'A':
                ax.set(ylim=(-.035, 1.045), yticks=[0, .5, 1])
                ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            else:
                ax.set(ylim=(-.85, 1.85), yticks=[1, 0], yticklabels=['Human', 'AI'])
            detector_title(ax, detector, f'{generator.title()} · ')
            if d == 1:
                ax.set_title(f'{generator.title()} · HC3 (symlog)', loc='left',
                             color=DETECTOR_COLORS[detector], weight='bold', pad=6)
    if version == 'A':
        fig.supylabel('Cumulative fraction', x=.006)
    fig.supxlabel('Archived score', y=.018)
    handles = [Line2D([], [], color=ORIGIN_COLORS['human'], lw=1.5, ls='--', label='Human'),
               Line2D([], [], color=ORIGIN_COLORS['ai'], lw=1.5, label='AI'),
               Line2D([], [], color=INK, ls=(0, (4, 3)), lw=1, label='Threshold 0.5')]
    if version == 'B':
        handles = handles[2:]
    legend(fig, handles, len(handles))
    write_json(RECORDS / f'{CURRENT}_scores.json', score_audit)
    finish(fig, CURRENT, 'Empirical CDFs' if version == 'A' else 'Boxes and exact-score stacked dots', 'Appendix candidate')


def sensitivity_rows(detector_index):
    rows = HISTORY['chunk_aggregation_sensitivity']['cells']
    human = next(c for c in rows if c['generator'] == 'qwen' and c['detector_index'] == detector_index and c['attack_index'] is None)
    ai = sorted([c for c in rows if c['detector_index'] == detector_index],
                key=lambda c: (GENERATORS.index(c['generator']), -1 if c['attack_index'] is None else c['attack_index']))
    labels = ['Human FPR'] + [c['generator'].title()+' · '+{'clean': 'clean', 'sentence_merge': 'merge',
              'instruct_paraphrase': 'instruction'}[c['condition']] for c in ai]
    return [(human, 'fpr')] + [(c, 'recall') for c in ai], labels


def old_fig5(version):
    global CURRENT
    CURRENT = f'old_fig5_{version}'
    horizontal = version == 'A'
    fig, axes = plt.subplots(1 if horizontal else 2, 2 if horizontal else 1,
                             figsize=(7, 3.65), sharex=True, sharey=True)
    fig.subplots_adjust(left=.235 if horizontal else .09, right=.985, bottom=.16,
                        top=.83, wspace=.12, hspace=.30)
    for d, (ax, detector) in enumerate(zip(axes.flat, DETECTORS[:2])):
        values, labels = sensitivity_rows(d)
        for i, (row, metric) in enumerate(values):
            for k, strategy in enumerate(['first_chunk_only', 'char_weighted_mean']):
                interval(ax, i+(k-.5)*.24, row['strategies'][strategy][metric], DETECTOR_COLORS[detector],
                         'o' if k == 0 else 's', horizontal=horizontal, open_marker=k == 0,
                         tag=[detector, row['generator'], row['condition'], strategy, metric])
        rate_axis(ax, horizontal=horizontal)
        if horizontal:
            ax.set(ylim=(6.6, -.6), yticks=range(7), yticklabels=labels)
        else:
            compact = ['Human\nFPR'] + [s.replace(' · ', '\n').replace('instruction', 'instr.') for s in labels[1:]]
            ax.set(xlim=(-.5, 6.5), xticks=range(7), xticklabels=compact)
        detector_title(ax, detector)
    handles = [Line2D([], [], color=INK, marker=m, markerfacecolor='white' if k == 0 else INK,
                       ls='', label=label, ms=4.6) for k, (m, label) in enumerate([('o', 'First chunk'), ('s', 'Full text')])]
    legend(fig, handles, 2)
    if horizontal:
        fig.supxlabel('Human FPR / AI recall', y=.025)
    else:
        fig.supylabel('Human FPR / AI recall', x=.006)
    finish(fig, CURRENT, 'Horizontal first/full forests' if horizontal else 'Stacked categorical first/full intervals', 'Appendix candidate')


def transition_cells(detector_index):
    return [next(c for c in HISTORY['transition_anatomy']['cells']
                 if c['generator'] == g and c['detector_index'] == detector_index and c['attack_index'] == a)
            for g in GENERATORS for a in [0, 1]]


def scatter_edits(ax, detector_index, generator=None):
    rows = [r for r in HISTORY['transition_anatomy']['edit_score_rows']
            if r['detector_index'] == detector_index and (generator is None or r['generator'] == generator)]
    for g in GENERATORS if generator is None else [generator]:
        for k, category in enumerate(CATEGORIES):
            selected = [r for r in rows if r['generator'] == g and r['category'] == category]
            x = [r['token_dissimilarity'] for r in selected]
            y = [r['delta_score'] for r in selected]
            color = CATEGORY_FACES[category] if generator is None else DETECTOR_COLORS[DETECTORS[detector_index]]
            dots = ax.scatter(x, y, s=16, marker=GEN_MARKERS[g] if generator is None else ['o', 's', 'D'][k],
                              facecolor=color if category != 'unchanged' else 'white',
                              edgecolor=INK if generator is None else DETECTOR_COLORS[DETECTORS[detector_index]],
                              linewidth=.45, alpha=.8, zorder=3+k)
            assert np.array_equal(dots.get_offsets(), np.column_stack([x, y]))
    ax.axhline(0, color=MUTED, lw=.7, zorder=0)
    ax.set(xlim=(-.02, .515), ylim=(-1.07, 1.07), xticks=[0, .25, .5], yticks=[-1, 0, 1])
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    return rows


def old_fig6(version):
    global CURRENT
    CURRENT = f'old_fig6_{version}'
    wide = version == 'A'
    fig, axes = plt.subplots(2, 2 if wide else 3, figsize=(7, 4.25),
                             gridspec_kw={'width_ratios': [1.10, 1.25] if wide else [1.25, 1, 1]})
    fig.subplots_adjust(left=.17, right=.985, bottom=.15, top=.80,
                        hspace=.38, wspace=.36 if wide else .30)
    scatter_records = []
    labels = ['Qwen · merge', 'Qwen · instr.', 'Mistral · merge', 'Mistral · instr.']
    for d, detector in enumerate(DETECTORS[:2]):
        ax = axes[d, 0]
        color = DETECTOR_COLORS[detector]
        cells = transition_cells(d)
        if wide:
            for k, (transition, filled) in enumerate([('TP->FN', False), ('FN->TP', True)]):
                counts = [c['matrix'][transition]['rate_of_all_ai']['numerator'] for c in cells]
                bars = ax.barh(np.arange(4)+(k-.5)*.28, counts, height=.24,
                               color=color if filled else 'white', edgecolor=color,
                               hatch=None if filled else '////', linewidth=1)
                assert [b.get_width() for b in bars] == counts
                ARTISTS.append({'figure': CURRENT, 'detector': detector, 'transition': transition, 'counts': counts})
            ax.set(xlim=(0, 8.5), xticks=[0, 4, 8], ylim=(3.55, -.55), yticks=range(4), yticklabels=labels)
            ax.set_xlabel('AI essays')
        else:
            keys = ['TP->TP', 'TP->FN', 'FN->TP', 'FN->FN']
            matrix = [[c['matrix'][key]['rate_of_all_ai']['numerator'] for key in keys] for c in cells]
            assert all(sum(row) == 30 for row in matrix)
            for y, row in enumerate(matrix):
                for x, value in enumerate(row):
                    ax.text(x, y, str(value), ha='center', va='center', color=color, weight='bold', fontsize=9)
            ARTISTS.append({'figure': CURRENT, 'detector': detector, 'transition_order': keys, 'count_matrix': matrix})
            ax.set(xlim=(-.5, 3.5), ylim=(3.55, -.55), yticks=range(4), yticklabels=labels,
                   xticks=range(4), xticklabels=['TP→TP', 'TP→FN', 'FN→TP', 'FN→FN'])
            ax.tick_params(axis='x', labelrotation=55)
            if d == 0:
                ax.tick_params(labelbottom=False)
        detector_title(ax, detector)
        for k, generator in enumerate([None] if wide else GENERATORS):
            scatter = axes[d, k+1]
            scatter_records.extend(scatter_edits(scatter, d, generator))
            scatter.set_ylabel('Score change', labelpad=2)
            if not wide and k == 1:
                scatter.tick_params(labelleft=False)
                scatter.set_ylabel('')
            if d == 0:
                scatter.set_title('Edit intensity' if wide else generator.title(), loc='left', weight='bold', pad=6)
            if d == 1:
                scatter.set_xlabel('Token dissimilarity')
    if wide:
        handles = [Patch(facecolor='white', edgecolor=INK, hatch='////', label='Lost'),
                   Patch(facecolor=INK, edgecolor=INK, label='Recovered')]
        handles += [Line2D([], [], color=INK, marker='o', markerfacecolor=CATEGORY_FACES[c], ls='',
                           label=l, ms=4.8) for c, l in zip(CATEGORIES, CATEGORY_LABELS)]
        # Generator markers are essential to interpreting pooled points.
        handles += [Line2D([], [], color=INK, marker=GEN_MARKERS[g], ls='', label=g.title(), ms=4.8) for g in GENERATORS]
        legend(fig, handles, 4, y=1.0)
    else:
        handles = [Line2D([], [], color=INK, marker=m, markerfacecolor='white' if i == 0 else INK,
                           ls='', label=l, ms=4.8) for i, (m, l) in enumerate(zip(['o', 's', 'D'], CATEGORY_LABELS))]
        legend(fig, handles, 3, y=.99)
    assert len(scatter_records) == 240
    write_json(RECORDS / f'{CURRENT}_edit_rows.json', scatter_records)
    finish(fig, CURRENT, 'Lost/Recovered + pooled edit scatter' if wide else 'All transition counts + generator-faceted edits', 'Main')


def appendix_a1(version):
    global CURRENT
    CURRENT = f'old_figA1_{version}'
    views = ['cars_legacy30', 'cars_qm_full60']
    conditions = ['clean', 'instruct_paraphrase_v2b']
    if version == 'A':
        fig, axes = plt.subplots(2, 2, figsize=(7, 3.6), sharex=True, sharey=True)
        fig.subplots_adjust(left=.14, right=.985, bottom=.14, top=.80, wspace=.12, hspace=.32)
        for i, condition in enumerate(conditions):
            for k, metric in enumerate(['ai_recall', 'auroc']):
                ax = axes[i, k]
                for y, detector in enumerate(DETECTORS):
                    for j, view in enumerate(views):
                        interval(ax, y+(j-.5)*.26, cell(view, detector, 'cal_fpr05', condition)[metric],
                                 DETECTOR_COLORS[detector], marker='o' if j == 0 else 's',
                                 horizontal=True, open_marker=j == 0, tag=[view, detector, condition, metric])
                rate_axis(ax, horizontal=True, percent=False)
                ax.set(ylim=(3.55, -.55), yticks=range(4), yticklabels=[DETECTOR_LABELS[d] for d in DETECTORS])
                ax.set_title(('Clean' if i == 0 else 'v2b')+' · '+('Recall' if k == 0 else 'AUROC'),
                             loc='left', weight='bold', pad=6)
        legend(fig, [Line2D([], [], color=INK, marker=m, markerfacecolor='white' if j == 0 else INK,
                            ls='', label=l) for j, (m, l) in enumerate([('o', '30-source cohort'), ('s', '60-source cohort')])], 2)
        fig.supxlabel('Recall / AUROC', y=.018)
    else:
        fig, axes = plt.subplots(2, 4, figsize=(7, 3.7), sharex=True, sharey=True)
        fig.subplots_adjust(left=.09, right=.985, bottom=.16, top=.80, wspace=.10, hspace=.30)
        for i, condition in enumerate(conditions):
            for k, detector in enumerate(DETECTORS):
                ax = axes[i, k]
                for x, view in enumerate(views):
                    for j, metric in enumerate(['ai_recall', 'auroc']):
                        interval(ax, x+(j-.5)*.20, cell(view, detector, 'cal_fpr05', condition)[metric],
                                 DETECTOR_COLORS[detector], marker='o' if j == 0 else 's', open_marker=j == 0,
                                 tag=[view, detector, condition, metric])
                rate_axis(ax, percent=False)
                ax.set(xlim=(-.4, 1.4), xticks=[0, 1], xticklabels=['30', '60'])
                if i == 0:
                    detector_title(ax, detector)
            fig.text(.09, .943 if i == 0 else axes[i, 0].get_position().y1+.024,
                     'Clean' if i == 0 else 'v2b', weight='bold')
        legend(fig, [Line2D([], [], color=INK, marker=m, markerfacecolor='white' if j == 0 else INK,
                            ls='', label=l) for j, (m, l) in enumerate([('o', 'Recall'), ('s', 'AUROC')])], 2)
        fig.supxlabel('Human sources per nested cohort', y=.02)
        fig.supylabel('Recall / AUROC', x=.006)
    finish(fig, CURRENT, 'Metric-faceted cohort forests' if version == 'A' else 'Detector-faceted cohort comparison', 'Appendix')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare', action='store_true')
    args = parser.parse_args()
    started = datetime.now(timezone.utc)
    clock = time.perf_counter()
    try:
        if args.prepare:
            prepare()
            print('Archive validation, profiling and candidate design complete.')
            return
        assert (HERE / 'design_plan.md').exists(), 'Profile and plan before rendering'
        apply_style()
        compact_fig2()
        for producer in [old_fig1, old_fig3, old_fig4, old_fig5, old_fig6, appendix_a1]:
            for version in ['A', 'B']:
                producer(version)
        write_json(RECORDS / 'artist_data_audit.json', {'status': 'passed', 'artists': ARTISTS,
                   'records': len(ARTISTS), 'source_intervals_unchanged': True,
                   'no_model_calls': True, 'numeric_coordinates_not_jittered': True})
        write_json(RECORDS / 'manifest.json', {
            'kind': 'archive_only_figure_redesign_round2', 'status': 'rendered_pending_visual_review',
            'utc_timestamp': started.isoformat(),
            'git_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'sources': json.loads((RECORDS / 'source_validation.json').read_text()),
            'split': 'Frozen held-out tests; development points explicitly identified',
            'threshold': 'Unchanged registered working points; historical strict score > 0.5',
            'seed': 'No new stochastic computation; source CIs bootstrap seed 0',
            'figures': FIGURES, 'library_versions': runtime_versions(),
            'wall_clock_seconds': time.perf_counter()-clock})
        print('Rendered', len(FIGURES), 'figures; numeric and basic layout audits passed.')
    except BaseException as error:
        write_json(RECORDS / f'failure_{started.strftime("%H%M%S%f")}.json', {
            'status': 'failed', 'utc_timestamp': started.isoformat(), 'error_type': type(error).__name__,
            'error': str(error), 'wall_clock_seconds': time.perf_counter()-clock})
        raise


if __name__ == '__main__':
    main()
