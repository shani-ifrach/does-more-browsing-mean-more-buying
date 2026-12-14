# Does More Browsing Mean More Buying?

## Project overview

**Research question.** Are the most active visitors on an e-commerce website also the most likely to make a purchase?

Browsing activity is measured using time spent on product-related pages and the number of product-related page visits. A session can involve substantial browsing and still end without a purchase. The two activity measures are examined separately, with visitor type providing a basis for comparing new and returning visitors. The research question was motivated by preliminary exploration of this dataset.

## Dataset and variables

The **Online Shoppers Purchasing Intention** dataset contains sessions observed over one year. Dataset documentation describes the construction of the sample and the use of navigation actions to record browsing features. The source CSV contains one row per session. Each prepared dataset retains four variables.

| Variable | Definition |
| --- | --- |
| `Revenue` | Whether the session ended in a purchase, encoded as 1 for purchase and 0 otherwise |
| `ProductRelated_Duration` | Recorded time spent on product-related pages during the session, in seconds |
| `ProductRelated` | Number of product-related page visits recorded during the session |
| `VisitorType` | Recorded visitor category, with new and returning visitors as the comparison groups |

The source CSV is included unchanged. The dataset is listed on [Kaggle](https://www.kaggle.com/datasets/imakash3011/online-shoppers-purchasing-intention-dataset) and documented by the [UCI Machine Learning Repository](https://doi.org/10.24432/C5F88Q). The included file was obtained from a local copy. Its SHA-256 digest is reported by the audit, and its byte-level equivalence to the current Kaggle download is unverified.

## Data preparation

The pipeline checks the full source schema, missing cells, category codes and numeric domains. It counts identical full-row patterns and reports unusually high activity values. The activity range audit uses the 25th, 50th, 75th and 99th percentiles with linear interpolation. Its upper outer fence is Q3 + 3 × (Q3 − Q1). Values above the fence are retained.

The audit found 12,330 sessions and no missing cells or values outside the checked domains. There were 76 repeated full-row patterns involving 201 rows. These rows are retained at validation because identical feature values can describe distinct sessions and the available fields cannot establish duplicate records.

| Visitor type | Source sessions | Zero duration, zero page visits | Zero duration, positive page visits | Primary sample |
| --- | ---: | ---: | ---: | ---: |
| New | 1,694 | 7 | 35 | 1,652 |
| Returning | 10,551 | 31 | 665 | 9,855 |
| Other | 85 | 0 | 17 | 0 |
| All | 12,330 | 38 | 717 | 11,507 |

The new-versus-returning comparison covers 12,245 sessions. The 85 sessions labeled `Other` fall outside the two comparison groups and are excluded from both prepared samples.

The primary sample contains the 11,507 new and returning sessions with positive recorded product-page duration. Both browsing measures use these same sessions. Among the 738 comparison sessions with zero duration, 38 also had no product-page visits, while 700 recorded at least one product-page visit. The zero durations are observed values of uncertain interpretation. The primary sample conditions on positive recorded duration to compare activity measures on the same set of sessions. The broader sample retains all zeros and provides the input for assessing sensitivity to this restriction.

## Exploratory analysis

Exploration uses the 11,507 sessions in the primary sample. The activity summary reports the mean, median, sample standard deviation, interquartile range and selected percentiles. The sample standard deviation uses the (n - 1) denominator, and percentiles use linear interpolation. The histograms show session counts within bins over each full observed range, with logarithmic activity axes. Duration bins are log-spaced, and page-visit bin edges are rounded to distinct integer boundaries.

| Activity measure | Mean | Median | 25th–75th percentile | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| Product-page duration (seconds) | 1,275.98 | 673 | 243.44–1,560.84 | 4,440.59 |
| Product-page visits | 33.82 | 20 | 9–40 | 113 |

Both activity measures have long upper tails on their original scales. Their rank correlation is 0.860, indicating that sessions with more product-page visits generally had longer recorded duration.

The Spearman matrix uses Pearson correlations of average ranks, giving tied values the same average rank. Purchase is coded as 1 and no purchase as 0. Visitor type is coded as 1 for returning and 0 for new. Purchase had positive rank associations with duration (0.195) and page visits (0.176). Returning visitor status was positively associated with both activity measures (0.150 and 0.157) and negatively associated with purchase (−0.099). For the two binary variables, ranking preserves the Pearson correlation of their 0/1 indicators. These coefficients describe the direction and strength of sample associations. The matrix leaves open how purchase rates vary across different activity levels.

[Figure 1. Distributions of browsing activity](results/figures/01_browsing_distributions.png) · [Figure 2. Spearman correlation matrix](results/figures/02_spearman_correlations.png)

## Research limitations

The dataset documentation states that sessions were selected to represent different users. This design supports the working independence assumption by reducing concerns about repeated users. The source file contains no user identifiers, so the sample construction cannot be verified from the records. Shared conditions, such as traffic patterns within periods, can still induce dependence.

The data are observational and cover one e-commerce setting. Browsing metrics measure recorded activity during a session, and the timing mechanism behind individual zeros is unspecified. The positive-duration restriction limits the scope of the primary results and changes the representation of visitor types. Associations estimated from these data concern the recorded sessions and may differ in other settings.

## Repository structure and reproduction

- `data/raw/` contains the original dataset.
- `src/prepare_data.py` validates the input and generates the samples and tables.
- `src/explore_activity.py` summarizes the activity measures and generates the figures.
- `results/tables/` contains the audit and exploratory tables.
- `results/figures/` contains the research figures.

Use Python 3.14. From the repository root, install the dependencies and run the analysis.

```bash
python3 -m pip install -r requirements.txt
python3 src/prepare_data.py
python3 src/explore_activity.py
```

In PyCharm, open the repository as a project, select a Python 3.14 interpreter, install the listed dependencies and run the scripts in the order shown. The preparation script writes two CSVs under `data/processed/`.

- `sessions_positive_duration.csv` contains the primary sample.
- `sessions_new_returning.csv` contains the broader comparison sample.

## References

- Sakar, C., & Kastro, Y. (2018). *Online Shoppers Purchasing Intention Dataset* [Data set]. UCI Machine Learning Repository. The dataset is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Dataset DOI](https://doi.org/10.24432/C5F88Q)
- Topal, İ. (2019). Estimation of online purchasing intention using decision tree. *Journal of Management and Economics Research, 17*(4), 269–280. Table 1 specifies the duration unit. [Article DOI](https://doi.org/10.11611/yead.542249)
