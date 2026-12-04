# Specialty Claims Simulator

A configurable Python package for synthetic policy, exposure, claim and longitudinal development data across marine, energy, construction, professional indemnity, D&O and cyber.

**All parameter assumptions are illustrative. They are not actual Markel portfolio characteristics, empirical estimates, or claims about any insurer. No real policyholder data is used.**

## Run

```bash
uv venv
uv pip install --python .venv/bin/python -e '.[dev,notebooks]'
source .venv/bin/activate
scsim --config configs/default.yaml --out outputs/default --formats parquet csv duckdb
pytest -q
```

```python
from specialty_claims_sim import Scenario, Line, simulate, validate, diagnostics
config = Scenario(seed=7, n_policies=1000)
result = simulate(config)
validate(result)
print(diagnostics(result))
result.export('outputs/example', ('parquet', 'csv', 'duckdb'))
# The full population is retained; this is the deliberately biased analytical sample:
selected = result.tables['claims'].query('selected')
```

`Scenario` validates configuration and rejects unknown keys. `configs/stress.yaml` increases inflation, catastrophe activity and data-quality defects. To customize a line, supply a `lines` mapping containing `Line` fields; this replaces the line catalogue rather than merging it. See [model and assumptions](docs/model.md) and [data dictionary](docs/data_dictionary.md). Each export includes the resolved scenario, row counts and a machine-readable field dictionary.

The six default lines vary in frequency, severity, reporting, litigation and settlement. All parameters, including reserve bias and development shape, can be set separately by line. Frequency supports Poisson or negative binomial; severity supports Gamma, lognormal, Pareto or a continuous lognormal/Pareto splice. Shared risk-group effects and year-level Gaussian copula shocks induce dependence; regional catastrophes add linked losses.

Observed `claims` and `events` respect valuation and recording delays. `claim_truth`, `policy_truth`, `full_history`, and `quality_audit` are evaluation-only tables. Never join them into production-style predictive features. Policies/exposures describe the whole simulated portfolio, including future contracts if valuation falls within the underwriting period. `catastrophes` is a full scenario event catalogue, not an as-of feed.

The causal benchmark is early specialist review at notification, affecting notification-to-first-closure duration. It includes confounding, known propensities and paired potential outcomes. It does not assert that the intervention works in real insurance practice.

## Statistical walkthroughs

`notebooks/*.py` are Jupytext percent-format notebooks with explanatory Markdown and executable examples. Run them directly, or convert with `jupytext --to ipynb notebooks/01_frequency_severity.py`. They cover distributions, hierarchy/dependence/catastrophes, financial terms, development/censoring, intervention ground truth, and observation bias. No external API credentials or services are needed.

This is a research simulator, not an actuarial calibration or production claims platform. See the explicit limitations in the model notes. Same seed, configuration and dependency versions reproduce all tables. There is no cross-version bitwise reproducibility guarantee.
