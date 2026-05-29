"""Generate deterministic ADP-like and Adaptive-like seed data."""

from __future__ import annotations

try:
    from .simulator_generator import generate_all
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_generator import generate_all


def main() -> None:
    result = generate_all()
    table_count = len(result["status"]["tables_written"])
    row_count = sum(row["row_count"] for row in result["status"]["tables_written"])
    print(f"Generated deterministic seed data: {row_count} rows across {table_count} tables.")


if __name__ == "__main__":
    main()
