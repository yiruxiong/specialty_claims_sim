# %% [markdown]
# # Development, censoring and data quality
# Effective events differ from recorded events. Claims not notified by valuation are IBNR. Operational tables deliberately omit future knowledge; full_history is oracle-only. Missing handlers depend on latent complexity and the selected sample overrepresents costly claims. All assumptions are illustrative, not Markel characteristics.

# %%
from specialty_claims_sim import Scenario, diagnostics, simulate, validate

s = simulate(
    Scenario(n_policies=500, valuation_date="2022-12-31", missing_probability=0.3)
)
print(validate(s), diagnostics(s))
print(s.tables["events"].groupby("event_type").size())
print(s.tables["claims"].handler_id.isna().mean())
print(s.tables["claims"].groupby("selected").paid_gbp.mean())
