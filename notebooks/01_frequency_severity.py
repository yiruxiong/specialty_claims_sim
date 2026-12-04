# %% [markdown]
# # Frequency and heavy tails
# Poisson equates conditional mean and variance; negative binomial adds overdispersion. The continuous splice retains ordinary losses while permitting a heavy tail. All parameters are illustrative, not Markel characteristics.

# %%
import numpy as np

from specialty_claims_sim.distributions import frequency, severity_ppf

rng = np.random.default_rng(42)
for family in ("poisson", "negative_binomial"):
    x = frequency(rng, np.full(20000, 2.0), family, 2)
    print(family, x.mean(), x.var())
for family in ("gamma", "lognormal", "pareto", "spliced"):
    print(family, severity_ppf(np.array([0.5, 0.9, 0.99]), family, 100000, 1.8))
