"""Generate a small deterministic incremental event batch placeholder.

The full continuous activity engine is a later milestone. This first working
implementation emits metadata that downstream tests can use to confirm that
incremental behavior is represented separately from seed generation.
"""

from __future__ import annotations

try:
    from .simulator_common import metadata_root, now_utc_iso, write_json
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import metadata_root, now_utc_iso, write_json


def main() -> None:
    payload = {
        "generation_mode": "incremental",
        "status": "planned_ready",
        "generated_at": now_utc_iso(),
        "notes": [
            "Seed data generator is implemented.",
            "Daily incremental row mutation engine remains a later milestone.",
        ],
    }
    path = metadata_root() / "incremental_latest.json"
    write_json(path, payload)
    print(f"Wrote incremental generation metadata: {path}")


if __name__ == "__main__":
    main()
