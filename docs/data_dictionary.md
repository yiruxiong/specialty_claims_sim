# Data dictionary

All data and assumptions are illustrative, not actual Markel portfolio characteristics. IDs are synthetic strings. Money is GBP unless the field explicitly says local or is a policy deductible, attachment or limit. Dates are timezone-naive calendar timestamps. Null event reserves mean “not a reserve event”; missing claim handlers are deliberate corruption.

| Table | Grain/key | Contents and use |
|---|---|---|
| policies | one policy / policy_id | line, annual inception/expiry, local currency and FX rate, deductible, attachment, limit, share, risk group, region |
| exposures | one policy / policy_id | exposure_years, insured_value (local descriptor), observed standard-normal risk_score |
| catastrophes | one event / catastrophe_id | effective date, region 0–3, shared lognormal intensity; full scenario catalogue |
| claims | one reported claim / claim_id | policy_id, notification_date, observed paid and outstanding reserve, status, handler, litigation and sample inclusion indicator |
| events | one recorded event / row | claim_id, effective event_date, recorded_date, event_type, amount_gbp, reserve balance, handler_id, detail; valuation censored |
| policy_truth | one policy / policy_id | latent risk effect, expected attritional count, realized attritional count |
| claim_truth | every claim / claim_id | occurrence, notification, final closure; complexity; treatment, propensity; paired duration outcomes; ground-up loss, ultimate, reinsurance, catastrophe link and selection probability |
| full_history | one event / row | all past and future events, same schema as events; oracle evaluation only |
| quality_audit | one altered field / row | claim_id, field, corruption mechanism; oracle evaluation only |

Foreign keys: exposures/policy_truth/claims/claim_truth → policies; events/full_history/quality_audit → claim_truth. Claim truth includes unreported and future claims that do not appear in observed claims. Empty catastrophe_id means attritional. Events have no unique event identifier; row order is deterministic, and simultaneous events are ordered by generation sequence.

`duration_untreated`, `duration_treated`, and `duration_observed` are continuous days to **first** closure. `closure_date` is the final closure after optional reopening. `treatment` is binary early specialist review. `propensity` and `selection_probability` are probabilities in (0,1). `risk_effect` is the policy's log-frequency effect; `expected_frequency` is a count for the covered exposure, not an annual rate. `attritional_count` excludes catastrophe claims.

Event types: notification, handler_assignment, document, intervention, legal_involvement, payment, reserve_revision, supplier_cost, closure, reopening, reinsurance_recovery, salvage_recovery. Amount is zero for nonfinancial events. Recoveries are positive inflows, payments/expenses positive outflows; never sum all types as if signed cash. Details distinguish initial/transfer assignments and document categories.

Exports include `data_dictionary.json` with every field's dtype, description and role, `scenario.json` with resolved settings, and `metadata.json` with table row counts and truth warnings. CSV does not preserve dtypes; Parquet and DuckDB are preferred for typed interchange.
