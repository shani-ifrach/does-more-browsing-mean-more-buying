"""Compare session purchase rates across common levels of browsing activity."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from prepare_data import ACTIVITY, ACTIVITY_UNITS, DURATION, PAGES, PROCESSED, ROOT, TABLES
from purchase_inference import equal_purchase_probabilities, purchase_rate_interval

FIGURE = ROOT / "results/figures/03_purchase_by_activity.png"
FAMILY_ALPHA = 0.05
QUANTILE_PROBABILITIES = (0.2, 0.4, 0.6, 0.8)


def fit_activity_cutoffs(values):
    """Keep quantile cutoffs that separate distinct, nonempty groups."""
    proposed = values.quantile(QUANTILE_PROBABILITIES, interpolation="linear").to_numpy()
    cumulative_counts = np.searchsorted(np.sort(values.to_numpy()), proposed, side="right")
    valid = (cumulative_counts > 0) & (cumulative_counts < len(values))
    _, first = np.unique(cumulative_counts[valid], return_index=True)
    cutoffs = proposed[valid][first]
    if cutoffs.size == 0:
        raise ValueError("The activity measure must support at least two nonempty groups.")
    return cutoffs


def assign_activity_groups(values, cutoffs):
    """Assign values equal to a cutoff to the lower-activity group."""
    if not np.isfinite(values).all():
        raise ValueError("Activity values must be finite to assign groups.")
    return np.searchsorted(cutoffs, values, side="left") + 1


def summarize_groups(sessions, variable, cutoffs):
    group = assign_activity_groups(sessions[variable], cutoffs)
    summary = sessions.groupby(group).agg(
        sessions=("Revenue", "size"), purchases=("Revenue", "sum"),
        observed_min=(variable, "min"), observed_max=(variable, "max"),
    ).rename_axis("activity_group").reset_index()
    summary["purchase_rate"] = summary["purchases"] / summary["sessions"]
    summary.insert(0, "variable", variable)
    summary.insert(1, "activity_unit", ACTIVITY_UNITS[variable])
    return summary


def plot_purchase_rates(groups):
    figure, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True, layout="constrained")
    figure.suptitle("Purchase Probability Across Browsing Activity Levels", fontsize=17, fontweight="bold")
    descriptions = {
        DURATION: ("Product-page duration", "Observed range in minutes (rounded)", "#5196CF"),
        PAGES: ("Product-page visits", "Observed range in page visits", "#8D77C8"),
    }
    for axis, variable in zip(axes, ACTIVITY, strict=True):
        subset = groups.loc[groups["variable"].eq(variable)]
        title, xlabel, color = descriptions[variable]
        rates = subset["purchase_rate"]
        positions = subset["activity_group"]
        errors = [rates - subset["ci95_lower"], subset["ci95_upper"] - rates]
        axis.errorbar(
            positions, rates, yerr=errors, color=color, marker="o", markersize=6,
            capsize=4, linewidth=2,
        )
        for position, rate, upper in zip(positions, rates, subset["ci95_upper"], strict=True):
            axis.annotate(
                f"{rate:.1%}", (position, upper), xytext=(0, 6),
                textcoords="offset points", ha="center", fontsize=9, color="#172638",
            )
        scale, digits = (60, 2) if variable == DURATION else (1, 0)
        labels = [
            f"Q{row.activity_group}\n"
            f"{row.observed_min / scale:,.{digits}f}–{row.observed_max / scale:,.{digits}f}\n"
            f"n = {row.sessions:,}"
            for row in subset.itertuples()
        ]
        axis.set_xticks(positions, labels, fontsize=8)
        axis.set_xlim(positions.min() - 0.4, positions.max() + 0.4)
        axis.set_title(title, loc="left", fontweight="bold")
        axis.set_xlabel(xlabel)
        axis.set_axisbelow(True)
        axis.grid(axis="y", color="#E6EBF0")
        axis.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Purchase rate (pointwise 95% CI)")
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    axes[0].set_ylim(0, min(1, groups["ci95_upper"].max() + 0.055))
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURE, dpi=320)
    plt.close(figure)


def main():
    primary = pd.read_csv(PROCESSED / "sessions_positive_duration.csv")
    broader = pd.read_csv(PROCESSED / "sessions_new_returning.csv")
    for sample in (primary, broader):
        if not sample["Revenue"].isin((0, 1)).all():
            raise ValueError("Revenue must be encoded as 0 or 1.")
        if not np.isfinite(sample.loc[:, list(ACTIVITY)]).all().all():
            raise ValueError("Grouping requires finite activity measurements.")

    primary_groups = []
    sensitivity_groups = []
    tests = []
    for variable in ACTIVITY:
        cutoffs = fit_activity_cutoffs(primary[variable])
        summary = summarize_groups(primary, variable, cutoffs)
        purchases = summary["purchases"].to_numpy()
        sessions = summary["sessions"].to_numpy()
        summary["lower_cutoff_exclusive"] = np.r_[np.nan, cutoffs]
        summary["upper_cutoff_inclusive"] = np.r_[cutoffs, np.nan]
        summary["ci95_lower"], summary["ci95_upper"] = purchase_rate_interval(purchases, sessions)
        primary_groups.append(summary)

        comparison = summarize_groups(broader, variable, cutoffs).merge(
            summary[["activity_group", "sessions", "purchase_rate"]],
            on="activity_group", suffixes=("", "_primary"), validate="one_to_one",
        )
        comparison["rate_change_pp"] = 100 * (comparison["purchase_rate"] - comparison["purchase_rate_primary"])
        sensitivity_groups.append(comparison)

        result = equal_purchase_probabilities(purchases, sessions)
        adjusted = min(1.0, result["p_value"] * len(ACTIVITY))
        tests.append({
            "variable": variable, **result, "family_alpha": FAMILY_ALPHA,
            "alpha_per_test": FAMILY_ALPHA / len(ACTIVITY),
            "p_value_bonferroni": adjusted, "reject_equal_rates": adjusted <= FAMILY_ALPHA,
        })

    groups = pd.concat(primary_groups, ignore_index=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    groups.to_csv(TABLES / "purchase_by_activity.csv", index=False)
    pd.concat(sensitivity_groups, ignore_index=True).to_csv(
        TABLES / "purchase_by_activity_zero_duration_sensitivity.csv", index=False,
    )
    pd.DataFrame(tests).to_csv(TABLES / "activity_purchase_glrt.csv", index=False)
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10,
                         "figure.facecolor": "white", "axes.facecolor": "white"}):
        plot_purchase_rates(groups)
    print(f"Purchase rates compared across activity levels in {len(primary):,} primary sessions.")


if __name__ == "__main__":
    main()
