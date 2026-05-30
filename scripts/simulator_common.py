"""Shared file, metadata, and table helpers for the simulator."""

from __future__ import annotations

import csv
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BATCH_ID = "seed_20260529_090000"
BASE_EXTRACTED_AT = "2026-05-29T09:00:00Z"


ADP_TABLES = [
    "adp_companies",
    "adp_sites",
    "adp_departments",
    "adp_job_families",
    "adp_job_profiles",
    "adp_positions",
    "adp_workers",
    "adp_worker_assignments",
    "adp_managers",
    "adp_employment_status_history",
    "adp_compensation",
    "adp_payroll_runs",
    "adp_pay_statements",
    "adp_pay_statement_lines",
    "adp_earnings",
    "adp_deductions",
    "adp_taxes",
    "adp_benefit_enrollments",
    "adp_timecards",
    "adp_timecard_lines",
    "adp_attendance_events",
    "adp_absence_requests",
    "adp_pto_balances",
    "adp_shift_schedules",
    "adp_overtime_events",
    "adp_hiring_events",
    "adp_termination_events",
    "adp_transfer_events",
    "adp_promotion_events",
    "adp_performance_reviews",
    "adp_training_records",
    "adp_compliance_certifications",
]

ADAPTIVE_TABLES = [
    "adaptive_versions",
    "adaptive_scenarios",
    "adaptive_accounts",
    "adaptive_levels",
    "adaptive_departments",
    "adaptive_planning_periods",
    "adaptive_headcount_plan",
    "adaptive_workforce_plan_lines",
    "adaptive_labor_budget",
    "adaptive_compensation_plan",
    "adaptive_hiring_plan",
    "adaptive_attrition_plan",
    "adaptive_overtime_forecast",
    "adaptive_benefits_forecast",
    "adaptive_payroll_tax_forecast",
    "adaptive_department_budget",
    "adaptive_site_workforce_forecast",
    "adaptive_plan_actual_bridge",
    "adaptive_variance_explanations",
]


def resolve_repo_path(value: str | os.PathLike[str]) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def data_root() -> Path:
    return resolve_repo_path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic"))


def adp_root(root: Path | None = None) -> Path:
    return (root or data_root()) / "adp"


def adaptive_root(root: Path | None = None) -> Path:
    return (root or data_root()) / "workday_adaptive"


def export_root(root: Path | None = None) -> Path:
    configured = os.getenv("SIMULATOR_EXPORT_ROOT")
    if configured and root is None:
        return resolve_repo_path(configured)
    return (root or data_root()) / "exports"


def metadata_root(root: Path | None = None) -> Path:
    return (root or data_root()) / "metadata"


def ensure_data_roots(root: Path | None = None) -> None:
    for path in [
        adp_root(root),
        adaptive_root(root),
        export_root(root),
        metadata_root(root),
    ]:
        path.mkdir(parents=True, exist_ok=True)


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def csv_path(domain: str, table_name: str, root: Path | None = None) -> Path:
    if domain == "adp":
        return adp_root(root) / f"{table_name}.csv"
    if domain == "workday_adaptive":
        return adaptive_root(root) / f"{table_name}.csv"
    raise ValueError(f"Unknown domain: {domain}")


def add_source_metadata(
    row: dict[str, Any],
    source_system: str,
    batch_id: str = DEFAULT_BATCH_ID,
    created_at: str = BASE_EXTRACTED_AT,
    updated_at: str = BASE_EXTRACTED_AT,
    extracted_at: str = BASE_EXTRACTED_AT,
    record_status: str = "active",
) -> dict[str, Any]:
    enriched = dict(row)
    source_record_id = enriched.get("source_record_id")
    if source_record_id is None:
        source_record_id = next((enriched[key] for key in enriched if key.endswith("_id")), "")
    enriched.setdefault("source_system", source_system)
    enriched.setdefault("source_record_id", str(source_record_id))
    enriched.setdefault("created_at", created_at)
    enriched.setdefault("updated_at", updated_at)
    enriched.setdefault("source_created_at", enriched["created_at"])
    enriched.setdefault("source_updated_at", enriched["updated_at"])
    enriched.setdefault("extracted_at", extracted_at)
    enriched.setdefault("ingestion_batch_id", batch_id)
    enriched.setdefault("extraction_batch_id", batch_id)
    enriched.setdefault("generated_at", extracted_at)
    enriched.setdefault("record_status", record_status)
    return enriched


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        seen: set[str] = set()
        for row in rows:
            for key in row:
                if key not in seen:
                    seen.add(key)
                    fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def read_table(domain: str, table_name: str, root: Path | None = None) -> list[dict[str, str]]:
    return read_csv(csv_path(domain, table_name, root))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def read_json_list(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("runs"), list):
        return payload["runs"]
    return []


def count_rows(path: Path) -> int:
    return len(read_csv(path))


def checksum_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def table_inventory(root: Path | None = None) -> list[dict[str, Any]]:
    inventory: list[dict[str, Any]] = []
    for domain, table_names in [("adp", ADP_TABLES), ("workday_adaptive", ADAPTIVE_TABLES)]:
        for table_name in table_names:
            path = csv_path(domain, table_name, root)
            inventory.append(
                {
                    "source_system": "adp_like" if domain == "adp" else "workday_adaptive_like",
                    "domain": domain,
                    "table_name": table_name,
                    "path": str(path),
                    "exists": path.exists(),
                    "row_count": count_rows(path) if path.exists() else 0,
                    "checksum": checksum_file(path) if path.exists() else None,
                }
            )
    return inventory


def write_generation_status(payload: dict[str, Any], root: Path | None = None) -> Path:
    status_path = metadata_root(root) / "generation_status.json"
    write_json(status_path, payload)
    return status_path


def run_history_path(root: Path | None = None) -> Path:
    return metadata_root(root) / "run_history.json"


def append_run_history(payload: dict[str, Any], root: Path | None = None) -> Path:
    path = run_history_path(root)
    rows = read_json_list(path)
    rows.append(payload)
    write_json(path, {"runs": rows[-250:]})
    return path


def read_run_history(root: Path | None = None) -> list[dict[str, Any]]:
    payload = read_json(run_history_path(root))
    runs = payload.get("runs", [])
    return runs if isinstance(runs, list) else []


def write_validation_status(payload: dict[str, Any], root: Path | None = None) -> Path:
    status_path = metadata_root(root) / "validation_latest.json"
    write_json(status_path, payload)
    return status_path


def latest_file_timestamp(paths: Iterable[Path]) -> str | None:
    mtimes = [path.stat().st_mtime for path in paths if path.exists()]
    if not mtimes:
        return None
    return datetime.fromtimestamp(max(mtimes), timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
