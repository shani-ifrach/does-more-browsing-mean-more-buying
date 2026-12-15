"""Inference for purchase probabilities in independent session groups."""

import numpy as np
from scipy.special import xlog1py, xlogy
from scipy.stats import binomtest, chi2, norm

MIN_EXPECTED_COUNT = 5
MIN_NORMAL_OUTCOME_COUNT = 10


def _validate_counts(purchases, sessions):
    """Validate one or more pairs of binomial counts before doing arithmetic."""
    purchases = np.asarray(purchases)
    sessions = np.asarray(sessions)
    if purchases.shape != sessions.shape or sessions.ndim > 1 or sessions.size == 0:
        raise ValueError("Purchase and session counts must have the same nonempty shape.")
    for counts in (purchases, sessions):
        if (
            counts.dtype.kind not in "iuf"
            or not np.isfinite(counts).all()
            or np.any(counts != np.floor(counts))
        ):
            raise ValueError("Purchase and session counts must be finite whole numbers.")
    if np.any(sessions <= 0) or np.any(purchases < 0) or np.any(purchases > sessions):
        raise ValueError("Group sizes must be positive, and purchase counts must be between zero and the group size.")
    return purchases, sessions


def _binomial_log_likelihood(purchases, sessions, probability):
    """Evaluate the Bernoulli log likelihood from grouped counts."""
    return np.sum(
        xlogy(purchases, probability)
        + xlog1py(sessions - purchases, -probability)
    )


def equal_purchase_probabilities(purchases, sessions):
    """Compare a common probability with separate probabilities via the GLRT."""
    purchases, sessions = _validate_counts(purchases, sessions)
    if sessions.size < 2:
        raise ValueError("The GLRT requires at least two nonempty groups.")

    pooled_rate = purchases.sum(dtype=np.float64) / sessions.sum(dtype=np.float64)
    expected_purchases = pooled_rate * sessions
    expected_non_purchases = (1 - pooled_rate) * sessions
    if min(expected_purchases.min(), expected_non_purchases.min()) < MIN_EXPECTED_COUNT:
        raise ValueError("Expected counts are too small for the chi-square calibration.")

    restricted = _binomial_log_likelihood(purchases, sessions, pooled_rate)
    unrestricted = _binomial_log_likelihood(purchases, sessions, purchases / sessions)
    statistic = max(0.0, 2 * (unrestricted - restricted))
    df = sessions.size - 1
    return {
        "groups": sessions.size,
        "pooled_rate": pooled_rate,
        "restricted_log_likelihood": restricted,
        "unrestricted_log_likelihood": unrestricted,
        "glrt_statistic": statistic,
        "degrees_of_freedom": df,
        "p_value": chi2.sf(statistic, df),
        "min_expected_purchases": expected_purchases.min(),
        "min_expected_non_purchases": expected_non_purchases.min(),
    }


def _validate_level(level):
    level = np.asarray(level)
    if level.ndim != 0 or level.dtype.kind not in "iuf" or not 0 < level < 1:
        raise ValueError("The confidence level must be a number strictly between zero and one.")
    return float(level)


def _rate_variance(rate, sessions):
    return rate * (1 - rate) / sessions


def purchase_rate_standard_error(purchases, sessions):
    """Return the plug-in binomial standard error for each observed rate."""
    purchases, sessions = _validate_counts(purchases, sessions)
    return np.sqrt(_rate_variance(purchases / sessions, sessions))


def exact_binomial_interval(purchases, sessions, level=0.95):
    """Return a Clopper–Pearson interval for one binomial probability."""
    purchases, sessions = _validate_counts(purchases, sessions)
    if sessions.ndim != 0:
        raise ValueError("The exact binomial interval requires one pair of scalar counts.")
    level = _validate_level(level)
    return binomtest(int(purchases), int(sessions)).proportion_ci(confidence_level=level, method="exact")


def _normal_rate_parameters(purchases, sessions, level):
    purchases, sessions = _validate_counts(purchases, sessions)
    level = _validate_level(level)
    if (np.any(purchases < MIN_NORMAL_OUTCOME_COUNT)
            or np.any(sessions - purchases < MIN_NORMAL_OUTCOME_COUNT)):
        raise ValueError("Normal intervals require at least ten purchases and non-purchases per group.")
    rate = purchases / sessions
    return rate, _rate_variance(rate, sessions), norm.isf((1 - level) / 2)


def purchase_rate_interval(purchases, sessions, level=0.95):
    """Return pointwise normal-approximation intervals for binomial proportions."""
    rate, variance, critical_value = _normal_rate_parameters(purchases, sessions, level)
    margin = critical_value * np.sqrt(variance)
    return rate - margin, rate + margin


def purchase_rate_difference(purchases, sessions, level=0.95):
    """Estimate the first group's rate minus the second with an unpooled interval."""
    rates, variances, critical_value = _normal_rate_parameters(purchases, sessions, level)
    if rates.shape != (2,):
        raise ValueError("A purchase-rate difference requires exactly two groups.")
    difference = rates[0] - rates[1]
    margin = critical_value * np.sqrt(variances.sum())
    return difference, difference - margin, difference + margin
