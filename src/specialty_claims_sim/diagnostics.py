"""Distribution summaries and structural validation, not empirical calibration."""

import numpy as np
import pandas as pd


def diagnostics(sim):
    t = sim.tables
    counts = t["policy_truth"]["attritional_count"].astype(float)
    losses = t["claim_truth"]["ground_up_local"].astype(float)
    return {
        "policy_count": len(counts),
        "claim_count": len(losses),
        "frequency_mean": float(counts.mean()) if len(counts) else None,
        "frequency_variance": float(counts.var(ddof=0)) if len(counts) else None,
        "severity_quantiles": {
            str(q): float(losses.quantile(q)) for q in (0.5, 0.9, 0.95, 0.99)
        }
        if len(losses)
        else {},
        "true_duration_ate_days": float(
            (
                t["claim_truth"].duration_treated - t["claim_truth"].duration_untreated
            ).mean()
        )
        if len(losses)
        else None,
        "reported_claims": len(t["claims"]),
        "ibnr_claims": int(
            (
                (
                    t["claim_truth"].occurrence_date
                    <= pd.Timestamp(sim.config.valuation_date)
                )
                & (
                    t["claim_truth"].notification_date
                    > pd.Timestamp(sim.config.valuation_date)
                )
            ).sum()
        ),
        "future_claims": int(
            (
                t["claim_truth"].occurrence_date
                > pd.Timestamp(sim.config.valuation_date)
            ).sum()
        ),
    }


def validate(sim):
    t = sim.tables
    errors = []
    for table, key in [
        ("policies", "policy_id"),
        ("claims", "claim_id"),
        ("claim_truth", "claim_id"),
    ]:
        if t[table][key].duplicated().any():
            errors.append(f"{table}: duplicate key")
    for table in ("claims", "claim_truth", "exposures", "policy_truth"):
        if not t[table].policy_id.isin(t["policies"].policy_id).all():
            errors.append(f"{table}: orphan policy")
    for table in ("events", "full_history"):
        frame = t[table]
        if not frame.claim_id.isin(t["claim_truth"].claim_id).all():
            errors.append(f"{table}: orphan claim")
        if (frame.amount_gbp.astype(float) < 0).any():
            errors.append(f"{table}: negative amount")
        if (frame.recorded_date < frame.event_date).any():
            errors.append(f"{table}: recording precedes event")
    if (t["events"].recorded_date > pd.Timestamp(sim.config.valuation_date)).any():
        errors.append("future leakage")
    truth = t["claim_truth"]
    if len(truth):
        paid = (
            t["full_history"]
            .query("event_type == 'payment'")
            .groupby("claim_id")
            .amount_gbp.sum()
            .reindex(truth.claim_id, fill_value=0)
            .to_numpy(float)
        )
        if not np.allclose(paid, truth.ultimate_gbp.to_numpy(float)):
            errors.append("ultimate/payment mismatch")
        if (truth.reinsurance_gbp > truth.ultimate_gbp + 1e-8).any():
            errors.append("recovery exceeds indemnity")
        if (truth.notification_date < truth.occurrence_date).any():
            errors.append("notification precedes occurrence")
    if errors:
        raise ValueError("; ".join(errors))
    return {"valid": True, "tables": len(t)}
