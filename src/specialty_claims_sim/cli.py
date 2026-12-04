import argparse
import json

from . import Scenario, diagnostics, simulate, validate


def main():
    parser = argparse.ArgumentParser(
        description="Illustrative specialty insurance simulator, not Markel data"
    )
    parser.add_argument("--config")
    parser.add_argument("--out", default="outputs/default")
    parser.add_argument(
        "--formats",
        nargs="+",
        choices=["parquet", "csv", "duckdb"],
        default=["parquet"],
    )
    args = parser.parse_args()
    result = simulate(Scenario.load(args.config) if args.config else Scenario())
    validate(result)
    result.export(args.out, args.formats)
    print(json.dumps(diagnostics(result), indent=2))


if __name__ == "__main__":
    main()
