"""Generate deterministic ADP-like workforce source data."""

from __future__ import annotations

try:
    from .simulator_common import ADP_TABLES, table_inventory
    from .simulator_generator import generate_adp
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import ADP_TABLES, table_inventory
    from simulator_generator import generate_adp


def main() -> None:
    generate_adp()
    inventory = [row for row in table_inventory() if row["table_name"] in ADP_TABLES]
    row_count = sum(row["row_count"] for row in inventory)
    print(f"Generated ADP-like workforce data: {row_count} rows across {len(inventory)} tables.")


if __name__ == "__main__":
    main()
