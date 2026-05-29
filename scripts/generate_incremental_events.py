"""Generate row-level incremental source-system changes."""

from __future__ import annotations

import argparse
from pathlib import Path

try:
    from .incremental_mutations import run_incremental
    from .simulator_common import data_root
except ImportError:  # pragma: no cover - supports direct script execution.
    from incremental_mutations import run_incremental
    from simulator_common import data_root


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate incremental HR simulator source changes.")
    parser.add_argument("--output-root", default=str(data_root()), help="Root folder for generated synthetic data.")
    parser.add_argument("--seed", type=int, default=20260529, help="Deterministic random seed.")
    parser.add_argument("--scale", type=int, default=1, help="Dataset scale. Only scale 1 is currently supported.")
    parser.add_argument("--cycle", type=int, default=1, help="Cycle number used to vary deterministic mutations.")
    args = parser.parse_args()
    result = run_incremental(seed=args.seed, root=Path(args.output_root), scale=args.scale, cycle=args.cycle)
    print(
        f"Incremental generation {result['generation_run_id']} completed with "
        f"{result['action_count']} actions."
    )


if __name__ == "__main__":
    main()
