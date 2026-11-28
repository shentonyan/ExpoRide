from __future__ import annotations

import argparse
from pathlib import Path

from exporide.cli import main

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    parser.add_argument(
        "--dashboard", type=Path, default=Path("dashboard/public/data/dashboard.json")
    )
    arguments = parser.parse_args()
    raise SystemExit(
        main(
            [
                "demo",
                "--config",
                str(arguments.config),
                "--output",
                str(arguments.output),
                "--dashboard",
                str(arguments.dashboard),
            ]
        )
    )
