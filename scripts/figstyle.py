"""Shared paper figure style; draft width until a venue template is selected."""

from pathlib import Path

TEXTWIDTH = 7.0
COLORS = ("#0072B2", "#D55E00", "#009E73")
MARKERS = ("o", "^", "s")
ANNOT = 7.5


def apply_style(width=TEXTWIDTH):
    try:
        import matplotlib
    except ImportError as error:
        raise RuntimeError("Matplotlib is required in the isolated plotting environment; the project runtime is unchanged.") from error
    matplotlib.use("Agg")
    matplotlib.rcParams.update({
        "font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix", "text.usetex": False,
        "font.size": 9, "axes.labelsize": 9.5, "axes.titlesize": 10,
        "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5,
        "axes.grid": False, "legend.frameon": False,
        "xtick.direction": "in", "ytick.direction": "in",
        "xtick.top": True, "ytick.right": True,
        "xtick.minor.visible": False, "ytick.minor.visible": False,
        "figure.dpi": 150, "savefig.dpi": 300, "pdf.fonttype": 42,
        "svg.fonttype": "none", "axes.linewidth": .7,
    })
    return width


def panel_title(ax, title):
    ax.set_title(title, pad=9)


def panel_letters(fig, axes):
    """Align letters with the upper frame and each ylabel/tick-label left edge."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for letter, ax in zip("abcdefghijklmnopqrstuvwxyz", axes):
        frame = ax.get_position()
        bbox = ax.yaxis.get_tightbbox(renderer)
        left = bbox.transformed(fig.transFigure.inverted()).x0 if bbox is not None else frame.x0
        fig.text(left, frame.y1 + .025, f"({letter})", ha="left", va="bottom", fontsize=10)


def save(fig, stem):
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    paths = []
    for extension in ("svg", "pdf", "png"):
        path = stem.with_suffix("." + extension)
        if path.exists():
            raise FileExistsError(f"Refusing to overwrite figure: {path}")
        fig.savefig(path, dpi=300, facecolor="white")
        paths.append(path)
    return paths
