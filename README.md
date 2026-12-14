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

## Research limitations

The dataset documentation states that sessions were selected to represent different users. This design supports the working independence assumption by reducing concerns about repeated users. The source file contains no user identifiers, so the sample construction cannot be verified from the records. Shared conditions, such as traffic patterns within periods, can still induce dependence.

The data are observational and cover one e-commerce setting. Browsing metrics measure recorded activity during a session, and the timing mechanism behind individual zeros is unspecified. The positive-duration restriction limits the scope of the primary results and changes the representation of visitor types. Associations estimated from these data concern the recorded sessions and may differ in other settings.

## Repository structure and reproduction

- `data/raw/` contains the original dataset.
- `src/prepare_data.py` validates the input and generates the samples and tables.
- `results/tables/` contains the data quality, sample flow and activity range audits.

Use Python 3.14. Data preparation uses the standard library. From the repository root, run:

```bash
python3 src/prepare_data.py
```

In PyCharm, open the repository as a project, select a Python 3.14 interpreter and run `src/prepare_data.py`. The script locates the input relative to the repository and writes two CSVs under `data/processed/`:

- `sessions_positive_duration.csv` contains the primary sample.
- `sessions_new_returning.csv` contains the broader comparison sample.

## References

- Sakar, C., & Kastro, Y. (2018). *Online Shoppers Purchasing Intention Dataset* [Data set]. UCI Machine Learning Repository. The dataset is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Dataset DOI](https://doi.org/10.24432/C5F88Q)
- Topal, İ. (2019). Estimation of online purchasing intention using decision tree. *Journal of Management and Economics Research, 17*(4), 269–280. Table 1 specifies the duration unit. [Article DOI](https://doi.org/10.11611/yead.542249)
