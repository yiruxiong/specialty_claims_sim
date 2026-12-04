import json

import duckdb
import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from specialty_claims_sim import Line, Scenario, diagnostics, simulate, validate
from specialty_claims_sim.distributions import frequency, layer_loss, severity_ppf


@pytest.fixture(scope="module")
def result():
    return simulate(
        Scenario(
            n_policies=400,
            lines={"marine": Line(frequency=2)},
            reopening_probability=1,
            catastrophe_rate=3,
        )
    )


def test_repeatability_and_structure(result):
    other = simulate(result.config)
    for name in result.tables:
        pd.testing.assert_frame_equal(result.tables[name], other.tables[name])
    assert validate(result)["valid"]
    assert len(result.tables["claim_truth"]) > 400


def test_frequency_moments():
    rng = np.random.default_rng(8)
    for family, var in [("poisson", 3), ("negative_binomial", 7.5)]:
        counts = frequency(rng, np.full(100000, 3.0), family, 2)
        assert abs(counts.mean() - 3) < 0.04
        assert abs(counts.var() - var) < 0.2


@pytest.mark.parametrize("family", ["gamma", "lognormal", "pareto", "spliced"])
def test_severity_quantiles(family):
    q = severity_ppf(np.array([0.01, 0.5, 0.9, 0.99]), family, 100, 2)
    assert np.isfinite(q).all() and (np.diff(q) > 0).all()


def test_splice_continuity():
    q = severity_ppf(np.array([0.9 - 1e-9, 0.9 + 1e-9]), "spliced", 100, 2)
    assert q[1] - q[0] < 1e-4


def test_terms():
    np.testing.assert_allclose(
        layer_loss([50, 150, 500], 50, 50, 200, 0.25), [0, 12.5, 50]
    )


def test_truth_and_censoring(result):
    t = result.tables
    truth = t["claim_truth"]
    np.testing.assert_allclose(
        truth.duration_treated,
        truth.duration_untreated * np.exp(result.config.intervention_log_effect),
    )
    np.testing.assert_allclose(
        truth.duration_observed,
        np.where(truth.treatment, truth.duration_treated, truth.duration_untreated),
    )
    assert (
        t["events"].recorded_date <= pd.Timestamp(result.config.valuation_date)
    ).all()
    assert set(t["events"].claim_id) <= set(t["claims"].claim_id)
    assert (truth.reinsurance_gbp <= truth.ultimate_gbp).all()
    assert {
        "reopening",
        "closure",
        "handler_assignment",
        "legal_involvement",
        "supplier_cost",
        "reinsurance_recovery",
        "document",
    } <= set(t["full_history"].event_type)
    paid = (
        t["events"].query("event_type=='payment'").groupby("claim_id").amount_gbp.sum()
    )
    np.testing.assert_allclose(
        t["claims"].paid_gbp, paid.reindex(t["claims"].claim_id, fill_value=0)
    )


def test_observation_changes_preserve_truth(result):
    cfg = result.config.model_copy(
        update={"missing_probability": 1.0, "quality_error_probability": 1.0}
    )
    altered = simulate(cfg)
    cols = [c for c in result.tables["claim_truth"] if c != "selected"]
    pd.testing.assert_frame_equal(
        result.tables["claim_truth"][cols], altered.tables["claim_truth"][cols]
    )
    assert altered.tables["claims"].handler_id.isna().any()
    assert altered.tables["claims"].status.str.endswith(" ").all()


@pytest.mark.parametrize("n", [0, 20])
def test_exports(tmp_path, n):
    result = simulate(Scenario(n_policies=n))
    validate(result)
    result.export(tmp_path, ("csv", "parquet", "duckdb"))
    with duckdb.connect(str(tmp_path / "simulation.duckdb")) as conn:
        for name, frame in result.tables.items():
            assert conn.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0] == len(
                frame
            )
            assert len(pd.read_parquet(tmp_path / f"{name}.parquet")) == len(frame)
            assert len(pd.read_csv(tmp_path / f"{name}.csv")) == len(frame)
    assert (
        "Illustrative"
        in json.loads((tmp_path / "metadata.json").read_text())["assumptions"]
    )


def test_config_and_zero_frequency():
    with pytest.raises(ValidationError):
        Scenario(share=2)
    with pytest.raises(ValidationError):
        Scenario(currencies={"USD": 0})
    with pytest.raises(ValidationError):
        Scenario(typo=1)
    result = simulate(
        Scenario(n_policies=50, catastrophe_rate=0, lines={"cyber": Line(frequency=0)})
    )
    assert diagnostics(result)["claim_count"] == 0
    validate(result)


def test_inflation_fx_and_catastrophe():
    base = Scenario(
        n_policies=300,
        first_year=2020,
        last_year=2020,
        lines={"energy": Line(frequency=1)},
        currencies={"USD": 1},
        deductible=0,
        limit=1e15,
        share=1,
        catastrophe_rate=0,
    )
    a = simulate(base).tables["claim_truth"]
    b = simulate(base.model_copy(update={"currencies": {"USD": 2}})).tables[
        "claim_truth"
    ]
    np.testing.assert_allclose(b.ultimate_gbp, a.ultimate_gbp * 2)
    d = simulate(base.model_copy(update={"calendar_effects": {2020: 1.5}})).tables[
        "claim_truth"
    ]
    np.testing.assert_allclose(d.ground_up_local, a.ground_up_local * 1.5)
    cats = simulate(
        base.model_copy(
            update={"catastrophe_rate": 20.0, "catastrophe_hit_probability": 1.0}
        )
    ).tables["claim_truth"]
    assert cats.catastrophe_id.ne("").any()


def test_ibnr_excludes_future_occurrences():
    s = simulate(Scenario(n_policies=500, valuation_date="2021-12-31"))
    d = diagnostics(s)
    assert (
        d["claim_count"] == d["reported_claims"] + d["ibnr_claims"] + d["future_claims"]
    )
    assert d["future_claims"] > 0


def test_validation_detects_corruption(result):
    from copy import deepcopy

    broken = deepcopy(result)
    broken.tables["full_history"].loc[0, "amount_gbp"] = -1
    with pytest.raises(ValueError, match="negative amount"):
        validate(broken)


def test_all_lines_present_and_limits():
    s = simulate(Scenario(n_policies=500))
    assert set(s.tables["policies"].line) == set(s.config.lines)
    truth = s.tables["claim_truth"].merge(s.tables["policies"], on="policy_id")
    assert (
        truth.ultimate_gbp <= truth["limit"] * truth.share * truth.fx_to_gbp + 1e-8
    ).all()
