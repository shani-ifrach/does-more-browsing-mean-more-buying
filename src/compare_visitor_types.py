"""Compare browsing activity and purchase rates by visitor type."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

from activity_purchase import read_pooled_duration_groups, summarize_groups, validate_pooled_duration_counts
from explore_activity import summarize_activity
from plot_style import (
    DARK_PURPLE, DARK_TEAL, LAVENDER, PLOT_STYLE, SAGE, duration_labels, save_figure, style_rate_axis,
)
from prepare_data import ACTIVITY, DURATION, NEW, PROCESSED, RETURNING, ROOT, TABLES
from purchase_inference import (
    equal_purchase_probabilities,
    purchase_rate_difference,
    purchase_rate_interval,
)

VISITOR_TYPES = (NEW, RETURNING)
VISITOR_LABELS = {NEW: "New", RETURNING: "Returning"}
VISITOR_STYLES = {NEW: (SAGE, DARK_TEAL, "o"), RETURNING: (LAVENDER, DARK_PURPLE, "s")}
DURATION_FIGURE = ROOT / "results/figures/05_duration_purchase_by_visitor_type.png"
ACTIVITY_FAMILY_ALPHA = 0.05
PURCHASE_ALPHA = 0.05
DURATION_FAMILY_ALPHA = 0.05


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
    summary["non_purchases"] = sessions - purchases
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


def compare_duration_within_visitor_types(visitors):
    pooled, cutoffs = read_pooled_duration_groups()
    cells = pd.concat({
        visitor: summarize_groups(visitors[visitor], DURATION, cutoffs).set_index("activity_group")
        for visitor in VISITOR_TYPES
    }, names=["visitor_type", "activity_group"])
    count_columns = ["sessions", "purchases"]
    if not cells.index.equals(pd.MultiIndex.from_product([VISITOR_TYPES, pooled.index], names=cells.index.names)):
        raise ValueError("Each visitor type must contain all five duration quintiles.")
    validate_pooled_duration_counts(cells[count_columns].groupby(level="activity_group").sum(), pooled)
    lower, upper = purchase_rate_interval(cells["purchases"], cells["sessions"])
    cells["purchase_rate_pct"] = 100 * cells["purchase_rate"]
    cells["ci95_lower_pct"] = 100 * lower
    cells["ci95_upper_pct"] = 100 * upper

    results = []
    for visitor in VISITOR_TYPES:
        group = cells.loc[visitor].reindex(pooled.index)
        result = equal_purchase_probabilities(group["purchases"], group["sessions"])
        extremes = group.loc[[5, 1]]
        contrast, lower, upper = purchase_rate_difference(extremes["purchases"], extremes["sessions"])
        adjusted = min(1.0, len(VISITOR_TYPES) * result["p_value"])
        results.append({
            "visitor_type": visitor, **result,
            "p_value_bonferroni": adjusted,
            "family_alpha": DURATION_FAMILY_ALPHA,
            "reject_equal_rates": adjusted <= DURATION_FAMILY_ALPHA,
            "q5_minus_q1_pp": 100 * contrast,
            "q5_minus_q1_ci95_lower_pp": 100 * lower,
            "q5_minus_q1_ci95_upper_pp": 100 * upper,
        })
    columns = [*count_columns, "non_purchases", "purchase_rate_pct", "ci95_lower_pct", "ci95_upper_pct"]
    return cells[columns].reset_index(), pd.DataFrame(results), cutoffs


def plot_duration_rates(cells, cutoffs):
    figure, axis = plt.subplots(figsize=(8.6, 5.1), layout="constrained")
    figure.suptitle("Purchase Probability by Visitor Type")
    labels = duration_labels(cutoffs)
    for visitor in VISITOR_TYPES:
        group = cells.loc[cells["visitor_type"].eq(visitor)]
        quintiles = group["activity_group"].to_numpy()
        rates = group["purchase_rate_pct"].to_numpy()
        fill, stroke, marker = VISITOR_STYLES[visitor]
        axis.fill_between(quintiles, group["ci95_lower_pct"].to_numpy(), group["ci95_upper_pct"].to_numpy(),
                          color=fill, alpha=0.28, linewidth=0)
        axis.plot(quintiles, rates, color=stroke, marker=marker, markerfacecolor=fill,
                  markersize=6, linewidth=2, label=f"{VISITOR_LABELS[visitor]} Visitors")

    axis.set_xticks(range(1, 6), labels, fontsize=10)
    axis.set_xlim(0.85, 5.15)
    axis.set_ylim(0, cells["ci95_upper_pct"].max() + 4)
    axis.set_xlabel("Pooled duration quintile (minutes, rounded)")
    axis.set_ylabel("Purchase rate")
    style_rate_axis(axis)
    axis.legend(loc="upper left", ncols=2, frameon=False)
    figure.supxlabel(
        "Shading shows pointwise 95% confidence intervals for the five discrete quintiles.",
        fontsize=9,
    )
    save_figure(figure, DURATION_FIGURE)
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
    duration_rates, duration_tests, cutoffs = compare_duration_within_visitor_types(visitors)
    TABLES.mkdir(parents=True, exist_ok=True)
    summary.to_csv(TABLES / "visitor_activity_summary.csv", index=False)
    ranks.to_csv(TABLES / "visitor_activity_mann_whitney.csv", index=False)
    rates.to_csv(TABLES / "visitor_purchase_rates.csv", index=False)
    purchase_test.to_csv(TABLES / "visitor_purchase_glrt.csv", index=False)
    duration_rates.to_csv(TABLES / "visitor_duration_purchase_rates.csv", index=False)
    duration_tests.to_csv(TABLES / "visitor_duration_purchase_inference.csv", index=False)
    with plt.rc_context(PLOT_STYLE):
        plot_duration_rates(duration_rates, cutoffs)
    print(f"Compared browsing and purchase rates by visitor type in {len(sessions):,} primary sessions.")


if __name__ == "__main__":
    main()
