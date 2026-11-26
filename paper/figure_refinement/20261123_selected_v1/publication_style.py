"""Shared semantic palette and axis rules for regenerated manuscript figures.

Old manuscript assets remain frozen. Subsequent replacement figures should
import this mapping rather than assign a new color to the same detector.
"""
from pathlib import Path

INK = '#213547'
MUTED = '#5B6B78'
DETECTOR_COLORS = {
    'fast': '#26739B',
    'hc3': '#B35C14',
    'radar': '#2E7D59',
    'desklib': '#9457A4',
}
DETECTOR_LABELS = {'fast': 'Fast', 'hc3': 'HC3', 'radar': 'RADAR', 'desklib': 'Desklib'}
POINTS = ('default_0.5', 'cal_fpr_strict', 'cal_fpr05')
POINT_LABELS = ('Default', 'Strict', 'FPR05')
MARKERS = ('o', 's', '^')
ORIGIN_COLORS = {'human': '#697782', 'ai': '#148D9A'}
EVIDENCE = '#177F7D'
FONTS = Path('/Users/zienzhu/.agents/skill-repos/FigGenie-paper-diagram-skill/skills/figgenie-paper-diagram/assets/fonts')


def apply_style():
    import matplotlib
    from matplotlib import font_manager
    for name in ['Arimo-Regular.ttf', 'Arimo-Bold.ttf']:
        font_manager.fontManager.addfont(str(FONTS / name))
    matplotlib.rcParams.update({
        'font.family': 'Arimo', 'font.size': 9,
        'axes.labelsize': 9, 'axes.titlesize': 9,
        'xtick.labelsize': 8, 'ytick.labelsize': 8,
        'legend.fontsize': 8, 'text.color': INK,
        'axes.labelcolor': INK, 'axes.edgecolor': INK,
        'axes.linewidth': 1.1, 'axes.grid': False,
        'axes.spines.top': True, 'axes.spines.right': True,
        'axes.spines.bottom': True, 'axes.spines.left': True,
        'xtick.direction': 'in', 'ytick.direction': 'in',
        'xtick.top': True, 'ytick.right': True,
        'xtick.major.size': 3.2, 'ytick.major.size': 3.2,
        'xtick.major.width': .95, 'ytick.major.width': .95,
        'xtick.color': INK, 'ytick.color': INK,
        'pdf.fonttype': 42, 'svg.fonttype': 'none',
        'savefig.dpi': 300,
    })


def palette_record():
    return {
        'detectors': DETECTOR_COLORS,
        'working_points': {key: {'label': label, 'marker': marker, 'fill': 'open' if i == 1 else 'filled'}
                           for i, (key, label, marker) in enumerate(zip(POINTS, POINT_LABELS, MARKERS))},
        'input_origin_icons': ORIGIN_COLORS,
        'workflow': {'structural': INK, 'muted': MUTED, 'evidence': EVIDENCE},
        'rules': [
            'Each detector keeps its color in every regenerated figure, including the example detector tiles in Fig1.',
            'Working point uses marker shape/fill, not a competing color assignment.',
            'Task uses facet position and title, not color.',
            'Workflow fills are neutral or pale teal. Saturated detector colors are reserved for detector identities.',
            'Any later generator-specific plot must register its distinct semantic mapping before drawing.',
        ],
        'axes': {'grid': False, 'ticks': 'in', 'all_spines': True, 'spine_width_pt': 1.1},
        'font': {'family': 'Arimo', 'license': 'SIL OFL 1.1'},
        'rollout': 'Applies to the selected refinements and subsequent regenerated figures. Frozen old manuscript images are not recolored in place.',
    }
