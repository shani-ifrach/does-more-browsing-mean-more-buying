# Purchase probability across browsing duration levels

## Analysis sample

The primary sample contains 11,507 new and returning sessions with strictly positive recorded product-page duration. The duration cutoffs, group purchase rates, confidence intervals and overall test use this sample.

## Duration groups

The 20th, 40th, 60th and 80th percentiles were computed by linear interpolation over all 11,507 primary sessions. Cutoff selection uses recorded duration alone. The first group contains values up to and including the first cutoff. Each interior group uses a lower-exclusive and upper-inclusive interval. The last group contains all values above the last cutoff. Identical durations receive the same group assignment. Repeated or redundant cutoffs are collapsed whenever they would produce empty groups. The primary sample supported five groups. The primary CSV reports exact cutoffs and observed group ranges, with durations in seconds. The figure displays observed duration ranges in minutes.

## Bernoulli model and maximum likelihood

The working model treats the observed duration groups as given and models sessions as independent, with a common purchase probability within each group. For a fixed duration interval, this probability describes a randomly drawn eligible session in that interval. Let $Y_{ij}$ be the purchase indicator for session $i$ in group $j$. It takes value 1 for purchase and 0 otherwise, with $Y_{ij} \sim \mathrm{Bernoulli}(p_j)$. Let $n_j$ be the number of sessions in group $j$, $x_j=\sum_i Y_{ij}$ the number of purchases, and $k$ the number of groups. Then $x_j$ is an observed count from the modeled $\operatorname{Binomial}(n_j,p_j)$ distribution.

For the observed session indicators, the likelihood and log likelihood are

$$
L(p_1,\ldots,p_k)=\prod_{j=1}^k p_j^{x_j}(1-p_j)^{n_j-x_j},
\qquad
\ell(p_1,\ldots,p_k)=\sum_{j=1}^k
\left[x_j\log(p_j)+(n_j-x_j)\log(1-p_j)\right].
$$

For $0<x_j<n_j$, differentiate with respect to $p_j$.

$$
\frac{\partial \ell}{\partial p_j}
=\frac{x_j}{p_j}-\frac{n_j-x_j}{1-p_j}
=\frac{x_j-n_jp_j}{p_j(1-p_j)}.
$$

The stationary point is $\widehat p_j=x_j/n_j$. It is the unique maximizer because the second derivative is $-x_j/p_j^2-(n_j-x_j)/(1-p_j)^2<0$. With zero or all purchases, the maximum occurs at the corresponding boundary, 0 or 1.

Under a common rate $p$, write $X=\sum_jx_j$ and $N=\sum_j n_j$. The restricted log likelihood is $X\log p+(N-X)\log(1-p)$. Its derivative is $(X-Np)/[p(1-p)]$, so the restricted MLE is $\widehat p_0=X/N$, the pooled purchase rate.

## Generalized likelihood ratio test

The hypotheses are

$$
H_0\colon p_1=\cdots=p_k, \qquad
H_1\colon p_j\ne p_\ell\text{ for at least one pair }j,\ell.
$$

Using the unrestricted likelihood in the numerator, define $\lambda=L(\widehat\mathbf p)/L(\widehat p_0,\ldots,\widehat p_0)$. The statistic is

$$
G^2=2\log\lambda
=2\left[\ell(\widehat\mathbf p)-\ell(\widehat p_0,\ldots,\widehat p_0)\right].
$$

Under $H_0$, the regular large-sample reference distribution is $\chi^2_{k-1}$ because the unrestricted model has $k$ free parameters and the restricted model has one. The approximation assumes independence, an interior common probability, and sufficiently many observations in every group as the sample grows. With fixed nonempty groups, the equality restrictions are smooth and linearly independent. The audit computes fitted counts $n_j\widehat p_0$ and $n_j(1-\widehat p_0)$ for each group. The smallest fitted cell count was 375.73, and all observed groups contained purchases and non-purchases. Independence remains a modeling assumption given the absence of user identifiers and possible shared conditions.

The cutoffs were fitted to the observed duration values. To justify the calibration, consider the null hypothesis that purchase probability is constant across all durations in the eligible population. Under this null and session independence, conditioning on the observed duration values fixes the group assignments and leaves a common Bernoulli purchase probability. The grouped purchase counts are then independent binomials under the null, supporting the large-sample chi-square approximation conditional on those activity values. This justification concerns the constant-probability null. A null that only equates the averages in fixed population quintiles allows probabilities to vary within those intervals and would require a separate argument when their cutoffs are estimated from the same sample.

With $k=5$, the reference has four degrees of freedom. The p-value is the upper-tail probability of this reference distribution. The overall duration GLRT uses a significance level of 0.05.

The GLRT and confidence interval calculations require finite whole-number counts, positive group sizes and purchase counts between zero and the corresponding group size. The confidence level must be strictly between zero and one.

## Confidence intervals and duration contrasts

For each group, a pointwise approximate 95% confidence interval uses the normal approximation to the sample proportion.

$$
\widehat p_j\;\pm\; z_{0.975}
\sqrt{\frac{\widehat p_j(1-\widehat p_j)}{n_j}}.
$$

The variance formula follows from the Bernoulli variance $p_j(1-p_j)$ and independence within groups. The formula substitutes the observed proportion for $p_j$. Every primary group recorded at least 128 purchases and at least 1,706 non-purchases. Under the working model with fixed boundaries, 95% refers to approximate coverage for one group probability across repeated samples. The calculation treats the observed cutoffs as fixed and omits uncertainty from estimating them. Coverage for the true population quintiles, or for all group probabilities jointly, would require a separate justification. The overall test addresses the constant-probability null, and the ranking of sample rates is descriptive.

The primary duration contrast is $\widehat p_5-\widehat p_1$. The upper-end contrast is $\widehat p_5-\widehat p_4$. Under the independent-session working model, the disjoint groups have independent proportions, so their variance estimates add. The pointwise interval for quintile 5 versus reference quintile $j$ is

$$
(\widehat p_5-\widehat p_j)\;\pm\; z_{0.975}
\sqrt{\frac{\widehat p_5(1-\widehat p_5)}{n_5}+\frac{\widehat p_j(1-\widehat p_j)}{n_j}}.
$$

The estimate and interval limits are multiplied by 100 to express them in percentage points. The two intervals share quintile 5 and each has a pointwise confidence level under the fixed-cutoff approximation. The pooled duration boundaries are the reference for subsequent subgroup comparisons.

## Sensitivity analysis

The supplementary sensitivity check uses all 12,245 new and returning sessions and applies the cutoffs fitted to the shared primary sample. It compares observed purchase rates at the same duration thresholds after admitting the zero-duration sessions. The changes are expressed in percentage points.

## References

- Geyer, C. J. (2020). *The Wilks, Wald, and Rao Tests*. [University of Minnesota](https://www.stat.umn.edu/geyer/8112/notes/tests.pdf)
- Pennsylvania State University. *Inference for the Population Proportion*. [STAT 500](https://online.stat.psu.edu/stat500/Lesson05)
