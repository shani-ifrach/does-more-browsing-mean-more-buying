"""Compare browsing activity and purchase rates by visitor type."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter
from scipy.stats import mannwhitneyu

from explore_activity import summarize_activity
from prepare_data import ACTIVITY, DURATION, NEW, PAGES, PROCESSED, RETURNING, ROOT, TABLES
from purchase_inference import (
    equal_purchase_probabilities,
    purchase_rate_difference,
    purchase_rate_interval,
)

VISITOR_TYPES = (NEW, RETURNING)
VISITOR_LABELS = {NEW: "New", RETURNING: "Returning"}
VISITOR_COLORS = {NEW: "#4B95A5", RETURNING: "#8E72C1"}
FIGURE = ROOT / "results/figures/04_activity_and_purchase_by_visitor_type.png"
ACTIVITY_FAMILY_ALPHA = 0.05
PURCHASE_ALPHA = 0.05


def compare_activity(visitors):
    summary = pd.concat(
        {visitor_type: summarize_activity(visitors[visitor_type]) for visitor_type in VISITOR_TYPES},
        names=["visitor_type", "variable"],
    ).reset_index()

    tests = []
    comparison_count = len(ACTIVITY)
    for activity in ACTIVITY:
        returning = visitors[RETURNING][activity]
        new = visitors[NEW][activity]
        test = mannwhitneyu(returning, new, alternative="two-sided", method="asymptotic")
        adjusted = min(1.0, comparison_count * test.pvalue)
        tests.append({
            "variable": activity,
            "n_returning": len(returning),
            "n_new": len(new),
            "u_returning": test.statistic,
            "probability_returning_higher_half_ties": test.statistic / (len(returning) * len(new)),
            "p_value": test.pvalue,
            "family_alpha": ACTIVITY_FAMILY_ALPHA,
            "alpha_per_test": ACTIVITY_FAMILY_ALPHA / comparison_count,
            "p_value_bonferroni": adjusted,
            "reject_equal_distributions": adjusted <= ACTIVITY_FAMILY_ALPHA,
        })
    columns = ["visitor_type", "variable", "activity_unit", "sessions", "mean",
               "sample_sd", "p25", "median", "p75", "iqr"]
    return summary[columns], pd.DataFrame(tests)


def compare_purchases(visitors):
    summary = pd.DataFrame({
        "visitor_type": VISITOR_TYPES,
        "sessions": [len(visitors[group]) for group in VISITOR_TYPES],
        "purchases": [int(visitors[group]["Revenue"].sum()) for group in VISITOR_TYPES],
    })
    purchases = summary["purchases"].to_numpy()
    sessions = summary["sessions"].to_numpy()
    summary["purchase_rate"] = purchases / sessions
    summary["ci95_lower"], summary["ci95_upper"] = purchase_rate_interval(purchases, sessions)

    result = equal_purchase_probabilities(purchases, sessions)
    difference, lower, upper = purchase_rate_difference(purchases, sessions)
    result.update({
        "comparison": "new_minus_returning",
        "difference_pp": 100 * difference,
        "difference_ci95_lower_pp": 100 * lower,
        "difference_ci95_upper_pp": 100 * upper,
        "alpha": PURCHASE_ALPHA,
        "reject_equal_rates": result["p_value"] <= PURCHASE_ALPHA,
    })
    return summary, pd.DataFrame([result])


def plot_summary(activity, purchases):
    figure, axes = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True, layout="constrained")
    figure.suptitle(
        "Browsing Activity and Purchase Probability by Visitor Type",
        fontsize=17, fontweight="bold",
    )
    panel_data = (
        (DURATION, activity[activity["variable"].eq(DURATION)], "Product-page duration",
         "Minutes · median and middle 50%", "median", "p25", "p75", 60),
        (PAGES, activity[activity["variable"].eq(PAGES)], "Product-page visits",
         "Page visits · median and middle 50%", "median", "p25", "p75", 1),
        ("purchase", purchases, "Purchase rate", "Rate and pointwise 95% CI",
         "purchase_rate", "ci95_lower", "ci95_upper", 1),
    )
    for axis, (metric, items, title, xlabel, point, lower, upper, scale) in zip(axes, panel_data, strict=True):
        for y, row in enumerate(items.to_dict("records")):
            value, low, high = (row[column] / scale for column in (point, lower, upper))
            color = VISITOR_COLORS[row["visitor_type"]]
            axis.errorbar(
                value, y, xerr=[[value - low], [high - value]], color=color, marker="o",
                markersize=7, linewidth=2.5, capsize=5,
            )
            label = f"{value:.1%}" if metric == "purchase" else f"{value:.1f}" if metric == DURATION else f"{value:g}"
            axis.annotate(
                label, (value, y), xytext=(0, 10), textcoords="offset points",
                ha="center", color="#172638", fontsize=10, fontweight="bold",
            )
        axis.set(xlabel=xlabel, xlim=(0, items[upper].max() / scale * 1.13))
        axis.set_title(title, loc="left", fontweight="bold")
        axis.set_axisbelow(True)
        axis.grid(axis="x", color="#E6EBF0")
        axis.spines[["top", "right"]].set_visible(False)
        axis.tick_params(axis="y", length=0)

    labels = [
        f"{VISITOR_LABELS[row.visitor_type]}\nn = {row.sessions:,}"
        for row in purchases.itertuples()
    ]
    axes[0].set_yticks(range(len(VISITOR_TYPES)), labels)
    axes[0].set_ylim(1.45, -0.5)
    axes[-1].xaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURE, dpi=320, facecolor="white")
    plt.close(figure)


def main():
    sessions = pd.read_csv(PROCESSED / "sessions_positive_duration.csv", float_precision="round_trip")
    activity = sessions.loc[:, list(ACTIVITY)]
    if not np.isfinite(activity).all().all() or activity.le(0).any().any():
        raise ValueError("The primary sample requires finite positive browsing activity.")
    if not sessions["Revenue"].isin((0, 1)).all():
        raise ValueError("Revenue must be encoded as 0 or 1.")
    if set(sessions["VisitorType"]) != set(VISITOR_TYPES):
        raise ValueError("The primary sample must contain both new and returning visitors only.")

    visitors = dict(tuple(sessions.groupby("VisitorType")))
    summary, ranks = compare_activity(visitors)
    rates, purchase_test = compare_purchases(visitors)
    TABLES.mkdir(parents=True, exist_ok=True)
    summary.to_csv(TABLES / "visitor_activity_summary.csv", index=False)
    ranks.to_csv(TABLES / "visitor_activity_mann_whitney.csv", index=False)
    rates.to_csv(TABLES / "visitor_purchase_rates.csv", index=False)
    purchase_test.to_csv(TABLES / "visitor_purchase_glrt.csv", index=False)
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10, "axes.facecolor": "white"}):
        plot_summary(summary, rates)
    print(f"Compared browsing and purchase rates by visitor type in {len(sessions):,} primary sessions.")


if __name__ == "__main__":
    main()
