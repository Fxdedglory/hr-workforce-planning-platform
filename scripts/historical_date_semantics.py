"""Apply business-date semantics to generated HR historical seed data."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from pathlib import Path
from typing import Any

try:
    from .simulator_common import (
        ADAPTIVE_TABLES,
        csv_path,
        metadata_root,
        read_csv,
        write_csv,
        write_json,
    )
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import (
        ADAPTIVE_TABLES,
        csv_path,
        metadata_root,
        read_csv,
        write_csv,
        write_json,
    )

ADP_DATE_FIELDS: dict[str, list[str]] = {
    "adp_hiring_events": ["event_date"],
    "adp_termination_events": ["event_date"],
    "adp_transfer_events": ["event_date", "effective_date"],
    "adp_promotion_events": ["event_date", "effective_date"],
    "adp_performance_reviews": ["review_period_start", "review_period_end", "review_date"],
    "adp_training_records": ["assigned_date", "completion_date"],
    "adp_compliance_certifications": ["issued_date"],
    "adp_pto_balances": ["balance_as_of_date"],
    "adp_absence_requests": ["request_date", "absence_start_date"],
    "adp_shift_schedules": ["schedule_start_date"],
}

ADP_OFFSET_FIELDS: dict[str, dict[str, int]] = {
    "adp_training_records": {"due_date": 30},
    "adp_compliance_certifications": {"expiration_date": 365},
    "adp_absence_requests": {"absence_end_date": 2},
    "adp_shift_schedules": {"schedule_end_date": 13},
}


def _month_starts(start_date: date, end_date: date) -> list[date]:
    current = date(start_date.year, start_date.month, 1)
    months: list[date] = []
    while current <= end_date:
        months.append(current)
        current = date(current.year + (current.month // 12), (current.month % 12) + 1, 1)
    return months


def _end_of_month(value: date) -> date:
    return date(value.year, value.month, monthrange(value.year, value.month)[1])


def _spread_date(index: int, count: int, start_date: date, end_date: date) -> date:
    if count <= 1:
        return start_date
    total_days = max((end_date - start_date).days, 0)
    return start_date + timedelta(days=round(index * total_days / (count - 1)))


def _rewrite_generic(path: Path, fields: list[str], offsets: dict[str, int], start_date: date, end_date: date) -> dict[str, Any]:
    rows = read_csv(path)
    if not rows:
        return {"table": path.stem, "row_count": 0, "fields": fields, "status": "empty"}

    for index, row in enumerate(rows):
        business_date = _spread_date(index, len(rows), start_date, end_date)
        for field in fields:
            if field in row:
                row[field] = business_date.isoformat()
        anchor = next((row[field] for field in fields if row.get(field)), business_date.isoformat())
        anchor_date = date.fromisoformat(anchor[:10])
        for field, days in offsets.items():
            if field in row:
                row[field] = (anchor_date + timedelta(days=days)).isoformat()

    write_csv(path, rows, list(rows[0].keys()))
    all_fields = [*fields, *offsets.keys()]
    observed = [row[field][:10] for row in rows for field in all_fields if row.get(field)]
    return {
        "table": path.stem,
        "row_count": len(rows),
        "fields": all_fields,
        "earliest_date": min(observed) if observed else None,
        "latest_date": max(observed) if observed else None,
        "status": "updated",
    }


def _rewrite_payroll(root: Path, start_date: date, end_date: date) -> list[dict[str, Any]]:
    run_path = csv_path("adp", "adp_payroll_runs", root)
    runs = read_csv(run_path)
    if not runs:
        return [{"table": "adp_payroll_runs", "row_count": 0, "status": "empty"}]

    run_dates: dict[str, dict[str, str]] = {}
    for index, run in enumerate(runs):
        period_end = _spread_date(index, len(runs), start_date + timedelta(days=13), end_date)
        period_start = period_end - timedelta(days=13)
        check_date = min(period_end + timedelta(days=5), end_date + timedelta(days=5))
        run["period_start_date"] = period_start.isoformat()
        run["period_end_date"] = period_end.isoformat()
        run["check_date"] = check_date.isoformat()
        run_dates[run["payroll_run_id"]] = {
            "period_start_date": run["period_start_date"],
            "period_end_date": run["period_end_date"],
            "check_date": run["check_date"],
        }
    write_csv(run_path, runs, list(runs[0].keys()))

    for table in ["adp_pay_statements", "adp_timecards"]:
        path = csv_path("adp", table, root)
        rows = read_csv(path)
        for row in rows:
            dates = run_dates.get(row.get("payroll_run_id", ""))
            if not dates:
                continue
            row["period_start_date"] = dates["period_start_date"]
            row["period_end_date"] = dates["period_end_date"]
            if "check_date" in row:
                row["check_date"] = dates["check_date"]
        if rows:
            write_csv(path, rows, list(rows[0].keys()))

    timecard_dates = {row["timecard_id"]: row["period_start_date"] for row in read_csv(csv_path("adp", "adp_timecards", root))}
    for table, date_field in [("adp_timecard_lines", "work_date"), ("adp_attendance_events", "event_date"), ("adp_overtime_events", "week_start_date")]:
        path = csv_path("adp", table, root)
        rows = read_csv(path)
        for index, row in enumerate(rows):
            anchor = timecard_dates.get(row.get("timecard_id", ""))
            if anchor:
                row[date_field] = (date.fromisoformat(anchor) + timedelta(days=index % 10)).isoformat()
        if rows:
            write_csv(path, rows, list(rows[0].keys()))

    return [
        {
            "table": "adp_payroll_runs",
            "row_count": len(runs),
            "fields": ["period_start_date", "period_end_date", "check_date"],
            "earliest_date": min(row["period_start_date"] for row in runs),
            "latest_date": max(row["period_end_date"] for row in runs),
            "status": "updated",
        }
    ]


def _rewrite_planning_periods(root: Path, start_date: date, end_date: date) -> list[dict[str, str]]:
    path = csv_path("workday_adaptive", "adaptive_planning_periods", root)
    existing = read_csv(path)
    template = existing[0] if existing else {}
    periods: list[dict[str, str]] = []
    for month_start in _month_starts(start_date, end_date):
        period_id = f"PER-{month_start.year}-{month_start.month:02d}"
        period_end = min(_end_of_month(month_start), end_date)
        row = {key: "" for key in template}
        row.update(template)
        row.update(
            {
                "planning_period_id": period_id,
                "period_name": f"{month_start.year}-{month_start.month:02d}",
                "fiscal_year": str(month_start.year),
                "fiscal_quarter": f"Q{((month_start.month - 1) // 3) + 1}",
                "fiscal_month": f"{month_start.month:02d}",
                "period_start_date": max(month_start, start_date).isoformat(),
                "period_end_date": period_end.isoformat(),
                "period_status": "actualized" if period_end < end_date else "forecast",
                "source_record_id": period_id,
            }
        )
        periods.append(row)
    if periods:
        write_csv(path, periods, list(periods[0].keys()))
    return periods


def _rewrite_adaptive_references(root: Path, periods: list[dict[str, str]]) -> list[dict[str, Any]]:
    if not periods:
        return []
    period_ids = [row["planning_period_id"] for row in periods]
    updated: list[dict[str, Any]] = []
    for table in ADAPTIVE_TABLES:
        if table == "adaptive_planning_periods":
            continue
        path = csv_path("workday_adaptive", table, root)
        rows = read_csv(path)
        if not rows or "planning_period_id" not in rows[0]:
            continue
        for index, row in enumerate(rows):
            row["planning_period_id"] = period_ids[index % len(period_ids)]
        write_csv(path, rows, list(rows[0].keys()))
        updated.append({"table": table, "row_count": len(rows), "fields": ["planning_period_id"], "status": "updated"})
    return updated


def apply_historical_date_semantics(root: Path, start_date: date, end_date: date, batch_id: str) -> dict[str, Any]:
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date")

    tables: list[dict[str, Any]] = []
    tables.extend(_rewrite_payroll(root, start_date, end_date))
    for table, fields in ADP_DATE_FIELDS.items():
        tables.append(_rewrite_generic(csv_path("adp", table, root), fields, ADP_OFFSET_FIELDS.get(table, {}), start_date, end_date))

    periods = _rewrite_planning_periods(root, start_date, end_date)
    tables.append(
        {
            "table": "adaptive_planning_periods",
            "row_count": len(periods),
            "fields": ["period_start_date", "period_end_date"],
            "earliest_date": start_date.isoformat(),
            "latest_date": end_date.isoformat(),
            "status": "updated",
        }
    )
    tables.extend(_rewrite_adaptive_references(root, periods))

    manifest = {
        "batch_id": batch_id,
        "source_system": "hr",
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "strategy": "payroll_and_planning_dates_spread_across_requested_window",
        "tables": tables,
    }
    write_json(metadata_root(root) / "historical_semantics_manifest.json", manifest)
    return manifest
