# Model rationale and illustrative assumptions

Every default and scenario parameter is **illustrative, not an actual Markel portfolio characteristic**. None has been fitted to insurer data.

## Frequency, exposures and hierarchy

Policies have annual calendar terms; the exposure is a uniformly sampled 0.5–1.0 fraction covered from inception. Attritional occurrence dates are uniform over that covered interval. Expected count is line frequency × exposure × exp(group effect + 0.3 risk score − variance/2). Twenty shared group effects are Normal(0, hierarchy_sd²). Risk scores are standard Normal. The variance correction makes the multiplicative risk factor marginally mean one, not exactly one in any realized sample.

Poisson has conditional variance equal to mean. Negative binomial uses size `dispersion`, giving variance μ + μ²/dispersion. Catastrophe claims are additional and do not enter the attritional frequency count. Policies are independently allocated across the configured lines, years, currencies, four regions and twenty groups with equal probability. Insured values are illustrative exposure descriptors and do not cap losses; policy limits do.

## Severity and dependence

Gamma has shape k and scale m/k, so `severity_scale` is its mean. Lognormal has median `severity_scale` and log standard deviation `severity_shape`. Pareto has minimum `severity_scale` and tail exponent `severity_shape`. A Pareto mean does not exist at exponent ≤1 and variance does not exist at exponent ≤2. Do not interpret unstable empirical moments as simulator failure.

The spliced distribution is a lognormal body (log standard deviation 0.9) up to its 90th percentile, joined continuously to a Pareto survival tail of mass 10%. Its shape parameter is the tail exponent. These parameters intentionally have family-specific meanings.

A shared year Normal shock and idiosyncratic Normal draws form a Gaussian copula with latent correlation `correlation`. This is not the Pearson correlation of final losses. Group effects and latent complexity further scale severities. Regional catastrophe counts are Poisson by year, with independent policy hit probabilities for policies on risk in that region. A common lognormal event intensity multiplies the catastrophe loss component. Catastrophe frequency is independent of underwriting line in this initial model.

## Calendar and money

Ground-up severity receives `(1+inflation)^(occurrence_year-first_year)` and the supplied occurrence-year calendar multiplier. Inflation is applied once, not again at each payment; payment-year social inflation is not modeled. Currency conversion uses a fixed configured GBP-per-local-unit rate, not a stochastic FX curve.

Indemnity = share × min(max(ground-up − deductible − attachment, 0), limit). Limit is occurrence layer width, attachment sits above the deductible, and zero-pay claims are retained. There is no annual aggregate exhaustion. Excess-of-loss reinsurance applies per claim to the insurer-share GBP indemnity with configured retention and width. Supplier/legal-related expenses sit outside indemnity limits. Salvage is an illustrative 2% of indemnity, separate from reinsurance; the model does not coordinate salvage with treaty recovery. It has no aggregate treaty terms, reinstatements or premium calculation.

## Development and histories

Reporting delay is lognormal around the line-specific median. Notification-to-first-closure duration is lognormal, with complexity and litigation effects. All days are calendar days. Paid-to-date follows a power curve `fraction^development_shape`. Intermediate outstanding reserves use the unpaid ultimate with diminishing multiplicative noise; initial reserves additionally use the line's bias. This intentionally gives the simulator access to future truth, not the modeled analyst.

Histories contain notification, document, reserve revision, payment, expense, handler transfer, intervention, legal involvement, closure, reopening and recoveries. Events carry effective and recorded dates. Reporting lags of 0–14 days can reorder recorded events. Snapshot paid totals include only payments recorded by valuation; reserve snapshots use the latest recorded revision unless the latest effective closure/reopening state is closed. Thus operational balances may temporarily disagree with true closure balances because of delayed posting. Reserve revisions are balance estimates, not incremental cash flows.

Reopened claims pay 90% before initial closure and 10% after reopening. The final closure date in truth differs from the first-closure potential outcome. Supplier costs are 4% of initial-phase payments plus 3% for litigated claims; reopening expenses are not modeled. Reinsurance is posted 30 days after final closure, salvage after 60 days. Handler identifiers are synthetic, with one scheduled reassignment. Document events are metadata, not generated legal documents. Events are not an accounting general ledger.

## Causal benchmark and observation process

Complexity is latent Normal with a risk-effect shift. Early review is assigned at notification by a logistic propensity depending on complexity and observed risk. Potential durations share the same exogenous duration draw: D1=max(1,D0 exp(effect)). The causal estimand is mean(D1−D0), notification-to-first-closure days, in the generated claim population. Treatment has no direct severity or reporting effect. With complexity hidden, ordinary observed-confounder adjustment need not identify this effect. The oracle truth allows testing that limitation. Censoring and selected samples change the target population; compare like-for-like estimands.

Missing handlers depend on complexity (informative missingness); status strings may be uppercased with trailing spaces. A selection indicator favors complex, expensive claims but does not remove rows. Use it explicitly to form a biased sample. Notification delay creates IBNR, and recording delay creates late postings. Independent observation RNG preserves the claim-generation process when missingness settings change. Quality audit records corrupted fields; it is evaluation-only information.

## Validation versus realism

Validation checks relational integrity, date order, valuation censoring, nonnegative cash amounts, ultimate-payment reconciliation and recovery bounds. Tests also check distribution moments, splice continuity, reproducibility, FX/calendar scaling, causal outcomes and export round trips. Diagnostics summarize empirical distributions; they do not certify external realism. Stress scenarios are sensitivity analyses, not forecasts.
