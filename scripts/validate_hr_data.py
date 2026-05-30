"""Validate generated HR workforce simulator data."""

from __future__ import annotations

import argparse
import re
from collections import defaultdict
from math import isclose
from pathlib import Path
from typing import Any

try:
    from .simulator_common import (
        ADAPTIVE_TABLES,
        ADP_TABLES,
        csv_path,
        data_root,
        append_run_history,
        now_utc_iso,
        read_table,
        table_inventory,
        write_validation_status,
    )
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import (
        ADAPTIVE_TABLES,
        ADP_TABLES,
        csv_path,
        data_root,
        append_run_history,
        now_utc_iso,
        read_table,
        table_inventory,
        write_validation_status,
    )


def _issue(severity: str, check: str, message: str, table: str = "", row_id: str = "") -> dict[str, str]:
    return {
        "severity": severity,
        "check": check,
        "table": table,
        "row_id": row_id,
        "message": message,
    }


def _as_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def _load_tables(root: Path) -> dict[str, list[dict[str, str]]]:
    return {
        **{table: read_table("adp", table, root) for table in ADP_TABLES},
        **{table: read_table("workday_adaptive", table, root) for table in ADAPTIVE_TABLES},
    }


EXPECTED_SITE_IDS = {
    "SITE-ALACHUA",
    "SITE-WLAF",
    "SITE-EP",
    "SITE-GLENCOE",
    "SITE-NEUNK",
    "SITE-GLASGOW",
    "SITE-MARTON",
}

COMMON_METADATA_FIELDS = {
    "source_system",
    "source_record_id",
    "created_at",
    "updated_at",
    "source_created_at",
    "source_updated_at",
    "extracted_at",
    "ingestion_batch_id",
    "extraction_batch_id",
    "generated_at",
}
VALID_SOURCE_SYSTEMS = {"adp_like", "workday_adaptive_like"}


def validate_required_files(root: Path) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    for domain, tables in [("adp", ADP_TABLES), ("workday_adaptive", ADAPTIVE_TABLES)]:
        for table in tables:
            path = csv_path(domain, table, root)
            if not path.exists():
                issues.append(_issue("error", "required_files", f"Missing required table file: {path}", table))
            elif path.stat().st_size == 0:
                issues.append(_issue("error", "required_files", f"Required table file is empty: {path}", table))
    return issues


def validate_foreign_keys(tables: dict[str, list[dict[str, str]]]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    companies = {row["company_id"] for row in tables["adp_companies"]}
    sites = {row["site_id"] for row in tables["adp_sites"]}
    departments = {row["department_id"] for row in tables["adp_departments"]}
    positions = {row["position_id"] for row in tables["adp_positions"]}
    profiles = {row["job_profile_id"] for row in tables["adp_job_profiles"]}
    workers = {row["worker_id"] for row in tables["adp_workers"]}

    for row in tables["adp_sites"]:
        if row["company_id"] not in companies:
            issues.append(_issue("error", "foreign_keys", "Site references missing company", "adp_sites", row["site_id"]))
    for row in tables["adp_departments"]:
        for field, valid in [("company_id", companies), ("site_id", sites)]:
            if row[field] not in valid:
                issues.append(_issue("error", "foreign_keys", f"Department references missing {field}", "adp_departments", row["department_id"]))
    for row in tables["adp_positions"]:
        checks = [("company_id", companies), ("site_id", sites), ("department_id", departments), ("job_profile_id", profiles)]
        for field, valid in checks:
            if row[field] not in valid:
                issues.append(_issue("error", "foreign_keys", f"Position references missing {field}", "adp_positions", row["position_id"]))
    for row in tables["adp_worker_assignments"]:
        checks = [
            ("worker_id", workers),
            ("company_id", companies),
            ("site_id", sites),
            ("department_id", departments),
            ("position_id", positions),
            ("job_profile_id", profiles),
        ]
        for field, valid in checks:
            if row[field] not in valid:
                issues.append(_issue("error", "foreign_keys", f"Assignment references missing {field}", "adp_worker_assignments", row["assignment_id"]))
    for table in [
        "adp_hiring_events",
        "adp_termination_events",
        "adp_transfer_events",
        "adp_promotion_events",
        "adp_performance_reviews",
        "adp_training_records",
        "adp_compliance_certifications",
    ]:
        for row in tables[table]:
            if row["worker_id"] not in workers:
                row_id = row.get(f"{table.replace('adp_', '')[:-1]}_id", row.get("worker_id", ""))
                issues.append(_issue("error", "foreign_keys", "Event references missing worker", table, row_id))
    return issues


def validate_active_assignments(tables: dict[str, list[dict[str, str]]]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    current_by_worker: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in tables["adp_worker_assignments"]:
        if row["is_current"] == "true":
            current_by_worker[row["worker_id"]].append(row)
    for worker in tables["adp_workers"]:
        worker_id = worker["worker_id"]
        current_count = len(current_by_worker.get(worker_id, []))
        if worker["current_status"] == "active" and current_count != 1:
            issues.append(_issue("error", "active_assignments", f"Active worker has {current_count} current assignments", "adp_workers", worker_id))
        if worker["current_status"] == "terminated" and current_count:
            issues.append(_issue("error", "active_assignments", "Terminated worker has current assignment", "adp_workers", worker_id))
    return issues


def validate_manager_cycles(tables: dict[str, list[dict[str, str]]]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    workers = {row["worker_id"] for row in tables["adp_workers"]}
    manager_map = {
        row["worker_id"]: row["manager_worker_id"]
        for row in tables["adp_managers"]
        if row.get("manager_worker_id") and row.get("is_current") == "true"
    }
    for worker_id, manager_id in manager_map.items():
        if manager_id not in workers:
            issues.append(_issue("error", "manager_hierarchy", "Manager relationship references missing worker", "adp_managers", worker_id))
            continue
        seen: set[str] = set()
        cursor = worker_id
        while cursor in manager_map:
            if cursor in seen:
                issues.append(_issue("error", "manager_hierarchy", "Manager hierarchy cycle detected", "adp_managers", worker_id))
                break
            seen.add(cursor)
            cursor = manager_map[cursor]
    return issues


def validate_payroll(tables: dict[str, list[dict[str, str]]]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    runs = {row["payroll_run_id"] for row in tables["adp_payroll_runs"]}
    workers_by_id = {row["worker_id"]: row for row in tables["adp_workers"]}
    lines_by_statement: dict[str, list[dict[str, str]]] = defaultdict(list)
    for line in tables["adp_pay_statement_lines"]:
        lines_by_statement[line["pay_statement_id"]].append(line)
    for statement in tables["adp_pay_statements"]:
        statement_id = statement["pay_statement_id"]
        if statement["payroll_run_id"] not in runs:
            issues.append(_issue("error", "payroll_fk", "Pay statement references missing payroll run", "adp_pay_statements", statement_id))
        worker = workers_by_id.get(statement["worker_id"])
        if not worker:
            issues.append(_issue("error", "payroll_fk", "Pay statement references missing worker", "adp_pay_statements", statement_id))
        elif worker["current_status"] != "active":
            termination_date = worker.get("termination_date")
            if not termination_date or statement["period_end_date"] > termination_date:
                issues.append(_issue("error", "payroll_fk", "Pay statement falls after worker termination", "adp_pay_statements", statement_id))
        lines = lines_by_statement.get(statement_id, [])
        if not lines:
            issues.append(_issue("error", "payroll_reconciliation", "Pay statement has no lines", "adp_pay_statements", statement_id))
            continue
        earning_total = sum(_as_float(row["amount"]) for row in lines if row["line_category"] == "earning")
        deduction_total = abs(sum(_as_float(row["amount"]) for row in lines if row["line_category"] == "deduction"))
        tax_total = abs(sum(_as_float(row["amount"]) for row in lines if row["line_category"] == "tax"))
        if not isclose(earning_total, _as_float(statement["gross_pay"]), abs_tol=0.05):
            issues.append(_issue("error", "payroll_reconciliation", "Earning lines do not match gross pay", "adp_pay_statements", statement_id))
        if not isclose(deduction_total, _as_float(statement["deduction_amount"]), abs_tol=0.05):
            issues.append(_issue("error", "payroll_reconciliation", "Deduction lines do not match statement deduction total", "adp_pay_statements", statement_id))
        if not isclose(tax_total, _as_float(statement["tax_amount"]), abs_tol=0.05):
            issues.append(_issue("error", "payroll_reconciliation", "Tax lines do not match statement tax total", "adp_pay_statements", statement_id))
        if not isclose(earning_total - deduction_total - tax_total, _as_float(statement["net_pay"]), abs_tol=0.05):
            issues.append(_issue("error", "payroll_reconciliation", "Lines do not reconcile to net pay", "adp_pay_statements", statement_id))
    return issues


def validate_time_and_labor(tables: dict[str, list[dict[str, str]]]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    workers_by_id = {row["worker_id"]: row for row in tables["adp_workers"]}
    line_hours: dict[str, float] = defaultdict(float)
    overtime_line_hours: dict[str, float] = defaultdict(float)
    for line in tables["adp_timecard_lines"]:
        line_hours[line["timecard_id"]] += _as_float(line["hours"])
        if line["pay_code"] == "OT":
            overtime_line_hours[line["timecard_id"]] += _as_float(line["hours"])
    for timecard in tables["adp_timecards"]:
        timecard_id = timecard["timecard_id"]
        worker = workers_by_id.get(timecard["worker_id"])
        if not worker:
            issues.append(_issue("error", "timecard_fk", "Timecard references missing worker", "adp_timecards", timecard_id))
        elif worker["current_status"] != "active":
            termination_date = worker.get("termination_date")
            if not termination_date or timecard["period_end_date"] > termination_date:
                issues.append(_issue("error", "timecard_fk", "Timecard falls after worker termination", "adp_timecards", timecard_id))
        total_hours = _as_float(timecard["total_hours"])
        if total_hours < 0 or total_hours > 120:
            issues.append(_issue("error", "timecard_plausibility", "Timecard hours outside plausible range", "adp_timecards", timecard_id))
        if not isclose(total_hours, line_hours.get(timecard_id, 0.0), abs_tol=0.05):
            issues.append(_issue("error", "timecard_plausibility", "Timecard line hours do not match total hours", "adp_timecards", timecard_id))
        overtime_hours = _as_float(timecard["overtime_hours"])
        if overtime_hours > max(total_hours - 80, 0) + 0.05:
            issues.append(_issue("error", "overtime_plausibility", "Overtime exceeds hours above 80 in pay period", "adp_timecards", timecard_id))
        if not isclose(overtime_hours, overtime_line_hours.get(timecard_id, 0.0), abs_tol=0.05):
            issues.append(_issue("error", "overtime_plausibility", "Overtime line hours do not match timecard overtime", "adp_timecards", timecard_id))
    valid_timecards = {row["timecard_id"] for row in tables["adp_timecards"]}
    for event in tables["adp_overtime_events"]:
        if event["timecard_id"] not in valid_timecards:
            issues.append(_issue("error", "overtime_fk", "Overtime event references missing timecard", "adp_overtime_events", event["overtime_event_id"]))
        if _as_float(event["overtime_hours"]) <= 0 or _as_float(event["overtime_hours"]) > 40:
            issues.append(_issue("error", "overtime_plausibility", "Overtime event hours outside plausible range", "adp_overtime_events", event["overtime_event_id"]))
    return issues


def validate_pto(tables: dict[str, list[dict[str, str]]]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    for row in tables["adp_pto_balances"]:
        expected = _as_float(row["hours_accrued_ytd"]) - _as_float(row["hours_used_ytd"]) + _as_float(row["hours_adjusted_ytd"])
        ending = _as_float(row["ending_balance_hours"])
        if not isclose(expected, ending, abs_tol=0.05):
            issues.append(_issue("error", "pto_balance_logic", "PTO ending balance does not reconcile", "adp_pto_balances", row["pto_balance_id"]))
        if ending < 0 and row["allow_negative_flag"] != "true":
            issues.append(_issue("error", "pto_balance_logic", "PTO balance is negative without allow flag", "adp_pto_balances", row["pto_balance_id"]))
    return issues


def validate_plan_actual(tables: dict[str, list[dict[str, str]]]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    headcount = {row["headcount_plan_id"] for row in tables["adaptive_headcount_plan"]}
    labor_budget = {row["labor_budget_id"] for row in tables["adaptive_labor_budget"]}
    versions = {row["version_id"] for row in tables["adaptive_versions"]}
    scenarios = {row["scenario_id"] for row in tables["adaptive_scenarios"]}
    periods = {row["planning_period_id"] for row in tables["adaptive_planning_periods"]}
    accounts = {row["account_id"] for row in tables["adaptive_accounts"]}
    adaptive_departments = {row["adaptive_department_id"] for row in tables["adaptive_departments"]}
    for row in tables["adaptive_plan_actual_bridge"]:
        checks = [
            ("headcount_plan_id", headcount),
            ("labor_budget_id", labor_budget),
            ("version_id", versions),
            ("scenario_id", scenarios),
            ("planning_period_id", periods),
            ("account_id", accounts),
            ("adaptive_department_id", adaptive_departments),
        ]
        for field, valid in checks:
            if row[field] not in valid:
                issues.append(_issue("error", "plan_actual_fk", f"Plan/actual bridge references missing {field}", "adaptive_plan_actual_bridge", row["plan_actual_bridge_id"]))
        planned = _as_float(row["planned_labor_cost"])
        actual = _as_float(row["actual_labor_cost"])
        variance = _as_float(row["variance_amount"])
        if not isclose(actual - planned, variance, abs_tol=0.05):
            issues.append(_issue("error", "plan_actual_math", "Plan/actual variance amount does not reconcile", "adaptive_plan_actual_bridge", row["plan_actual_bridge_id"]))
    return issues


def validate_enterprise_integration_contract(
    tables: dict[str, list[dict[str, str]]],
    *,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    adp_site_ids = {row["site_id"] for row in tables["adp_sites"]}
    adaptive_site_ids = {
        row["source_site_id"]
        for row in tables["adaptive_departments"]
        if row.get("source_site_id")
    }
    if adp_site_ids != EXPECTED_SITE_IDS:
        issues.append(
            _issue(
                "error",
                "enterprise_site_alignment",
                f"ADP sites do not match conformed site ids: missing={sorted(EXPECTED_SITE_IDS - adp_site_ids)} extra={sorted(adp_site_ids - EXPECTED_SITE_IDS)}",
                "adp_sites",
            )
        )
    if not adaptive_site_ids.issubset(EXPECTED_SITE_IDS):
        issues.append(
            _issue(
                "error",
                "enterprise_site_alignment",
                f"Adaptive departments contain non-conformed site ids: {sorted(adaptive_site_ids - EXPECTED_SITE_IDS)}",
                "adaptive_departments",
            )
        )

    for table_name, rows in tables.items():
        if not rows:
            continue
        missing_metadata = COMMON_METADATA_FIELDS - set(rows[0])
        if missing_metadata:
            issues.append(
                _issue(
                    "error",
                    "source_metadata",
                    f"{table_name} missing source metadata columns: {sorted(missing_metadata)}",
                    table_name,
                )
            )
            continue
        bad_sources = sorted({row.get("source_system", "") for row in rows} - VALID_SOURCE_SYSTEMS)
        if bad_sources:
            issues.append(
                _issue(
                    "error",
                    "source_metadata",
                    f"{table_name} contains invalid source_system values: {bad_sources}",
                    table_name,
                )
            )
        seen_source_ids: set[str] = set()
        duplicate_source_ids: set[str] = set()
        for row in rows:
            source_record_id = row.get("source_record_id", "")
            if not source_record_id:
                issues.append(_issue("error", "source_metadata", "Missing source_record_id.", table_name))
            elif source_record_id in seen_source_ids:
                duplicate_source_ids.add(source_record_id)
            seen_source_ids.add(source_record_id)
            for field in ["source_created_at", "source_updated_at"]:
                value = row.get(field, "")
                if not value:
                    continue
                if start_date and value[:10] < start_date:
                    issues.append(_issue("error", "historical_range", f"{field} before configured range.", table_name, source_record_id))
                if end_date and value[:10] > end_date:
                    issues.append(_issue("error", "historical_range", f"{field} after configured range.", table_name, source_record_id))
        if duplicate_source_ids:
            issues.append(
                _issue(
                    "error",
                    "duplicate_source_records",
                    f"Duplicate source_record_id values: {sorted(duplicate_source_ids)[:5]}",
                    table_name,
                )
            )

    period_pattern = re.compile(r"^20\d{2}-(0[1-9]|1[0-2])$")
    for period in tables["adaptive_planning_periods"]:
        if not period_pattern.match(period.get("period_name", "")):
            issues.append(
                _issue(
                    "error",
                    "fiscal_period_format",
                    "Adaptive planning period_name must use YYYY-MM format.",
                    "adaptive_planning_periods",
                    period.get("planning_period_id", ""),
                )
            )
    return issues


def validate_all(root: Path | None = None, *, start_date: str | None = None, end_date: str | None = None) -> dict[str, Any]:
    root = root or data_root()
    validated_at = now_utc_iso()
    issues: list[dict[str, str]] = []
    issues.extend(validate_required_files(root))
    tables = _load_tables(root)
    if not issues:
        issues.extend(validate_foreign_keys(tables))
        issues.extend(validate_active_assignments(tables))
        issues.extend(validate_manager_cycles(tables))
        issues.extend(validate_payroll(tables))
        issues.extend(validate_time_and_labor(tables))
        issues.extend(validate_pto(tables))
        issues.extend(validate_plan_actual(tables))
        issues.extend(validate_enterprise_integration_contract(tables, start_date=start_date, end_date=end_date))
    error_count = sum(1 for issue in issues if issue["severity"] == "error")
    warning_count = sum(1 for issue in issues if issue["severity"] == "warning")
    status = "passed" if error_count == 0 else "failed"
    result = {
        "validation_run_id": "validation_" + validated_at.replace("-", "").replace(":", "").replace("T", "_").replace("Z", ""),
        "validation_status": status,
        "validated_at": validated_at,
        "error_count": error_count,
        "warning_count": warning_count,
        "issue_count": len(issues),
        "issues": issues[:250],
        "table_inventory": table_inventory(root),
    }
    write_validation_status(result, root)
    append_run_history(
        {
            "run_id": result["validation_run_id"],
            "run_type": "validation",
            "mode": "validate",
            "status": status,
            "generated_at": validated_at,
            "row_count": sum(row["row_count"] for row in result["table_inventory"]),
            "table_count": len(result["table_inventory"]),
            "errors": error_count,
            "warnings": warning_count,
            "extraction_batch_id": "",
        },
        root,
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate generated HR workforce simulator data.")
    parser.add_argument("--output-root", default=str(data_root()), help="Root folder for generated synthetic data.")
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--end-date", default=None)
    args = parser.parse_args()

    result = validate_all(root=Path(args.output_root), start_date=args.start_date, end_date=args.end_date)
    print(
        f"Validation {result['validation_status']}: "
        f"{result['error_count']} errors, {result['warning_count']} warnings."
    )


if __name__ == "__main__":
    main()
