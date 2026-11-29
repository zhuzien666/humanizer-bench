"""Shared semantic palette and axis rules for regenerated manuscript figures.

Detector and working-point encodings are shared across the final figures.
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
FONT_FAMILY = 'DejaVu Sans'


def apply_style(font_dir=None):
    import matplotlib
    from matplotlib import font_manager
    global FONT_FAMILY
    if font_dir is not None:
        folder = Path(font_dir)
        for name in ['Arimo-Regular.ttf', 'Arimo-Bold.ttf']:
            font_manager.fontManager.addfont(str(folder / name))
        FONT_FAMILY = 'Arimo'
    matplotlib.rcParams['font.family'] = FONT_FAMILY
    matplotlib.rcParams.update({
        'font.family': FONT_FAMILY, 'font.size': 9,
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
