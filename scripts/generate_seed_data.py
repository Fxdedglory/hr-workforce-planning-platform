"""Generate deterministic ADP-like and Adaptive-like seed data."""

from __future__ import annotations

import argparse
from pathlib import Path

try:
    from .simulator_common import data_root
    from .simulator_generator import generate_all
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import data_root
    from simulator_generator import generate_all


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", default=str(data_root()))
    parser.add_argument("--seed", type=int, default=20260529)
    parser.add_argument("--scale", type=int, default=None)
    parser.add_argument("--profile", choices=["demo", "small", "medium", "large", "enterprise"], default="demo")
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--end-date", default=None)
    args = parser.parse_args()

    result = generate_all(
        seed=args.seed,
        root=Path(args.output_root),
        scale=args.scale,
        profile=args.profile,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    table_count = len(result["status"]["tables_written"])
    row_count = sum(row["row_count"] for row in result["status"]["tables_written"])
    print(f"Generated deterministic seed data: {row_count} rows across {table_count} tables.")


if __name__ == "__main__":
    main()
