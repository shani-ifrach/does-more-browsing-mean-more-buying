"""Summarize browsing activity and rank associations in the primary sample."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

from plot_style import DARK_PURPLE, DARK_TEAL, LAVENDER, PLOT_STYLE, SAGE, TEXT, WHITE, save_figure
from prepare_data import ACTIVITY, ACTIVITY_UNITS, DURATION, NEW, PAGES, PROCESSED, RETURNING, ROOT, TABLES

FIGURES = ROOT / "results/figures"
VISITOR_CODES = {NEW: 0, RETURNING: 1}
LABELS = {
    DURATION: "Product-page duration",
    PAGES: "Product-page visits",
    "Revenue": "Purchase",
    "VisitorType": "Returning visitor",
    "Weekend": "Weekend",
}
PERCENTILES = (5, 25, 50, 75, 95, 99)


def summarize_activity(sessions):
    activity = sessions.loc[:, list(ACTIVITY)]
    summary = activity.describe(percentiles=[p / 100 for p in PERCENTILES]).T.rename(
        columns={"count": "sessions", "std": "sample_sd", "50%": "median",
                 **{f"{p}%": f"p{p:02}" for p in PERCENTILES if p != 50}}
    )
    summary["sessions"] = summary["sessions"].astype(int)
    summary["iqr"] = summary["p75"] - summary["p25"]
    summary["activity_unit"] = summary.index.map(ACTIVITY_UNITS)
    return summary[
        ["activity_unit", "sessions", "mean", "sample_sd", "min",
         "p05", "p25", "median", "p75", "p95", "p99", "max", "iqr"]
    ]


def spearman_matrix(sessions):
    coded = sessions.loc[:, list(LABELS)].copy()
    coded["VisitorType"] = coded["VisitorType"].map(VISITOR_CODES)
    if not coded["Weekend"].isin((0, 1)).all():
        raise ValueError("Weekend must be encoded as 0 for weekdays or 1 for weekends.")
    if coded.isna().any().any() or coded.nunique().lt(2).any():
        raise ValueError("The correlation matrix requires complete, varying study variables.")
    # Average ranks assign equal values the same position, including binary outcomes.
    return coded.rank(method="average").corr(method="pearson")


def plot_distributions(sessions):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    fig.suptitle("Distributions of Product Browsing Activity")
    histograms = (
        (DURATION, "Duration (minutes, log scale)", SAGE, DARK_TEAL, "min"),
        (PAGES, "Product-page visits (log scale)", LAVENDER, DARK_PURPLE, "visits"),
    )
    for panel, ax, spec in zip("AB", axes, histograms, strict=True):
        variable, xlabel, color, line_color, unit = spec
        values = sessions[variable]
        if variable == DURATION:
            values = values / 60
        edges = np.geomspace(values.min(), values.max(), num=27)
        if variable == PAGES:
            # Integer boundaries keep the count bins distinct at low activity levels.
            edges = np.unique(np.ceil(edges))
            edges[-1] = values.max() + 1
        counts, _, _ = ax.hist(values, bins=edges, color=color, edgecolor=WHITE, linewidth=0.8)
        median = values.median()
        ax.axvline(median, color=line_color, linestyle="--", linewidth=1.6)
        ax.set_ylim(0, counts.max() * 1.20)
        ax.annotate(f"Median {median:,.2f} min" if unit == "min" else f"Median {median:g} visits",
                    xy=(median, 0.93), xycoords=ax.get_xaxis_transform(),
                    xytext=(6, 0), textcoords="offset points", color=line_color, va="center")
        ax.set_xscale("log")
        ax.set_xlim(edges[0], edges[-1])
        ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.3g}" if value < 1 else f"{value:,.0f}"))
        ax.set_title(f"{panel}. {LABELS[variable].capitalize()}", loc="left", fontweight="bold")
        ax.set(xlabel=xlabel, ylabel="Sessions")
        ax.set_axisbelow(True)
        ax.grid(axis="y")
        ax.spines[["top", "right"]].set_visible(False)
    save_figure(fig, FIGURES / "01_browsing_distributions.png")
    plt.close(fig)


def plot_correlations(matrix):
    fig, ax = plt.subplots(figsize=(8.1, 5.9), layout="constrained")
    fig.suptitle("Spearman Correlation Matrix")
    cmap = LinearSegmentedColormap.from_list(
        "spearman", [DARK_PURPLE, LAVENDER, WHITE, SAGE, DARK_TEAL]
    )
    values = matrix.to_numpy()
    edges = np.arange(len(matrix) + 1) - 0.5
    image = ax.pcolormesh(edges, edges, values, cmap=cmap, vmin=-1, vmax=1)
    ax.set_aspect("equal")
    ax.invert_yaxis()
    positions = range(len(matrix))
    ax.set_xticks(positions, [LABELS[column] for column in matrix], rotation=28, ha="right")
    ax.set_yticks(positions, [LABELS[column] for column in matrix])
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    for (row, column), value in np.ndenumerate(values):
        color = WHITE if abs(value) >= 0.80 else TEXT
        ax.text(column, row, f"{value:.3f}", ha="center", va="center", color=color)
    bar = fig.colorbar(image, ax=ax, label="Spearman rank correlation", ticks=[-1, -0.5, 0, 0.5, 1])
    bar.outline.set_visible(False)
    save_figure(fig, FIGURES / "02_spearman_correlations.png")
    plt.close(fig)


def main():
    sessions = pd.read_csv(PROCESSED / "sessions_positive_duration.csv")
    activity = sessions.loc[:, list(ACTIVITY)]
    if len(sessions) < 2 or not np.isfinite(activity).all().all() or activity.le(0).any().any():
        raise ValueError("The primary sample must contain finite positive activity values.")
    if not sessions["Revenue"].isin((0, 1)).all():
        raise ValueError("Revenue must be encoded as 0 or 1.")

    summary = summarize_activity(sessions)
    correlations = spearman_matrix(sessions)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    summary.to_csv(TABLES / "browsing_activity_summary.csv", index_label="variable", float_format="%.6f")
    correlations.to_csv(TABLES / "spearman_correlations.csv", index_label="variable", float_format="%.6f")

    with plt.rc_context(PLOT_STYLE):
        plot_distributions(sessions)
        plot_correlations(correlations)
    print(f"Exploratory analysis complete for {len(sessions):,} primary-sample sessions.")


if __name__ == "__main__":
    main()
