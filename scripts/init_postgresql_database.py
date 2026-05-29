"""Initialize optional PostgreSQL persistence for the HR simulator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from .postgresql_common import DDL_PATH, run_ddl
except ImportError:  # pragma: no cover - supports direct script execution.
    from postgresql_common import DDL_PATH, run_ddl


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None, help="PostgreSQL connection string. Defaults to SIMULATOR_DATABASE_URL.")
    parser.add_argument("--ddl-path", default=str(DDL_PATH), help="DDL file to execute.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    run_ddl(database_url=args.database_url, ddl_path=Path(args.ddl_path))
    print(f"Initialized PostgreSQL simulator schema from {args.ddl_path}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
