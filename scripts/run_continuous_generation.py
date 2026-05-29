"""Run the HR simulator as a living source system."""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any

try:
    from .export_source_batches import create_export_batch
    from .incremental_mutations import run_incremental
    from .simulator_common import append_run_history, data_root, export_root, metadata_root, now_utc_iso, write_json, read_json
    from .validate_hr_data import validate_all
except ImportError:  # pragma: no cover - supports direct script execution.
    from export_source_batches import create_export_batch
    from incremental_mutations import run_incremental
    from simulator_common import append_run_history, data_root, export_root, metadata_root, now_utc_iso, write_json, read_json
    from validate_hr_data import validate_all


MIN_INTERVAL_SECONDS = 5
MAX_CYCLES = 100


def continuous_status_path(root: Path | None = None) -> Path:
    return metadata_root(root) / "continuous_status.json"


def continuous_stop_file(root: Path | None = None) -> Path:
    return metadata_root(root) / "STOP_CONTINUOUS"


def continuous_log_path() -> Path:
    path = Path("logs") / "continuous_generation.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def read_continuous_status(root: Path | None = None) -> dict[str, Any]:
    payload = read_json(continuous_status_path(root))
    return payload if payload else {"status": "stopped", "message": "No continuous generation run has been recorded."}


def write_continuous_status(payload: dict[str, Any], root: Path | None = None) -> None:
    write_json(continuous_status_path(root), payload)


def request_continuous_stop(root: Path | None = None) -> dict[str, Any]:
    timestamp = now_utc_iso()
    stop_file = continuous_stop_file(root)
    stop_file.parent.mkdir(parents=True, exist_ok=True)
    stop_file.write_text(f"stop requested at {timestamp}\n", encoding="utf-8")
    status_payload = read_continuous_status(root)
    status_payload.update({"status": "stop_requested", "stop_requested_at": timestamp, "stop_file": str(stop_file)})
    write_continuous_status(status_payload, root)
    return status_payload


def _log(message: str) -> None:
    with continuous_log_path().open("a", encoding="utf-8") as handle:
        handle.write(message + "\n")


def _validate_guardrails(interval_seconds: int, cycles: int | None, infinite: bool) -> None:
    if infinite:
        if interval_seconds < MIN_INTERVAL_SECONDS:
            raise ValueError(f"Infinite mode requires interval_seconds >= {MIN_INTERVAL_SECONDS}.")
        return
    if cycles is None:
        raise ValueError("Finite continuous generation requires --cycles.")
    if cycles < 1:
        raise ValueError("Cycles must be at least 1.")
    if cycles > MAX_CYCLES:
        raise ValueError(f"Cycles must be <= {MAX_CYCLES}.")
    if cycles > 1 and interval_seconds < MIN_INTERVAL_SECONDS:
        raise ValueError(f"Runs with more than one cycle require interval_seconds >= {MIN_INTERVAL_SECONDS}.")


def run_continuous_generation(
    interval_seconds: int = MIN_INTERVAL_SECONDS,
    cycles: int | None = 1,
    seed: int = 20260529,
    scale: int = 1,
    root: Path | None = None,
    exports_root: Path | None = None,
    infinite: bool = False,
    stop_file: Path | None = None,
    validate_each_cycle: bool = True,
    export_each_cycle: bool = True,
) -> dict[str, Any]:
    root = root or data_root()
    exports_root = exports_root or export_root(root)
    stop_file = stop_file or continuous_stop_file(root)
    _validate_guardrails(interval_seconds, cycles, infinite)
    if stop_file.exists():
        stop_file.unlink()

    started_at = now_utc_iso()
    run_id = "continuous_" + started_at.replace("-", "").replace(":", "").replace("T", "_").replace("Z", "")
    status_payload: dict[str, Any] = {
        "continuous_run_id": run_id,
        "status": "running",
        "started_at": started_at,
        "updated_at": started_at,
        "interval_seconds": interval_seconds,
        "cycles_requested": "infinite" if infinite else cycles,
        "cycles_completed": 0,
        "seed": seed,
        "scale": scale,
        "output_root": str(root),
        "export_root": str(exports_root),
        "stop_file": str(stop_file),
        "latest_cycle": None,
        "log_path": str(continuous_log_path()),
    }
    write_continuous_status(status_payload, root)
    _log(f"{started_at} {run_id} started interval={interval_seconds} cycles={status_payload['cycles_requested']}")

    cycle = 0
    try:
        while infinite or cycle < int(cycles or 0):
            if stop_file.exists():
                status_payload["status"] = "stopped"
                status_payload["stop_reason"] = "stop_file"
                break
            cycle += 1
            cycle_started = now_utc_iso()
            generation = run_incremental(seed=seed, root=root, scale=scale, cycle=cycle)
            validation = validate_all(root=root) if validate_each_cycle else {"validation_status": "not_run", "error_count": 0, "warning_count": 0}
            manifest = (
                create_export_batch(root=root, export_root_override=exports_root, batch_id=f"{run_id}_cycle_{cycle:03d}")
                if export_each_cycle
                else {}
            )
            cycle_status = {
                "cycle": cycle,
                "started_at": cycle_started,
                "completed_at": now_utc_iso(),
                "generation_run_id": generation["generation_run_id"],
                "action_count": generation["action_count"],
                "validation_status": validation.get("validation_status"),
                "errors": validation.get("error_count", 0),
                "warnings": validation.get("warning_count", 0),
                "extraction_batch_id": manifest.get("extraction_batch_id", ""),
                "row_count": sum(row["row_count"] for row in generation["tables_written"]),
            }
            status_payload.update(
                {
                    "status": "running",
                    "updated_at": cycle_status["completed_at"],
                    "cycles_completed": cycle,
                    "latest_cycle": cycle_status,
                }
            )
            write_continuous_status(status_payload, root)
            _log(
                f"{cycle_status['completed_at']} {run_id} cycle={cycle} "
                f"actions={cycle_status['action_count']} validation={cycle_status['validation_status']} "
                f"export={cycle_status['extraction_batch_id']}"
            )
            if not infinite and cycle >= int(cycles or 0):
                break
            time.sleep(interval_seconds)
        if status_payload.get("status") == "running":
            status_payload["status"] = "completed"
    except Exception as exc:
        status_payload["status"] = "failed"
        status_payload["error"] = str(exc)
        raise
    finally:
        status_payload["completed_at"] = now_utc_iso()
        status_payload["updated_at"] = status_payload["completed_at"]
        write_continuous_status(status_payload, root)
        append_run_history(
            {
                "run_id": run_id,
                "run_type": "continuous",
                "mode": "infinite" if infinite else "finite",
                "status": status_payload["status"],
                "generated_at": status_payload["completed_at"],
                "row_count": status_payload.get("latest_cycle", {}).get("row_count", 0) if status_payload.get("latest_cycle") else 0,
                "table_count": 0,
                "errors": status_payload.get("latest_cycle", {}).get("errors", 0) if status_payload.get("latest_cycle") else 0,
                "warnings": status_payload.get("latest_cycle", {}).get("warnings", 0) if status_payload.get("latest_cycle") else 0,
                "extraction_batch_id": status_payload.get("latest_cycle", {}).get("extraction_batch_id", "") if status_payload.get("latest_cycle") else "",
                "cycles_completed": status_payload.get("cycles_completed", 0),
            },
            root,
        )
        _log(f"{status_payload['completed_at']} {run_id} {status_payload['status']} cycles={status_payload.get('cycles_completed', 0)}")
    return status_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Run continuous HR simulator generation.")
    parser.add_argument("--interval-seconds", type=int, default=MIN_INTERVAL_SECONDS)
    parser.add_argument("--cycles", type=int, default=1)
    parser.add_argument("--seed", type=int, default=20260529)
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--output-root", default=str(data_root()))
    parser.add_argument("--export-root", default=None)
    parser.add_argument("--infinite", action="store_true", help="Explicitly opt into infinite mode.")
    parser.add_argument("--stop-file", default=None, help="Path to a stop file checked before every cycle.")
    parser.add_argument("--no-validate", action="store_true")
    parser.add_argument("--no-export", action="store_true")
    args = parser.parse_args()

    status_payload = run_continuous_generation(
        interval_seconds=args.interval_seconds,
        cycles=args.cycles,
        seed=args.seed,
        scale=args.scale,
        root=Path(args.output_root),
        exports_root=Path(args.export_root) if args.export_root else None,
        infinite=args.infinite,
        stop_file=Path(args.stop_file) if args.stop_file else None,
        validate_each_cycle=not args.no_validate,
        export_each_cycle=not args.no_export,
    )
    print(
        f"Continuous generation {status_payload['continuous_run_id']} "
        f"{status_payload['status']} after {status_payload['cycles_completed']} cycles."
    )


if __name__ == "__main__":
    main()

