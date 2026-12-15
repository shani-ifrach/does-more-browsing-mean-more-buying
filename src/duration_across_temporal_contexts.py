"""Compare purchase rates across pooled duration quintiles within visit timing groups."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter

from activity_purchase import (
    DURATION_GROUPS, read_pooled_duration_groups, summarize_groups, validate_pooled_duration_counts,
)
from plot_style import (
    DARK_PEACH, DARK_PURPLE, DARK_TEAL, GRAY, GRID, LAVENDER, PEACH, PLOT_STYLE,
    SAGE, TEXT, WHITE, duration_labels, save_figure,
)
from prepare_data import DURATION, NEW, PROCESSED, QUARTER_BY_MONTH, QUARTERS, RETURNING, ROOT, TABLES
from purchase_inference import (
    MIN_EXPECTED_COUNT, MIN_NORMAL_OUTCOME_COUNT, equal_purchase_probabilities,
    exact_binomial_interval, purchase_rate_difference, purchase_rate_interval,
)

FIGURE = ROOT / "results/figures/06_duration_purchase_by_temporal_context.png"
CONTEXTS = {"Weekend": {0: "Weekday", 1: "Weekend"}, "Calendar_Quarter": dict(zip(
    QUARTERS, ("Q1 – January–March", "Q2 – April–June", "Q3 – July–September", "Q4 – October–December"),
    strict=True,
))}
ALPHA = 0.05
FAMILY_SIZE = sum(map(len, CONTEXTS.values()))
CONTEXT_LABELS = dict(zip(
    ("Overall", *CONTEXTS["Weekend"].values(), *CONTEXTS["Calendar_Quarter"].values()),
    ("Overall", "Weekday", "Weekend", "Jan–Mar", "Apr–Jun", "Jul–Sep", "Oct–Dec"),
    strict=True,
))
ROW_LIMITS = (FAMILY_SIZE + 0.5, -0.5)


def summarize_contexts(sessions, pooled, cutoffs):
    """Audit every planned cell, including cells with no visits."""
    counts = ["sessions", "purchases"]
    partitions = []
    for variable, labels in CONTEXTS.items():
        groups = {}
        for value, label in labels.items():
            subset = sessions.loc[sessions[variable].eq(value)]
            group = summarize_groups(subset, DURATION, cutoffs).set_index("activity_group")
            group = group.reindex(pooled.index)
            group[counts] = group[counts].fillna(0).astype(int)
            groups[label] = group[counts]
        partition = pd.concat(groups, names=["context", "duration_quintile"])
        validate_pooled_duration_counts(partition.groupby(level=1).sum().rename_axis(pooled.index.name), pooled)
        partition.insert(0, "context_variable", variable)
        partitions.append(partition)
    cells = pd.concat(partitions).reset_index()
    cells["non_purchases"] = cells["sessions"] - cells["purchases"]
    cells["purchase_rate_pct"] = 100 * cells["purchases"] / cells["sessions"].replace(0, np.nan)
    context_counts = cells.groupby("context")[counts].transform("sum")
    null_rate = context_counts["purchases"] / context_counts["sessions"].replace(0, np.nan)
    cells["expected_purchases_under_null"] = cells["sessions"] * null_rate
    cells["expected_non_purchases_under_null"] = cells["sessions"] * (1 - null_rate)
    cells["lower_cutoff_exclusive_min"] = cells["duration_quintile"].map(pooled["lower_cutoff_exclusive"]) / 60
    cells["upper_cutoff_inclusive_min"] = cells["duration_quintile"].map(pooled["upper_cutoff_inclusive"]) / 60
    return cells


def cell_rate_intervals(cells):
    intervals = []
    for cell in cells.itertuples(index=False):
        if cell.sessions == 0:
            lower, upper, method = np.nan, np.nan, "unavailable_empty_cell"
        elif min(cell.purchases, cell.non_purchases) < MIN_NORMAL_OUTCOME_COUNT:
            lower, upper = exact_binomial_interval(cell.purchases, cell.sessions, 1 - ALPHA)
            method = "clopper_pearson"
        else:
            lower, upper = purchase_rate_interval(cell.purchases, cell.sessions, level=1 - ALPHA)
            method = "normal_approximation"
        intervals.append((100 * lower, 100 * upper, method))
    columns = ["ci95_lower_pct", "ci95_upper_pct", "pointwise_ci_method"]
    return cells.join(pd.DataFrame(intervals, columns=columns))


def test_equal_rates(cells):
    labels = [label for partition in CONTEXTS.values() for label in partition.values()]
    expected_grid = pd.MultiIndex.from_product((labels, DURATION_GROUPS))
    observed_grid = pd.MultiIndex.from_frame(cells[["context", "duration_quintile"]])
    if not observed_grid.equals(expected_grid):
        raise ValueError("The temporal table requires all five duration quintiles in every context.")
    results = []
    for context, group in cells.groupby("context", sort=False):
        expected = group[["expected_purchases_under_null", "expected_non_purchases_under_null"]]
        result = {
            "context_variable": group["context_variable"].iat[0],
            "context": context,
            "sessions": group["sessions"].sum(),
            "purchases": group["purchases"].sum(),
            "non_purchases": group["non_purchases"].sum(),
            "family_size": FAMILY_SIZE,
            "family_alpha": ALPHA,
            "alpha_per_test": ALPHA / FAMILY_SIZE,
        }
        if group["sessions"].eq(0).any() or not expected.ge(MIN_EXPECTED_COUNT).all().all():
            result["status"] = "skipped_insufficient_expected_counts_or_empty_cell"
        else:
            result.update(equal_purchase_probabilities(group["purchases"], group["sessions"]))
            result["p_value_bonferroni"] = min(1.0, FAMILY_SIZE * result["p_value"])
            result["reject_equal_rates"] = result["p_value_bonferroni"] <= ALPHA
            result["status"] = "tested"
        results.append(result)
    return pd.DataFrame(results)


def duration_contrast(group, level):
    extremes = group.loc[[5, 1]]
    purchases, sessions = extremes["purchases"], extremes["sessions"]
    if sessions.eq(0).any():
        return np.nan, np.nan, np.nan, "unavailable_empty_endpoint"
    if (purchases.lt(MIN_NORMAL_OUTCOME_COUNT).any()
            or (sessions - purchases).lt(MIN_NORMAL_OUTCOME_COUNT).any()):
        # Joint coverage of the two binomial intervals is at least the target level.
        component_level = 1 - (1 - level) / 2
        high, low = [
            exact_binomial_interval(bought, total, component_level)
            for bought, total in zip(purchases, sessions, strict=True)
        ]
        rates = purchases / sessions
        return rates.loc[5] - rates.loc[1], high.low - low.high, high.high - low.low, "projected_clopper_pearson"
    return *purchase_rate_difference(purchases, sessions, level=level), "unpooled_normal"


def summarize_contrasts(cells, pooled):
    groups = {"Overall": ("All", pooled)}
    groups.update({
        context: (group["context_variable"].iat[0], group.set_index("duration_quintile"))
        for context, group in cells.groupby("context", sort=False)
    })
    results = []
    for context, (variable, group) in groups.items():
        difference, lower, upper, method = duration_contrast(group, 1 - ALPHA)
        result = {
            "context_variable": variable, "context": context,
            "q5_minus_q1_pp": 100 * difference,
            "pointwise_ci_level": 1 - ALPHA,
            "ci95_lower_pp": 100 * lower, "ci95_upper_pp": 100 * upper,
            "ci_method": method,
        }
        if context != "Overall":
            adjusted_level = 1 - ALPHA / FAMILY_SIZE
            _, lower, upper, _ = duration_contrast(group, adjusted_level)
            result.update({
                "bonferroni_ci_family_size": FAMILY_SIZE,
                "bonferroni_ci_level": adjusted_level,
                "bonferroni_ci_lower_pp": 100 * lower, "bonferroni_ci_upper_pp": 100 * upper,
            })
        results.append(result)
    return pd.DataFrame(results)


def plot_heatmap(figure, axis, cells, cutoffs):
    rates = cells["purchase_rate_pct"].to_numpy().reshape(FAMILY_SIZE, 5)
    exact = cells["pointwise_ci_method"].eq("clopper_pearson").to_numpy().reshape(rates.shape)
    labels = [CONTEXT_LABELS[label] for label in cells["context"].unique()]
    palette = LinearSegmentedColormap.from_list("purchase_rates", ["#F4FAF7", SAGE, DARK_TEAL])
    palette.set_bad(GRAY)
    duration_edges = np.arange(rates.shape[1] + 1) - 0.5
    context_edges = np.arange(1, FAMILY_SIZE + 2) - 0.5
    heatmap = axis.pcolormesh(duration_edges, context_edges, rates, cmap=palette, vmin=0)
    for (row, column), rate in np.ndenumerate(rates):
        position = row + 1
        if exact[row, column]:
            axis.add_patch(Rectangle((column - 0.46, position - 0.46), 0.92, 0.92,
                                     fill=False, edgecolor=TEXT, linestyle="--", linewidth=1.2))
        label = "No visits" if np.isnan(rate) else f"{rate:.1f}%"
        color = WHITE if np.isfinite(rate) and heatmap.norm(rate) >= 0.78 else TEXT
        axis.text(column, position, label, color=color, ha="center", va="center", fontweight="bold")
    axis.axhline(2.5, color=WHITE, linewidth=4)
    axis.set_yticks(range(1, FAMILY_SIZE + 1), labels)
    axis.set_ylim(*ROW_LIMITS)
    axis.set_xticks(range(5), duration_labels(cutoffs, prefix="Q"))
    axis.set_xlabel("Pooled duration quintile (minutes, rounded)")
    axis.set_title("A. Purchase Probability by Duration", loc="left", fontweight="bold", pad=12)
    axis.tick_params(length=0, pad=6)
    axis.spines[:].set_visible(False)
    bar = figure.colorbar(heatmap, ax=axis, fraction=0.045, pad=0.035, format=PercentFormatter(100))
    bar.set_label("Purchase rate")
    bar.outline.set_visible(False)


def plot_forest(axis, contrasts):
    styles = {
        "All": (DARK_TEAL, DARK_TEAL, "D"),
        "Weekend": (LAVENDER, DARK_PURPLE, "o"),
        "Calendar_Quarter": (PEACH, DARK_PEACH, "o"),
    }
    positions = range(FAMILY_SIZE + 1)
    for position, row in zip(positions, contrasts.itertuples(index=False), strict=True):
        if pd.isna(row.q5_minus_q1_pp):
            axis.text(0.04, position, "Unavailable", transform=axis.get_yaxis_transform(), va="center")
            continue
        fill, stroke, marker = styles[row.context_variable]
        axis.errorbar(row.q5_minus_q1_pp, position, fmt=marker, markerfacecolor=fill,
                      xerr=[[row.q5_minus_q1_pp - row.ci95_lower_pp],
                            [row.ci95_upper_pp - row.q5_minus_q1_pp]],
                      color=stroke, capsize=3, linewidth=1.7, zorder=3)
        axis.annotate(f"{row.q5_minus_q1_pp:+.2f}".replace("-", "−"),
                      (row.ci95_upper_pp, position), xytext=(6, 0), textcoords="offset points",
                      ha="left", va="center", fontsize=9)
    axis.axvline(0, color="#717A80", linestyle="--", linewidth=1)
    for divider in (0.5, 2.5):
        axis.axhline(divider, color=GRID, linewidth=1)
    left = min(0, contrasts["ci95_lower_pp"].min())
    right = max(0, contrasts["ci95_upper_pp"].max())
    span = max(10, right - left)
    axis.set_xlim(left - 0.08 * span, right + 0.22 * span)
    axis.set_ylim(*ROW_LIMITS)
    axis.set_yticks(positions, [CONTEXT_LABELS[label] for label in contrasts["context"]])
    axis.get_yticklabels()[0].set_fontweight("bold")
    axis.set_xlabel("Duration Q5 − Q1 (percentage points, pointwise 95% CI)")
    axis.set_title("B. Purchase Rate Difference", loc="left", fontweight="bold", pad=12)
    axis.grid(axis="x")
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.tick_params(axis="y", length=0, pad=6)


def plot_results(cells, contrasts, cutoffs):
    with plt.rc_context(PLOT_STYLE):
        figure, (heatmap, forest) = plt.subplots(
            ncols=2, figsize=(14.5, 5.5), width_ratios=(1.05, 1), layout="constrained",
        )
        figure.set_constrained_layout_pads(wspace=0.08, h_pad=0.12)
        figure.suptitle("Purchase Probability Across Visit Timing Groups")
        plot_heatmap(figure, heatmap, cells, cutoffs)
        plot_forest(forest, contrasts)
        if cells["pointwise_ci_method"].eq("clopper_pearson").any():
            figure.supxlabel(
                "Dashed heatmap outline marks a sparse cell with an exact binomial interval in the cell table.",
                fontsize=9,
            )
        save_figure(figure, FIGURE)
        plt.close(figure)


def main():
    sessions = pd.read_csv(PROCESSED / "sessions_positive_duration.csv", float_precision="round_trip")
    if not np.isfinite(sessions[DURATION]).all() or not sessions[DURATION].gt(0).all():
        raise ValueError("The primary sample requires finite positive product-page durations.")
    if set(sessions["VisitorType"]) != {NEW, RETURNING} or not sessions["Revenue"].isin((0, 1)).all():
        raise ValueError("The primary sample requires new and returning visits with binary outcomes.")
    if not sessions["Weekend"].isin(CONTEXTS["Weekend"]).all():
        raise ValueError("Weekend must be encoded as 0 or 1.")
    if not sessions["Month"].map(QUARTER_BY_MONTH).eq(sessions["Calendar_Quarter"]).all():
        raise ValueError("Every session must have a calendar quarter consistent with its month.")

    pooled, cutoffs = read_pooled_duration_groups()
    cells = summarize_contexts(sessions, pooled, cutoffs)
    rates = cell_rate_intervals(cells)
    tests = test_equal_rates(cells)
    contrasts = summarize_contrasts(cells, pooled)
    rates.to_csv(TABLES / "temporal_duration_purchase_rates.csv", index=False)
    contrasts.to_csv(TABLES / "temporal_duration_purchase_contrasts.csv", index=False)
    tests.to_csv(TABLES / "temporal_duration_purchase_glrt.csv", index=False)
    plot_results(rates, contrasts, cutoffs)
    print(f"Compared duration and purchase rates across visit timing in {len(sessions):,} primary sessions.")


if __name__ == "__main__":
    main()
