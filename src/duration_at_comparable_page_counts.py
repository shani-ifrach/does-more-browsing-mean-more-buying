"""Compare purchase rates across pooled duration quintiles within page-count bands."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from activity_purchase import (
    DURATION_GROUPS, assign_activity_groups, read_pooled_duration_groups, validate_pooled_duration_counts,
)
from plot_style import (
    DARK_PEACH, DARK_PURPLE, DARK_TEAL, LAVENDER, PEACH, PLOT_STYLE, SAGE,
    duration_labels, save_figure, style_rate_axis,
)
from prepare_data import DURATION, NEW, PAGES, PROCESSED, RETURNING, ROOT, TABLES
from purchase_inference import (
    MIN_EXPECTED_COUNT, MIN_NORMAL_OUTCOME_COUNT, equal_purchase_probabilities,
    purchase_rate_difference, purchase_rate_interval,
)

# Retain the original boundaries at 7 and 26 when merging adjacent bands.
PAGE_CUTOFFS = (7, 26)
PAGE_BANDS = ("1–7", "8–26", "27+")
MIN_CELL_SIZE = 100
ALPHA = 0.05


def tabulate_sessions(sessions, duration_summary, cutoffs):
    quintiles = duration_summary.index
    if (not sessions["Revenue"].isin((0, 1)).all()
            or not sessions["VisitorType"].isin((NEW, RETURNING)).all()):
        raise ValueError("The primary sample requires binary Revenue and new or returning visits.")
    activity = sessions[[DURATION, PAGES]]
    if (not np.isfinite(activity).all().all() or activity.le(0).any().any()
            or not sessions[PAGES].mod(1).eq(0).all()):
        raise ValueError("The primary sample requires positive durations and positive integer page counts.")

    timed = sessions.assign(
        page_band=assign_activity_groups(sessions[PAGES], PAGE_CUTOFFS),
        duration_quintile=assign_activity_groups(sessions[DURATION], cutoffs),
        duration_minutes=sessions[DURATION] / 60,
    )
    cells = timed.groupby(["page_band", "duration_quintile"]).agg(
        sessions=("Revenue", "size"), purchases=("Revenue", "sum"),
        min_observed_minutes=("duration_minutes", "min"),
        max_observed_minutes=("duration_minutes", "max"),
    ).reindex(pd.MultiIndex.from_product(
        [range(1, len(PAGE_BANDS) + 1), quintiles], names=["page_band", "duration_quintile"],
    ))
    counts = ["sessions", "purchases"]
    cells[counts] = cells[counts].fillna(0).astype(int)
    recovered = cells[counts].groupby(level="duration_quintile").sum()
    validate_pooled_duration_counts(recovered, duration_summary)

    cells["non_purchases"] = cells["sessions"] - cells["purchases"]
    cells["purchase_rate_pct"] = 100 * cells["purchases"] / cells["sessions"].replace(0, np.nan)
    cells["size_eligible"] = cells["sessions"] >= MIN_CELL_SIZE
    eligible = cells["size_eligible"] & cells[["purchases", "non_purchases"]].ge(MIN_NORMAL_OUTCOME_COUNT).all(axis=1)
    cells["interval_eligible"] = eligible
    cells["ci95_lower_pct"] = np.nan
    cells["ci95_upper_pct"] = np.nan
    if eligible.any():
        lower, upper = purchase_rate_interval(cells.loc[eligible, "purchases"], cells.loc[eligible, "sessions"])
        cells.loc[eligible, "ci95_lower_pct"] = 100 * lower
        cells.loc[eligible, "ci95_upper_pct"] = 100 * upper
    cells = cells.reset_index()
    page_bounds = pd.DataFrame({
        "lower_page_visits_inclusive": (1, *(cutoff + 1 for cutoff in PAGE_CUTOFFS)),
        "upper_page_visits_inclusive": (*PAGE_CUTOFFS, np.nan),
        "page_band": PAGE_BANDS,
    }, index=range(1, len(PAGE_BANDS) + 1))
    cells = cells.join(page_bounds.drop(columns="page_band"), on="page_band")
    cells["page_band"] = cells["page_band"].map(page_bounds["page_band"])
    cells["lower_cutoff_exclusive_min"] = cells["duration_quintile"].map(
        duration_summary["lower_cutoff_exclusive"],
    ) / 60
    cells["upper_cutoff_inclusive_min"] = cells["duration_quintile"].map(
        duration_summary["upper_cutoff_inclusive"],
    ) / 60
    return cells


def compare_within_bands(cells):
    """Test each supported band and add fitted outcomes to the cell table."""
    expected_grid = pd.MultiIndex.from_product((PAGE_BANDS, DURATION_GROUPS))
    observed_grid = pd.MultiIndex.from_frame(cells[["page_band", "duration_quintile"]])
    if not observed_grid.equals(expected_grid):
        raise ValueError("The page-count table requires all five duration quintiles in every band.")
    results = []
    cells["expected_purchases_under_null"] = np.nan
    cells["expected_non_purchases_under_null"] = np.nan
    for page_band, group in cells.groupby("page_band", sort=False):
        supported = group.loc[group["size_eligible"]]
        test = {
            "page_band": page_band,
            "tested_duration_quintiles": ", ".join(supported["duration_quintile"].astype(str)),
            "family_alpha": ALPHA,
            "family_size": len(PAGE_BANDS),
            "q5_minus_q1_pp": np.nan,
            "q5_minus_q1_ci95_lower_pp": np.nan,
            "q5_minus_q1_ci95_upper_pp": np.nan,
        }
        if len(supported) < 2:
            test["glrt_status"] = "Fewer than two supported quintiles"
        else:
            pooled = supported["purchases"].sum() / supported["sessions"].sum()
            min_expected = supported["sessions"].min() * min(pooled, 1 - pooled)
            if min_expected < MIN_EXPECTED_COUNT:
                test["glrt_status"] = "Expected counts below five"
            else:
                result = equal_purchase_probabilities(supported["purchases"], supported["sessions"])
                cells.loc[supported.index, "expected_purchases_under_null"] = supported["sessions"] * pooled
                cells.loc[supported.index, "expected_non_purchases_under_null"] = supported["sessions"] * (1 - pooled)
                adjusted = min(1.0, result["p_value"] * len(PAGE_BANDS))
                test.update(result, glrt_status="Computed", p_value_bonferroni=adjusted,
                            reject_equal_rates=adjusted <= ALPHA)

        extremes = group.set_index("duration_quintile").loc[[5, 1]]
        test["q5_minus_q1_status"] = "Insufficient support in Q1 or Q5"
        if extremes["interval_eligible"].all():
            delta, lower, upper = purchase_rate_difference(extremes["purchases"], extremes["sessions"])
            test.update(q5_minus_q1_status="Computed", q5_minus_q1_pp=100 * delta,
                        q5_minus_q1_ci95_lower_pp=100 * lower, q5_minus_q1_ci95_upper_pp=100 * upper)
        results.append(test)
    return pd.DataFrame(results)


def plot_rates(cells, duration_summary):
    figure, axes = plt.subplots(1, len(PAGE_BANDS), figsize=(13.2, 4.6),
                                sharex=True, sharey=True, layout="constrained")
    figure.suptitle("Purchase Probability at Comparable Page Counts")
    figure.supxlabel(
        "Pooled duration quintile (minutes, rounded)\n"
        "Status labels identify cells omitted from the interval display. Counts and observed rates are in the cell table.",
        fontsize=10,
    )
    figure.supylabel("Purchase rate (pointwise 95% CI)", fontsize=10)
    cutoffs = duration_summary["upper_cutoff_inclusive"].dropna().to_numpy()
    labels = duration_labels(cutoffs)
    colors = ((SAGE, DARK_TEAL), (LAVENDER, DARK_PURPLE), (PEACH, DARK_PEACH))
    bands = cells.groupby("page_band", sort=False)
    for panel, axis, (page_band, group), (fill, stroke) in zip("ABC", axes, bands, colors, strict=True):
        shown = group.loc[group["interval_eligible"]]
        rates = shown["purchase_rate_pct"]
        errors = [rates - shown["ci95_lower_pct"], shown["ci95_upper_pct"] - rates]
        axis.errorbar(shown["duration_quintile"], rates, yerr=errors, fmt="o", color=stroke,
                      markerfacecolor=fill, markersize=6, linewidth=1.5, capsize=3)
        for row in group.loc[~group["interval_eligible"]].itertuples():
            status = "No visits" if row.sessions == 0 else "Sparse cell"
            if row.sessions > 0 and row.purchases == 0:
                status = "Zero\npurchases"
            axis.text(row.duration_quintile, 0.91, status, transform=axis.get_xaxis_transform(),
                      ha="center", va="top", fontsize=8)
        axis.set_title(f"{panel}. {page_band} product-page visits", loc="left", fontsize=11, fontweight="bold")
        axis.set_xticks(range(1, 6), labels)
        axis.tick_params(axis="x", labelbottom=True, labelsize=8)
        axis.set_xlim(0.55, 5.45)
        style_rate_axis(axis)
    axes[0].set_ylim(bottom=0)
    save_figure(figure, ROOT / "results/figures/04_duration_at_comparable_page_counts.png")
    plt.close(figure)


def main():
    sessions = pd.read_csv(PROCESSED / "sessions_positive_duration.csv", float_precision="round_trip")
    duration_summary, cutoffs = read_pooled_duration_groups()
    cells = tabulate_sessions(sessions, duration_summary, cutoffs)
    inference = compare_within_bands(cells)
    cells.to_csv(TABLES / "duration_by_page_count.csv", index=False)
    inference.to_csv(TABLES / "duration_by_page_count_inference.csv", index=False)
    with plt.rc_context(PLOT_STYLE):
        plot_rates(cells, duration_summary)
    print(f"Duration compared across page-count bands in {len(sessions):,} primary sessions.")


if __name__ == "__main__":
    main()
