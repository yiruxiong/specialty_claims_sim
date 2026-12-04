# %% [markdown]
# # Hierarchy, catastrophe and financial terms
# Shared group/year effects create clustering; catastrophe IDs connect losses from one event. Layer terms operate before participation and GBP conversion. Per-claim reinsurance is separate from salvage and expense. All assumptions are illustrative, not Markel characteristics.

# %%
from specialty_claims_sim import Scenario, simulate
from specialty_claims_sim.distributions import layer_loss

s = simulate(
    Scenario(n_policies=500, catastrophe_rate=4, catastrophe_hit_probability=0.5)
)
print(
    s.tables["claim_truth"].groupby("catastrophe_id").ultimate_gbp.agg(["count", "sum"])
)
print(layer_loss([10000, 100000, 5000000], 10000, 100000, 1000000, 0.25))
print(
    s.tables["policy_truth"]
    .groupby(s.tables["policies"].risk_group)
    .expected_frequency.mean()
)
