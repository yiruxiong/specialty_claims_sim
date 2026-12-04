# %% [markdown]
# # Calendar inflation, FX and reproducible scenarios
# All assumptions are illustrative, not actual Markel portfolio characteristics.
# Inflation compounds by occurrence year and calendar shocks multiply it. FX is
# GBP per local unit, held fixed in a scenario. Financial limits can attenuate
# severity inflation. These simplifications should be stress-tested, not mistaken
# for calibrated payment-year inflation or stochastic currency forecasting.
# Exports preserve configuration, dependency versions, and field dictionaries.

# %%
from tempfile import TemporaryDirectory

from specialty_claims_sim import Scenario, diagnostics, simulate, validate

baseline = Scenario(n_policies=200, seed=91)
for inflation in (0.0, 0.04, 0.15):
    result = simulate(baseline.model_copy(update={"inflation": inflation}))
    print(inflation, diagnostics(result)["severity_quantiles"])
    validate(result)
with TemporaryDirectory() as directory:
    result.export(directory, ("csv", "parquet", "duckdb"))
    print("Exported nine tables in all three formats with scenario metadata.")
