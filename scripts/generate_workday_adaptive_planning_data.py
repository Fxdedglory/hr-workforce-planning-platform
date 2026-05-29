"""Generate deterministic Workday Adaptive-like planning source data."""

from __future__ import annotations

try:
    from .simulator_common import ADAPTIVE_TABLES, table_inventory
    from .simulator_generator import generate_adaptive
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import ADAPTIVE_TABLES, table_inventory
    from simulator_generator import generate_adaptive


def main() -> None:
    generate_adaptive()
    inventory = [row for row in table_inventory() if row["table_name"] in ADAPTIVE_TABLES]
    row_count = sum(row["row_count"] for row in inventory)
    print(f"Generated Adaptive-like planning data: {row_count} rows across {len(inventory)} tables.")


if __name__ == "__main__":
    main()
