# Does More Browsing Mean More Buying?

## Project overview

**Research question.** Are the most active visitors on an e-commerce website also the most likely to make a purchase?

Browsing activity is measured using recorded time on product-related pages and the number of product-related page visits. The primary analysis concerns sessions from new and returning visitors with positive recorded product-page duration. Both activity measures are examined separately in this same set of sessions. The research question was motivated by preliminary exploration of this dataset.

## Dataset and variables

The **Online Shoppers Purchasing Intention** dataset contains sessions observed over one year. Dataset documentation describes the construction of the sample and the use of navigation actions to record browsing features. The source CSV contains one row per session. Each prepared dataset retains four variables.

| Variable | Definition |
| --- | --- |
| `Revenue` | Whether the session ended in a purchase, encoded as 1 for purchase and 0 otherwise |
| `ProductRelated_Duration` | Recorded time spent on product-related pages during the session, in seconds |
| `ProductRelated` | Number of product-related page visits recorded during the session |
| `VisitorType` | Recorded visitor category, with new and returning visitors as the comparison groups |

The source CSV is included unchanged. The dataset is listed on [Kaggle](https://www.kaggle.com/datasets/imakash3011/online-shoppers-purchasing-intention-dataset) and documented by the [UCI Machine Learning Repository](https://doi.org/10.24432/C5F88Q). The included CSV matches the CSVs in the saved Kaggle and official UCI downloads byte for byte. The Kaggle download metadata identifies dataset archive 1541571 and bundle 2542239. The audit records the shared SHA-256 digest.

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

The new-versus-returning comparison covers 12,245 sessions. The 85 sessions labeled `Other` fall outside the two comparison groups and are excluded from both prepared samples.

The shared primary sample contains 11,507 sessions. It is used for exploratory summaries, rank correlations, activity cutoffs, purchase rates, confidence intervals, and hypothesis tests for both measures. Every session with zero recorded product-page duration is excluded from these calculations, including analyses of page visits. Using the same sessions for both measures keeps the composition of the sample consistent.

Among the 738 excluded new and returning sessions, 38 had no product-page visits and 700 recorded at least one. The timing mechanism behind these zeros is uncertain. The complete set of 12,245 new and returning sessions is used for the data audit and a supplementary sensitivity check of the positive-duration restriction.

## Exploratory analysis

Exploration uses the 11,507 sessions in the primary sample. The activity summary reports the mean, median, sample standard deviation, interquartile range and selected percentiles. The sample standard deviation uses the (n - 1) denominator, and percentiles use linear interpolation. The histograms show session counts within bins over each full observed range, with logarithmic activity axes. Duration is shown in minutes in the figures and descriptive table below. Duration bins are log-spaced, and page-visit bin edges are rounded to distinct integer boundaries. The CSV output retains the original seconds.

| Activity measure | Mean | Median | 25th–75th percentile | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| Product-page duration (minutes) | 21.27 | 11.22 | 4.06–26.01 | 74.01 |
| Product-page visits | 33.82 | 20 | 9–40 | 113 |

Both activity measures have long upper tails on their original scales. Their rank correlation is 0.860, indicating that sessions with more product-page visits generally had longer recorded duration.

The Spearman matrix uses Pearson correlations of average ranks, giving tied values the same average rank. Purchase is coded as 1 and no purchase as 0. Visitor type is coded as 1 for returning and 0 for new. Purchase had positive rank associations with duration (0.195) and page visits (0.176). Returning visitor status was positively associated with both activity measures (0.150 and 0.157) and negatively associated with purchase (−0.099). For the two binary variables, ranking preserves the Pearson correlation of their 0/1 indicators. These coefficients describe the direction and strength of sample associations. The matrix leaves open how purchase rates vary across different activity levels.

[Figure 1. Distributions of browsing activity](results/figures/01_browsing_distributions.png) · [Figure 2. Spearman correlation matrix](results/figures/02_spearman_correlations.png)

## Purchase probability across activity levels

For each browsing measure, the 20th, 40th, 60th and 80th percentiles were estimated from the primary sample using activity values alone. Identical activity values stayed together, which produced unequal group sizes for the page-visit counts. Purchase rates are shown with approximate pointwise 95% confidence intervals that treat the observed group boundaries as fixed. The intervals reflect purchase-rate uncertainty under that working model. Re-estimating the boundaries in another sample can change the intervals' target groups and coverage. See the [likelihood derivation and assumptions](docs/purchase_activity_methods.md).

| Activity measure | Q1 | Q2 | Q3 | Q4 | Q5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Product-page duration | 5.56% | 10.82% | 19.30% | 20.08% | 25.89% |
| Product-page visits | 6.08% | 13.42% | 17.73% | 20.01% | 25.15% |

Sample purchase rates rose across both sets of activity levels, with their highest values in Q5. Under the independent-session model, both generalized likelihood ratio tests rejected the hypothesis of a constant purchase probability over activity values. The tests used five activity groups and an asymptotic chi-square reference distribution with four degrees of freedom. For duration, G² = 479.29 and the Bonferroni-adjusted p-value was 4.04 × 10⁻¹⁰². For page visits, G² = 384.32 and the adjusted p-value was 1.36 × 10⁻⁸¹. The overall tests provide evidence of an association at the observed activity levels. The ordering of the rates, including the highest rate in Q5, is descriptive.

In a supplementary check, applying the primary cutoffs to all new and returning sessions preserved the observed ordering. The lowest group's rate changed from 5.56% to 4.64% for duration and from 6.08% to 5.06% for page visits. The page-visit Q2 rate fell by 0.03 percentage points.

[Figure 3. Purchase probability across browsing activity levels](results/figures/03_purchase_by_activity.png)

## Browsing activity and purchase probability by visitor type

Returning sessions had higher median activity on both measures. Their observed purchase rate was lower than that of new sessions.

| Measure | New visitors (n = 1,652) | Returning visitors (n = 9,855) |
| --- | ---: | ---: |
| Median duration, minutes (25th–75th percentile) | 7.12 (3.04–14.35) | 12.34 (4.33–28.40) |
| Median product-page visits (25th–75th percentile) | 13 (7–23) | 21 (9–44) |
| Purchases and purchase rate | 417 (25.24%) | 1,462 (14.84%) |

The two-sided Mann–Whitney tests found differences in the distributions for duration (adjusted p = 4.02 × 10⁻⁵⁸) and page visits (adjusted p = 1.38 × 10⁻⁶³). The returning-versus-new pairwise activity effects were 0.624 for duration and 0.629 for page visits, with ties counted as half. The two-group purchase GLRT gave G² = 101.56 with one degree of freedom (p = 6.92 × 10⁻²⁴). The new-minus-returning purchase-rate difference was 10.41 percentage points (approximate 95% CI 8.20–12.62).

These marginal comparisons combine sessions at different activity levels. They motivate comparing visitor types within the same activity groups. See the [visitor-type methods](docs/visitor_type_methods.md) for model assumptions and interval calculations.

[Figure 4. Browsing activity and purchase probability by visitor type](results/figures/04_activity_and_purchase_by_visitor_type.png)

## Research limitations

The dataset documentation states that sessions were selected to represent different users. This design supports the working independence assumption by reducing concerns about repeated users. The source file contains no user identifiers, so the sample construction cannot be verified from the records. Shared conditions, such as traffic patterns within periods, can still induce dependence.

The data are observational and cover one e-commerce setting. Browsing metrics measure recorded activity during a session, and the timing mechanism behind individual zeros is unspecified. The positive-duration restriction limits the scope of the primary results and changes the representation of visitor types. Associations estimated from these data concern the recorded sessions and may differ in other settings.

## Repository structure and reproduction

- `data/raw/` contains the original dataset.
- `src/prepare_data.py` validates the input and generates the samples and tables.
- `src/explore_activity.py` summarizes the activity measures and generates the figures.
- `src/activity_purchase.py` assigns activity levels and compares their purchase rates.
- `src/compare_visitor_types.py` compares activity and purchase rates by visitor type.
- `src/purchase_inference.py` contains the shared Bernoulli inference functions.
- `results/tables/` contains the audit, exploratory and purchase-rate tables.
- `results/figures/` contains the research figures.

Use Python 3.14. From the repository root, install the dependencies and run the analysis.

```bash
python3 -m pip install -r requirements.txt
python3 src/prepare_data.py
python3 src/explore_activity.py
python3 src/activity_purchase.py
python3 src/compare_visitor_types.py
```

In PyCharm, open the repository as a project, select a Python 3.14 interpreter, install the listed dependencies and run the scripts in the order shown. The preparation script writes two CSVs under `data/processed/`.

- `sessions_positive_duration.csv` contains the primary sample.
- `sessions_new_returning.csv` contains the broader comparison sample.

## References

- Sakar, C., & Kastro, Y. (2018). *Online Shoppers Purchasing Intention Dataset* [Data set]. UCI Machine Learning Repository. The dataset is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Dataset DOI](https://doi.org/10.24432/C5F88Q)
- Topal, İ. (2019). Estimation of online purchasing intention using decision tree. *Journal of Management and Economics Research, 17*(4), 269–280. Table 1 specifies the duration unit. [Article DOI](https://doi.org/10.11611/yead.542249)
