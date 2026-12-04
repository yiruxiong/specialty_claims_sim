"""Frequency counts and inverse-CDF severities support a Gaussian copula."""

import numpy as np
from scipy import stats


def frequency(rng, mean, family="poisson", dispersion=2):
    if family == "poisson":
        return rng.poisson(mean)
    if family == "negative_binomial":
        return rng.negative_binomial(dispersion, dispersion / (dispersion + mean))
    raise ValueError(f"Unknown frequency family: {family}")


def severity_ppf(u, family, scale, shape):
    u = np.clip(u, 1e-12, 1 - 1e-12)
    if family == "gamma":
        return stats.gamma.ppf(u, a=shape, scale=scale / shape)
    if family == "lognormal":
        return stats.lognorm.ppf(u, s=shape, scale=scale)
    if family == "pareto":
        return stats.pareto.ppf(u, b=shape, scale=scale)
    if family == "spliced":
        # 90% truncated lognormal body, continuous Pareto tail above threshold.
        threshold = stats.lognorm.ppf(0.9, s=0.9, scale=scale)
        body = stats.lognorm.ppf(np.minimum(u, 0.9), s=0.9, scale=scale)
        tail = threshold * ((1 - u) / 0.1) ** (-1 / shape)
        return np.where(u <= 0.9, body, tail)
    raise ValueError(f"Unknown severity family: {family}")


def layer_loss(loss, deductible, attachment, limit, share=1):
    """Occurrence limit; attachment sits above the deductible; expenses excluded."""
    return (
        np.minimum(np.maximum(np.asarray(loss) - deductible - attachment, 0), limit)
        * share
    )
