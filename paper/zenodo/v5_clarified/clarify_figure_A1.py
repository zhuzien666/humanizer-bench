"""Same archived points and thresholds, with explicit fitting/test cohort labels."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/latex_revision/20261125_v5'
os.environ['MPLCONFIGDIR'] = str(OUT / 'matplotlib_cache')
sys.path.insert(0, str(ROOT / 'paper/figure_refinement/20261123_selected_v1'))
from publication_style import apply_style, INK, DETECTOR_COLORS, ORIGIN_COLORS
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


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


apply_style()
data = json.loads((OUT / 'archive-audit.json').read_text())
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
artist_checks = []
for d, detector in enumerate(['fast', 'hc3']):
    for g, generator in enumerate(['qwen', 'mistral']):
        ax = axes[d, g]
        panel = next(p for p in data['figure_A1'] if (p['detector'], p['generator']) == (detector, generator))
        if d == 1:
            ax.set_xscale('symlog', linthresh=.01)
            ax.set_xticks([0, .01, .1, .5, 1], ['0', '.01', '.1', '.5', '1'])
        else:
            ax.set_xticks([0, .5, 1])
        ax.set(xlim=(-.018, 1.055) if d == 0 else (-.0007, 1.25),
               ylim=(-.85, 1.85), yticks=[1, 0], yticklabels=['Human', 'AI'])
        for name, style in zip(names, styles):
            threshold = data['threshold'][detector][name]['threshold']
            line = ax.axvline(threshold, color=INK, ls=style, lw=1.05, alpha=.88, zorder=1)
            assert list(line.get_xdata()) == [threshold, threshold]
        for label, origin, y in [(0, 'human', 1), (1, 'ai', 0)]:
            values = [r['score'] for r in panel['points'] if r['label'] == label]
            dots = ax.scatter(values, y + np.array(stacked_positions(values, ax)), s=12,
                              facecolor=ORIGIN_COLORS[origin], edgecolor='white', linewidth=.25,
                              marker='o' if label == 0 or generator == 'qwen' else '^', zorder=4)
            assert np.array_equal(dots.get_offsets()[:, 0], values)
            artist_checks.append({'detector': detector, 'generator': generator, 'origin': origin,
                                  'score_coordinates_equal_archive': True, 'count': len(values)})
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
for ext in ['pdf', 'png']:
    fig.savefig(OUT / ('figure_A1_clarified.' + ext), dpi=300, facecolor='white')
record = {'change': 'cohort labels and exceedance annotation only; same 240 displayed score points and 12 threshold lines',
          'artist_checks': artist_checks,
          'outputs': [{'name': 'figure_A1_clarified.' + ext,
                       'sha256': hashlib.sha256((OUT / ('figure_A1_clarified.' + ext)).read_bytes()).hexdigest()}
                      for ext in ['pdf', 'png']]}
(OUT / 'figure_A1_artist_checks.json').write_text(json.dumps(record, indent=2) + '\n')
plt.close(fig)
