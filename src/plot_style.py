"""Shared styling and export settings for the research figures."""

from matplotlib.ticker import PercentFormatter

SAGE = "#76B9AC"
LAVENDER = "#A99AD8"
PEACH = "#D5AE7F"
TEAL = "#509B8B"
GRAY = "#DADFE4"
TEXT = "#333333"
WHITE = "#FFFFFF"

DARK_TEAL = "#327567"
DARK_PURPLE = "#725D9D"
DARK_PEACH = "#986333"
GRID = "#E7EAED"

PLOT_STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "figure.titlesize": 16,
    "figure.titleweight": "bold",
    "figure.facecolor": WHITE,
    "axes.facecolor": WHITE,
    "axes.edgecolor": "#7D858B",
    "axes.labelcolor": TEXT,
    "text.color": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "grid.color": GRID,
    "grid.linewidth": 0.7,
    "axes.axisbelow": True,
}


def duration_labels(cutoffs, prefix="Q"):
    """Format shared duration boundaries from seconds as rounded minutes."""
    minutes = cutoffs / 60
    ranges = [f"≤{minutes[0]:.2f}"]
    ranges.extend(f"{lower:.2f}–{upper:.2f}" for lower, upper in zip(minutes[:-1], minutes[1:], strict=True))
    ranges.append(f">{minutes[-1]:.2f}")
    return [f"{prefix}{group}\n{bounds}" for group, bounds in enumerate(ranges, 1)]


def style_rate_axis(axis, xmax=100):
    axis.yaxis.set_major_formatter(PercentFormatter(xmax=xmax, decimals=0))
    axis.grid(axis="y")
    axis.spines[["top", "right"]].set_visible(False)


def save_figure(figure, png_path):
    png_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(png_path, dpi=320)
