"""CSV repository helpers for worker and position workflow tables."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from .models import WorkforceOperationAudit

WORKFORCE_TABLES = frozenset(
    {
        "adp_workers",
        "adp_positions",
        "adp_worker_assignments",
        "adp_departments",
        "adp_employment_status_history",
        "adp_job_profiles",
        "adp_managers",
        "adp_sites",
        "adp_absence_requests",
        "adp_compensation",
        "adp_pto_balances",
        "adp_timecards",
        "adp_timecard_lines",
        "adp_attendance_events",
        "adp_shift_schedules",
        "adp_overtime_events",
        "employee_leave_periods",
        "employee_schedule_blocks",
        "adp_payroll_runs",
        "adp_pay_statements",
        "adp_pay_statement_lines",
        "adp_termination_events",
        "adp_transfer_events",
        "adp_promotion_events",
        "benefit_plans",
        "enrollment_periods",
        "employee_enrollments",
        "benefit_life_events",
        "talent_requisitions",
        "talent_candidates",
        "talent_offers",
        "onboarding_tasks",
        "timecard_approval_events",
        "overtime_requests",
        "work_schedules",
        "schedule_assignments",
        "payroll_run_workflow_events",
        "payroll_adjustments",
        "payroll_export_requests",
        "training_courses",
        "training_course_assignments",
        "training_reminder_events",
        "employee_certifications",
        "adp_training_records",
        "adp_compliance_certifications",
        "headcount_plans",
        "headcount_plan_lines",
        "labor_budgets",
        "labor_budget_lines",
        "forecast_scenarios",
        "forecast_outputs",
        "planning_report_requests",
    }
)


class WorkforceCsvRepository:
    """Small CSV/JSON repository for the first workforce workflow layer."""

    def __init__(self, data_root: Path | str = "data/synthetic") -> None:
        self.data_root = Path(data_root)

    def table_path(self, table_name: str) -> Path:
        self._require_table(table_name)
        return self.data_root / "adp" / f"{table_name}.csv"

    @property
    def audit_path(self) -> Path:
        return self.data_root / "metadata" / "workforce_operations.json"

    def read_rows(self, table_name: str) -> list[dict[str, str]]:
        path = self.table_path(table_name)
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def write_rows(
        self,
        table_name: str,
        rows: list[dict[str, Any]],
        *,
        fieldnames: list[str] | None = None,
    ) -> Path:
        path = self.table_path(table_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        columns = fieldnames or self._fieldnames_for_write(path, rows)
        if not columns:
            raise ValueError("fieldnames are required when writing an empty new table")

        temp_path = path.with_name(f".{path.name}.tmp")
        with temp_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        temp_path.replace(path)
        return path

    def append_rows(self, table_name: str, rows: list[dict[str, Any]]) -> Path:
        existing = self.read_rows(table_name)
        existing.extend(dict(row) for row in rows)
        return self.write_rows(table_name, existing)

    def append_many(self, rows_by_table: dict[str, list[dict[str, Any]]]) -> None:
        for table_name, rows in rows_by_table.items():
            self.append_rows(table_name, rows)

    def find_position(self, position_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_positions", "position_id", position_id)

    def find_worker(self, worker_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_workers", "worker_id", worker_id)

    def find_current_assignment_by_position(self, position_id: str) -> dict[str, str] | None:
        return self._find_current_assignment("position_id", position_id)

    def find_current_assignment_by_worker(self, worker_id: str) -> dict[str, str] | None:
        return self._find_current_assignment("worker_id", worker_id)

    def find_department(self, department_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_departments", "department_id", department_id)

    def find_site(self, site_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_sites", "site_id", site_id)

    def find_job_profile(self, job_profile_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_job_profiles", "job_profile_id", job_profile_id)

    def find_absence_request(self, absence_request_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_absence_requests", "absence_request_id", absence_request_id)

    def find_benefit_plan(self, plan_id: str) -> dict[str, str] | None:
        return self._find_by_id("benefit_plans", "plan_id", plan_id)

    def find_enrollment_period(self, enrollment_period_id: str) -> dict[str, str] | None:
        return self._find_by_id("enrollment_periods", "enrollment_period_id", enrollment_period_id)

    def find_life_event(self, event_id: str) -> dict[str, str] | None:
        return self._find_by_id("benefit_life_events", "event_id", event_id)

    def find_talent_requisition(self, requisition_id: str) -> dict[str, str] | None:
        return self._find_by_id("talent_requisitions", "requisition_id", requisition_id)

    def find_talent_candidate(self, candidate_id: str) -> dict[str, str] | None:
        return self._find_by_id("talent_candidates", "candidate_id", candidate_id)

    def find_talent_offer(self, offer_id: str) -> dict[str, str] | None:
        return self._find_by_id("talent_offers", "offer_id", offer_id)

    def find_onboarding_task(self, task_id: str) -> dict[str, str] | None:
        return self._find_by_id("onboarding_tasks", "task_id", task_id)

    def find_timecard(self, timecard_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_timecards", "timecard_id", timecard_id)

    def find_overtime_request(self, request_id: str) -> dict[str, str] | None:
        return self._find_by_id("overtime_requests", "request_id", request_id)

    def find_work_schedule(self, schedule_id: str) -> dict[str, str] | None:
        return self._find_by_id("work_schedules", "schedule_id", schedule_id)

    def find_schedule_assignment(self, assignment_id: str) -> dict[str, str] | None:
        return self._find_by_id("schedule_assignments", "schedule_assignment_id", assignment_id)

    def find_employee_leave_period(self, leave_id: str) -> dict[str, str] | None:
        return self._find_by_id("employee_leave_periods", "leave_id", leave_id)

    def find_employee_schedule_block(self, schedule_id: str) -> dict[str, str] | None:
        return self._find_by_id("employee_schedule_blocks", "schedule_id", schedule_id)

    def find_adp_payroll_run(self, payroll_run_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_payroll_runs", "payroll_run_id", payroll_run_id)

    def find_payroll_workflow_event(self, event_id: str) -> dict[str, str] | None:
        return self._find_by_id("payroll_run_workflow_events", "event_id", event_id)

    def find_payroll_adjustment(self, adjustment_id: str) -> dict[str, str] | None:
        return self._find_by_id("payroll_adjustments", "adjustment_id", adjustment_id)

    def find_training_course(self, course_id: str) -> dict[str, str] | None:
        return self._find_by_id("training_courses", "course_id", course_id)

    def find_training_assignment(self, assignment_id: str) -> dict[str, str] | None:
        return self._find_by_id("training_course_assignments", "assignment_id", assignment_id)

    def find_employee_certification(self, certification_id: str) -> dict[str, str] | None:
        return self._find_by_id("employee_certifications", "certification_id", certification_id)

    def find_adp_compliance_certification(self, certification_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_compliance_certifications", "compliance_certification_id", certification_id)

    def find_headcount_plan(self, plan_id: str) -> dict[str, str] | None:
        return self._find_by_id("headcount_plans", "plan_id", plan_id)

    def find_headcount_plan_line(self, line_id: str) -> dict[str, str] | None:
        return self._find_by_id("headcount_plan_lines", "line_id", line_id)

    def find_labor_budget(self, budget_id: str) -> dict[str, str] | None:
        return self._find_by_id("labor_budgets", "budget_id", budget_id)

    def find_labor_budget_line(self, line_id: str) -> dict[str, str] | None:
        return self._find_by_id("labor_budget_lines", "line_id", line_id)

    def find_forecast_scenario(self, scenario_id: str) -> dict[str, str] | None:
        return self._find_by_id("forecast_scenarios", "scenario_id", scenario_id)

    def find_pto_balance_by_worker(self, worker_id: str) -> dict[str, str] | None:
        for row in self.read_rows("adp_pto_balances"):
            if row.get("worker_id") == worker_id and row.get("record_status", "active") == "active":
                return row
        return None

    def find_duplicate_active_benefit_plan(
        self,
        *,
        plan_name: str,
        plan_type: str,
        plan_year_start: str,
        plan_year_end: str,
    ) -> dict[str, str] | None:
        target = (
            self._normalized_key(plan_name),
            self._normalized_key(plan_type),
            str(plan_year_start or "").strip(),
            str(plan_year_end or "").strip(),
        )
        for row in self.read_rows("benefit_plans"):
            candidate = (
                self._normalized_key(row.get("plan_name")),
                self._normalized_key(row.get("plan_type")),
                str(row.get("plan_year_start") or "").strip(),
                str(row.get("plan_year_end") or "").strip(),
            )
            if (
                candidate == target
                and self._normalized_key(row.get("status")) == "active"
                and self._normalized_key(row.get("record_status", "active")) == "active"
            ):
                return row
        return None

    def find_duplicate_enrollment_period(
        self,
        *,
        enrollment_period_name: str,
        plan_year: str,
    ) -> dict[str, str] | None:
        target = (
            self._normalized_key(enrollment_period_name),
            str(plan_year or "").strip(),
        )
        for row in self.read_rows("enrollment_periods"):
            candidate = (
                self._normalized_key(row.get("enrollment_period_name")),
                str(row.get("plan_year") or "").strip(),
            )
            if candidate == target and self._normalized_key(row.get("record_status", "active")) == "active":
                return row
        return None

    def find_duplicate_employee_enrollment(
        self,
        *,
        worker_id: str,
        enrollment_period_id: str,
        plan_id: str,
    ) -> dict[str, str] | None:
        blocked_statuses = {"draft", "submitted", "finalized"}
        for row in self.read_rows("employee_enrollments"):
            if (
                row.get("worker_id") == worker_id
                and row.get("enrollment_period_id") == enrollment_period_id
                and row.get("plan_id") == plan_id
                and self._normalized_key(row.get("record_status", "active")) == "active"
                and self._normalized_key(row.get("election_status")) in blocked_statuses
            ):
                return row
        return None

    def find_duplicate_submitted_life_event(
        self,
        *,
        worker_id: str,
        life_event_type: str,
        event_date: str,
    ) -> dict[str, str] | None:
        target = (
            worker_id,
            self._normalized_key(life_event_type),
            str(event_date or "").strip(),
        )
        for row in self.read_rows("benefit_life_events"):
            candidate = (
                row.get("worker_id", ""),
                self._normalized_key(row.get("life_event_type")),
                str(row.get("event_date") or "").strip(),
            )
            if (
                candidate == target
                and self._normalized_key(row.get("record_status", "active")) == "active"
                and self._normalized_key(row.get("verification_status")) == "submitted"
            ):
                return row
        return None

    def find_duplicate_talent_requisition(
        self,
        *,
        job_title: str,
        department_id: str,
        target_start_date: str,
    ) -> dict[str, str] | None:
        target = (
            self._normalized_key(job_title),
            str(department_id or "").strip(),
            str(target_start_date or "").strip(),
        )
        active_statuses = {"approved", "open", "submitted", "pending approval"}
        for row in self.read_rows("talent_requisitions"):
            candidate = (
                self._normalized_key(row.get("job_title")),
                str(row.get("department_id") or "").strip(),
                str(row.get("target_start_date") or "").strip(),
            )
            if (
                candidate == target
                and self._normalized_key(row.get("record_status", "active")) == "active"
                and self._normalized_key(row.get("status")) in active_statuses
            ):
                return row
        return None

    def find_duplicate_talent_candidate_email(
        self,
        *,
        requisition_id: str,
        email: str,
    ) -> dict[str, str] | None:
        target_email = self._normalized_key(email)
        for row in self.read_rows("talent_candidates"):
            if (
                row.get("requisition_id") == requisition_id
                and self._normalized_key(row.get("email")) == target_email
                and self._normalized_key(row.get("status")) != "rejected"
                and self._normalized_key(row.get("record_status", "active")) == "active"
            ):
                return row
        return None

    def find_duplicate_overtime_request(
        self,
        *,
        worker_id: str,
        request_date: str,
    ) -> dict[str, str] | None:
        active_statuses = {"submitted", "approved"}
        for row in self.read_rows("overtime_requests"):
            if (
                row.get("worker_id") == worker_id
                and str(row.get("request_date") or "").strip() == str(request_date or "").strip()
                and self._normalized_key(row.get("status")) in active_statuses
                and self._normalized_key(row.get("record_status", "active")) == "active"
            ):
                return row
        return None

    def find_duplicate_active_work_schedule(self, *, schedule_name: str) -> dict[str, str] | None:
        target = self._normalized_key(schedule_name)
        for row in self.read_rows("work_schedules"):
            if (
                self._normalized_key(row.get("schedule_name")) == target
                and self._normalized_key(row.get("status")) == "active"
                and self._normalized_key(row.get("record_status", "active")) == "active"
            ):
                return row
        return None

    def find_active_schedule_assignment(
        self,
        *,
        schedule_id: str,
        worker_id: str,
    ) -> dict[str, str] | None:
        for row in self.read_rows("schedule_assignments"):
            if (
                row.get("schedule_id") == schedule_id
                and row.get("worker_id") == worker_id
                and self._normalized_key(row.get("assignment_status")) == "active"
                and self._normalized_key(row.get("record_status", "active")) == "active"
            ):
                return row
        return None

    def find_duplicate_payroll_run(
        self,
        *,
        payroll_group: str,
        pay_period_start: str,
        pay_period_end: str,
    ) -> dict[str, str] | None:
        target = (
            self._normalized_key(payroll_group),
            str(pay_period_start or "").strip(),
            str(pay_period_end or "").strip(),
        )
        for row in self.read_rows("adp_payroll_runs"):
            candidate = (
                self._normalized_key(row.get("pay_group")),
                str(row.get("period_start_date") or "").strip(),
                str(row.get("period_end_date") or "").strip(),
            )
            if candidate == target and self._normalized_key(row.get("run_status")) != "voided":
                return row
        latest_by_run: dict[str, dict[str, str]] = {}
        for row in self.read_rows("payroll_run_workflow_events"):
            run_id = row.get("payroll_run_id", "")
            if run_id:
                latest_by_run[run_id] = row
        for row in latest_by_run.values():
            candidate = (
                self._normalized_key(row.get("payroll_group")),
                str(row.get("pay_period_start") or "").strip(),
                str(row.get("pay_period_end") or "").strip(),
            )
            if candidate == target and self._normalized_key(row.get("run_status")) != "voided":
                return row
        return None

    def find_duplicate_training_course(self, *, course_code: str) -> dict[str, str] | None:
        target = self._normalized_key(course_code)
        for row in self.read_rows("training_courses"):
            if (
                self._normalized_key(row.get("course_code")) == target
                and self._normalized_key(row.get("status")) in {"active", "draft"}
                and self._normalized_key(row.get("record_status", "active")) == "active"
            ):
                return row
        return None

    def find_duplicate_training_assignment(
        self,
        *,
        course_id: str,
        worker_id: str,
        due_date: str,
    ) -> dict[str, str] | None:
        active_statuses = {"assigned", "in progress", "completed", "overdue"}
        for row in self.read_rows("training_course_assignments"):
            if (
                row.get("course_id") == course_id
                and row.get("worker_id") == worker_id
                and str(row.get("due_date") or "").strip() == str(due_date or "").strip()
                and self._normalized_key(row.get("assignment_status")) in active_statuses
                and self._normalized_key(row.get("record_status", "active")) == "active"
            ):
                return row
        return None

    def find_duplicate_employee_certification(
        self,
        *,
        worker_id: str,
        certification_name: str,
        certificate_number: str,
    ) -> dict[str, str] | None:
        target_number = self._normalized_key(certificate_number)
        for row in self.read_rows("employee_certifications"):
            same_number = True if not target_number else self._normalized_key(row.get("certificate_number")) == target_number
            if (
                row.get("worker_id") == worker_id
                and self._normalized_key(row.get("certification_name")) == self._normalized_key(certification_name)
                and same_number
                and self._normalized_key(row.get("status")) in {"active", "expiring"}
                and self._normalized_key(row.get("record_status", "active")) == "active"
            ):
                return row
        return None

    def find_duplicate_headcount_plan(self, *, plan_name: str, fiscal_year: str) -> dict[str, str] | None:
        target = (self._normalized_key(plan_name), str(fiscal_year or "").strip())
        for row in self.read_rows("headcount_plans"):
            candidate = (self._normalized_key(row.get("plan_name")), str(row.get("fiscal_year") or "").strip())
            if candidate == target and self._normalized_key(row.get("record_status", "active")) == "active":
                return row
        return None

    def find_duplicate_labor_budget(self, *, budget_name: str, fiscal_year: str) -> dict[str, str] | None:
        target = (self._normalized_key(budget_name), str(fiscal_year or "").strip())
        for row in self.read_rows("labor_budgets"):
            candidate = (self._normalized_key(row.get("budget_name")), str(row.get("fiscal_year") or "").strip())
            if candidate == target and self._normalized_key(row.get("record_status", "active")) == "active":
                return row
        return None

    def find_duplicate_forecast_scenario(self, *, scenario_name: str, base_period: str) -> dict[str, str] | None:
        target = (self._normalized_key(scenario_name), str(base_period or "").strip())
        for row in self.read_rows("forecast_scenarios"):
            candidate = (self._normalized_key(row.get("scenario_name")), str(row.get("base_period") or "").strip())
            if candidate == target and self._normalized_key(row.get("record_status", "active")) == "active":
                return row
        return None

    def generate_next_worker_id(self) -> str:
        return self._next_prefixed_id("adp_workers", "worker_id", "WKR", 5)

    def generate_next_employee_number(self) -> str:
        max_number = 100000
        for row in self.read_rows("adp_workers"):
            suffix = self._numeric_suffix(row.get("employee_number", ""), "E")
            if suffix is not None:
                max_number = max(max_number, suffix)
        return f"E{max_number + 1:06d}"

    def generate_next_assignment_id(self) -> str:
        return self._next_prefixed_id("adp_worker_assignments", "assignment_id", "ASN", 6)

    def generate_next_position_id(self) -> str:
        return self._next_prefixed_id("adp_positions", "position_id", "POS", 5)

    def generate_next_transfer_event_id(self) -> str:
        return self._next_prefixed_id("adp_transfer_events", "transfer_event_id", "TRN", 5)

    def generate_next_termination_event_id(self) -> str:
        return self._next_prefixed_id("adp_termination_events", "termination_event_id", "TER", 5)

    def generate_next_manager_relationship_id(self) -> str:
        return self._next_prefixed_id("adp_managers", "manager_relationship_id", "MGR", 6)

    def generate_next_compensation_id(self) -> str:
        return self._next_prefixed_id("adp_compensation", "compensation_id", "CMPN", 6)

    def generate_next_promotion_event_id(self) -> str:
        return self._next_prefixed_id("adp_promotion_events", "promotion_event_id", "PRM", 5)

    def generate_next_employment_status_history_id(self) -> str:
        return self._next_prefixed_id(
            "adp_employment_status_history",
            "employment_status_history_id",
            "ESH",
            6,
        )

    def generate_next_absence_request_id(self) -> str:
        return self._next_prefixed_id("adp_absence_requests", "absence_request_id", "ABS", 6)

    def generate_next_benefit_plan_id(self) -> str:
        return self._next_prefixed_id("benefit_plans", "plan_id", "BPL", 6)

    def generate_next_enrollment_period_id(self) -> str:
        return self._next_prefixed_id("enrollment_periods", "enrollment_period_id", "ENR", 6)

    def generate_next_employee_enrollment_id(self) -> str:
        return self._next_prefixed_id("employee_enrollments", "enrollment_id", "ELE", 6)

    def generate_next_life_event_id(self) -> str:
        return self._next_prefixed_id("benefit_life_events", "event_id", "LFE", 6)

    def generate_next_talent_requisition_id(self) -> str:
        return self._next_prefixed_id("talent_requisitions", "requisition_id", "REQ", 6)

    def generate_next_talent_candidate_id(self) -> str:
        return self._next_prefixed_id("talent_candidates", "candidate_id", "CAN", 6)

    def generate_next_talent_offer_id(self) -> str:
        return self._next_prefixed_id("talent_offers", "offer_id", "OFF", 6)

    def generate_next_onboarding_task_id(self) -> str:
        return self._next_prefixed_id("onboarding_tasks", "task_id", "OBT", 6)

    def generate_next_timecard_approval_event_id(self) -> str:
        return self._next_prefixed_id("timecard_approval_events", "event_id", "TAE", 6)

    def generate_next_overtime_request_id(self) -> str:
        return self._next_prefixed_id("overtime_requests", "request_id", "OTR", 6)

    def generate_next_leave_id(self) -> str:
        return self._next_prefixed_id("employee_leave_periods", "leave_id", "LOA", 6)

    def generate_next_employee_schedule_block_id(self) -> str:
        return self._next_prefixed_id("employee_schedule_blocks", "schedule_id", "SCH", 6)

    def generate_next_work_schedule_id(self) -> str:
        return self._next_prefixed_id("work_schedules", "schedule_id", "WSC", 6)

    def generate_next_schedule_assignment_id(self) -> str:
        return self._next_prefixed_id("schedule_assignments", "schedule_assignment_id", "SCA", 6)

    def generate_next_payroll_run_id(self) -> str:
        max_number = 0
        for table_name in ["adp_payroll_runs", "payroll_run_workflow_events"]:
            for row in self.read_rows(table_name):
                suffix = self._numeric_suffix(row.get("payroll_run_id", ""), "PAYRUN")
                if suffix is not None:
                    max_number = max(max_number, suffix)
        return f"PAYRUN{max_number + 1:05d}"

    def generate_next_payroll_run_event_id(self) -> str:
        return self._next_prefixed_id("payroll_run_workflow_events", "event_id", "PWE", 6)

    def generate_next_payroll_adjustment_id(self) -> str:
        return self._next_prefixed_id("payroll_adjustments", "adjustment_id", "PAD", 6)

    def generate_next_payroll_export_request_id(self) -> str:
        return self._next_prefixed_id("payroll_export_requests", "export_request_id", "PER", 6)

    def generate_next_training_course_id(self) -> str:
        return self._next_prefixed_id("training_courses", "course_id", "TRC", 6)

    def generate_next_training_assignment_id(self) -> str:
        return self._next_prefixed_id("training_course_assignments", "assignment_id", "TCA", 6)

    def generate_next_training_reminder_event_id(self) -> str:
        return self._next_prefixed_id("training_reminder_events", "reminder_event_id", "TRE", 6)

    def generate_next_training_record_id(self) -> str:
        return self._next_prefixed_id("adp_training_records", "training_record_id", "TRNREC", 7)

    def generate_next_employee_certification_id(self) -> str:
        return self._next_prefixed_id("employee_certifications", "certification_id", "ECERT", 6)

    def generate_next_headcount_plan_id(self) -> str:
        return self._next_prefixed_id("headcount_plans", "plan_id", "HPLAN", 6)

    def generate_next_headcount_plan_line_id(self) -> str:
        return self._next_prefixed_id("headcount_plan_lines", "line_id", "HPL", 6)

    def generate_next_labor_budget_id(self) -> str:
        return self._next_prefixed_id("labor_budgets", "budget_id", "LBUD", 6)

    def generate_next_labor_budget_line_id(self) -> str:
        return self._next_prefixed_id("labor_budget_lines", "line_id", "LBL", 6)

    def generate_next_forecast_scenario_id(self) -> str:
        return self._next_prefixed_id("forecast_scenarios", "scenario_id", "FSC", 6)

    def generate_next_forecast_output_id(self) -> str:
        return self._next_prefixed_id("forecast_outputs", "output_id", "FOUT", 6)

    def generate_next_planning_report_request_id(self) -> str:
        return self._next_prefixed_id("planning_report_requests", "report_request_id", "PRR", 6)

    def read_workforce_operation_audits(self) -> list[dict[str, Any]]:
        if not self.audit_path.exists():
            return []
        payload = json.loads(self.audit_path.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            return [row for row in payload if isinstance(row, dict)]
        if isinstance(payload, dict) and isinstance(payload.get("operations"), list):
            return [row for row in payload["operations"] if isinstance(row, dict)]
        return []

    def read_metadata(self, file_name: str) -> dict[str, Any]:
        path = self.data_root / "metadata" / file_name
        if not path.exists():
            return {}
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}

    def write_metadata(self, file_name: str, payload: dict[str, Any]) -> Path:
        path = self.data_root / "metadata" / file_name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    def append_workforce_operation_audit(self, audit: WorkforceOperationAudit | dict[str, Any]) -> Path:
        operations = self.read_workforce_operation_audits()
        operations.append(self._audit_payload(audit))
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        self.audit_path.write_text(
            json.dumps({"operations": operations[-250:]}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return self.audit_path

    def _find_by_id(self, table_name: str, field_name: str, value: str) -> dict[str, str] | None:
        for row in self.read_rows(table_name):
            if row.get(field_name) == value:
                return row
        return None

    def _find_current_assignment(self, field_name: str, value: str) -> dict[str, str] | None:
        for row in self.read_rows("adp_worker_assignments"):
            if row.get(field_name) == value and row.get("is_current") == "true":
                return row
        return None

    def _next_prefixed_id(self, table_name: str, id_field: str, prefix: str, width: int) -> str:
        max_number = 0
        for row in self.read_rows(table_name):
            suffix = self._numeric_suffix(row.get(id_field, ""), prefix)
            if suffix is not None:
                max_number = max(max_number, suffix)
        return f"{prefix}{max_number + 1:0{width}d}"

    @staticmethod
    def _numeric_suffix(value: str, prefix: str) -> int | None:
        text = str(value or "")
        if not text.startswith(prefix):
            return None
        suffix = text[len(prefix) :]
        return int(suffix) if suffix.isdigit() else None

    @staticmethod
    def _normalized_key(value: str | None) -> str:
        return " ".join(str(value or "").strip().lower().split())

    @staticmethod
    def _fieldnames_for_write(path: Path, rows: list[dict[str, Any]]) -> list[str]:
        fieldnames: list[str] = []
        seen: set[str] = set()
        if path.exists():
            with path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.reader(handle)
                existing = next(reader, [])
            for field in existing:
                if field and field not in seen:
                    seen.add(field)
                    fieldnames.append(field)
        for row in rows:
            for field in row:
                if field not in seen:
                    seen.add(field)
                    fieldnames.append(field)
        return fieldnames

    @staticmethod
    def _audit_payload(audit: WorkforceOperationAudit | dict[str, Any]) -> dict[str, Any]:
        if is_dataclass(audit):
            return asdict(audit)
        return dict(audit)

    @staticmethod
    def _require_table(table_name: str) -> None:
        if table_name not in WORKFORCE_TABLES:
            allowed = ", ".join(sorted(WORKFORCE_TABLES))
            raise ValueError(f"Unsupported workforce table '{table_name}'. Allowed tables: {allowed}")


class InMemoryWorkforceBatchRepository(WorkforceCsvRepository):
    """Workflow repository adapter over an existing in-memory simulator batch."""

    def __init__(
        self,
        tables: dict[str, list[dict[str, Any]]],
        *,
        data_root: Path | str = "data/synthetic",
        metadata: dict[str, dict[str, Any]] | None = None,
        audits: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(data_root)
        self.tables = tables
        self.metadata = metadata if metadata is not None else {}
        self.audits = audits if audits is not None else []

    def read_rows(self, table_name: str) -> list[dict[str, str]]:
        self._require_table(table_name)
        return [dict(row) for row in self.tables.get(table_name, [])]

    def write_rows(
        self,
        table_name: str,
        rows: list[dict[str, Any]],
        *,
        fieldnames: list[str] | None = None,
    ) -> Path:
        self._require_table(table_name)
        if table_name not in self.tables:
            self.tables[table_name] = []
        self.tables[table_name][:] = [dict(row) for row in rows]
        return self.table_path(table_name)

    def append_rows(self, table_name: str, rows: list[dict[str, Any]]) -> None:
        if table_name not in self.tables:
            self.tables[table_name] = []
        self.tables[table_name].extend(dict(row) for row in rows)

    def append_many(self, rows_by_table: dict[str, list[dict[str, Any]]]) -> None:
        for table_name, rows in rows_by_table.items():
            self.append_rows(table_name, rows)

    def read_workforce_operation_audits(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.audits]

    def read_metadata(self, file_name: str) -> dict[str, Any]:
        return dict(self.metadata.get(file_name, {}))

    def write_metadata(self, file_name: str, payload: dict[str, Any]) -> Path:
        self.metadata[file_name] = dict(payload)
        return self.data_root / "metadata" / file_name

    def append_workforce_operation_audit(self, audit: WorkforceOperationAudit | dict[str, Any]) -> Path:
        self.audits.append(self._audit_payload(audit))
        return self.audit_path
