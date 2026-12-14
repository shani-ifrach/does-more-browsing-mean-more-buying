"""Compare session purchase rates across common levels of browsing duration."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from prepare_data import ACTIVITY_UNITS, DURATION, PROCESSED, ROOT, TABLES
from purchase_inference import equal_purchase_probabilities, purchase_rate_difference, purchase_rate_interval

FIGURE = ROOT / "results/figures/03_purchase_by_activity.png"
ALPHA = 0.05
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


def read_pooled_duration_groups():
    """Load the shared duration quintiles and exact boundaries from the pooled analysis."""
    groups = pd.read_csv(TABLES / "purchase_by_activity.csv", float_precision="round_trip")
    groups = groups.loc[groups["variable"].eq(DURATION)].set_index("activity_group")
    cutoffs = groups["upper_cutoff_inclusive"].dropna().to_numpy()
    if groups.index.tolist() != [1, 2, 3, 4, 5] or len(cutoffs) != 4:
        raise ValueError("Run the duration analysis to obtain the five pooled quintiles.")
    if not np.isfinite(cutoffs).all() or np.any(np.diff(cutoffs) <= 0):
        raise ValueError("Duration cutoffs must be finite and strictly increasing.")
    return groups, cutoffs


def validate_pooled_duration_counts(counts, pooled):
    """Verify that a stratified analysis recovers the pooled session and purchase counts."""
    columns = ["sessions", "purchases"]
    if not counts.index.equals(pooled.index) or not np.array_equal(counts[columns], pooled[columns]):
        raise ValueError("The primary sample and duration cutoffs must match the pooled results.")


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


def duration_rate_contrasts(groups):
    """Compare the highest duration group with the lowest and next highest groups."""
    by_level = groups.set_index("activity_group")
    highest = by_level.index[-1]
    references = by_level.index[[0, -2]].unique()
    contrasts = []
    for reference in references:
        pair = by_level.loc[[highest, reference]]
        difference, lower, upper = purchase_rate_difference(pair["purchases"], pair["sessions"])
        contrasts.append({
            "higher_duration_group": highest,
            "reference_duration_group": reference,
            "rate_difference_pp": 100 * difference,
            "ci95_lower_pp": 100 * lower,
            "ci95_upper_pp": 100 * upper,
        })
    return pd.DataFrame(contrasts)


def plot_duration_purchase_rates(groups):
    figure, axis = plt.subplots(figsize=(8, 5), layout="constrained")
    axis.set_title("Purchase Probability by Product-Page Duration", fontsize=16, fontweight="bold")
    rates = groups["purchase_rate"]
    positions = groups["activity_group"]
    errors = [rates - groups["ci95_lower"], groups["ci95_upper"] - rates]
    axis.errorbar(
        positions, rates, yerr=errors, color="#5196CF", marker="o", markersize=6,
        capsize=4, linewidth=2,
    )
    for position, rate, upper in zip(positions, rates, groups["ci95_upper"], strict=True):
        axis.annotate(
            f"{rate:.1%}", (position, upper), xytext=(0, 6),
            textcoords="offset points", ha="center", fontsize=9, color="#172638",
        )
    labels = [
        f"Q{row.activity_group}\n"
        f"{row.observed_min / 60:,.2f}–{row.observed_max / 60:,.2f}\n"
        f"n = {row.sessions:,}"
        for row in groups.itertuples()
    ]
    axis.set_xticks(positions, labels, fontsize=9)
    axis.set_xlim(positions.min() - 0.4, positions.max() + 0.4)
    axis.set_xlabel("Observed product-page duration in minutes (rounded)")
    axis.set_ylabel("Purchase rate (pointwise 95% CI)")
    axis.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    axis.set_ylim(0, min(1, groups["ci95_upper"].max() + 0.055))
    axis.set_axisbelow(True)
    axis.grid(axis="y", color="#E6EBF0")
    axis.spines[["top", "right"]].set_visible(False)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURE, dpi=320)
    plt.close(figure)


def main():
    primary = pd.read_csv(PROCESSED / "sessions_positive_duration.csv")
    broader = pd.read_csv(PROCESSED / "sessions_new_returning.csv")
    for sample in (primary, broader):
        if not sample["Revenue"].isin((0, 1)).all():
            raise ValueError("Revenue must be encoded as 0 or 1.")
        if not np.isfinite(sample[DURATION]).all():
            raise ValueError("Grouping requires finite duration measurements.")

    cutoffs = fit_activity_cutoffs(primary[DURATION])
    duration_groups = summarize_groups(primary, DURATION, cutoffs)
    purchases = duration_groups["purchases"].to_numpy()
    sessions = duration_groups["sessions"].to_numpy()
    duration_groups["lower_cutoff_exclusive"] = np.r_[np.nan, cutoffs]
    duration_groups["upper_cutoff_inclusive"] = np.r_[cutoffs, np.nan]
    duration_groups["ci95_lower"], duration_groups["ci95_upper"] = purchase_rate_interval(purchases, sessions)

    comparison = summarize_groups(broader, DURATION, cutoffs).merge(
        duration_groups[["activity_group", "sessions", "purchase_rate"]],
        on="activity_group", suffixes=("", "_primary"), validate="one_to_one",
    )
    comparison["rate_change_pp"] = 100 * (comparison["purchase_rate"] - comparison["purchase_rate_primary"])

    result = equal_purchase_probabilities(purchases, sessions)
    test = {"variable": DURATION, **result, "alpha": ALPHA, "reject_equal_rates": result["p_value"] <= ALPHA}
    TABLES.mkdir(parents=True, exist_ok=True)
    duration_groups.to_csv(TABLES / "purchase_by_activity.csv", index=False)
    duration_rate_contrasts(duration_groups).to_csv(
        TABLES / "duration_purchase_rate_contrasts.csv", index=False,
    )
    comparison.to_csv(TABLES / "purchase_by_activity_zero_duration_sensitivity.csv", index=False)
    pd.DataFrame([test]).to_csv(TABLES / "activity_purchase_glrt.csv", index=False)
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10,
                         "figure.facecolor": "white", "axes.facecolor": "white"}):
        plot_duration_purchase_rates(duration_groups)
    print(f"Purchase rates compared across duration groups in {len(primary):,} primary sessions.")


if __name__ == "__main__":
    main()
