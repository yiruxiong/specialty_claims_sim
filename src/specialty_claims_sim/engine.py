"""Event-based simulator. Truth and future histories are never observational features."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import norm

from .config import Scenario
from .distributions import frequency, layer_loss, severity_ppf

SCHEMAS = {
    "policies": [
        "policy_id",
        "line",
        "inception",
        "expiry",
        "currency",
        "fx_to_gbp",
        "deductible",
        "attachment",
        "limit",
        "share",
        "risk_group",
        "region",
    ],
    "exposures": ["policy_id", "exposure_years", "insured_value", "risk_score"],
    "catastrophes": ["catastrophe_id", "date", "region", "intensity"],
    "claims": [
        "claim_id",
        "policy_id",
        "notification_date",
        "paid_gbp",
        "case_reserve_gbp",
        "status",
        "handler_id",
        "litigated",
        "selected",
    ],
    "events": [
        "claim_id",
        "event_date",
        "recorded_date",
        "event_type",
        "amount_gbp",
        "case_reserve_gbp",
        "handler_id",
        "detail",
    ],
    "claim_truth": [
        "claim_id",
        "policy_id",
        "occurrence_date",
        "notification_date",
        "closure_date",
        "complexity",
        "treatment",
        "propensity",
        "duration_untreated",
        "duration_treated",
        "duration_observed",
        "ground_up_local",
        "ultimate_gbp",
        "reinsurance_gbp",
        "catastrophe_id",
        "selected",
        "selection_probability",
    ],
    "policy_truth": [
        "policy_id",
        "risk_effect",
        "expected_frequency",
        "attritional_count",
    ],
    "full_history": [
        "claim_id",
        "event_date",
        "recorded_date",
        "event_type",
        "amount_gbp",
        "case_reserve_gbp",
        "handler_id",
        "detail",
    ],
    "quality_audit": ["claim_id", "field", "mechanism"],
}


@dataclass
class Simulation:
    config: Scenario
    tables: dict[str, pd.DataFrame]

    def export(self, directory, formats=("parquet",)):
        from .io import export

        return export(self, directory, formats)


def simulate(config=None):
    c = config or Scenario()
    # Independent streams keep observational corruption from changing latent truth.
    rng, quality = [
        np.random.default_rng(s) for s in np.random.SeedSequence(c.seed).spawn(2)
    ]
    rows = {k: [] for k in SCHEMAS}
    years = range(c.first_year, c.last_year + 1)
    group_effects = rng.normal(0, c.hierarchy_sd, 20)
    year_shocks = {y: rng.normal() for y in years}
    cats = []
    for year in years:
        for _ in range(rng.poisson(c.catastrophe_rate)):
            event = (
                f"CAT{len(cats):05}",
                pd.Timestamp(year, 1, 1) + pd.Timedelta(days=int(rng.integers(365))),
                int(rng.integers(4)),
                float(rng.lognormal(0, 0.5)),
            )
            cats.append(event)
            rows["catastrophes"].append(event)
    for i in range(c.n_policies):
        pid = f"P{i:07}"
        line = str(rng.choice(list(c.lines)))
        p = c.lines[line]
        year = int(rng.integers(c.first_year, c.last_year + 1))
        inception = pd.Timestamp(year, 1, 1)
        expiry = pd.Timestamp(year + 1, 1, 1)
        days = (expiry - inception).days
        currency = str(rng.choice(list(c.currencies)))
        fx = c.currencies[currency]
        group = int(rng.integers(20))
        region = int(rng.integers(4))
        risk = float(rng.normal())
        effect = float(group_effects[group] + 0.3 * risk)
        exposure = float(rng.uniform(0.5, 1))
        mu = (
            p.frequency * exposure * np.exp(effect - 0.5 * (c.hierarchy_sd**2 + 0.3**2))
        )
        count = int(frequency(rng, mu, p.frequency_family, p.dispersion))
        rows["policies"].append(
            (
                pid,
                line,
                inception,
                expiry,
                currency,
                fx,
                c.deductible,
                c.attachment,
                c.limit,
                c.share,
                group,
                region,
            )
        )
        rows["exposures"].append((pid, exposure, float(rng.lognormal(15, 1)), risk))
        rows["policy_truth"].append((pid, effect, mu, count))
        losses = [
            (
                inception
                + pd.Timedelta(days=int(rng.integers(max(1, int(days * exposure))))),
                "",
                1.0,
            )
            for _ in range(count)
        ]
        for catid, dt, reg, intensity in cats:
            if (
                reg == region
                and inception
                <= dt
                < inception + pd.Timedelta(days=int(days * exposure))
                and rng.random() < c.catastrophe_hit_probability
            ):
                losses.append((dt, catid, intensity))
        for occurrence, catid, intensity in losses:
            cid = f"C{len(rows['claim_truth']):08}"
            complexity = float(rng.normal(0.4 * effect, 1))
            propensity = float(expit(-0.5 + 0.8 * complexity + 0.3 * risk))
            treated = int(rng.random() < propensity)
            litigation = bool(
                rng.random()
                < expit(
                    np.log(
                        max(p.litigation_probability, 1e-12)
                        / max(1 - p.litigation_probability, 1e-12)
                    )
                    + 0.4 * complexity
                )
            )
            delay = max(1, int(rng.lognormal(np.log(p.reporting_days), 0.8)))
            notification = occurrence + pd.Timedelta(days=delay)
            d0 = max(
                1,
                float(
                    rng.lognormal(
                        np.log(p.settlement_days)
                        + 0.25 * complexity
                        + 0.3 * litigation,
                        0.45,
                    )
                ),
            )
            d1 = max(1, d0 * np.exp(c.intervention_log_effect))
            duration = d1 if treated else d0
            closure = notification + pd.Timedelta(days=int(np.ceil(duration)))
            z = (
                np.sqrt(c.correlation) * year_shocks[year]
                + np.sqrt(1 - c.correlation) * rng.normal()
            )
            ground = float(
                severity_ppf(
                    norm.cdf(z), p.severity_family, p.severity_scale, p.severity_shape
                )
            )
            ground *= np.exp(0.2 * effect + 0.2 * complexity)
            if catid:
                ground += c.catastrophe_scale * intensity * rng.lognormal(0, 0.4)
            ground *= (1 + c.inflation) ** (
                year - c.first_year
            ) * c.calendar_effects.get(year, 1)
            ultimate = (
                float(layer_loss(ground, c.deductible, c.attachment, c.limit, c.share))
                * fx
            )
            ri = float(
                layer_loss(
                    ultimate, c.reinsurance_attachment_gbp, 0, c.reinsurance_limit_gbp
                )
            )
            selection_prob = float(
                expit(
                    1
                    + c.selection_strength * (complexity + np.log1p(ultimate / 100000))
                )
            )
            selected = bool(quality.random() < selection_prob)
            handler = f"H{int(rng.integers(30)):03}"
            history = []

            def add(
                dt,
                kind,
                amount=0.0,
                reserve=np.nan,
                detail="",
                lag=True,
                history=history,
                cid=cid,
            ):
                recorded = dt + pd.Timedelta(
                    days=int(rng.integers(0, 15)) if lag else 0
                )
                history.append(
                    [
                        cid,
                        dt,
                        recorded,
                        kind,
                        float(amount),
                        float(reserve),
                        handler,  # noqa: B023 - synchronous call uses current assigned handler
                        detail,
                    ]
                )

            add(notification, "notification", lag=False)
            add(notification, "handler_assignment", detail="initial", lag=False)
            add(notification, "document", detail="first_notification", lag=False)
            if treated:
                add(
                    notification,
                    "intervention",
                    detail="early_specialist_review",
                    lag=False,
                )
            if litigation:
                add(
                    notification + pd.Timedelta(days=1),
                    "legal_involvement",
                    detail="external_counsel",
                )
            n = max(2, min(24, int(duration / 90) + 2))
            reopen = bool(rng.random() < c.reopening_probability and ultimate > 0)
            main_fraction = 0.9 if reopen else 1.0
            paid = 0.0
            add(
                notification,
                "reserve_revision",
                reserve=ultimate * p.initial_reserve_bias * np.exp(rng.normal(0, 0.25)),
                lag=False,
            )
            for j in range(1, n + 1):
                fraction = j / n
                dt = notification + pd.Timedelta(days=int(np.ceil(duration * fraction)))
                target = ultimate * main_fraction * fraction**p.development_shape
                payment = target - paid
                paid = target
                add(dt, "payment", payment)
                reserve = max(
                    0,
                    (ultimate * main_fraction - paid)
                    * np.exp(rng.normal(0, 0.25 * (1 - fraction))),
                )
                add(dt, "reserve_revision", reserve=reserve)
                add(dt, "document", detail="adjuster_report")
                add(
                    dt,
                    "supplier_cost",
                    payment * (0.04 + 0.03 * litigation),
                    detail="expense_outside_policy_limit",
                )
                if j == n // 2:
                    handler = f"H{int(rng.integers(30)):03}"
                    add(dt, "handler_assignment", detail="transfer")
            add(closure, "closure", reserve=0, lag=False)
            final_closure = closure
            if reopen:
                reopened = closure + pd.Timedelta(days=int(rng.integers(30, 181)))
                add(reopened, "reopening", reserve=ultimate - paid, lag=False)
                add(reopened, "reserve_revision", reserve=ultimate - paid, lag=False)
                final_closure = reopened + pd.Timedelta(days=90)
                add(final_closure, "payment", ultimate - paid)
                add(final_closure, "reserve_revision", reserve=0, lag=False)
                add(final_closure, "closure", reserve=0, lag=False)
            add(final_closure + pd.Timedelta(days=30), "reinsurance_recovery", ri)
            add(
                final_closure + pd.Timedelta(days=60),
                "salvage_recovery",
                ultimate * 0.02,
            )
            history.sort(key=lambda x: x[1])
            rows["full_history"].extend(history)
            rows["claim_truth"].append(
                (
                    cid,
                    pid,
                    occurrence,
                    notification,
                    final_closure,
                    complexity,
                    treated,
                    propensity,
                    d0,
                    d1,
                    duration,
                    ground,
                    ultimate,
                    ri,
                    catid,
                    selected,
                    selection_prob,
                )
            )
            visible = [
                e
                for e in history
                if e[1] <= pd.Timestamp(c.valuation_date)
                and e[2] <= pd.Timestamp(c.valuation_date)
            ]
            if notification <= pd.Timestamp(c.valuation_date):
                rows["events"].extend(visible)
                # Snapshot uses recorded-time order, including delayed revisions.
                known = sorted(visible, key=lambda e: (e[2], e[1]))
                paid_now = sum(e[4] for e in known if e[3] == "payment")
                reserves = [e[5] for e in known if e[3] == "reserve_revision"]
                states = [e[3] for e in visible if e[3] in ("closure", "reopening")]
                status = "closed" if states and states[-1] == "closure" else "open"
                reserve_now = (
                    0 if status == "closed" else (reserves[-1] if reserves else 0)
                )
                handlers = [e[6] for e in known if e[3] == "handler_assignment"]
                observed_handler = handlers[-1]
                if (
                    quality.random()
                    < c.missing_probability * float(expit(complexity)) * 2
                ):
                    observed_handler = None
                    rows["quality_audit"].append(
                        (cid, "handler_id", "complexity_dependent_missingness")
                    )
                if quality.random() < c.quality_error_probability:
                    status = status.upper() + " "
                    rows["quality_audit"].append((cid, "status", "inconsistent_coding"))
                rows["claims"].append(
                    (
                        cid,
                        pid,
                        notification,
                        paid_now,
                        reserve_now,
                        status,
                        observed_handler,
                        litigation,
                        selected,
                    )
                )
    tables = {
        name: pd.DataFrame(data, columns=SCHEMAS[name]) for name, data in rows.items()
    }
    for table in tables.values():
        for col in table.columns:
            if col.endswith("_date") or col in ("inception", "expiry", "date"):
                table[col] = pd.to_datetime(table[col])
    return Simulation(c, tables)
