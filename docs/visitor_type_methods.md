# Browsing duration and purchase probability across visitor types

## Sample

The analysis uses 1,652 new and 9,855 returning sessions with positive recorded product-page duration. Each record represents a session. The within-type analysis and the marginal visitor comparisons use the same 11,507 sessions as the pooled duration analysis.

## Purchase probability across duration quintiles within each visitor type

The [pooled duration table](../results/tables/purchase_by_activity.csv) supplies the four unrounded cutoffs. A value equal to a cutoff belongs to the shorter-duration group. The two visitor types use identical cutoffs, and their session and purchase counts are reconciled with the pooled totals for every quintile.

The [quintile table](../results/tables/visitor_duration_purchase_rates.csv) gives session and outcome counts, purchase percentages and pointwise 95% intervals for all ten cells. Each rate is the number of purchases divided by the number of sessions. Each visitor type has one GLRT comparing a common purchase probability with separate probabilities across its five duration quintiles. The test uses the [independent-session Bernoulli model and asymptotic chi-square calibration](purchase_activity_methods.md#generalized-likelihood-ratio-test) with four degrees of freedom. For calibration, conditioning on the observed durations and visitor types fixes group membership under the working null of a constant purchase probability across durations within that visitor type. Across the ten cells, the minimum observed purchase count was 39, the minimum non-purchase count was 62, and the smallest expected count under either fitted null was 25.49. These meet the checks used for the normal intervals and the chi-square approximation. The two within-type tests form one Bonferroni family at level 0.05. Each raw p-value is multiplied by two, with a maximum of 1. The marginal tests below address separate questions.

The Q5 − Q1 contrast uses the [unpooled normal interval for a difference of proportions](purchase_activity_methods.md#confidence-intervals-and-duration-contrasts), expressed in percentage points. The intervals for individual rates and contrasts treat the observed pooled cutoffs as fixed and have pointwise coverage. The [figure](../results/figures/05_duration_purchase_by_visitor_type.png) shows one series per visitor type across the pooled duration quintiles. Each marker and its interval apply to one quintile. The shaded areas connect adjacent interval limits as a visual guide. The omnibus tests assess whether the rates are equal across quintiles and allow nonmonotonic patterns. Differences between visitor types at the same quintile are supplementary descriptive comparisons. Comparing the strength of the duration association between types would require a direct test of the contrast difference. [Within-type inference results](../results/tables/visitor_duration_purchase_inference.csv)

## Browsing activity

For each activity measure, the two-sided Mann–Whitney test compares new and returning sessions. Its null hypothesis is equality of the two activity distributions. The test requires independent observations and an ordered outcome. The normal approximation uses a tie adjustment in the variance and a continuity correction. The median and interquartile range describe the center and middle half of each sample. A difference in rank distributions can reflect differences in location, spread or shape.

To calculate the statistic, rank the pooled observations and give tied observations their average rank. If $R_R$ is the sum of returning-session ranks and $n_R$ the number of returning sessions, then

$$
U_R=R_R-\frac{n_R(n_R+1)}2.
$$

Equivalently, $U_R$ counts each returning–new pair with a higher value for the returning session as one and each tie as one half. With $n_N$ new sessions, the reported effect is

$$
\widehat A=\frac{U_R}{n_Rn_N}.
$$

It estimates the probability that a randomly selected returning session has a higher activity value than a randomly selected new session, with ties assigned half weight. A value of 0.50 represents balance in this pairwise comparison. The p-values test equality of distributions, and the effect describes direction and magnitude on the pairwise scale. The two activity tests form one Bonferroni family at the 0.05 level, with a threshold of 0.025 per test.

## Purchase probability

For the separate purchase question, the hypotheses are $H_0\colon p_N=p_R$ and $H_1\colon p_N\ne p_R$. The [Bernoulli GLRT](purchase_activity_methods.md#generalized-likelihood-ratio-test) uses two groups. The unrestricted estimates are the two observed purchase rates. The restricted estimate is the pooled purchase rate. The reference distribution is asymptotically chi-square with one degree of freedom, and the smallest expected count under the fitted null model is 269.76. The purchase test uses a 0.05 significance level.

The purchase-rate difference is reported as new minus returning. Its pointwise approximate 95% interval uses the independent-sample normal approximation, with separate rate estimates for the two variances.

$$
(\widehat p_N-\widehat p_R)
\;\pm\;1.96\sqrt{
\frac{\widehat p_N(1-\widehat p_N)}{n_N}+
\frac{\widehat p_R(1-\widehat p_R)}{n_R}
}.
$$

The sum inside the square root follows from the variance of a difference between independent proportions. Each group contains more than ten purchases and ten non-purchases. The [purchase rate table](../results/tables/visitor_purchase_rates.csv) reports intervals for the individual rates. The interval for the difference is reported in the [purchase test table](../results/tables/visitor_purchase_glrt.csv).

## References

- SciPy. [Mann–Whitney U test and asymptotic calibration](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html)
- Pennsylvania State University. [Inference for Two Samples](https://online.stat.psu.edu/stat200/Lesson09)
