"""Compare purchase rates across pooled duration quintiles within page-count bands."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from activity_purchase import assign_activity_groups
from prepare_data import DURATION, PAGES, PROCESSED, ROOT, TABLES
from purchase_inference import equal_purchase_probabilities, purchase_rate_difference, purchase_rate_interval

# Retain the original boundaries at 7 and 26 when merging adjacent bands.
PAGE_CUTOFFS = (7, 26)
PAGE_BANDS = ("1–7", "8–26", "27+")
MIN_CELL_SIZE = 100
MIN_OUTCOME_COUNT = 10
ALPHA = 0.05


def tabulate_sessions(sessions, duration_summary):
    cutoffs = duration_summary["upper_cutoff_inclusive"].dropna().to_numpy()
    quintiles = duration_summary.index
    if quintiles.tolist() != [1, 2, 3, 4, 5] or len(cutoffs) != 4:
        raise ValueError("Run the duration analysis to obtain the five pooled quintiles.")
    if not np.isfinite(cutoffs).all() or np.any(np.diff(cutoffs) <= 0):
        raise ValueError("Duration cutoffs must be finite and strictly increasing.")
    if (not sessions["Revenue"].isin((0, 1)).all()
            or not sessions["VisitorType"].isin(("New_Visitor", "Returning_Visitor")).all()):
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
    if not np.array_equal(recovered.to_numpy(), duration_summary[counts].to_numpy()):
        raise ValueError("The primary sample and duration cutoffs must match the pooled results.")

    cells["non_purchases"] = cells["sessions"] - cells["purchases"]
    cells["purchase_rate_pct"] = 100 * cells["purchases"] / cells["sessions"].replace(0, np.nan)
    cells["size_eligible"] = cells["sessions"] >= MIN_CELL_SIZE
    eligible = cells["size_eligible"] & cells[["purchases", "non_purchases"]].ge(MIN_OUTCOME_COUNT).all(axis=1)
    cells["interval_eligible"] = eligible
    cells["ci95_lower_pct"] = np.nan
    cells["ci95_upper_pct"] = np.nan
    if eligible.any():
        lower, upper = purchase_rate_interval(cells.loc[eligible, "purchases"], cells.loc[eligible, "sessions"])
        cells.loc[eligible, "ci95_lower_pct"] = 100 * lower
        cells.loc[eligible, "ci95_upper_pct"] = 100 * upper
    cells = cells.reset_index()
    cells["page_band"] = cells["page_band"].map(dict(enumerate(PAGE_BANDS, 1)))
    return cells


def compare_within_bands(cells):
    results = []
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
            if min_expected < 5:
                test["glrt_status"] = "Expected counts below five"
            else:
                result = equal_purchase_probabilities(supported["purchases"], supported["sessions"])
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
    figure, axes = plt.subplots(1, len(PAGE_BANDS), figsize=(12, 4.1), sharex=True, sharey=True, layout="constrained")
    figure.suptitle("Purchase Probability by Duration at Comparable Page Counts", fontweight="bold")
    figure.supxlabel("Pooled duration quintile (minutes, rounded)", fontsize=10)
    figure.supylabel("Purchase rate (pointwise 95% CI)", fontsize=10)
    bounds = duration_summary["upper_cutoff_inclusive"].dropna() / 60
    ranges = [f"≤{bounds.iloc[0]:.2f}"]
    ranges.extend(f"{lower:.2f}–{upper:.2f}" for lower, upper in zip(bounds.iloc[:-1], bounds.iloc[1:], strict=True))
    ranges.append(f">{bounds.iloc[-1]:.2f}")
    labels = [f"Q{q}\n{label}" for q, label in enumerate(ranges, 1)]
    for axis, (page_band, group) in zip(axes, cells.groupby("page_band", sort=False), strict=True):
        rates = group["purchase_rate_pct"].where(group["interval_eligible"])
        errors = [rates - group["ci95_lower_pct"], group["ci95_upper_pct"] - rates]
        axis.errorbar(group["duration_quintile"], rates, yerr=errors, color="#386BA3",
                      marker="o", linewidth=1.6, capsize=3)
        axis.set_title(f"{page_band} product-page visits", loc="left", fontsize=11, fontweight="bold")
        axis.set_xticks(range(1, 6), labels)
        axis.tick_params(axis="x", labelbottom=True, labelsize=8)
        axis.set_xlim(0.7, 5.3)
        axis.set_axisbelow(True)
        axis.grid(axis="y", color="#E6EBF0")
        axis.spines[["top", "right"]].set_visible(False)
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    axes[0].set_ylim(bottom=0)
    figure.savefig(ROOT / "results/figures/04_duration_at_comparable_page_counts.png", dpi=320)
    plt.close(figure)


def main():
    sessions = pd.read_csv(PROCESSED / "sessions_positive_duration.csv")
    duration_summary = pd.read_csv(TABLES / "purchase_by_activity.csv", float_precision="round_trip")
    duration_summary = duration_summary.loc[duration_summary["variable"].eq(DURATION)].set_index("activity_group")
    cells = tabulate_sessions(sessions, duration_summary)
    inference = compare_within_bands(cells)
    cells.to_csv(TABLES / "duration_by_page_count.csv", index=False)
    inference.to_csv(TABLES / "duration_by_page_count_inference.csv", index=False)
    plot_rates(cells, duration_summary)
    print(f"Duration compared across page-count bands in {len(sessions):,} primary sessions.")


if __name__ == "__main__":
    main()
