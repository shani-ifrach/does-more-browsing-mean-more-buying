"""Compare session purchase rates across common levels of browsing duration."""

from math import comb

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from plot_style import DARK_TEAL, PLOT_STYLE, SAGE, TEAL, TEXT, save_figure, style_rate_axis
from prepare_data import ACTIVITY_UNITS, DURATION, NEW, PAGES, PROCESSED, RETURNING, ROOT, TABLES
from purchase_inference import (
    equal_purchase_probabilities, purchase_rate_difference, purchase_rate_interval,
    purchase_rate_standard_error,
)

FIGURE = ROOT / "results/figures/03_purchase_by_activity.png"
ALPHA = 0.05
QUANTILE_PROBABILITIES = (0.2, 0.4, 0.6, 0.8)
DURATION_GROUPS = tuple(range(1, len(QUANTILE_PROBABILITIES) + 2))


def fit_activity_cutoffs(values):
    """Keep quantile cutoffs that separate distinct, nonempty groups."""
    if values.empty or values.dtype.kind not in "iuf" or not np.isfinite(values).all():
        raise ValueError("Quantile fitting requires nonempty, finite numeric activity values.")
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
    values = np.asarray(values)
    cutoffs = np.asarray(cutoffs)
    if values.ndim != 1 or values.dtype.kind not in "iuf" or not np.isfinite(values).all():
        raise ValueError("Activity values must be one-dimensional and finite.")
    if (cutoffs.ndim != 1 or cutoffs.size == 0 or cutoffs.dtype.kind not in "iuf"
            or not np.isfinite(cutoffs).all() or np.any(cutoffs[1:] <= cutoffs[:-1])):
        raise ValueError("Activity cutoffs must be finite and strictly increasing.")
    return np.searchsorted(cutoffs, values, side="left") + 1


def read_pooled_duration_groups():
    """Load the shared duration quintiles and exact boundaries from the pooled analysis."""
    groups = pd.read_csv(TABLES / "purchase_by_activity.csv", float_precision="round_trip")
    groups = groups.loc[groups["variable"].eq(DURATION)].set_index("activity_group")
    if tuple(groups.index) != DURATION_GROUPS:
        raise ValueError("Run the duration analysis to obtain the five pooled quintiles.")
    upper = groups["upper_cutoff_inclusive"].to_numpy()
    lower = groups["lower_cutoff_exclusive"].to_numpy()
    cutoffs = upper[:-1]
    if (not np.isnan(lower[0]) or not np.isnan(upper[-1])
            or not np.array_equal(lower[1:], cutoffs)
            or not np.isfinite(cutoffs).all() or np.any(np.diff(cutoffs) <= 0)):
        raise ValueError("The pooled duration table must contain four consistent and increasing cutoffs.")
    return groups, cutoffs


def validate_pooled_duration_counts(counts, pooled):
    """Verify that a stratified analysis recovers the pooled session and purchase counts."""
    columns = ["sessions", "purchases"]
    if not counts.index.equals(pooled.index) or not np.array_equal(counts[columns], pooled[columns]):
        raise ValueError("The primary sample and duration cutoffs must match the pooled results.")


def summarize_groups(sessions, variable, cutoffs):
    if not sessions["Revenue"].isin((0, 1)).all():
        raise ValueError("Revenue must be encoded as 0 or 1.")
    group = assign_activity_groups(sessions[variable], cutoffs)
    summary = sessions.groupby(group).agg(
        sessions=("Revenue", "size"), purchases=("Revenue", "sum"),
        observed_min=(variable, "min"), observed_max=(variable, "max"),
    ).rename_axis("activity_group").reset_index()
    summary["non_purchases"] = summary["sessions"] - summary["purchases"]
    summary["purchase_rate"] = summary["purchases"] / summary["sessions"]
    summary.insert(0, "variable", variable)
    summary.insert(1, "activity_unit", ACTIVITY_UNITS[variable])
    return summary


def duration_rate_contrasts(groups):
    """Compare the highest duration group with the lowest and next highest groups."""
    by_level = groups.set_index("activity_group")
    highest = DURATION_GROUPS[-1]
    if tuple(by_level.index) != DURATION_GROUPS:
        raise ValueError("The duration contrasts require all five pooled quintiles.")
    contrasts = []
    for reference in (DURATION_GROUPS[0], DURATION_GROUPS[-2]):
        pair = by_level.loc[[highest, reference]]
        difference, lower, upper = purchase_rate_difference(pair["purchases"], pair["sessions"])
        contrasts.append({
            "higher_duration_group": highest,
            "reference_duration_group": reference,
            "rate_difference_pp": 100 * difference,
            "standard_error_pp": 100 * np.linalg.norm(
                purchase_rate_standard_error(pair["purchases"], pair["sessions"]),
            ),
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
    colors = [TEAL if position in (positions.min(), positions.max()) else SAGE for position in positions]
    axis.bar(positions, rates, width=0.64, color=colors)
    axis.errorbar(positions, rates, yerr=errors, fmt="none", color=DARK_TEAL, capsize=4, linewidth=1.6)
    for position, rate, upper in zip(positions, rates, groups["ci95_upper"], strict=True):
        axis.annotate(
            f"{rate:.2%}", (position, upper), xytext=(0, 6),
            textcoords="offset points", ha="center", fontsize=9, color=TEXT,
        )
    labels = [
        f"Q{row.activity_group}\n"
        f"{row.observed_min / 60:,.2f}–{row.observed_max / 60:,.2f}\n"
        f"n = {row.sessions:,}"
        for row in groups.itertuples()
    ]
    axis.set_xticks(positions, labels, fontsize=9)
    axis.set_xlim(positions.min() - 0.6, positions.max() + 0.6)
    axis.set_xlabel("Observed product-page duration in minutes (rounded)")
    axis.set_ylabel("Purchase rate (pointwise 95% CI)")
    style_rate_axis(axis, xmax=1)
    axis.set_ylim(0, min(1, groups["ci95_upper"].max() + 0.055))
    save_figure(figure, FIGURE)
    plt.close(figure)


def main():
    primary = pd.read_csv(PROCESSED / "sessions_positive_duration.csv", float_precision="round_trip")
    broader = pd.read_csv(PROCESSED / "sessions_new_returning.csv", float_precision="round_trip")
    for sample in (primary, broader):
        if set(sample["VisitorType"]) != {NEW, RETURNING}:
            raise ValueError("The analysis samples must contain new and returning visits only.")
        if not np.isfinite(sample[DURATION]).all() or sample[DURATION].lt(0).any():
            raise ValueError("Grouping requires finite nonnegative duration measurements.")
    if not primary[DURATION].gt(0).all():
        raise ValueError("The primary sample requires positive durations.")

    cutoffs = fit_activity_cutoffs(primary[DURATION])
    if len(cutoffs) != len(QUANTILE_PROBABILITIES):
        raise ValueError("The primary duration analysis requires five nonempty quintiles.")
    duration_groups = summarize_groups(primary, DURATION, cutoffs)
    purchases = duration_groups["purchases"].to_numpy()
    sessions = duration_groups["sessions"].to_numpy()
    duration_groups["lower_cutoff_exclusive"] = np.r_[np.nan, cutoffs]
    duration_groups["upper_cutoff_inclusive"] = np.r_[cutoffs, np.nan]
    duration_groups["standard_error"] = purchase_rate_standard_error(purchases, sessions)
    duration_groups["ci95_lower"], duration_groups["ci95_upper"] = purchase_rate_interval(purchases, sessions)

    # Use the original outcome-blind page-count quantiles for a descriptive supplement.
    page_counts = primary[PAGES]
    if not page_counts.gt(0).all() or not page_counts.mod(1).eq(0).all():
        raise ValueError("The primary sample requires positive integer page counts.")
    page_cutoffs = fit_activity_cutoffs(page_counts)
    page_groups = summarize_groups(primary, PAGES, page_cutoffs)
    page_groups["lower_page_visits_inclusive"] = np.r_[1, np.floor(page_cutoffs).astype(int) + 1]
    page_groups["upper_page_visits_inclusive"] = np.r_[np.floor(page_cutoffs), np.nan]
    page_groups = page_groups.drop(columns=["observed_min", "observed_max"])

    comparison = summarize_groups(broader, DURATION, cutoffs).merge(
        duration_groups[["activity_group", "sessions", "purchase_rate"]],
        on="activity_group", suffixes=("", "_primary"), validate="one_to_one",
    )
    comparison["rate_change_pp"] = 100 * (comparison["purchase_rate"] - comparison["purchase_rate_primary"])

    result = equal_purchase_probabilities(purchases, sessions)
    test = {"variable": DURATION, **result, "alpha": ALPHA, "reject_equal_rates": result["p_value"] <= ALPHA}
    q4, q5 = DURATION_GROUPS[-2:]
    upper_groups = duration_groups.set_index("activity_group").loc[[q4, q5]]
    upper_test = equal_purchase_probabilities(upper_groups["purchases"], upper_groups["sessions"])
    # Account for selecting the exploratory pair from the pooled quintiles.
    pairwise_family_size = comb(len(DURATION_GROUPS), 2)
    upper_adjusted = min(1.0, pairwise_family_size * upper_test["p_value"])
    upper_test = {
        "quintile_1": q4, "quintile_2": q5, **upper_test,
        "family_size": pairwise_family_size, "family_alpha": ALPHA,
        "alpha_per_test": ALPHA / pairwise_family_size,
        "p_value_bonferroni": upper_adjusted, "reject_equal_rates": upper_adjusted <= ALPHA,
    }

    TABLES.mkdir(parents=True, exist_ok=True)
    duration_groups.to_csv(TABLES / "purchase_by_activity.csv", index=False)
    page_groups.to_csv(TABLES / "purchase_by_page_count_supplement.csv", index=False)
    duration_rate_contrasts(duration_groups).to_csv(
        TABLES / "duration_purchase_rate_contrasts.csv", index=False,
    )
    comparison.to_csv(TABLES / "purchase_by_activity_zero_duration_sensitivity.csv", index=False)
    pd.DataFrame([test]).to_csv(TABLES / "activity_purchase_glrt.csv", index=False)
    pd.DataFrame([upper_test]).to_csv(TABLES / "duration_q4_q5_glrt.csv", index=False)
    with plt.rc_context(PLOT_STYLE):
        plot_duration_purchase_rates(duration_groups)
    print(f"Purchase rates compared across duration groups in {len(primary):,} primary sessions.")


if __name__ == "__main__":
    main()
