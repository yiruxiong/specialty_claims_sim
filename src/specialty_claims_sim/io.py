"""Portable exports, with metadata and an explicit truth-table boundary."""

import json
import platform
from importlib.metadata import version
from pathlib import Path

import duckdb


def export(sim, directory, formats=("parquet",)):
    if isinstance(formats, str):
        formats = (formats,)
    unknown = set(formats) - {"parquet", "csv", "duckdb"}
    if unknown:
        raise ValueError(f"Unsupported formats: {unknown}")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    dictionary = {}
    for name, table in sim.tables.items():
        dictionary[name] = {
            col: {
                "dtype": str(table[col].dtype),
                "description": describe(col),
                "role": "ground_truth"
                if name
                in ("claim_truth", "policy_truth", "full_history", "quality_audit")
                else "observed_or_contract",
            }
            for col in table
        }
        if "parquet" in formats:
            table.to_parquet(directory / f"{name}.parquet", index=False)
        if "csv" in formats:
            table.to_csv(directory / f"{name}.csv", index=False)
    if "duckdb" in formats:
        with duckdb.connect(str(directory / "simulation.duckdb")) as conn:
            for name, table in sim.tables.items():
                conn.register("_source", table)
                conn.execute(
                    f'CREATE OR REPLACE TABLE "{name}" AS SELECT * FROM _source'
                )
                conn.unregister("_source")
    (directory / "scenario.json").write_text(sim.config.model_dump_json(indent=2))
    (directory / "data_dictionary.json").write_text(json.dumps(dictionary, indent=2))
    (directory / "metadata.json").write_text(
        json.dumps(
            {
                "assumptions": sim.config.assumption_label,
                "python": platform.python_version(),
                "versions": {
                    name: version(name)
                    for name in (
                        "specialty-claims-sim",
                        "numpy",
                        "pandas",
                        "scipy",
                        "pydantic",
                        "pyarrow",
                        "duckdb",
                    )
                },
                "truth_warning": "Never use claim_truth, policy_truth, full_history or quality_audit as predictive features.",
                "rows": {k: len(v) for k, v in sim.tables.items()},
            },
            indent=2,
        )
    )
    return directory


def describe(col):
    definitions = {
        "duration_untreated": "Potential notification-to-first-closure duration in days without intervention.",
        "duration_treated": "Potential notification-to-first-closure duration in days with intervention, sharing the same exogenous noise.",
        "duration_observed": "Assigned potential duration in days; excludes later reopening.",
        "complexity": "Latent continuous confounder; unavailable to operational models.",
        "propensity": "True probability of early specialist intervention conditional on latent and observed risk.",
        "selected": "Indicator for inclusion in a biased downstream analytical sample; full population is retained.",
        "selection_probability": "True inclusion probability; selection favors complex and costly claims.",
        "ground_up_local": "Inflated ground-up occurrence loss in policy currency before financial terms.",
        "ultimate_gbp": "Ultimate indemnity at participation share in GBP, before recoveries; excludes supplier expense.",
        "amount_gbp": "Nonnegative event amount in GBP; event_type distinguishes payments, expenses and recoveries.",
        "case_reserve_gbp": "Outstanding indemnity estimate in GBP, not a reserve movement; null for non-reserve events.",
        "exposure_years": "Covered fraction of policy year starting at inception.",
        "fx_to_gbp": "Fixed scenario GBP per unit of policy currency.",
        "event_date": "Effective event timestamp.",
        "recorded_date": "Timestamp when the operational system learns the event.",
        "share": "Insurer participation fraction.",
        "limit": "Per-occurrence layer width in local currency.",
        "attachment": "Layer attachment above deductible in local currency.",
        "deductible": "Ground-up deductible in local currency.",
        "reinsurance_gbp": "Per-claim excess-of-loss recovery on insurer-share GBP indemnity.",
    }
    return definitions.get(
        col,
        col.replace("_", " ").capitalize() + ". See docs/model.md for table semantics.",
    )
