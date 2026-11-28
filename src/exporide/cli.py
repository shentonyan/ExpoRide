from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from .config import Config
from .data import load_sensor_csv
from .pipeline import run_pipeline, write_outputs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="exporide", description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="Run the deterministic synthetic demonstration")
    demo.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    demo.add_argument("--output", type=Path, default=Path("outputs"))
    demo.add_argument(
        "--dashboard", type=Path, default=Path("dashboard/public/data/dashboard.json")
    )

    validate = subparsers.add_parser("validate-data", help="Validate a privacy-safe sensor CSV")
    validate.add_argument("input", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "validate-data":
        _, metadata = load_sensor_csv(args.input)
        print(json.dumps(metadata, indent=2, sort_keys=True))
        return 0
    if args.command == "demo":
        config = Config.from_yaml(args.config)
        result = run_pipeline(config)
        write_outputs(result, args.output, args.dashboard)
        print(json.dumps(result.metrics, indent=2, sort_keys=True))
        return 0
    raise AssertionError("Unhandled command")


if __name__ == "__main__":
    raise SystemExit(main())
