# Browsing activity and purchase probability by visitor type

## Sample

The analysis compares 1,652 sessions from new visitors with 9,855 from returning visitors. Both browsing measures and the purchase outcome use the same 11,507 sessions with positive recorded product-page duration. The comparisons are marginal across activity levels. Each record represents a session.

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

The sum inside the square root follows from the variance of a difference between independent proportions. Each group contains more than ten purchases and ten non-purchases. The figure shows intervals for the individual rates. The interval for the difference is reported in the purchase test table.

## References

- SciPy. [Mann–Whitney U test and asymptotic calibration](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html)
- Pennsylvania State University. [Inference for Two Samples](https://online.stat.psu.edu/stat200/Lesson09)
