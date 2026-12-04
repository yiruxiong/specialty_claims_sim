"""All defaults are illustrative assumptions, not Markel portfolio characteristics."""

from datetime import date
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Line(StrictModel):
    frequency: float = Field(default=0.15, ge=0)
    frequency_family: Literal["poisson", "negative_binomial"] = "negative_binomial"
    dispersion: float = Field(default=2, gt=0)
    severity_family: Literal["gamma", "lognormal", "pareto", "spliced"] = "spliced"
    severity_scale: float = Field(default=100000, gt=0)
    severity_shape: float = Field(default=1.8, gt=0)
    reporting_days: float = Field(default=45, gt=0)
    settlement_days: float = Field(default=400, gt=0)
    litigation_probability: float = Field(default=0.2, ge=0, le=1)
    development_shape: float = Field(default=1.5, gt=0)
    initial_reserve_bias: float = Field(default=0.8, gt=0)


def default_lines():
    return {
        "marine": Line(reporting_days=20, settlement_days=220),
        "energy": Line(frequency=0.08, severity_scale=500000, settlement_days=500),
        "construction": Line(reporting_days=90, settlement_days=700),
        "professional_indemnity": Line(
            reporting_days=180, settlement_days=1000, litigation_probability=0.45
        ),
        "D&O": Line(
            frequency=0.06,
            reporting_days=240,
            settlement_days=1200,
            litigation_probability=0.6,
        ),
        "cyber": Line(
            frequency=0.22,
            reporting_days=7,
            settlement_days=150,
            severity_family="lognormal",
        ),
    }


class Scenario(StrictModel):
    assumption_label: Literal[
        "Illustrative; not actual Markel portfolio characteristics"
    ] = "Illustrative; not actual Markel portfolio characteristics"
    seed: int = Field(default=42, ge=0)
    n_policies: int = Field(default=2000, ge=0)
    first_year: int = Field(default=2019, ge=1900, le=2090)
    last_year: int = Field(default=2024, ge=1900, le=2090)
    valuation_date: date = date(2025, 12, 31)
    lines: dict[str, Line] = Field(default_factory=default_lines)
    inflation: float = Field(default=0.04, gt=-1)
    calendar_effects: dict[int, float] = Field(default_factory=dict)
    hierarchy_sd: float = Field(default=0.35, ge=0)
    correlation: float = Field(default=0.25, ge=0, lt=1)
    catastrophe_rate: float = Field(default=0.6, ge=0)
    catastrophe_hit_probability: float = Field(default=0.08, ge=0, le=1)
    catastrophe_scale: float = Field(default=1000000, gt=0)
    currencies: dict[str, float] = Field(
        default_factory=lambda: {"GBP": 1.0, "USD": 0.79, "EUR": 0.86}
    )
    deductible: float = Field(default=10000, ge=0)
    attachment: float = Field(default=0, ge=0)
    limit: float = Field(default=2000000, gt=0)
    share: float = Field(default=0.5, gt=0, le=1)
    reinsurance_attachment_gbp: float = Field(default=250000, ge=0)
    reinsurance_limit_gbp: float = Field(default=1000000, ge=0)
    intervention_log_effect: float = -0.25
    reopening_probability: float = Field(default=0.05, ge=0, le=1)
    missing_probability: float = Field(default=0.05, ge=0, le=1)
    quality_error_probability: float = Field(default=0.02, ge=0, le=1)
    selection_strength: float = Field(default=0.6, ge=0)

    @model_validator(mode="after")
    def valid(self):
        if self.last_year < self.first_year or not self.lines or not self.currencies:
            raise ValueError("Require ordered years and nonempty lines/currencies")
        if any(v <= 0 for v in self.currencies.values()) or any(
            v <= 0 for v in self.calendar_effects.values()
        ):
            raise ValueError("FX and calendar multipliers must be positive")
        if self.valuation_date < date(self.first_year, 1, 1):
            raise ValueError("Valuation predates portfolio")
        return self

    @classmethod
    def load(cls, path):
        with open(path) as f:
            return cls.model_validate(yaml.safe_load(f) or {})
