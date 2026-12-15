# Purchase probability across browsing duration levels

## Analysis sample

The primary sample contains 11,507 new and returning sessions with strictly positive recorded product-page duration. The duration cutoffs, group purchase rates, confidence intervals and overall test use this sample.

## Duration groups

The 20th, 40th, 60th and 80th percentiles were computed by linear interpolation over all 11,507 primary sessions. Quintile grouping makes the pooled group sizes similar and allows the shape of the observed rates to be inspected. Cutoff selection uses recorded duration alone. The first group contains values up to and including the first cutoff. Each interior group uses a lower-exclusive and upper-inclusive interval. The last group contains all values above the last cutoff. Identical durations receive the same group assignment. Repeated or redundant cutoffs are collapsed whenever they would produce empty groups. The primary sample supported five groups. The [group results](../results/tables/purchase_by_activity.csv) report exact cutoffs and observed group ranges in seconds. The [figure](../results/figures/03_purchase_by_activity.png) displays observed ranges in minutes.

## Bernoulli model and maximum likelihood

The working model treats the observed duration groups as given. Sessions are independent and each session in group *j* has a Bernoulli outcome, coded 1 for purchase and 0 otherwise.

| Symbol | Meaning |
| --- | --- |
| `k` | Number of duration groups |
| `n[j]` | Number of sessions in group *j* |
| `x[j]` | Observed purchases in group *j* |
| `p[j]` | Purchase probability in group *j* |
| `p̂[j]` | Estimated purchase probability in group *j* |

The purchase count in group *j* has a binomial distribution with `n[j]` trials and success probability `p[j]` under this model.

For the observed session indicators, the likelihood and log likelihood are

```text
L = product over j of p[j]^x[j] × (1 − p[j])^(n[j] − x[j])
ℓ = sum over j of [x[j] log(p[j]) + (n[j] − x[j]) log(1 − p[j])]
```

For `0 < x[j] < n[j]`, differentiate with respect to `p[j]`.

```text
First derivative  = x[j]/p[j] − (n[j] − x[j])/(1 − p[j])
                  = (x[j] − n[j] × p[j]) / (p[j] × (1 − p[j]))
Second derivative = −x[j]/p[j]² − (n[j] − x[j])/(1 − p[j])² < 0
```

Setting the first derivative to zero gives `p̂[j] = x[j] / n[j]`. The negative second derivative makes this the unique maximum. With zero or all purchases, the maximum occurs at the corresponding boundary, 0 or 1.

Under a common rate `p`, let `X` be the total purchases and `N` the total sessions. Setting the restricted derivative to zero gives the pooled estimate.

```text
Restricted log likelihood = X log(p) + (N − X) log(1 − p)
Derivative                = (X − N × p) / (p × (1 − p))
Pooled estimate           = p̂₀ = X / N
```

## Generalized likelihood ratio test

```text
H₀: All duration groups have the same purchase probability.
H₁: At least two duration groups have different purchase probabilities.
```

The full parameter space is $[0,1]^k$. The null space is its diagonal $\{(p,\ldots,p): 0\leq p\leq 1\}$, and the alternative is the rest of the full space. The binomial coefficients from the grouped counts are common to both fits and cancel in the ratio.

Let `L_full` be the likelihood with a separate estimate for each group and `L_null` the likelihood with the common pooled estimate. The corresponding log likelihoods are `ℓ_full` and `ℓ_null`.

```text
λ  = L_full / L_null
G² = 2 log(λ) = 2 × (ℓ_full − ℓ_null)
```

Under the null, the large-sample reference is a chi-square distribution with `k − 1` degrees of freedom because the unrestricted model has `k` free parameters and the restricted model has one. The approximation assumes independent sessions, a common probability strictly between zero and one, and sufficiently large groups. The code checks that the fitted purchase and non-purchase counts, `n[j] × p̂₀` and `n[j] × (1 − p̂₀)`, are each at least five in every group. The smallest fitted count was 375.73. Independence remains a modeling assumption given the absence of user identifiers and possible shared conditions.

For the test calibration, the working null assumes that purchase probability is constant across eligible durations. Conditioning on the observed durations then fixes the group assignments, and the grouped purchase counts are independent binomials under the null. A different null that equates only the average probabilities within fixed population quintiles permits variation within those intervals and requires a separate calibration when the cutoffs are estimated from the sample.

For the five pooled groups, G² was 479.29 with four degrees of freedom and an asymptotic p-value of 2.02 × 10⁻¹⁰². At the 0.05 significance level this provides evidence against a constant purchase probability across durations. The GLRT is an omnibus test for differences among groups. The direction and ordering of the observed rates are described by the estimates. [GLRT results](../results/tables/activity_purchase_glrt.csv)

The GLRT and confidence interval calculations require finite whole-number counts, positive group sizes and purchase counts between zero and the corresponding group size. The confidence level must be strictly between zero and one.

## Confidence intervals and duration contrasts

For each group, a pointwise approximate 95% confidence interval uses the normal approximation to the sample proportion.

```text
Estimated variance of p̂[j] = p̂[j] × (1 − p̂[j]) / n[j]
Estimated standard error   = √(estimated variance)
Approximate 95% interval   = p̂[j] ± 1.96 × estimated standard error
```

The variance formula follows from the Bernoulli variance `p[j] × (1 − p[j])` and independence within groups. The estimate substitutes the observed proportion for `p[j]`. The code requires at least ten observed purchases and ten observed non-purchases per group for the normal approximation. The minimum observed counts were 128 and 1,706, respectively. Each interval treats the empirical cutoff values as fixed and targets the purchase probability in the corresponding duration interval. Coverage for population-defined quintiles would need to account for cutoff estimation. Joint coverage across several rates would also require a separate calculation.

The primary duration contrast compares quintile 5 with quintile 1. The exploratory upper-end contrast compares quintile 5 with quintile 4. For each comparison, let *j* be the reference quintile. Under the independent-session working model, the two groups are disjoint, so their variance estimates add.

```text
Estimated difference = p̂[5] − p̂[j]
Estimated variance   = estimated variance of p̂[5] + estimated variance of p̂[j]
Approximate 95% interval = estimated difference ± 1.96 × √(estimated variance)
```

The estimate and interval limits are multiplied by 100 to express them in percentage points. The two contrasts share quintile 5, so their estimates are dependent. Each interval has an approximate pointwise 95% confidence level under the fixed-cutoff model. The pooled duration boundaries are reused for subgroup comparisons. [Contrast results](../results/tables/duration_purchase_rate_contrasts.csv)

## Exploratory comparison between Q4 and Q5

The two-sided GLRT compares $H_0: p_4=p_5$ with $H_1: p_4\ne p_5$ on sessions in the two highest pooled duration quintiles. The null model fits one pooled rate across Q4 and Q5, and the full model fits a separate rate for each. The statistic has an asymptotic chi-square reference distribution with one degree of freedom. The minimum expected purchase and non-purchase counts under the fitted null were 528.89 and 1,772.11. Inference uses the independent-session working model and the observed duration cutoffs.

The upper-end pair was examined after inspecting the pooled rates. To account for the choice of pair, the Bonferroni adjustment uses all ten unordered pairs of the five duration quintiles as the potential comparison family. Only Q4 versus Q5 is tested. The family significance level is 0.05, which gives a per-comparison threshold of 0.005. The raw p-value is 2.72 × 10⁻⁶ and the adjusted p-value is 2.72 × 10⁻⁵. The primary five-quintile GLRT addresses a separate omnibus hypothesis. The interval for the Q5 − Q4 difference remains pointwise. [Pairwise GLRT results](../results/tables/duration_q4_q5_glrt.csv)

## Sensitivity analysis

The supplementary sensitivity check uses all 12,245 new and returning sessions and applies the cutoffs fitted to the shared primary sample. It compares observed purchase rates at the same duration thresholds after admitting the zero-duration sessions. The changes are expressed in percentage points. This comparison holds the observed duration thresholds fixed and is descriptive.

## References

- Geyer, C. J. (2020). *The Wilks, Wald, and Rao Tests*. [University of Minnesota](https://www.stat.umn.edu/geyer/8112/notes/tests.pdf)
- Pennsylvania State University. *STAT 500: Applied Statistics*. [Section 5.3, Inference for the Population Proportion](https://online.stat.psu.edu/stat500/Lesson05) and [Lesson 7, Comparing Two Population Parameters](https://online.stat.psu.edu/stat500/Lesson07).
