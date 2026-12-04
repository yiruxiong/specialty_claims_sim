# %% [markdown]
# # Intervention potential outcomes
# Early specialist review affects settlement duration only. Treatment depends on latent complexity: naive contrasts are confounded. Oracle paired outcomes reveal the target ATE even when observed data cannot identify it. Censoring and selection require defining the target population carefully. All effects are illustrative, not Markel characteristics.

# %%
from specialty_claims_sim import Scenario, simulate

s = simulate(Scenario(n_policies=3000))
t = s.tables["claim_truth"]
print("Oracle ATE days:", (t.duration_treated - t.duration_untreated).mean())
print(
    "Naive observed contrast:",
    t.loc[t.treatment == 1, "duration_observed"].mean()
    - t.loc[t.treatment == 0, "duration_observed"].mean(),
)
print("Propensity range:", t.propensity.min(), t.propensity.max())
print(
    "Selected-sample oracle ATE:",
    (
        t.loc[t.selected, "duration_treated"] - t.loc[t.selected, "duration_untreated"]
    ).mean(),
)
