# Browsing duration and purchase probability across visit timing groups

## Sample and coverage

The analysis uses the primary sample of 11,507 new and returning sessions with positive product-page duration, including 1,879 purchases. Day type and calendar quarter are analyzed separately using the [pooled duration quintiles](../results/tables/purchase_by_activity.csv). A value equal to a cutoff belongs to the shorter-duration group. Each temporal partition reproduces the pooled session and purchase counts in every quintile.

The source covers one year. It includes no sessions in January or April. Calendar Q1 therefore covers February and March, and calendar Q2 covers May and June. Quarter sample sizes differ. The results describe the observed periods and provide no basis for estimating recurring seasonal patterns or attributing differences to holidays or promotions.

## Cell estimates and feasibility

The [cell table](../results/tables/temporal_duration_purchase_rates.csv) reports counts, rates, pointwise 95% confidence intervals and null-expected frequencies for 30 cells. Under the independent-session Bernoulli working model, the purchase count in a cell is binomial and the maximum likelihood estimate is purchases divided by sessions. Intervals treat the empirical pooled cutoffs as fixed.

The normal approximation is used when each observed outcome count is at least ten. The shortest-duration cell in calendar Q1 contains two purchases in 490 sessions. Its plug-in normal 95% interval would extend below zero. The equal-tailed Clopper–Pearson interval gives 0.049% to 1.467%. For count $x$ and size $n$, the lower limit solves $P_p(X\geq x)=\alpha/2$ and the upper limit solves $P_p(X\leq x)=\alpha/2$ with $X\sim\operatorname{Binomial}(n,p)$. The boundary limits are 0 for $x=0$ and 1 for $x=n$, respectively. Because the outcome count is discrete, coverage can exceed the nominal level under the binomial model. Empty cells receive no rate or interval.

## Within-context generalized likelihood ratio tests

Each GLRT compares one common purchase probability with separate probabilities across the five duration quintiles. Under the fitted null, the expected outcome counts are the cell size times the pooled purchase and non-purchase probabilities for that context. The smallest expected purchase count was 21.26 and the smallest expected non-purchase count was 187.74. All cells met the threshold of five under the null, including the sparse observed cell in calendar Q1.

The test statistic is twice the difference in maximized log likelihoods. Its reference distribution is asymptotically chi-square with four degrees of freedom. The six within-context tests form one Bonferroni family at level 0.05, with a per-test threshold of 0.05/6. Adjusted p-values are the raw p-values multiplied by six and capped at one. Bonferroni accommodates overlap between the temporal partitions. Session dependence within time periods can still affect the calibration of the underlying tests. [GLRT results](../results/tables/temporal_duration_purchase_glrt.csv)

## Endpoint contrasts

The [contrast table](../results/tables/temporal_duration_purchase_contrasts.csv) reports the estimated rate in the fifth duration quintile minus the rate in the first, in percentage points. The unpooled normal interval adds the estimated sampling variances of the two independent sample proportions. When either endpoint has fewer than ten observations of an outcome, the interval projects two Clopper–Pearson intervals onto their difference. For a 95% contrast interval, each component interval has confidence level 97.5%. Given intervals `[L5, U5]` and `[L1, U1]`, the projected interval is `[L5 − U1, U5 − L1]`. The union bound gives at least the target coverage under the binomial working model because each component misses with probability at most half the contrast's error budget. A missing endpoint prevents a contrast estimate.

The [forest plot](../results/figures/06_duration_purchase_by_temporal_context.png) shows pointwise 95% intervals, including the overall contrast as a reference. The contrast table also gives a separate Bonferroni set for the six temporal contrasts, with a nominal level of 99.167% per interval for 95% family coverage. Coverage for the normal intervals is approximate. The overall contrast is outside the temporal family.

## Interpretation

Purchase probabilities varied across duration quintiles on weekdays, on weekends and in calendar Q1, Q2 and Q4 under the working model. The highest-minus-lowest contrast was positive in all five contexts and their Bonferroni intervals excluded zero. Calendar Q2 had a lower observed rate in the fifth duration quintile than in the fourth. Calendar Q3 gave insufficient evidence of variation, with an adjusted GLRT p-value of 1.00 and a pointwise contrast interval spanning zero.

The omnibus tests assess equality across quintiles within a context. Comparing the size of the association between contexts would require a direct comparison of effects. These observational analyses estimate associations within each temporal partition, with the mix of page counts and visitor types present in that partition.
