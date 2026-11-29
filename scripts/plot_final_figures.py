"""Generate only the eight final manuscript figures from the public frozen data.

No model inference, input text, previous figure directories, or private tooling is used.
"""
import argparse
import csv
import html
import json
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors
from matplotlib import colors as mpl_colors
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.ticker import PercentFormatter
import numpy as np
from plot_style import apply_style, INK, MUTED, DETECTOR_COLORS, DETECTOR_LABELS, POINTS, POINT_LABELS, MARKERS, ORIGIN_COLORS, EVIDENCE

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.flagship.io import DATA as DEFAULT_DATA, read_json, verify_data

TASKS = [('cars_full60', 'Car-Free Cities'), ('venus_full60', 'Exploring Venus')]
DETECTORS = list(DETECTOR_COLORS)
CONDITIONS = ['clean', 'sentence_merge', 'instruct_paraphrase_v2b']
CONDITION_LABELS = ['Clean', 'Merge', 'v2b']
ARTISTS = []


def cell(view, detector, point='default_0.5', condition='clean'):
    return next(c for c in STATS['cells'] if (c['view'], c['detector'], c['generator'], c['working_point'], c['condition']) == (view, detector, 'pooled', point, condition))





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





def finish(fig, name, description=None, role=None):
    for ax in fig.axes:
        ax.grid(False, which='both')
        ax.tick_params(direction='in', top=True, right=True, pad=4)
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(1.1)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in fig.findobj(Text):
        if not (text.get_visible() and text.get_text()):
            continue
        box = text.get_window_extent(renderer)
        if box.x0 < -1 or box.y0 < -1 or box.x1 > fig.bbox.x1 + 1 or box.y1 > fig.bbox.y1 + 1:
            raise ValueError('Clipped text in ' + name + ': ' + text.get_text())
    for extension in ('png', 'pdf', 'svg'):
        target = OUT / (name + '.' + extension)
        if target.exists():
            raise FileExistsError(target)
        fig.savefig(target, dpi=300, facecolor='white')
    plt.close(fig)


def save(fig, name):
    finish(fig, name)



class Architecture:
    """Editable native SVG, with schematic symbols kept inside their nodes."""
    def __init__(self):
        self.parts = []
        self.nodes = []
        self.edges = []

    def text(self, x, y, label, size=9, weight=400, color=INK, anchor='start'):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{html.escape(label)}</text>')

    def rect(self, x, y, width, height, fill='white', stroke='#AFBEC9', radius=4, weight=.8):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>')

    def path(self, value, color=INK, width=1, fill='none'):
        self.parts.append(f'<path d="{value}" fill="{fill}" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')

    def circle(self, cx, cy, radius, fill='white', stroke=INK, width=1):
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def page(self, x, y, width=23, height=28, color=INK, altered=False):
        self.path(f'M{x},{y} H{x+width-6} L{x+width},{y+6} V{y+height} H{x} Z',color,.9,'#FFFFFF')
        self.path(f'M{x+width-6},{y} V{y+6} H{x+width}',color,.8)
        lengths = [width-8,width-11,width-7] if altered else [width-7,width-7,width-12]
        for i,length in enumerate(lengths):
            self.path(f'M{x+4},{y+11+i*5} h{length}',color,1.4 if altered and i==1 else .8)

    def arrow(self, id, source, target, points, control=False, evidence=False):
        color = MUTED if control else EVIDENCE if evidence else INK
        self.edges.append({'id':id,'from':source,'to':target,'kind':'control' if control else 'data','route':'orthogonal'})
        path='M '+' L '.join(f'{x},{y}' for x,y in points)
        dash=' stroke-dasharray="4 3"' if control else ''
        marker='arrow-control' if control else 'arrow-evidence' if evidence else 'arrow-main'
        self.parts.append(f'<g id="e:{id}" data-from="{source}" data-to="{target}"><path d="{path}" fill="none" stroke="{color}" stroke-width="{.9 if control else 1.05}"{dash} marker-end="url(#{marker})"/></g>')

    def node(self, id, x, y, w, h, labels, parent=None, evidence=False):
        item={'id':id,'label':' '.join(labels),'kind':'store' if id=='archive' else 'module','role':'existing'}
        if parent:item['parent']=parent
        self.nodes.append(item)
        self.parts.append(f'<g id="n:{id}" data-kind="node">')
        self.rect(x,y,w,h,'#EAF5F3' if evidence else 'white',EVIDENCE if evidence else '#91A6B5',weight=.9)

    def end(self):
        self.parts.append('</g>')

    def draw(self):
        self.node('prepared',18,12,220,44,['Frozen inputs'])
        self.page(31,22,20,25,color=MUTED)
        self.path('M28,24 V50 H46',MUTED,.9)
        self.text(67,39,'Frozen inputs',10,700)
        self.end()

        self.node('settings',286,12,200,44,['Frozen thresholds','Quality records'])
        for yy,cx in [(25,309),(32,317),(40,307)]:
            self.path(f'M300,{yy} H324',MUTED,.9)
            self.circle(cx,yy,2.3,'white',MUTED,.85)
        self.text(339,31,'Frozen thresholds',9,700)
        self.text(339,45,'Quality records',8)
        self.end()

        self.parts.append('<g id="c:core">')
        self.rect(12,76,480,140,'#F3F7FA','#CAD7E0',radius=5,weight=.7)
        self.text(24,93,'Evaluation core',9,700)
        self.end()

        self.node('dataset',18,103,102,81,['Dataset','Human','AI'],parent='core')
        self.text(69,119,'Dataset',9,700,anchor='middle')
        self.page(35,130,22,28,color=ORIGIN_COLORS['human'])
        self.page(80,130,22,28,color=ORIGIN_COLORS['ai'])
        self.text(46,174,'Human',8,color=ORIGIN_COLORS['human'],anchor='middle')
        self.text(91,174,'AI',8,color=ORIGIN_COLORS['ai'],anchor='middle')
        self.end()

        self.node('attack',140,103,102,81,['Attack','Shared AI variants'],parent='core')
        self.text(191,119,'Attack',9,700,anchor='middle')
        self.page(152,132,21,27,color=ORIGIN_COLORS['ai'])
        self.page(209,128,21,27,color=ORIGIN_COLORS['ai'],altered=True)
        self.path('M177,145 H201 M197,141 L201,145 L197,149',ORIGIN_COLORS['ai'],1.1)
        self.path('M205,131 V159 H225',ORIGIN_COLORS['ai'],.8)
        self.text(191,174,'Shared AI variants',8,anchor='middle')
        self.end()

        self.node('detector',262,103,102,81,['Detectors','Fast','HC3','RADAR','Desklib'],parent='core')
        self.text(313,119,'Detectors',9,700,anchor='middle')
        for i,(key,label) in enumerate(DETECTOR_LABELS.items()):
            x=271+(i%2)*45; y=132+(i//2)*24
            rgb=mpl_colors.to_rgb(DETECTOR_COLORS[key])
            pale=mpl_colors.to_hex(tuple(.91+.09*v for v in rgb))
            self.rect(x,y,39,17,pale,DETECTOR_COLORS[key],radius=2,weight=.8)
            self.text(x+19.5,y+11.5,label,8,700,DETECTOR_COLORS[key],'middle')
        self.end()

        self.node('metrics',384,103,102,81,['Metrics','Rates + ranking'],parent='core')
        self.text(435,119,'Metrics',9,700,anchor='middle')
        self.path('M411,133 V160 H461',INK,1.05)
        for x,y in [(422,147),(438,140),(454,134)]:
            self.path(f'M{x},{y-5} V{y+5} M{x-3},{y-5} H{x+3} M{x-3},{y+5} H{x+3}',MUTED,.85)
            self.circle(x,y,2.1,EVIDENCE,EVIDENCE,.8)
        self.text(435,174,'Rates + ranking',8,anchor='middle')
        self.end()

        self.node('archive',18,249,220,60,['Evidence archive','Text · chunks · scores'],evidence=True)
        self.path('M34,270 V291 C34,299 65,299 65,291 V270',EVIDENCE,1.1,'#F7FCFB')
        self.parts.append(f'<ellipse cx="49.5" cy="270" rx="15.5" ry="5" fill="#D6ECE8" stroke="{EVIDENCE}" stroke-width="1.1"/>')
        self.path('M34,281 C34,289 65,289 65,281',EVIDENCE,.9)
        self.text(82,273,'Evidence archive',10,700,color=EVIDENCE)
        self.text(82,291,'Text · chunks · scores',8)
        self.end()

        self.node('analysis',286,249,200,60,['Offline replay','Study analysis'],evidence=True)
        self.page(306,271,16,21,color=EVIDENCE)
        self.path('M303,293 C292,283 298,266 310,265 C318,263 325,266 328,273 M323,272 L328,273 L328,268',EVIDENCE,1.2)
        self.text(339,273,'Offline replay',10,700,color=EVIDENCE)
        self.text(339,291,'Study analysis',8)
        self.end()

        self.arrow('prepared-dataset','prepared','dataset',[(18,34),(6,34),(6,143.5),(18,143.5)])
        for id,a,b,x in [('variants','dataset','attack',120),('scoring','attack','detector',242),('summaries','detector','metrics',364)]:
            self.arrow(id,a,b,[(x,143.5),(x+20,143.5)])
        self.arrow('clean-bypass','dataset','detector',[(69,184),(69,204),(313,204),(313,184)])
        self.text(191,199,'Human + clean AI',8,anchor='middle')
        self.arrow('recording','core','archive',[(492,160),(497,160),(497,232),(128,232),(128,249)],evidence=True)
        self.arrow('replay','archive','analysis',[(238,279),(286,279)],evidence=True)
        self.arrow('settings-analysis','settings','analysis',[(486,34),(501,34),(501,279),(486,279)],control=True)

        definitions=''.join(f'<marker id="arrow-{key}" markerWidth="5" markerHeight="5" refX="4.5" refY="2.5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L5,2.5 L0,5 Z" fill="{color}"/></marker>' for key,color in [('main',INK),('control',MUTED),('evidence',EVIDENCE)])
        svg='<svg xmlns="http://www.w3.org/2000/svg" width="504pt" height="320pt" viewBox="0 0 504 320" style="font-family:Arimo, Arial, sans-serif"><defs>'+definitions+'</defs><rect width="504" height="320" fill="white"/>'+''.join(self.parts)+'</svg>'
        svg = svg.replace('font-family:Arimo, Arial, sans-serif', 'font-family:' + matplotlib.rcParams['font.family'][0] + ', sans-serif')
        target = OUT / 'figure_1.svg'
        if target.exists():
            raise FileExistsError(target)
        target.write_text(svg)
        import cairosvg
        for extension in ('pdf', 'png'):
            output = OUT / ('figure_1.' + extension)
            if output.exists():
                raise FileExistsError(output)
            if extension == 'pdf':
                cairosvg.svg2pdf(bytestring=svg.encode(), write_to=str(output))
            else:
                cairosvg.svg2png(bytestring=svg.encode(), write_to=str(output), scale=300/72)



def figure_2():
    global CURRENT
    CURRENT = 'figure_2'
    splits = ['Dev', 'Cars', 'Venus']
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
    finish(fig, CURRENT)



def figure_3():
    global CURRENT
    CURRENT = 'figure_3'
    fig, axes = plt.subplots(2, 4, figsize=(7, 3.65), sharex=True, sharey=True)
    fig.subplots_adjust(left=.092, right=.986, top=.86, bottom=.14, hspace=.24, wspace=.10)
    for i, (view, title) in enumerate(TASKS):
        for j, detector in enumerate(DETECTORS):
            ax = axes[i, j]
            color = DETECTOR_COLORS[detector]
            for k, point in enumerate(POINTS[:2]):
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
                                  'point': point, 'xy': [x['estimate'], y['estimate']],
                                  'wilson_xy': [x['wilson95'], y['wilson95']]})
            ax.set(xlim=(-.025, .45), ylim=(-.04, 1.06), xticks=[0, .2, .4], yticks=[0, .5, 1])
            ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            if i == 0:
                detector_title(ax, detector)
        fig.text(.092, .957 if i == 0 else axes[i, 0].get_position().y1+.025,
                 f'({chr(97+i)})  {title}', fontsize=9, fontweight='bold')
    fig.legend(handles=point_handles()[:2], loc='upper right', bbox_to_anchor=(.995, .995),
               ncol=2, frameon=False, handletextpad=.4, columnspacing=1.0)
    fig.supxlabel('Human false-positive rate', y=.018, fontsize=9)
    fig.supylabel('AI recall after v2b rewriting', x=.006, fontsize=9)
    fig.canvas.draw()
    for ax in axes.flat:
        safe = ax.get_window_extent().padded(-fig.dpi/72)
        for line in ax.lines:
            box = line.get_window_extent()
            assert safe.contains(box.x0, box.y0) and safe.contains(box.x1, box.y1)
    finish(fig, CURRENT, 'Default versus Strict only; FPR05 removed from display by user request', 'Main')


def figure_4():
    global CURRENT
    CURRENT = 'figure_4'
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.65), sharey=True)
    fig.subplots_adjust(left=.085, right=.985, bottom=.17, top=.77, wspace=.12)
    markers = ['o', 's', '^', 'D']
    for ax, (view, title) in zip(axes, TASKS):
        for j, detector in enumerate(DETECTORS):
            for k, condition in enumerate(CONDITIONS):
                metric = cell(view, detector, condition=condition)['auroc']
                assert min(ci(metric)) > .5, 'The requested viewport must not omit an interval'
                interval(ax, k+(j-1.5)*.14, metric, DETECTOR_COLORS[detector], marker=markers[j],
                           tag=[view, detector, condition, 'auroc'])
        ax.set(ylim=(.5, 1.045), yticks=[.5, .75, 1], xticks=range(3),
               xticklabels=CONDITION_LABELS, xlim=(-.45, 2.45))
        ax.set_title(title, loc='left', fontweight='bold', pad=6)
    axes[0].set_ylabel('AUROC')
    handles = detector_handles()
    for handle, marker in zip(handles, markers):
        handle.set_marker(marker)
    legend(fig, handles, 4)
    finish(fig, CURRENT, 'Selected A; y-axis starts at chance AUROC 0.5, no interval omitted', 'Main')


def figure_5():
    global CURRENT
    CURRENT = 'figure_5'
    with (DATA / 'meaning_audit.csv').open(newline='') as stream:
        cases = list(csv.DictReader(stream))
    if len(cases) != 20:
        raise ValueError('Expected all twenty rated source/rewrite pairs')
    groups = [('preserved', 'Preserved', '#0072B2', 'o'),
              ('minor_drift', 'Minor drift', '#E69F00', '^'),
              ('major_drift', 'Major drift', '#CC79A7', 'D')]
    fig, axes = plt.subplots(2, 2, figsize=(5.8, 4.65), sharex='col', sharey='row')
    fig.subplots_adjust(left=.14, right=.985, bottom=.14, top=.84, wspace=.05, hspace=.30)
    for i, detector in enumerate(('hc3', 'radar')):
        for j, metric in enumerate(('token_dissimilarity', 'semantic_cosine')):
            ax = axes[i, j]
            for group, label, color, marker in groups:
                rows = [r for r in cases if r['meaning_preservation'] == group]
                x = [float(r[metric]) for r in rows]
                y = [abs(float(r[detector + '_v2b_score']) - float(r[detector + '_clean_score'])) for r in rows]
                dots = ax.scatter(x, y, s=27, c=color, marker=marker, edgecolors=INK, linewidths=.4, alpha=.9)
                if not np.array_equal(dots.get_offsets()[:, 0], x) or not np.array_equal(dots.get_offsets()[:, 1], y):
                    raise ValueError('Scatter coordinates differ from archived values')
                ARTISTS.append({'figure': CURRENT, 'detector': detector, 'metric': metric,
                                'group': group, 'case_ids': [r['case_id'] for r in rows], 'x': x, 'y': y})
            ax.set_xlim((.45, .85) if j == 0 else (.935, .985))
            ax.set_ylim((-.04, 1.07) if i == 0 else (-.012, .32))
            ax.set_yticks([0, .5, 1] if i == 0 else [0, .15, .30])
            ax.set_xticks([.5, .65, .8] if j == 0 else [.94, .96, .98])
            if j == 0:
                ax.set_ylabel('|Δ score|')
            if i == 1:
                ax.set_xlabel('Token dissimilarity' if j == 0 else 'MiniLM cosine')
        fig.text(.015, .68 if i == 0 else .32, DETECTOR_LABELS[detector], rotation=90,
                 ha='center', va='center', weight='bold', color=DETECTOR_COLORS[detector])
    handles = [Line2D([], [], color=INK, marker=m, markerfacecolor=c, markeredgewidth=.4,
                      ls='', label=l, ms=5) for _, l, c, m in groups]
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.57, .995), ncol=3,
               frameon=False, handletextpad=.4, columnspacing=1)
    fig.text(.5625, .875, 'Reviewed v2b cases', ha='center', fontsize=9, weight='bold')
    finish(fig, CURRENT)



def stacked_positions(values, ax):
    """Reuse the earlier dot stacking rule without moving any score coordinate."""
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


def figure_A1():
    styles = [(0, (6, 3)), (0, (2, 2)), (0, (7, 2, 2, 2))]
    names = ['default_0.5', 'cal_fpr_strict', 'cal_fpr05']
    fig, axes = plt.subplots(2, 2, figsize=(7, 4.35), sharex='row', sharey=True)
    fig.subplots_adjust(left=.095, right=.985, bottom=.14, top=.77, hspace=.42, wspace=.12)
    fig.text(.5, .99, 'Scores: held-out Car-Free Cities (historical cohort)',
             ha='center', va='top', fontsize=10, weight='bold')
    fig.text(.5, .944, 'Thresholds: frozen on Electoral College development essays',
             ha='center', va='top', fontsize=8.6)
    handles = [Line2D([], [], color=INK, ls=style, lw=1.05, label=label) for style, label in zip(
        styles, ['Default (0.5)', 'Strict (Dev maximum)', 'FPR05 (Dev 57th score)'])]
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.54, .91),
               ncol=3, frameon=False, handlelength=2.7, columnspacing=1.2)
    for d, detector in enumerate(['fast', 'hc3']):
        for g, generator in enumerate(['qwen', 'mistral']):
            ax = axes[d, g]
            panel = next(p for p in FIGURE_VALUES['figure_A1'] if (p['detector'], p['generator']) == (detector, generator))
            if d == 1:
                ax.set_xscale('symlog', linthresh=.01)
                ax.set_xticks([0, .01, .1, .5, 1], ['0', '.01', '.1', '.5', '1'])
            else:
                ax.set_xticks([0, .5, 1])
            ax.set(xlim=(-.018, 1.055) if d == 0 else (-.0007, 1.25),
                   ylim=(-.85, 1.85), yticks=[1, 0], yticklabels=['Human', 'AI'])
            for name, style in zip(names, styles):
                threshold = REG['thresholds'][detector][name]['threshold']
                line = ax.axvline(threshold, color=INK, ls=style, lw=1.05, alpha=.88, zorder=1)
                assert list(line.get_xdata()) == [threshold, threshold]
            for label, origin, y in [(0, 'human', 1), (1, 'ai', 0)]:
                values = [r['score'] for r in panel['points'] if r['label'] == label]
                dots = ax.scatter(values, y + np.array(stacked_positions(values, ax)), s=12,
                                  facecolor=ORIGIN_COLORS[origin], edgecolor='white', linewidth=.25,
                                  marker='o' if label == 0 or generator == 'qwen' else '^', zorder=4)
                assert np.array_equal(dots.get_offsets()[:, 0], values)
                ARTISTS.append({'figure': 'figure_A1', 'detector': detector, 'generator': generator,
                                'origin': origin, 'scores': values, 'thresholds': REG['thresholds'][detector]})
            title = generator.title() + (' · Fast' if d == 0 else ' · HC3 (symlog)')
            ax.set_title(title, loc='left', color=DETECTOR_COLORS[detector], weight='bold', pad=6)
            if detector == 'fast':
                ax.text(.025, .94, 'Human > Strict: 2/30', transform=ax.transAxes,
                        ha='left', va='top', fontsize=7.1)
    fig.supxlabel('Archived score', y=.018)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in fig.findobj(matplotlib.text.Text):
        if text.get_visible() and text.get_text():
            box = text.get_window_extent(renderer)
            assert box.x0 >= -1 and box.y0 >= -1 and box.x1 <= fig.bbox.x1 + 1 and box.y1 <= fig.bbox.y1 + 1

    finish(fig, 'figure_A1')



def figure_A2():
    global CURRENT
    CURRENT='figure_A2'
    conditions=['human','clean','sentence_merge','instruct_paraphrase_v2b']
    fig,axes=plt.subplots(1,2,figsize=(7,3.05),sharex=True,sharey=True)
    fig.subplots_adjust(left=.175,right=.985,bottom=.18,top=.80,wspace=.14)
    for ax,detector in zip(axes,['fast','radar']):
        if detector=='radar':ax.axhspan(2.64,3.36,color='#EDF5EF',zorder=0)
        for y,condition in enumerate(conditions):
            row=next(r for r in FIGURE_VALUES['figure_A2']['cells'] if r['detector']==detector and r['condition']==condition)
            for k,strategy in enumerate(['first','full']):
                interval(ax,y+(k-.5)*.28,row[strategy],DETECTOR_COLORS[detector],
                     'o' if k==0 else 's',horizontal=True,open_marker=k==0,tag=[detector,condition,strategy])
        ax.set(xlim=(-.045,1.065),xticks=[0,.5,1],ylim=(3.6,-.6),yticks=range(4),
               yticklabels=['Human FPR','Clean recall','Merge recall','v2b recall'])
        ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
        ax.set_title(DETECTOR_LABELS[detector],loc='left',color=DETECTOR_COLORS[detector],weight='bold',pad=6)
    axes[-1].text(.025,3,'+28.3 pp',ha='left',va='center',fontsize=8,fontweight='bold',color=INK)
    handles=[Line2D([],[],color=INK,marker=m,markerfacecolor='white' if i==0 else INK,
          ls='',label=l,ms=4.6) for i,(m,l) in enumerate([('o','First chunk'),('s','Full text')])]
    fig.text(.175,.955,'Car-Free Cities · Mistral',fontsize=9,fontweight='bold')
    fig.legend(handles=handles,loc='upper right',bbox_to_anchor=(.995,.995),ncol=2,frameon=False)
    fig.supxlabel('Human FPR / AI recall',y=.025)
    save(fig,CURRENT)


def figure_A3():
    global CURRENT
    CURRENT='figure_A3'
    views=['cars_legacy30','cars_qm_full60'];conditions=['clean','instruct_paraphrase_v2b']
    detectors=list(DETECTOR_COLORS)
    fig,axes=plt.subplots(2,4,figsize=(7,3.65),sharex=True,sharey=True)
    fig.subplots_adjust(left=.09,right=.985,bottom=.18,top=.85,wspace=.10,hspace=.24)
    positions=[]
    for i,view in enumerate(views):
        for k,detector in enumerate(detectors):
            ax=axes[i,k]
            for x,condition in enumerate(conditions):
                cell=next(c for c in STATS['cells'] if c['view']==view and c['detector']==detector
                    and c['generator']=='pooled' and c['working_point']=='cal_fpr05' and c['condition']==condition)
                for j,metric in enumerate(['ai_recall','auroc']):
                    interval(ax,x+(j-.5)*.20,cell[metric],DETECTOR_COLORS[detector],
                         'o' if j==0 else 's',horizontal=False,open_marker=j==0,tag=[view,detector,condition,metric])
            ax.set(ylim=(-.045,1.065),yticks=[0,.5,1],xlim=(-.4,1.4),xticks=[0,1],xticklabels=['Clean','v2b'])
        y=axes[i,0].get_position().y1+.025
        fig.text(.09,y,'30 per source' if i==0 else '60 per source',weight='bold')
        positions.append({'row':i,'offset_above_axes':.025,'header_y':y})
    for k,detector in enumerate(detectors):
        box=axes[1,k].get_position()
        fig.text((box.x0+box.x1)/2,.088,DETECTOR_LABELS[detector],ha='center',va='bottom',
                 color=DETECTOR_COLORS[detector],fontsize=9,weight='bold')
    handles=[Line2D([],[],color=INK,marker=m,markerfacecolor='white' if i==0 else INK,
         ls='',label=l) for i,(m,l) in enumerate([('o','Recall'),('s','AUROC')])]
    fig.legend(handles=handles,loc='upper right',bbox_to_anchor=(.995,.995),ncol=2,frameon=False,handletextpad=.4,columnspacing=1)
    fig.supylabel('Recall / AUROC',x=.028)
    assert all(not ax.get_title() for ax in axes.flat)
    save(fig,CURRENT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DEFAULT_DATA)
    parser.add_argument('--out', type=Path, required=True, help='new output directory outside the source checkout')
    parser.add_argument('--font-dir', type=Path, help='optional directory containing licensed Arimo-Regular.ttf and Arimo-Bold.ttf; otherwise bundled DejaVu Sans is used')
    args = parser.parse_args()
    global OUT, DATA, STATS, REG, FIGURE_VALUES
    DATA = args.data.resolve()
    OUT = args.out.resolve()
    if OUT.is_relative_to(ROOT) or OUT.exists():
        raise ValueError('Use a new figure directory outside the source checkout')
    verify_data(DATA)
    STATS = read_json(DATA / 'expected_results.json')
    REG = read_json(DATA / 'thresholds.json')
    FIGURE_VALUES = read_json(DATA / 'figure_values.json')
    apply_style(args.font_dir)
    OUT.mkdir(parents=True)
    Architecture().draw()
    for draw in (figure_2, figure_3, figure_4, figure_5, figure_A1, figure_A2, figure_A3):
        draw()
    (OUT / 'plotted_values.json').write_text(json.dumps(ARTISTS, indent=2, allow_nan=False) + '\n')
    print('Generated eight final figures (PNG/PDF/SVG), with numeric artist checks; no inference')


if __name__ == '__main__':
    main()
