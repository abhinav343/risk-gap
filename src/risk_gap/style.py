import matplotlib as mpl

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def use():
    mpl.rcParams.update({
        "figure.dpi": 100, "savefig.dpi": 170, "savefig.bbox": "tight", "figure.facecolor": "white",
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": INK2,
        "axes.edgecolor": AXIS, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "axes.titlesize": 12, "axes.titlelocation": "left", "axes.titleweight": "bold",
        "axes.titlepad": 12, "legend.frameon": False, "lines.linewidth": 2, "xtick.major.size": 0, "ytick.major.size": 0,
    })
