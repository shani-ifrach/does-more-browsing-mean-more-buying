# Does More Browsing Mean More Buying?

## Project overview

**Research question.** How is product browsing duration associated with purchase probability, and does this relationship persist across different visitor and session characteristics?

Recorded time on product-related pages is the primary measure of interest. The number of product-related page visits describes the extent of browsing, and visitor type, weekday or weekend, and calendar quarter describe the session context. The primary sample consists of new and returning visitor sessions with positive recorded product-page duration. The research question was motivated by preliminary exploration of this dataset.

## Dataset and variables

The **Online Shoppers Purchasing Intention** dataset contains sessions observed over a one-year period. Dataset documentation describes the construction of the sample and the use of navigation actions to record browsing features. The source CSV contains one row per session. The prepared samples contain the following study variables.

| Variable | Definition |
| --- | --- |
| `Revenue` | Whether the session ended in a purchase, encoded as 1 for purchase and 0 otherwise |
| `ProductRelated_Duration` | Recorded time spent on product-related pages during the session, in seconds |
| `ProductRelated` | Number of product-related page visits recorded during the session |
| `VisitorType` | Recorded visitor category, with new and returning visitors as the comparison groups |
| `Month` | Calendar month of the session, using the labels in the source CSV |
| `Weekend` | Whether the session occurred on a weekend, encoded as 1 for weekends and 0 for weekdays |
| `Calendar_Quarter` | Quarter derived from `Month` using the fixed calendar boundaries January–March (Q1), April–June (Q2), July–September (Q3) and October–December (Q4) |

The [Kaggle listing](https://www.kaggle.com/datasets/imakash3011/online-shoppers-purchasing-intention-dataset) identifies this dataset as a copy of the [UCI Online Shoppers Purchasing Intention dataset](https://doi.org/10.24432/C5F88Q). The included source CSV matches the files in the Kaggle download (archive 1541571, bundle 2542239) and the official UCI download byte for byte. Use the included CSV to reproduce the analysis. The [data-quality audit](results/tables/data_quality.csv) records its SHA-256 digest.

## Data preparation

The pipeline checks the full source schema, missing cells, category codes and numeric domains. It counts identical full-row patterns and reports unusually high activity values. The activity range audit uses the 25th, 50th, 75th and 99th percentiles with linear interpolation. Its upper outer fence is Q3 + 3 × (Q3 − Q1). Values above the fence are retained.

CSV tables that report activity magnitudes label them in the `activity_unit` column. Duration values in those tables are in seconds, and page activity values are counts of page visits. The README summary and graphs display duration in minutes.

The audit found 12,330 sessions and no missing cells or values outside the checked domains. There were 76 repeated full-row patterns involving 201 rows. These rows are retained at validation because identical feature values can describe distinct sessions and the available fields cannot establish duplicate records.

| Visitor type | Source sessions | Zero duration, zero page visits | Zero duration, positive page visits | Primary sample |
| --- | ---: | ---: | ---: | ---: |
| New | 1,694 | 7 | 35 | 1,652 |
| Returning | 10,551 | 31 | 665 | 9,855 |
| Other | 85 | 0 | 17 | 0 |
| All | 12,330 | 38 | 717 | 11,507 |

The 85 sessions labeled `Other` appear in the source audit only. The [sample-flow table](results/tables/sample_flow.csv) gives the outcome counts at each filter step and by visitor type.

| Sample | Sessions | Purchases | Non-purchases |
| --- | ---: | ---: | ---: |
| Source CSV | 12,330 | 1,908 | 10,422 |
| New and returning | 12,245 | 1,892 | 10,353 |
| New and returning with positive duration | 11,507 | 1,879 | 9,628 |

The shared primary sample contains 11,507 sessions. It is used for exploratory summaries, rank correlations, activity cutoffs, purchase rates, confidence intervals, and hypothesis tests for both measures. Every session with zero recorded product-page duration is excluded from these calculations, including analyses of page visits. Using the same sessions for both measures keeps the composition of the sample consistent.

Among the 738 excluded new and returning sessions, 38 had no product-page visits and 700 recorded at least one. A zero therefore leaves the actual duration unclear for many visits with page activity. Restricting the primary sample to positive recorded duration makes the duration groups easier to interpret. The broader sample supports the audit and the supplementary sensitivity check. Its observed purchase rate is 15.45%, compared with 16.33% in the primary sample. The filter excludes 42 of 1,694 new sessions (2.48%) and 696 of 10,551 returning sessions (6.60%).

### Calendar coverage

`Month` and `Weekend` passed the existing missing-value and category checks. The [temporal sample profile](results/tables/temporal_sample_profile.csv) shows month, quarter and weekend counts for the source, the broader sample and the primary sample. The [quarter-by-weekend table](results/tables/quarter_by_weekend.csv) shows joint counts for the same samples. Both tables include results by visitor type and overall. `session_share` is the proportion of sessions in the relevant sample and visitor group. The temporal profile reports `purchase_rate_pct` as a percentage. The joint audit reports `purchase_rate` as a proportion. Rates are blank for empty cells.

January and April have no sessions in the source file. Q1 and Q2 therefore represent the months observed within each quarter. In the primary sample, Q4 accounts for 42.82% of all sessions, while Q3 accounts for 10.98%. These summaries document the available coverage for later comparisons by time context.

## Exploratory analysis

Exploration describes product browsing and assesses whether purchase sessions tend to rank higher in recorded duration. It uses the 11,507 sessions in the primary sample. The activity summary reports the mean, median, sample standard deviation, interquartile range and selected percentiles. The sample standard deviation uses the (n - 1) denominator, and percentiles use linear interpolation. Each histogram shows the number of sessions in each bin, with a logarithmic horizontal axis to display the long upper tail. Duration is shown in minutes in the figure and table below. Duration bins are log-spaced, and page-visit bin edges are rounded to distinct integer boundaries. Dashed lines mark the medians, and both panels show the full observed range. The [activity summary CSV](results/tables/browsing_activity_summary.csv) retains the original seconds.

| Activity measure | Mean | Median | 25th–75th percentile | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| Product-page duration (minutes) | 21.27 | 11.22 | 4.06–26.01 | 74.01 |
| Product-page visits | 33.82 | 20 | 9–40 | 113 |

The mean exceeds the median for both measures, consistent with their long upper tails.

The [Spearman matrix](results/tables/spearman_correlations.csv) uses Pearson correlations of ranks, assigning tied values their average rank. All five variables use the same 11,507 sessions. Purchase, returning visitor status and weekend are coded as 1, with 0 for no purchase, new visitor or weekday, respectively. For two binary variables, ranking preserves the Pearson correlation of their 0/1 indicators. Month and calendar quarter are used to describe time groups and to compare the duration–purchase association within calendar quarters.

The positive duration–purchase coefficient (0.195) means that sessions ending in a purchase tended to rank higher in recorded duration. Page visits also showed a positive association with purchase (0.176). The largest off-diagonal coefficient (0.860) was between duration and page visits. Sessions with more product-page visits generally ranked higher in duration, motivating a comparison among sessions with similar page counts. Returning sessions tended to rank higher in duration (0.150) and page visits (0.157), and their association with purchase was negative (−0.099). All coefficients are marginal. Grouped purchase rates quantify how purchase probability varies across the duration distribution.

[Figure 1. Distributions of browsing activity](results/figures/01_browsing_distributions.png) · [Figure 2. Spearman correlation matrix](results/figures/02_spearman_correlations.png)

### Browsing and purchases by visit timing

The temporal sample profile includes means and medians for duration in minutes and page visits by day type and by quarter. The overall primary-sample medians and purchase percentages are shown below.

| Visit timing | Sessions | Median duration (minutes) | Median product-page visits | Purchase rate |
| --- | ---: | ---: | ---: | ---: |
| Weekday | 8,781 | 11.08 | 19 | 15.77% |
| Weekend | 2,726 | 11.68 | 21 | 18.12% |
| Calendar Q1 | 1,917 | 7.97 | 14 | 10.17% |
| Calendar Q2 | 3,399 | 9.93 | 19 | 11.59% |
| Calendar Q3 | 1,264 | 10.52 | 22 | 17.64% |
| Calendar Q4 | 4,927 | 13.99 | 23 | 21.66% |

Weekend has small marginal rank correlations with duration (0.015), page visits (0.024), purchase (0.027) and returning visitor status (−0.046). Median activity and purchase rates also vary across the observed quarters. The descriptive comparisons motivate examining purchase rates at common duration levels within each visitor type, day type and quarter, alongside comparisons among visits with similar page counts.

## Purchase probability across browsing duration levels

This analysis estimates the overall association between recorded product-page duration and purchase probability across the 11,507 eligible sessions, before comparisons within visitor or session groups. The observational design supports an association interpretation.

Duration quintiles keep the overall groups similar in size while showing variation beyond a two-group comparison. The 20th, 40th, 60th and 80th percentiles were estimated from the primary sample using duration alone. Identical durations stayed together. Purchase rates are shown with approximate pointwise 95% confidence intervals that treat the observed group boundaries as fixed. Re-estimating the boundaries in another sample can change the intervals' target groups and coverage. See the [likelihood derivation and assumptions](docs/purchase_activity_methods.md).

| Duration quintile | Duration bounds (minutes, rounded) | Sessions | Purchases | Purchase rate | Pointwise 95% CI |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Up to 3.07 | 2,302 | 128 | 5.56% | 4.62%–6.50% |
| 2 | Above 3.07 up to 7.84 | 2,301 | 249 | 10.82% | 9.55%–12.09% |
| 3 | Above 7.84 up to 15.57 | 2,301 | 444 | 19.30% | 17.68%–20.91% |
| 4 | Above 15.57 up to 31.39 | 2,301 | 462 | 20.08% | 18.44%–21.71% |
| 5 | Above 31.39 | 2,302 | 596 | 25.89% | 24.10%–27.68% |

The [group results](results/tables/purchase_by_activity.csv) retain the unrounded cutoffs in seconds. These pooled duration cutoffs define the duration levels for subsequent subgroup comparisons.

Under the independent-session model, the GLRT gave G² = 479.29 and a p-value of 2.02 × 10⁻¹⁰² using an asymptotic chi-square reference distribution with four degrees of freedom. The result provides evidence that purchase probabilities vary across duration groups. The ordering of the observed rates is descriptive.

The main contrast, quintile 5 minus quintile 1, was **20.33 percentage points** (pointwise 95% CI 18.31–22.35). Quintile 5 exceeded quintile 4 by **5.81 percentage points** (pointwise 95% CI 3.39–8.24). Both intervals use the unpooled normal approximation and treat the empirical cutoffs as fixed. The exploratory [Q4–Q5 GLRT](results/tables/duration_q4_q5_glrt.csv) gave G² = 22.01 with one degree of freedom (raw p = 2.72 × 10⁻⁶, Bonferroni-adjusted p = 2.72 × 10⁻⁵ for the ten possible quintile pairs). The two intervals remain pointwise. The [contrast results](results/tables/duration_purchase_rate_contrasts.csv) report effect estimates and pointwise intervals.

In the [sensitivity check](results/tables/purchase_by_activity_zero_duration_sensitivity.csv), applying the primary duration cutoffs to all new and returning sessions put all 738 additional sessions, including 13 purchases, in the lowest group. The observed ordering was preserved, and the lowest group's rate changed from 5.56% to 4.64%. The observed Q5–Q1 gap widened from 20.33 to 21.25 percentage points under these fixed boundaries.

The [supplementary page-count table](results/tables/purchase_by_page_count_supplement.csv) describes purchase rates across the five pooled page-count groups. The rates range from 6.08% for 1–7 page visits to 25.15% for 49 or more visits. This comparison provides context for the within-band duration analysis below.

[Figure 3. Purchase probability by product-page duration](results/figures/03_purchase_by_activity.png)

## Browsing duration and purchase probability at comparable page counts

The rank association of 0.860 between duration and page visits motivates comparing purchase rates across duration levels within three page-count bands. This analysis uses the same 11,507 sessions and the same five pooled duration quintiles as the overall duration analysis. The [cell table](results/tables/duration_by_page_count.csv) gives page-count bounds, pooled duration bounds and observed ranges in minutes, session and outcome counts, and purchase percentages for all 15 cells. For cells included in a within-band GLRT it also gives expected outcome counts under the fitted null. The figure plots rates and pointwise 95% intervals for cells with at least 100 sessions and ten observations of each outcome. Status labels identify omitted cells, with all counts and observed rates available in the cell table.

| Product-page visits | Duration quintiles compared | Observed purchase rates in that order | Bonferroni-adjusted GLRT p-value |
| --- | --- | --- | ---: |
| 1–7 | Q1–Q3 | 5.35%, 7.64%, 11.63% | 0.0338 |
| 8–26 | Q1–Q5 | 6.19%, 11.71%, 20.25%, 20.98%, 22.70% | 5.03 × 10⁻²³ |
| 27+ | Q2–Q5 | 9.52%, 18.82%, 20.45%, 26.20% | 8.30 × 10⁻⁸ |

Purchase probabilities varied across the supported duration quintiles in all three bands under the working model and the 0.05 family significance level. The 8–26 band supported the full duration contrast. Its purchase rate rose from 6.19% in Q1 (36 of 582 sessions) to 22.70% in Q5 (42 of 185), a difference of 16.52 percentage points (pointwise 95% CI 10.17–22.86). The outer bands support comparisons over narrower duration ranges. Page counts can still vary within each band, especially in the open-ended 27+ group. See the [methods and overlap assessment](docs/comparable_page_counts_methods.md) and the [inference results](results/tables/duration_by_page_count_inference.csv).

[Figure 4. Purchase probability by duration at comparable page counts](results/figures/04_duration_at_comparable_page_counts.png)

## Browsing duration and purchase probability across visitor types

New and returning visitors are compared across the same five pooled duration quintiles defined in the overall analysis. The [quintile table](results/tables/visitor_duration_purchase_rates.csv) reports sessions, purchases, non-purchases, purchase percentages and pointwise 95% intervals for each visitor type and quintile. Figure 5 uses the shaded limits and connecting lines to guide comparisons across the five discrete quintiles.

| Visitor type | Q1 | Q2 | Q3 | Q4 | Q5 | Q5 − Q1 (percentage points, 95% CI) | Bonferroni-adjusted GLRT p-value |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| New | 11.90% | 18.51% | 34.65% | 39.30% | 38.61% | 26.71 (16.72–36.70) | 2.12 × 10⁻²² |
| Returning | 4.14% | 8.85% | 16.03% | 17.66% | 25.31% | 21.16 (19.13–23.19) | 4.91 × 10⁻⁹⁹ |

The within-type GLRTs provide evidence that purchase probabilities vary across duration quintiles in both visitor types. The observed rates rose across all five quintiles among returning sessions. Among new sessions, the observed rate rose through Q4, then moved from 39.30% to 38.61% in Q5. The Q5 interval is wider for new sessions, with 101 visits compared with 2,201 returning visits. The differences between the two visitor curves and between their Q5 − Q1 estimates are descriptive. See the [methods](docs/visitor_type_methods.md) and [inference results](results/tables/visitor_duration_purchase_inference.csv).

[Figure 5. Purchase probability by duration and visitor type](results/figures/05_duration_purchase_by_visitor_type.png)

### Marginal comparisons by visitor type

Returning sessions had higher median activity on both measures. Their observed purchase rate was lower than that of new sessions.

| Measure | New visitors (n = 1,652) | Returning visitors (n = 9,855) |
| --- | ---: | ---: |
| Median duration, minutes (25th–75th percentile) | 7.12 (3.04–14.35) | 12.34 (4.33–28.40) |
| Median product-page visits (25th–75th percentile) | 13 (7–23) | 21 (9–44) |
| Purchases and purchase rate | 417 (25.24%) | 1,462 (14.84%) |

The two-sided Mann–Whitney tests found differences in the distributions for duration (adjusted p = 4.02 × 10⁻⁵⁸) and page visits (adjusted p = 1.38 × 10⁻⁶³). The returning-versus-new pairwise activity effects were 0.624 for duration and 0.629 for page visits, with ties counted as half. The two-group purchase GLRT gave G² = 101.56 with one degree of freedom (p = 6.92 × 10⁻²⁴). The new-minus-returning purchase-rate difference was 10.41 percentage points (approximate 95% CI 8.20–12.62).

These marginal comparisons combine sessions at different activity levels. The [overall purchase estimates](results/tables/visitor_purchase_rates.csv) include confidence intervals for each visitor type.

## Browsing duration and purchase probability across temporal contexts

The day-type and quarter analyses use the same 11,507 primary sessions and five pooled duration quintiles. The [cell table](results/tables/temporal_duration_purchase_rates.csv) reports rates, observed counts, pointwise intervals and null-expected frequencies in all 30 cells. The shortest-duration cell in calendar Q1 had two purchases in 490 sessions and uses an exact binomial interval. Figure 6 shows the five observed rates per timing group on the left and the longest-minus-shortest differences with pointwise 95% intervals on the right. All six contexts met the expected-count criterion for the GLRT.

| Visit timing | Sessions | Purchases | Highest − lowest duration quintile (pp, pointwise 95% CI) | Bonferroni-adjusted GLRT p-value |
| --- | ---: | ---: | ---: | ---: |
| Overall | 11,507 | 1,879 | 20.33 (18.31 to 22.35) | — |
| Weekday | 8,781 | 1,385 | 20.51 (18.23 to 22.80) | 2.20 × 10⁻⁷⁸ |
| Weekend | 2,726 | 494 | 19.66 (15.32 to 23.99) | 7.05 × 10⁻²² |
| Calendar Q1 | 1,917 | 195 | 23.52 (15.94 to 31.18) | 8.09 × 10⁻³² |
| Calendar Q2 | 3,399 | 394 | 12.39 (9.39 to 15.39) | 2.19 × 10⁻³⁴ |
| Calendar Q3 | 1,264 | 223 | −1.83 (−8.59 to 4.92) | 1.00 |
| Calendar Q4 | 4,927 | 1,067 | 24.24 (21.04 to 27.44) | 1.25 × 10⁻⁴⁶ |

The [six GLRTs](results/tables/temporal_duration_purchase_glrt.csv) provide evidence of variation across duration quintiles in both day types and calendar Q1, Q2 and Q4. These groups also had positive endpoint differences in the [Bonferroni contrast intervals](results/tables/temporal_duration_purchase_contrasts.csv). In calendar Q2, the observed rate declined from the fourth duration quintile to the fifth. For calendar Q3, the GLRT gave insufficient evidence of variation and the endpoint interval included zero. The results extend the pooled duration analysis to multiple visit timing groups.

The two temporal partitions are analyzed separately. Quarter coverage is unequal and limited to the observed months of a single year, with no sessions in January or April. See the [methods and limitations](docs/temporal_context_methods.md).

[Figure 6. Purchase probability by duration and visit timing](results/figures/06_duration_purchase_by_temporal_context.png)

## Research limitations

The UCI dataset documentation reports that the dataset was constructed with one session per user during a one-year period. This design supports the working independence assumption by reducing concerns about repeated users. The source file contains no user identifiers, so the sample construction cannot be verified from the records. Shared conditions, such as traffic patterns within periods, can still induce dependence.

The data are observational and cover one e-commerce setting. Browsing metrics measure recorded activity during a session, and the timing mechanism behind individual zeros is unspecified. The positive-duration restriction limits the scope of the primary results and changes the representation of visitor types. Associations estimated from these data concern the recorded sessions and may differ in other settings. The page-count, visitor-type and time analyses evaluate separate groupings. Each estimate reflects the other characteristics present in its group.

## Repository structure and reproduction

- `data/raw/` contains the original dataset.
- `src/prepare_data.py` validates the input and generates the samples and tables.
- `src/explore_activity.py` summarizes the activity measures and generates the figures.
- `src/activity_purchase.py` assigns activity levels and compares their purchase rates.
- `src/duration_at_comparable_page_counts.py` reuses the pooled duration groups to compare purchase rates within page-count bands.
- `src/compare_visitor_types.py` compares activity and purchase rates by visitor type.
- `src/duration_across_temporal_contexts.py` compares duration-specific purchase rates within each day type and calendar quarter.
- `src/purchase_inference.py` contains the shared Bernoulli inference functions.
- `results/tables/` contains the audit, exploratory and purchase-rate tables.
- `results/figures/` contains the research figures as 320 DPI PNGs.

Use Python 3.14. From the repository root, create and activate a virtual environment, install the dependencies and run the analysis.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/prepare_data.py
python src/explore_activity.py
python src/activity_purchase.py
python src/duration_at_comparable_page_counts.py
python src/compare_visitor_types.py
python src/duration_across_temporal_contexts.py
PYTHONPATH=src python -m unittest discover -s tests
```

In PyCharm, open the repository as a project, select a Python 3.14 interpreter, install the listed dependencies and run the scripts in the order shown. The preparation script writes two CSVs under `data/processed/`.

- `sessions_positive_duration.csv` contains the primary sample.
- `sessions_new_returning.csv` contains the broader comparison sample.

## References

- Sakar, C., & Kastro, Y. (2018). *Online Shoppers Purchasing Intention Dataset* [Data set]. UCI Machine Learning Repository. The dataset is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Dataset DOI](https://doi.org/10.24432/C5F88Q)
- Topal, İ. (2019). Estimation of online purchasing intention using decision tree. *Journal of Management and Economics Research, 17*(4), 269–280. Table 1 specifies the duration unit. [Article DOI](https://doi.org/10.11611/yead.542249)
