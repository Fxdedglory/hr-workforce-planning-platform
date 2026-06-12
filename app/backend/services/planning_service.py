"""Workflow service for Meridian Planning and Analytics foundation operations."""

from __future__ import annotations

import csv
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .models import (
    AffectedEntityRef,
    ForecastScenarioCompareRequest,
    ForecastScenarioPreview,
    ForecastScenarioPromoteRequest,
    ForecastScenarioRequest,
    ForecastScenarioResult,
    HeadcountPlanApprovalRequest,
    HeadcountPlanLineUpdateRequest,
    HeadcountPlanPreview,
    HeadcountPlanRequest,
    HeadcountPlanResult,
    HeadcountPlanSubmitRequest,
    LaborBudgetApprovalRequest,
    LaborBudgetLineUpdateRequest,
    LaborBudgetPreview,
    LaborBudgetRequest,
    LaborBudgetResult,
    LaborBudgetSubmitRequest,
    PlanVsActualExportRequest,
    PlanVsActualReportRequest,
    PlanVsActualReportResult,
    WorkforceOperationAudit,
)
from .workforce_repository import WorkforceCsvRepository


class PlanningWorkflowService:
    """Workflow-specific Planning and Analytics operations backed by CSV/JSON data."""

    PLAN_PERIODS = {
        "annual": "Annual",
        "h1": "H1",
        "h2": "H2",
        "quarterly": "Quarterly",
    }
    BASELINE_METHODS = {
        "current headcount": "Current Headcount",
        "last year actuals": "Last Year Actuals",
        "custom": "Custom",
    }
    PLAN_STATUSES = {
        "draft": "Draft",
        "submitted": "Submitted",
        "pending finance": "Pending Finance",
        "pending hr": "Pending HR",
        "approved": "Approved",
        "rejected": "Rejected",
    }
    BUDGET_STATUSES = {
        "draft": "Draft",
        "submitted": "Submitted",
        "pending finance": "Pending Finance",
        "approved": "Approved",
        "rejected": "Rejected",
    }
    FORECAST_STATUSES = {
        "draft": "Draft",
        "calculated": "Calculated",
        "approved": "Approved",
        "promoted": "Promoted",
        "archived": "Archived",
    }
    GROUP_BY = {"department": "Department", "site": "Site", "period": "Period"}
    EXPORT_FORMATS = {"csv": "CSV", "json": "JSON", "xlsx": "XLSX"}

    def __init__(self, repository: WorkforceCsvRepository | None = None) -> None:
        self.repository = repository or WorkforceCsvRepository()

    def list_headcount_plans(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = [self._headcount_plan_row(row) for row in self.repository.read_rows("headcount_plans")]
        rows.sort(key=lambda row: row.get("created_at", row.get("plan_name", "")), reverse=True)
        return self._list_payload("headcount_plans", rows, limit=limit, offset=offset)

    def list_headcount_plan_lines(
        self,
        *,
        plan_id: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> dict[str, Any]:
        rows = self.repository.read_rows("headcount_plan_lines")
        if plan_id:
            rows = [row for row in rows if row.get("plan_id") == plan_id]
        return self._list_payload("headcount_plan_lines", rows, limit=limit, offset=offset)

    def list_labor_budgets(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = [self._labor_budget_row(row) for row in self.repository.read_rows("labor_budgets")]
        rows.sort(key=lambda row: row.get("created_at", row.get("budget_name", "")), reverse=True)
        return self._list_payload("labor_budgets", rows, limit=limit, offset=offset)

    def list_labor_budget_lines(
        self,
        *,
        budget_id: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> dict[str, Any]:
        rows = self.repository.read_rows("labor_budget_lines")
        if budget_id:
            rows = [row for row in rows if row.get("budget_id") == budget_id]
        return self._list_payload("labor_budget_lines", rows, limit=limit, offset=offset)

    def list_forecast_scenarios(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        workflow_rows = [self._forecast_scenario_row(row, source_kind="workflow") for row in self.repository.read_rows("forecast_scenarios")]
        existing_ids = {row.get("scenario_id") for row in workflow_rows}
        derived_rows = [
            self._derived_forecast_scenario_row(row)
            for row in self._read_adaptive_rows("adaptive_scenarios")
            if row.get("scenario_id") not in existing_ids
        ]
        rows = [*workflow_rows, *derived_rows]
        rows.sort(key=lambda row: (row.get("source_kind") != "workflow", row.get("scenario_name", "")))
        return self._list_payload("forecast_scenarios", rows, limit=limit, offset=offset)

    def list_forecast_outputs(
        self,
        *,
        scenario_id: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> dict[str, Any]:
        rows = self.repository.read_rows("forecast_outputs")
        if scenario_id:
            rows = [row for row in rows if row.get("scenario_id") == scenario_id]
        return self._list_payload("forecast_outputs", rows, limit=limit, offset=offset)

    def list_planning_report_requests(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self.repository.read_rows("planning_report_requests")
        rows.sort(key=lambda row: row.get("requested_at", ""), reverse=True)
        return self._list_payload("planning_report_requests", rows, limit=limit, offset=offset)

    def preview_headcount_plan(self, request: HeadcountPlanRequest) -> HeadcountPlanPreview:
        plan_id = self.repository.generate_next_headcount_plan_id()
        errors, warnings = self._headcount_plan_errors(request)
        plan = self._proposed_headcount_plan(request, plan_id)
        lines = self._default_headcount_plan_lines(plan_id)
        plan_ref = AffectedEntityRef("headcount_plan", plan_id, "headcount_plans")
        line_refs = tuple(AffectedEntityRef("headcount_plan_line", row["line_id"], "headcount_plan_lines") for row in lines)
        can_commit = not errors
        return HeadcountPlanPreview(
            operation_id=f"headcount_plan_preview_{plan_id}",
            status="ok" if can_commit else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=(plan_ref, *line_refs),
            after_refs=(plan_ref, *line_refs),
            metadata={
                "operation_type": "headcount_plan_created",
                "can_commit": can_commit,
                "blocking_errors": errors,
                "plan_id": plan_id,
                "proposed_plan": plan,
                "proposed_lines": lines,
                "line_count": len(lines),
                "validation_status": "not_run",
            },
        )

    def commit_headcount_plan(self, request: HeadcountPlanRequest) -> HeadcountPlanResult:
        preview = self.preview_headcount_plan(request)
        plan_id = preview.metadata["plan_id"]
        operation_id = f"headcount_plan_create_{plan_id}"
        if preview.metadata.get("blocking_errors"):
            return self._blocked_headcount_result(operation_id, preview, "headcount_plan_created")
        timestamp = self._now_utc_iso()
        plan = self._with_source_metadata(
            dict(preview.metadata["proposed_plan"]),
            source_record_id=plan_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        lines = [
            self._with_source_metadata(
                dict(row),
                source_record_id=row["line_id"],
                operation_id=operation_id,
                timestamp=timestamp,
                record_status="active",
            )
            for row in preview.metadata["proposed_lines"]
        ]
        self.repository.append_rows("headcount_plans", [plan])
        if lines:
            self.repository.append_rows("headcount_plan_lines", lines)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="headcount_plan_created",
            audit_event_type="HEADCOUNT_PLAN_CREATED",
            request=request,
            timestamp=timestamp,
            effective_date=plan.get("plan_start_date"),
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            metadata={"plan_id": plan_id, "line_count": len(lines), "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            "headcount_plan_created",
            ["headcount_plans", "headcount_plan_lines"],
        )
        return HeadcountPlanResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "headcount_plan_created",
                "can_commit": False,
                "blocking_errors": [],
                "plan_id": plan_id,
                "created_plan": plan,
                "created_lines": lines,
                "line_count": len(lines),
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "HEADCOUNT_PLAN_CREATED",
                "validation_status": "not_run",
            },
        )

    def update_headcount_plan_line(
        self,
        plan_id: str,
        request: HeadcountPlanLineUpdateRequest,
    ) -> HeadcountPlanResult:
        plan = self.repository.find_headcount_plan(plan_id)
        department = self.repository.find_department(request.department_id)
        errors: list[str] = []
        if plan is None:
            errors.append(f"Headcount plan not found: {plan_id}")
        elif self._canonical_plan_status(plan.get("status")) not in {"Draft", "Rejected"}:
            errors.append(f"Headcount plan must be Draft or Rejected; found {plan.get('status') or 'unknown'}.")
        if department is None:
            errors.append(f"department_id {request.department_id} was not found.")
        targets = [self._parse_non_negative_int(value) for value in [request.q1_target, request.q2_target, request.q3_target, request.q4_target]]
        if any(value is None for value in targets):
            errors.append("q1_target, q2_target, q3_target, and q4_target must be integers greater than or equal to 0.")
        existing_line = self._headcount_line_for_department(plan_id, request.department_id)
        baseline = self._parse_int((existing_line or {}).get("baseline_headcount")) or self._baseline_headcount_for_department(request.department_id)
        if targets and all(value is not None for value in targets):
            max_target = max(int(value) for value in targets if value is not None)
            if baseline > 0 and max_target > int(baseline * 1.25) and not request.justification.strip():
                errors.append("justification is required when target headcount increases by more than 25%.")
        line_id = (existing_line or {}).get("line_id") or self.repository.generate_next_headcount_plan_line_id()
        operation_id = f"headcount_plan_line_update_{line_id}_{self._compact_timestamp()}"
        line_ref = AffectedEntityRef("headcount_plan_line", line_id, "headcount_plan_lines")
        if errors:
            return HeadcountPlanResult(
                operation_id=operation_id,
                status="blocked",
                affected_entities=(line_ref,),
                before_refs=(line_ref,),
                after_refs=(line_ref,),
                metadata={
                    "operation_type": "headcount_plan_line_updated",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "plan_id": plan_id,
                    "line_id": line_id,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        updated_line = self._with_source_metadata(
            {
                **(existing_line or {}),
                "line_id": line_id,
                "plan_id": plan_id,
                "department_id": request.department_id.strip(),
                "department_name": (department or {}).get("department_name", request.department_id.strip()),
                "baseline_headcount": str(baseline),
                "q1_target": str(int(targets[0] or 0)),
                "q2_target": str(int(targets[1] or 0)),
                "q3_target": str(int(targets[2] or 0)),
                "q4_target": str(int(targets[3] or 0)),
                "justification": request.justification.strip(),
            },
            source_record_id=line_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        rows = self.repository.read_rows("headcount_plan_lines")
        if not self._replace_row(rows, "line_id", line_id, updated_line):
            rows.append(updated_line)
        self.repository.write_rows("headcount_plan_lines", rows)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="headcount_plan_line_updated",
            audit_event_type="HEADCOUNT_PLAN_LINE_UPDATED",
            request=request,
            timestamp=timestamp,
            effective_date=timestamp[:10],
            affected_entities=(line_ref,),
            before_refs=(line_ref,),
            after_refs=(line_ref,),
            metadata={"plan_id": plan_id, "line_id": line_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "headcount_plan_line_updated", ["headcount_plan_lines"])
        return HeadcountPlanResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(line_ref,),
            before_refs=(line_ref,),
            after_refs=(line_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "headcount_plan_line_updated",
                "can_commit": False,
                "blocking_errors": [],
                "plan_id": plan_id,
                "line_id": line_id,
                "updated_line": updated_line,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "HEADCOUNT_PLAN_LINE_UPDATED",
                "validation_status": "not_run",
            },
        )

    def submit_headcount_plan(self, plan_id: str, request: HeadcountPlanSubmitRequest) -> HeadcountPlanResult:
        return self._transition_headcount_plan(
            plan_id,
            request,
            operation_type="headcount_plan_submitted",
            audit_event_type="HEADCOUNT_PLAN_SUBMITTED",
            target_status="Pending Finance",
            allowed_statuses={"Draft", "Rejected"},
            extra_metadata={"submission_notes": request.submission_notes.strip()},
        )

    def approve_headcount_plan(self, plan_id: str, request: HeadcountPlanApprovalRequest) -> HeadcountPlanResult:
        plan = self.repository.find_headcount_plan(plan_id)
        role = self._status_key(request.approver_role)
        current_status = self._canonical_plan_status((plan or {}).get("status"))
        if role in {"finance", "finance director", "finance admin"}:
            return self._transition_headcount_plan(
                plan_id,
                request,
                operation_type="headcount_plan_approved_finance",
                audit_event_type="HEADCOUNT_PLAN_APPROVED_FINANCE",
                target_status="Pending HR",
                allowed_statuses={"Pending Finance"},
                extra_metadata={"approval_notes": request.approval_notes.strip(), "approver_role": request.approver_role.strip()},
            )
        if role in {"hr", "hr admin", "people ops", "people operations"}:
            return self._transition_headcount_plan(
                plan_id,
                request,
                operation_type="headcount_plan_approved_hr",
                audit_event_type="HEADCOUNT_PLAN_APPROVED_HR",
                target_status="Approved",
                allowed_statuses={"Pending HR"},
                extra_metadata={"approval_notes": request.approval_notes.strip(), "approver_role": request.approver_role.strip()},
            )
        errors = [f"approver_role must be Finance Director or HR Admin; found {request.approver_role or 'missing'}."]
        if plan is not None and current_status is not None:
            errors.append(f"current status is {current_status}.")
        return self._blocked_transition_result(plan_id, "headcount_plan_approved", errors, "headcount_plans")

    def reject_headcount_plan(self, plan_id: str, request: HeadcountPlanApprovalRequest) -> HeadcountPlanResult:
        if not request.rejection_reason.strip():
            return self._blocked_transition_result(
                plan_id,
                "headcount_plan_rejected",
                ["rejection_reason is required."],
                "headcount_plans",
            )
        return self._transition_headcount_plan(
            plan_id,
            request,
            operation_type="headcount_plan_rejected",
            audit_event_type="HEADCOUNT_PLAN_REJECTED",
            target_status="Rejected",
            allowed_statuses={"Pending Finance", "Pending HR", "Submitted"},
            extra_metadata={"rejection_reason": request.rejection_reason.strip()},
        )

    def preview_labor_budget(self, request: LaborBudgetRequest) -> LaborBudgetPreview:
        budget_id = self.repository.generate_next_labor_budget_id()
        errors, warnings = self._labor_budget_errors(request)
        budget = self._proposed_labor_budget(request, budget_id)
        lines = self._default_labor_budget_lines(budget_id, request)
        budget_ref = AffectedEntityRef("labor_budget", budget_id, "labor_budgets")
        line_refs = tuple(AffectedEntityRef("labor_budget_line", row["line_id"], "labor_budget_lines") for row in lines)
        can_commit = not errors
        return LaborBudgetPreview(
            operation_id=f"labor_budget_preview_{budget_id}",
            status="ok" if can_commit else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=(budget_ref, *line_refs),
            after_refs=(budget_ref, *line_refs),
            metadata={
                "operation_type": "labor_budget_created",
                "can_commit": can_commit,
                "blocking_errors": errors,
                "budget_id": budget_id,
                "proposed_budget": budget,
                "proposed_lines": lines,
                "line_count": len(lines),
                "validation_status": "not_run",
            },
        )

    def commit_labor_budget(self, request: LaborBudgetRequest) -> LaborBudgetResult:
        preview = self.preview_labor_budget(request)
        budget_id = preview.metadata["budget_id"]
        operation_id = f"labor_budget_create_{budget_id}"
        if preview.metadata.get("blocking_errors"):
            return self._blocked_labor_result(operation_id, preview, "labor_budget_created")
        timestamp = self._now_utc_iso()
        budget = self._with_source_metadata(
            dict(preview.metadata["proposed_budget"]),
            source_record_id=budget_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        lines = [
            self._with_source_metadata(
                dict(row),
                source_record_id=row["line_id"],
                operation_id=operation_id,
                timestamp=timestamp,
                record_status="active",
            )
            for row in preview.metadata["proposed_lines"]
        ]
        self.repository.append_rows("labor_budgets", [budget])
        if lines:
            self.repository.append_rows("labor_budget_lines", lines)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="labor_budget_created",
            audit_event_type="LABOR_BUDGET_CREATED",
            request=request,
            timestamp=timestamp,
            effective_date=f"{request.fiscal_year}-01-01" if request.fiscal_year.isdigit() else timestamp[:10],
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            metadata={"budget_id": budget_id, "line_count": len(lines), "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            "labor_budget_created",
            ["labor_budgets", "labor_budget_lines"],
        )
        return LaborBudgetResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "labor_budget_created",
                "can_commit": False,
                "blocking_errors": [],
                "budget_id": budget_id,
                "created_budget": budget,
                "created_lines": lines,
                "line_count": len(lines),
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "LABOR_BUDGET_CREATED",
                "validation_status": "not_run",
            },
        )

    def update_labor_budget_line(self, budget_id: str, request: LaborBudgetLineUpdateRequest) -> LaborBudgetResult:
        budget = self.repository.find_labor_budget(budget_id)
        department = self.repository.find_department(request.department_id)
        errors: list[str] = []
        if budget is None:
            errors.append(f"Labor budget not found: {budget_id}")
        elif self._canonical_budget_status(budget.get("status")) not in {"Draft", "Rejected"}:
            errors.append(f"Labor budget must be Draft or Rejected; found {budget.get('status') or 'unknown'}.")
        if department is None:
            errors.append(f"department_id {request.department_id} was not found.")
        amounts = {
            "salaries_budget": self._parse_non_negative_float(request.salaries_budget),
            "benefits_budget": self._parse_non_negative_float(request.benefits_budget),
            "overtime_budget": self._parse_non_negative_float(request.overtime_budget),
            "contractor_budget": self._parse_non_negative_float(request.contractor_budget),
            "total_budget": self._parse_non_negative_float(request.total_budget),
        }
        if any(value is None for value in amounts.values()):
            errors.append("labor budget line amounts must be numeric and greater than or equal to 0.")
        component_total = sum(value or 0 for key, value in amounts.items() if key != "total_budget")
        if amounts["total_budget"] is not None and abs((amounts["total_budget"] or 0) - component_total) > 1:
            errors.append("total_budget must equal salaries + benefits + overtime + contractor budget.")
        existing_line = self._labor_line_for_department(budget_id, request.department_id)
        previous_total = self._parse_float((existing_line or {}).get("total_budget")) or 0
        new_total = amounts["total_budget"] or 0
        if previous_total > 0 and abs(new_total - previous_total) / previous_total > 0.05 and not request.revision_reason.strip():
            errors.append("revision_reason is required when total budget changes by more than 5%.")
        line_id = (existing_line or {}).get("line_id") or self.repository.generate_next_labor_budget_line_id()
        operation_id = f"labor_budget_line_update_{line_id}_{self._compact_timestamp()}"
        line_ref = AffectedEntityRef("labor_budget_line", line_id, "labor_budget_lines")
        if errors:
            return LaborBudgetResult(
                operation_id=operation_id,
                status="blocked",
                affected_entities=(line_ref,),
                before_refs=(line_ref,),
                after_refs=(line_ref,),
                metadata={
                    "operation_type": "labor_budget_line_updated",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "budget_id": budget_id,
                    "line_id": line_id,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        updated_line = self._with_source_metadata(
            {
                **(existing_line or {}),
                "line_id": line_id,
                "budget_id": budget_id,
                "department_id": request.department_id.strip(),
                "department_name": (department or {}).get("department_name", request.department_id.strip()),
                "salaries_budget": self._money(amounts["salaries_budget"] or 0),
                "benefits_budget": self._money(amounts["benefits_budget"] or 0),
                "overtime_budget": self._money(amounts["overtime_budget"] or 0),
                "contractor_budget": self._money(amounts["contractor_budget"] or 0),
                "total_budget": self._money(new_total),
                "revision_reason": request.revision_reason.strip(),
            },
            source_record_id=line_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        rows = self.repository.read_rows("labor_budget_lines")
        if not self._replace_row(rows, "line_id", line_id, updated_line):
            rows.append(updated_line)
        self.repository.write_rows("labor_budget_lines", rows)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="labor_budget_line_updated",
            audit_event_type="LABOR_BUDGET_LINE_UPDATED",
            request=request,
            timestamp=timestamp,
            effective_date=timestamp[:10],
            affected_entities=(line_ref,),
            before_refs=(line_ref,),
            after_refs=(line_ref,),
            metadata={"budget_id": budget_id, "line_id": line_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "labor_budget_line_updated", ["labor_budget_lines"])
        return LaborBudgetResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(line_ref,),
            before_refs=(line_ref,),
            after_refs=(line_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "labor_budget_line_updated",
                "can_commit": False,
                "blocking_errors": [],
                "budget_id": budget_id,
                "line_id": line_id,
                "updated_line": updated_line,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "LABOR_BUDGET_LINE_UPDATED",
                "validation_status": "not_run",
            },
        )

    def submit_labor_budget(self, budget_id: str, request: LaborBudgetSubmitRequest) -> LaborBudgetResult:
        return self._transition_labor_budget(
            budget_id,
            request,
            operation_type="labor_budget_submitted",
            audit_event_type="LABOR_BUDGET_SUBMITTED",
            target_status="Pending Finance",
            allowed_statuses={"Draft", "Rejected"},
            extra_metadata={"submission_notes": request.submission_notes.strip()},
        )

    def approve_labor_budget(self, budget_id: str, request: LaborBudgetApprovalRequest) -> LaborBudgetResult:
        role = self._status_key(request.approver_role)
        if role not in {"finance", "finance director", "finance admin"}:
            return self._blocked_labor_transition_result(
                budget_id,
                "labor_budget_approved",
                [f"approver_role must be Finance Director; found {request.approver_role or 'missing'}."],
            )
        return self._transition_labor_budget(
            budget_id,
            request,
            operation_type="labor_budget_approved",
            audit_event_type="LABOR_BUDGET_APPROVED",
            target_status="Approved",
            allowed_statuses={"Pending Finance"},
            extra_metadata={"approval_notes": request.approval_notes.strip(), "approver_role": request.approver_role.strip()},
        )

    def reject_labor_budget(self, budget_id: str, request: LaborBudgetApprovalRequest) -> LaborBudgetResult:
        if not request.rejection_reason.strip():
            return self._blocked_labor_transition_result(
                budget_id,
                "labor_budget_rejected",
                ["rejection_reason is required."],
            )
        return self._transition_labor_budget(
            budget_id,
            request,
            operation_type="labor_budget_rejected",
            audit_event_type="LABOR_BUDGET_REJECTED",
            target_status="Rejected",
            allowed_statuses={"Pending Finance"},
            extra_metadata={"rejection_reason": request.rejection_reason.strip()},
        )

    def preview_forecast_scenario(self, request: ForecastScenarioRequest) -> ForecastScenarioPreview:
        scenario_id = self.repository.generate_next_forecast_scenario_id()
        errors, warnings = self._forecast_scenario_errors(request)
        scenario = self._proposed_forecast_scenario(request, scenario_id)
        outputs = self._default_forecast_outputs(scenario_id, request)
        scenario_ref = AffectedEntityRef("forecast_scenario", scenario_id, "forecast_scenarios")
        output_refs = tuple(AffectedEntityRef("forecast_output", row["output_id"], "forecast_outputs") for row in outputs)
        can_commit = not errors
        return ForecastScenarioPreview(
            operation_id=f"forecast_scenario_preview_{scenario_id}",
            status="ok" if can_commit else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=(scenario_ref, *output_refs),
            after_refs=(scenario_ref, *output_refs),
            metadata={
                "operation_type": "forecast_scenario_created",
                "can_commit": can_commit,
                "blocking_errors": errors,
                "scenario_id": scenario_id,
                "proposed_scenario": scenario,
                "proposed_outputs": outputs,
                "output_count": len(outputs),
                "validation_status": "not_run",
            },
        )

    def commit_forecast_scenario(self, request: ForecastScenarioRequest) -> ForecastScenarioResult:
        preview = self.preview_forecast_scenario(request)
        scenario_id = preview.metadata["scenario_id"]
        operation_id = f"forecast_scenario_create_{scenario_id}"
        if preview.metadata.get("blocking_errors"):
            return ForecastScenarioResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        scenario = self._with_source_metadata(
            dict(preview.metadata["proposed_scenario"]),
            source_record_id=scenario_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        outputs = [
            self._with_source_metadata(
                dict(row),
                source_record_id=row["output_id"],
                operation_id=operation_id,
                timestamp=timestamp,
                record_status="active",
            )
            for row in preview.metadata["proposed_outputs"]
        ]
        self.repository.append_rows("forecast_scenarios", [scenario])
        if outputs:
            self.repository.append_rows("forecast_outputs", outputs)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="forecast_scenario_created",
            audit_event_type="FORECAST_SCENARIO_CREATED",
            request=request,
            timestamp=timestamp,
            effective_date=timestamp[:10],
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            metadata={"scenario_id": scenario_id, "output_count": len(outputs), "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            "forecast_scenario_created",
            ["forecast_scenarios", "forecast_outputs"],
        )
        return ForecastScenarioResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "forecast_scenario_created",
                "can_commit": False,
                "blocking_errors": [],
                "scenario_id": scenario_id,
                "created_scenario": scenario,
                "created_outputs": outputs,
                "output_count": len(outputs),
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "FORECAST_SCENARIO_CREATED",
                "validation_status": "not_run",
            },
        )

    def compare_forecast_scenarios(self, request: ForecastScenarioCompareRequest) -> ForecastScenarioResult:
        scenario_ids = self._normalized_ids(request.scenario_ids)
        operation_id = f"forecast_scenario_compare_{self._compact_timestamp()}"
        errors: list[str] = []
        if len(scenario_ids) < 2:
            errors.append("at least two scenario_ids are required for comparison.")
        summaries: list[dict[str, Any]] = []
        for scenario_id in scenario_ids:
            scenario = self._find_scenario_any(scenario_id)
            if scenario is None:
                errors.append(f"scenario_id {scenario_id} was not found.")
                continue
            summaries.append(self._scenario_summary(scenario_id, scenario))
        base_id = request.base_scenario_id.strip() or (scenario_ids[0] if scenario_ids else "")
        if base_id and base_id not in scenario_ids:
            errors.append("base_scenario_id must be one of scenario_ids.")
        if errors:
            return ForecastScenarioResult(
                operation_id=operation_id,
                status="blocked",
                metadata={
                    "operation_type": "forecast_scenarios_compared",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "scenario_ids": scenario_ids,
                    "validation_status": "not_run",
                },
            )
        base = next((row for row in summaries if row["scenario_id"] == base_id), summaries[0] if summaries else {})
        compared = []
        for row in summaries:
            compared.append(
                {
                    **row,
                    "headcount_delta_vs_base": row["total_headcount"] - base.get("total_headcount", 0),
                    "labor_cost_delta_vs_base": self._money(row["total_labor_cost"] - base.get("total_labor_cost", 0)),
                }
            )
        refs = tuple(AffectedEntityRef("forecast_scenario", row["scenario_id"], "forecast_scenarios") for row in summaries)
        return ForecastScenarioResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=refs,
            before_refs=refs,
            after_refs=refs,
            metadata={
                "operation_type": "forecast_scenarios_compared",
                "can_commit": False,
                "blocking_errors": [],
                "base_scenario_id": base_id,
                "scenario_ids": scenario_ids,
                "comparison": compared,
                "validation_status": "not_run",
            },
        )

    def promote_forecast_scenario(
        self,
        scenario_id: str,
        request: ForecastScenarioPromoteRequest,
    ) -> ForecastScenarioResult:
        scenario = self.repository.find_forecast_scenario(scenario_id)
        errors: list[str] = []
        if scenario is None:
            errors.append(f"Forecast scenario not found: {scenario_id}")
        elif self._canonical_forecast_status(scenario.get("status")) not in {"Calculated", "Approved"}:
            errors.append(f"Forecast scenario must be Calculated or Approved; found {scenario.get('status') or 'unknown'}.")
        fiscal_year = request.fiscal_year.strip() or self._fiscal_year_from_period((scenario or {}).get("base_period"))
        budget_name = request.budget_name.strip() or f"{(scenario or {}).get('scenario_name', scenario_id)} Promoted Budget"
        if self.repository.find_duplicate_labor_budget(budget_name=budget_name, fiscal_year=fiscal_year):
            errors.append("Duplicate labor budget exists for budget_name and fiscal_year.")
        operation_id = f"forecast_scenario_promote_{scenario_id}_{self._compact_timestamp()}"
        scenario_ref = AffectedEntityRef("forecast_scenario", scenario_id, "forecast_scenarios")
        if errors:
            return ForecastScenarioResult(
                operation_id=operation_id,
                status="blocked",
                affected_entities=(scenario_ref,),
                before_refs=(scenario_ref,),
                after_refs=(scenario_ref,),
                metadata={
                    "operation_type": "forecast_scenario_promoted_to_budget",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "scenario_id": scenario_id,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        budget_id = self.repository.generate_next_labor_budget_id()
        budget = self._with_source_metadata(
            {
                "budget_id": budget_id,
                "budget_name": budget_name,
                "fiscal_year": fiscal_year,
                "budget_period": self._canonical_plan_period(request.budget_period) or "Annual",
                "status": "Draft",
                "source_scenario_id": scenario_id,
                "import_from_headcount_plan": "false",
                "headcount_plan_id": "",
                "notes": request.notes.strip(),
            },
            source_record_id=budget_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        output_rows = self._outputs_for_scenario(scenario_id)
        lines = [
            self._with_source_metadata(
                {
                    "line_id": line_id,
                    "budget_id": budget_id,
                    "department_id": row.get("department_id", ""),
                    "department_name": row.get("department_name", ""),
                    "salaries_budget": row.get("forecast_labor_cost", "0.00"),
                    "benefits_budget": self._money((self._parse_float(row.get("forecast_labor_cost")) or 0) * 0.18),
                    "overtime_budget": "0.00",
                    "contractor_budget": "0.00",
                    "total_budget": self._money((self._parse_float(row.get("forecast_labor_cost")) or 0) * 1.18),
                    "revision_reason": f"Promoted from scenario {scenario_id}",
                },
                source_record_id=line_id,
                operation_id=operation_id,
                timestamp=timestamp,
                record_status="active",
            )
            for line_id, row in zip(
                self._sequential_ids(self.repository.generate_next_labor_budget_line_id(), "LBL", len(output_rows)),
                output_rows,
            )
        ]
        updated_scenario = self._with_update_metadata({**scenario, "status": "Promoted", "promoted_budget_id": budget_id}, operation_id=operation_id, timestamp=timestamp)
        scenario_rows = self.repository.read_rows("forecast_scenarios")
        self._replace_row(scenario_rows, "scenario_id", scenario_id, updated_scenario)
        self.repository.write_rows("forecast_scenarios", scenario_rows)
        self.repository.append_rows("labor_budgets", [budget])
        if lines:
            self.repository.append_rows("labor_budget_lines", lines)
        budget_ref = AffectedEntityRef("labor_budget", budget_id, "labor_budgets")
        line_refs = tuple(AffectedEntityRef("labor_budget_line", row["line_id"], "labor_budget_lines") for row in lines)
        affected = (scenario_ref, budget_ref, *line_refs)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="forecast_scenario_promoted_to_budget",
            audit_event_type="SCENARIO_PROMOTED_TO_BUDGET",
            request=request,
            timestamp=timestamp,
            effective_date=timestamp[:10],
            affected_entities=affected,
            before_refs=(scenario_ref,),
            after_refs=affected,
            metadata={"scenario_id": scenario_id, "budget_id": budget_id, "line_count": len(lines), "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            "forecast_scenario_promoted_to_budget",
            ["forecast_scenarios", "labor_budgets", "labor_budget_lines"],
        )
        return ForecastScenarioResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=affected,
            before_refs=(scenario_ref,),
            after_refs=affected,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "forecast_scenario_promoted_to_budget",
                "can_commit": False,
                "blocking_errors": [],
                "scenario_id": scenario_id,
                "budget_id": budget_id,
                "created_budget": budget,
                "created_lines": lines,
                "updated_scenario": updated_scenario,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "SCENARIO_PROMOTED_TO_BUDGET",
                "validation_status": "not_run",
            },
        )

    def run_plan_vs_actual_report(self, request: PlanVsActualReportRequest) -> PlanVsActualReportResult:
        operation_id = f"plan_vs_actual_report_{self._compact_timestamp()}"
        errors = self._plan_vs_actual_errors(request)
        if errors:
            return PlanVsActualReportResult(
                operation_id=operation_id,
                status="blocked",
                metadata={
                    "operation_type": "plan_vs_actual_report_generated",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "validation_status": "not_run",
                },
            )
        rows = self._plan_actual_report_rows(request)
        totals = self._plan_actual_totals(rows)
        timestamp = self._now_utc_iso()
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="plan_vs_actual_report_generated",
            audit_event_type="PLAN_VS_ACTUAL_REPORT_GENERATED",
            request=request,
            timestamp=timestamp,
            effective_date=request.report_period_end,
            affected_entities=(),
            metadata={"row_count": len(rows), "validation_status": "not_run"},
        )
        return PlanVsActualReportResult(
            operation_id=operation_id,
            status="completed",
            audit_ref=audit_ref,
            metadata={
                "operation_type": "plan_vs_actual_report_generated",
                "can_commit": False,
                "blocking_errors": [],
                "report_rows": rows,
                "summary": totals,
                "row_count": len(rows),
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "PLAN_VS_ACTUAL_REPORT_GENERATED",
                "validation_status": "not_run",
            },
        )

    def export_plan_vs_actual_report(self, request: PlanVsActualExportRequest) -> PlanVsActualReportResult:
        operation_id = f"plan_vs_actual_export_{self._compact_timestamp()}"
        report_request = PlanVsActualReportRequest(
            report_period_start=request.report_period_start,
            report_period_end=request.report_period_end,
            departments=request.departments,
            group_by=request.group_by,
            include_headcount=request.include_headcount,
            include_compensation=request.include_compensation,
            include_benefits=request.include_benefits,
            include_overtime=request.include_overtime,
            format=request.format,
            trigger=request.trigger,
            source=request.source,
            request_id=request.request_id,
            actor_label=request.actor_label,
            metadata=request.metadata,
        )
        errors = self._plan_vs_actual_errors(report_request)
        export_format = self._canonical_export_format(request.format)
        if export_format is None:
            errors.append("format must be CSV, JSON, or XLSX.")
        if errors:
            return PlanVsActualReportResult(
                operation_id=operation_id,
                status="blocked",
                metadata={
                    "operation_type": "plan_vs_actual_exported",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "validation_status": "not_run",
                },
            )
        rows = self._plan_actual_report_rows(report_request)
        totals = self._plan_actual_totals(rows)
        timestamp = self._now_utc_iso()
        report_request_id = self.repository.generate_next_planning_report_request_id()
        row = self._with_source_metadata(
            {
                "report_request_id": report_request_id,
                "report_type": "Plan vs Actual",
                "report_period_start": request.report_period_start.strip(),
                "report_period_end": request.report_period_end.strip(),
                "departments": "|".join(self._normalized_ids(request.departments)),
                "group_by": self._canonical_group_by(request.group_by) or "Department",
                "format": export_format or "CSV",
                "requested_at": timestamp,
                "status": "Completed",
                "row_count": str(len(rows)),
                "planned_headcount": str(totals["planned_headcount"]),
                "actual_headcount": str(totals["actual_headcount"]),
                "planned_labor_cost": self._money(totals["planned_labor_cost"]),
                "actual_labor_cost": self._money(totals["actual_labor_cost"]),
                "variance_amount": self._money(totals["variance_amount"]),
            },
            source_record_id=report_request_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("planning_report_requests", [row])
        report_ref = AffectedEntityRef("planning_report_request", report_request_id, "planning_report_requests")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="plan_vs_actual_exported",
            audit_event_type="PLAN_VS_ACTUAL_EXPORTED",
            request=request,
            timestamp=timestamp,
            effective_date=request.report_period_end,
            affected_entities=(report_ref,),
            after_refs=(report_ref,),
            metadata={"report_request_id": report_request_id, "row_count": len(rows), "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "plan_vs_actual_exported", ["planning_report_requests"])
        return PlanVsActualReportResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(report_ref,),
            after_refs=(report_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "plan_vs_actual_exported",
                "can_commit": False,
                "blocking_errors": [],
                "report_request_id": report_request_id,
                "created_report_request": row,
                "report_rows": rows,
                "summary": totals,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "PLAN_VS_ACTUAL_EXPORTED",
                "validation_status": "not_run",
            },
        )

    def _headcount_plan_errors(self, request: HeadcountPlanRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        for field_name, value in [
            ("plan_name", request.plan_name),
            ("plan_period", request.plan_period),
            ("fiscal_year", request.fiscal_year),
            ("plan_start_date", request.plan_start_date),
            ("plan_end_date", request.plan_end_date),
            ("baseline_method", request.baseline_method),
        ]:
            if not str(value or "").strip():
                errors.append(f"{field_name} is required.")
        start_date = self._parse_iso_date(request.plan_start_date)
        end_date = self._parse_iso_date(request.plan_end_date)
        if request.plan_start_date.strip() and start_date is None:
            errors.append("plan_start_date must be an ISO date in YYYY-MM-DD format.")
        if request.plan_end_date.strip() and end_date is None:
            errors.append("plan_end_date must be an ISO date in YYYY-MM-DD format.")
        if start_date is not None and end_date is not None and end_date <= start_date:
            errors.append("plan_end_date must be after plan_start_date.")
        if self._canonical_plan_period(request.plan_period) is None:
            errors.append("plan_period must be Annual, H1, H2, or Quarterly.")
        if self._canonical_baseline_method(request.baseline_method) is None:
            errors.append("baseline_method must be Current Headcount, Last Year Actuals, or Custom.")
        status_value = self._canonical_plan_status(request.status)
        if status_value is None:
            errors.append("status must be Draft, Submitted, Pending Finance, Pending HR, Approved, or Rejected.")
        elif status_value not in {"Draft"}:
            errors.append("new headcount plans must start in Draft status.")
        if request.fiscal_year.strip() and not request.fiscal_year.strip().isdigit():
            errors.append("fiscal_year must be a four-digit year.")
        if self.repository.find_duplicate_headcount_plan(plan_name=request.plan_name, fiscal_year=request.fiscal_year):
            errors.append("Duplicate headcount plan exists for plan_name and fiscal_year.")
        if not self.repository.read_rows("adp_departments"):
            warnings.append("No departments are available; the plan will be created without plan lines.")
        return errors, warnings

    def _labor_budget_errors(self, request: LaborBudgetRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        for field_name, value in [
            ("budget_name", request.budget_name),
            ("fiscal_year", request.fiscal_year),
            ("budget_period", request.budget_period),
        ]:
            if not str(value or "").strip():
                errors.append(f"{field_name} is required.")
        if request.fiscal_year.strip() and not request.fiscal_year.strip().isdigit():
            errors.append("fiscal_year must be a four-digit year.")
        if self._canonical_plan_period(request.budget_period) is None:
            errors.append("budget_period must be Annual, H1, H2, or Quarterly.")
        status_value = self._canonical_budget_status(request.status)
        if status_value is None:
            errors.append("status must be Draft, Submitted, Pending Finance, Approved, or Rejected.")
        elif status_value != "Draft":
            errors.append("new labor budgets must start in Draft status.")
        if request.import_from_headcount_plan:
            if not request.headcount_plan_id:
                errors.append("headcount_plan_id is required when import_from_headcount_plan is true.")
            elif self.repository.find_headcount_plan(request.headcount_plan_id) is None:
                errors.append(f"headcount_plan_id {request.headcount_plan_id} was not found.")
        if self.repository.find_duplicate_labor_budget(budget_name=request.budget_name, fiscal_year=request.fiscal_year):
            errors.append("Duplicate labor budget exists for budget_name and fiscal_year.")
        if not self.repository.read_rows("adp_departments"):
            warnings.append("No departments are available; the budget will be created without budget lines.")
        return errors, warnings

    def _forecast_scenario_errors(self, request: ForecastScenarioRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        for field_name, value in [
            ("scenario_name", request.scenario_name),
            ("base_period", request.base_period),
            ("headcount_growth_assumption", request.headcount_growth_assumption),
            ("compensation_inflation_assumption", request.compensation_inflation_assumption),
            ("benefits_cost_inflation_assumption", request.benefits_cost_inflation_assumption),
            ("attrition_rate_assumption", request.attrition_rate_assumption),
            ("new_hire_ramp_months", request.new_hire_ramp_months),
        ]:
            if not str(value or "").strip():
                errors.append(f"{field_name} is required.")
        for field_name, value in [
            ("headcount_growth_assumption", request.headcount_growth_assumption),
            ("compensation_inflation_assumption", request.compensation_inflation_assumption),
            ("benefits_cost_inflation_assumption", request.benefits_cost_inflation_assumption),
            ("attrition_rate_assumption", request.attrition_rate_assumption),
        ]:
            parsed = self._parse_float(value)
            if parsed is None:
                errors.append(f"{field_name} must be numeric.")
            elif parsed < -1 or parsed > 10:
                errors.append(f"{field_name} must be between -1.0 and 10.0.")
        ramp = self._parse_non_negative_int(request.new_hire_ramp_months)
        if ramp is None:
            errors.append("new_hire_ramp_months must be an integer greater than or equal to 0.")
        status_value = self._canonical_forecast_status(request.status)
        if status_value is None:
            errors.append("status must be Draft, Calculated, Approved, Promoted, or Archived.")
        elif status_value not in {"Draft", "Calculated"}:
            errors.append("new forecast scenarios must start in Draft or Calculated status.")
        if self.repository.find_duplicate_forecast_scenario(scenario_name=request.scenario_name, base_period=request.base_period):
            errors.append("Duplicate forecast scenario exists for scenario_name and base_period.")
        if not self._baseline_planning_departments():
            warnings.append("No planning department baseline rows are available; forecast outputs will be empty.")
        return errors, warnings

    def _plan_vs_actual_errors(self, request: PlanVsActualReportRequest) -> list[str]:
        errors: list[str] = []
        start = self._parse_iso_date(request.report_period_start)
        end = self._parse_iso_date(request.report_period_end)
        if not request.report_period_start.strip():
            errors.append("report_period_start is required.")
        elif start is None:
            errors.append("report_period_start must be an ISO date in YYYY-MM-DD format.")
        if not request.report_period_end.strip():
            errors.append("report_period_end is required.")
        elif end is None:
            errors.append("report_period_end must be an ISO date in YYYY-MM-DD format.")
        if start is not None and end is not None and end < start:
            errors.append("report_period_end must be on or after report_period_start.")
        if self._canonical_group_by(request.group_by) is None:
            errors.append("group_by must be Department, Site, or Period.")
        if not any([request.include_headcount, request.include_compensation, request.include_benefits, request.include_overtime]):
            errors.append("At least one report metric must be selected.")
        missing_departments = [department_id for department_id in self._normalized_ids(request.departments) if self.repository.find_department(department_id) is None]
        if missing_departments:
            errors.append(f"Unknown department ids: {', '.join(missing_departments)}.")
        return errors

    def _proposed_headcount_plan(self, request: HeadcountPlanRequest, plan_id: str) -> dict[str, str]:
        return {
            "plan_id": plan_id,
            "plan_name": request.plan_name.strip(),
            "plan_period": self._canonical_plan_period(request.plan_period) or request.plan_period.strip(),
            "fiscal_year": request.fiscal_year.strip(),
            "plan_start_date": request.plan_start_date.strip(),
            "plan_end_date": request.plan_end_date.strip(),
            "baseline_method": self._canonical_baseline_method(request.baseline_method) or request.baseline_method.strip(),
            "status": "Draft",
            "approval_stage": "Not Submitted",
            "notes": request.notes.strip(),
        }

    def _proposed_labor_budget(self, request: LaborBudgetRequest, budget_id: str) -> dict[str, str]:
        return {
            "budget_id": budget_id,
            "budget_name": request.budget_name.strip(),
            "fiscal_year": request.fiscal_year.strip(),
            "budget_period": self._canonical_plan_period(request.budget_period) or request.budget_period.strip(),
            "import_from_headcount_plan": str(bool(request.import_from_headcount_plan)).lower(),
            "headcount_plan_id": (request.headcount_plan_id or "").strip(),
            "status": "Draft",
            "approval_stage": "Not Submitted",
            "notes": request.notes.strip(),
        }

    def _proposed_forecast_scenario(self, request: ForecastScenarioRequest, scenario_id: str) -> dict[str, str]:
        return {
            "scenario_id": scenario_id,
            "scenario_name": request.scenario_name.strip(),
            "description": request.description.strip(),
            "base_period": request.base_period.strip(),
            "headcount_growth_assumption": self._decimal_text(request.headcount_growth_assumption),
            "compensation_inflation_assumption": self._decimal_text(request.compensation_inflation_assumption),
            "benefits_cost_inflation_assumption": self._decimal_text(request.benefits_cost_inflation_assumption),
            "attrition_rate_assumption": self._decimal_text(request.attrition_rate_assumption),
            "new_hire_ramp_months": str(self._parse_non_negative_int(request.new_hire_ramp_months) or 0),
            "status": self._canonical_forecast_status(request.status) or "Draft",
            "promoted_budget_id": "",
        }

    def _default_headcount_plan_lines(self, plan_id: str) -> list[dict[str, str]]:
        departments = self._active_departments()
        first_id = self.repository.generate_next_headcount_plan_line_id()
        line_ids = self._sequential_ids(first_id, "HPL", len(departments))
        rows: list[dict[str, str]] = []
        for line_id, department in zip(line_ids, departments):
            department_id = department.get("department_id", "")
            baseline = self._baseline_headcount_for_department(department_id)
            rows.append(
                {
                    "line_id": line_id,
                    "plan_id": plan_id,
                    "department_id": department_id,
                    "department_name": department.get("department_name", department_id),
                    "baseline_headcount": str(baseline),
                    "q1_target": str(baseline),
                    "q2_target": str(baseline),
                    "q3_target": str(baseline),
                    "q4_target": str(baseline),
                    "justification": "Baseline imported from current workforce data",
                }
            )
        return rows

    def _default_labor_budget_lines(self, budget_id: str, request: LaborBudgetRequest) -> list[dict[str, str]]:
        departments = self._active_departments()
        first_id = self.repository.generate_next_labor_budget_line_id()
        line_ids = self._sequential_ids(first_id, "LBL", len(departments))
        labor_cost_by_department = self._baseline_labor_costs_by_department()
        headcount_by_department: dict[str, int] = {}
        if request.import_from_headcount_plan and request.headcount_plan_id:
            for line in self.repository.read_rows("headcount_plan_lines"):
                if line.get("plan_id") == request.headcount_plan_id:
                    headcount_by_department[line.get("department_id", "")] = self._parse_int(line.get("q4_target")) or 0
        rows: list[dict[str, str]] = []
        for line_id, department in zip(line_ids, departments):
            department_id = department.get("department_id", "")
            baseline_headcount = headcount_by_department.get(department_id, self._baseline_headcount_for_department(department_id))
            generated_cost = labor_cost_by_department.get(department_id, 0.0)
            total = generated_cost or float(baseline_headcount * 115000)
            salaries = total * 0.78
            benefits = total * 0.18
            overtime = total * 0.03
            contractor = max(total - salaries - benefits - overtime, 0)
            rows.append(
                {
                    "line_id": line_id,
                    "budget_id": budget_id,
                    "department_id": department_id,
                    "department_name": department.get("department_name", department_id),
                    "salaries_budget": self._money(salaries),
                    "benefits_budget": self._money(benefits),
                    "overtime_budget": self._money(overtime),
                    "contractor_budget": self._money(contractor),
                    "total_budget": self._money(salaries + benefits + overtime + contractor),
                    "revision_reason": "Initial budget baseline",
                }
            )
        return rows

    def _default_forecast_outputs(self, scenario_id: str, request: ForecastScenarioRequest) -> list[dict[str, str]]:
        baseline_rows = self._baseline_planning_departments()
        growth = self._parse_float(request.headcount_growth_assumption) or 0
        comp_inflation = self._parse_float(request.compensation_inflation_assumption) or 0
        benefit_inflation = self._parse_float(request.benefits_cost_inflation_assumption) or 0
        attrition = self._parse_float(request.attrition_rate_assumption) or 0
        first_id = self.repository.generate_next_forecast_output_id()
        output_ids = self._sequential_ids(first_id, "FOUT", len(baseline_rows))
        outputs: list[dict[str, str]] = []
        for output_id, row in zip(output_ids, baseline_rows):
            baseline_headcount = int(row["baseline_headcount"])
            forecast_headcount = max(round(baseline_headcount * (1 + growth - attrition)), 0)
            baseline_cost = float(row["baseline_labor_cost"])
            forecast_cost = baseline_cost * (1 + comp_inflation + benefit_inflation)
            outputs.append(
                {
                    "output_id": output_id,
                    "scenario_id": scenario_id,
                    "department_id": row["department_id"],
                    "department_name": row["department_name"],
                    "base_period": request.base_period.strip(),
                    "baseline_headcount": str(baseline_headcount),
                    "forecast_headcount": str(forecast_headcount),
                    "baseline_labor_cost": self._money(baseline_cost),
                    "forecast_labor_cost": self._money(forecast_cost),
                    "headcount_delta": str(forecast_headcount - baseline_headcount),
                    "labor_cost_delta": self._money(forecast_cost - baseline_cost),
                }
            )
        return outputs

    def _transition_headcount_plan(
        self,
        plan_id: str,
        request: HeadcountPlanSubmitRequest | HeadcountPlanApprovalRequest,
        *,
        operation_type: str,
        audit_event_type: str,
        target_status: str,
        allowed_statuses: set[str],
        extra_metadata: dict[str, Any],
    ) -> HeadcountPlanResult:
        plan = self.repository.find_headcount_plan(plan_id)
        plan_ref = AffectedEntityRef("headcount_plan", plan_id, "headcount_plans")
        operation_id = f"{operation_type}_{plan_id}_{self._compact_timestamp()}"
        errors: list[str] = []
        if plan is None:
            errors.append(f"Headcount plan not found: {plan_id}")
        else:
            current_status = self._canonical_plan_status(plan.get("status"))
            if current_status not in allowed_statuses:
                errors.append(f"Headcount plan status must be one of {sorted(allowed_statuses)}; found {plan.get('status') or 'unknown'}.")
        if errors:
            return self._blocked_transition_result(plan_id, operation_type, errors, "headcount_plans", operation_id=operation_id)
        timestamp = self._now_utc_iso()
        updated = self._with_update_metadata(
            {
                **plan,
                "status": target_status,
                "approval_stage": target_status,
                **{key: str(value) for key, value in extra_metadata.items() if value not in (None, "")},
            },
            operation_id=operation_id,
            timestamp=timestamp,
        )
        rows = self.repository.read_rows("headcount_plans")
        self._replace_row(rows, "plan_id", plan_id, updated)
        self.repository.write_rows("headcount_plans", rows)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type=operation_type,
            audit_event_type=audit_event_type,
            request=request,
            timestamp=timestamp,
            effective_date=timestamp[:10],
            affected_entities=(plan_ref,),
            before_refs=(plan_ref,),
            after_refs=(plan_ref,),
            metadata={"plan_id": plan_id, "status": target_status, "validation_status": "not_run", **extra_metadata},
        )
        self._mark_workflow_freshness(operation_id, timestamp, operation_type, ["headcount_plans"])
        return HeadcountPlanResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(plan_ref,),
            before_refs=(plan_ref,),
            after_refs=(plan_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": operation_type,
                "can_commit": False,
                "blocking_errors": [],
                "plan_id": plan_id,
                "updated_plan": updated,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": audit_event_type,
                "validation_status": "not_run",
            },
        )

    def _transition_labor_budget(
        self,
        budget_id: str,
        request: LaborBudgetSubmitRequest | LaborBudgetApprovalRequest,
        *,
        operation_type: str,
        audit_event_type: str,
        target_status: str,
        allowed_statuses: set[str],
        extra_metadata: dict[str, Any],
    ) -> LaborBudgetResult:
        budget = self.repository.find_labor_budget(budget_id)
        budget_ref = AffectedEntityRef("labor_budget", budget_id, "labor_budgets")
        operation_id = f"{operation_type}_{budget_id}_{self._compact_timestamp()}"
        errors: list[str] = []
        if budget is None:
            errors.append(f"Labor budget not found: {budget_id}")
        else:
            current_status = self._canonical_budget_status(budget.get("status"))
            if current_status not in allowed_statuses:
                errors.append(f"Labor budget status must be one of {sorted(allowed_statuses)}; found {budget.get('status') or 'unknown'}.")
        if errors:
            return self._blocked_labor_transition_result(budget_id, operation_type, errors, operation_id=operation_id)
        timestamp = self._now_utc_iso()
        updated = self._with_update_metadata(
            {
                **budget,
                "status": target_status,
                "approval_stage": target_status,
                **{key: str(value) for key, value in extra_metadata.items() if value not in (None, "")},
            },
            operation_id=operation_id,
            timestamp=timestamp,
        )
        rows = self.repository.read_rows("labor_budgets")
        self._replace_row(rows, "budget_id", budget_id, updated)
        self.repository.write_rows("labor_budgets", rows)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type=operation_type,
            audit_event_type=audit_event_type,
            request=request,
            timestamp=timestamp,
            effective_date=timestamp[:10],
            affected_entities=(budget_ref,),
            before_refs=(budget_ref,),
            after_refs=(budget_ref,),
            metadata={"budget_id": budget_id, "status": target_status, "validation_status": "not_run", **extra_metadata},
        )
        self._mark_workflow_freshness(operation_id, timestamp, operation_type, ["labor_budgets"])
        return LaborBudgetResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(budget_ref,),
            before_refs=(budget_ref,),
            after_refs=(budget_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": operation_type,
                "can_commit": False,
                "blocking_errors": [],
                "budget_id": budget_id,
                "updated_budget": updated,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": audit_event_type,
                "validation_status": "not_run",
            },
        )

    def _blocked_headcount_result(
        self,
        operation_id: str,
        preview: HeadcountPlanPreview,
        operation_type: str,
    ) -> HeadcountPlanResult:
        return HeadcountPlanResult(
            operation_id=operation_id,
            status="blocked",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            metadata={**preview.metadata, "operation_type": operation_type, "can_commit": False},
        )

    def _blocked_labor_result(
        self,
        operation_id: str,
        preview: LaborBudgetPreview,
        operation_type: str,
    ) -> LaborBudgetResult:
        return LaborBudgetResult(
            operation_id=operation_id,
            status="blocked",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            metadata={**preview.metadata, "operation_type": operation_type, "can_commit": False},
        )

    def _blocked_transition_result(
        self,
        entity_id: str,
        operation_type: str,
        errors: list[str],
        table_name: str,
        *,
        operation_id: str | None = None,
    ) -> HeadcountPlanResult:
        ref = AffectedEntityRef("headcount_plan", entity_id, table_name)
        return HeadcountPlanResult(
            operation_id=operation_id or f"{operation_type}_{entity_id}_{self._compact_timestamp()}",
            status="blocked",
            affected_entities=(ref,),
            before_refs=(ref,),
            after_refs=(ref,),
            metadata={
                "operation_type": operation_type,
                "can_commit": False,
                "blocking_errors": errors,
                "plan_id": entity_id,
                "validation_status": "not_run",
            },
        )

    def _blocked_labor_transition_result(
        self,
        budget_id: str,
        operation_type: str,
        errors: list[str],
        *,
        operation_id: str | None = None,
    ) -> LaborBudgetResult:
        ref = AffectedEntityRef("labor_budget", budget_id, "labor_budgets")
        return LaborBudgetResult(
            operation_id=operation_id or f"{operation_type}_{budget_id}_{self._compact_timestamp()}",
            status="blocked",
            affected_entities=(ref,),
            before_refs=(ref,),
            after_refs=(ref,),
            metadata={
                "operation_type": operation_type,
                "can_commit": False,
                "blocking_errors": errors,
                "budget_id": budget_id,
                "validation_status": "not_run",
            },
        )

    def _headcount_plan_row(self, row: dict[str, str]) -> dict[str, str]:
        lines = [line for line in self.repository.read_rows("headcount_plan_lines") if line.get("plan_id") == row.get("plan_id")]
        q4_total = sum(self._parse_int(line.get("q4_target")) or 0 for line in lines)
        return {**row, "line_count": str(len(lines)), "q4_target_total": str(q4_total)}

    def _labor_budget_row(self, row: dict[str, str]) -> dict[str, str]:
        lines = [line for line in self.repository.read_rows("labor_budget_lines") if line.get("budget_id") == row.get("budget_id")]
        total = sum(self._parse_float(line.get("total_budget")) or 0 for line in lines)
        return {**row, "line_count": str(len(lines)), "total_budget": self._money(total)}

    def _forecast_scenario_row(self, row: dict[str, str], *, source_kind: str) -> dict[str, str]:
        outputs = self._outputs_for_scenario(row.get("scenario_id", ""))
        total_headcount = sum(self._parse_int(output.get("forecast_headcount")) or 0 for output in outputs)
        total_cost = sum(self._parse_float(output.get("forecast_labor_cost")) or 0 for output in outputs)
        return {
            **row,
            "source_kind": source_kind,
            "output_count": str(len(outputs)),
            "total_forecast_headcount": str(total_headcount),
            "total_forecast_labor_cost": self._money(total_cost),
        }

    @staticmethod
    def _derived_forecast_scenario_row(row: dict[str, str]) -> dict[str, str]:
        return {
            "scenario_id": row.get("scenario_id", ""),
            "scenario_name": row.get("scenario_name", ""),
            "description": row.get("scenario_description", ""),
            "base_period": "",
            "headcount_growth_assumption": "",
            "compensation_inflation_assumption": "",
            "benefits_cost_inflation_assumption": "",
            "attrition_rate_assumption": "",
            "new_hire_ramp_months": "",
            "status": row.get("scenario_status", "active").title(),
            "source_kind": "generated",
            "output_count": "0",
            "total_forecast_headcount": "0",
            "total_forecast_labor_cost": "0.00",
            "record_status": row.get("record_status", "active"),
        }

    def _active_departments(self) -> list[dict[str, str]]:
        rows = [
            row
            for row in self.repository.read_rows("adp_departments")
            if self._status_key(row.get("record_status", "active")) == "active"
        ]
        rows.sort(key=lambda row: row.get("department_name", row.get("department_id", "")))
        return rows

    def _baseline_headcount_for_department(self, department_id: str) -> int:
        positions = [
            row
            for row in self.repository.read_rows("adp_positions")
            if row.get("department_id") == department_id
            and self._status_key(row.get("position_status")) == "filled"
            and self._status_key(row.get("record_status", "active")) == "active"
        ]
        if positions:
            return len(positions)
        generated = [
            row
            for row in self._read_adaptive_rows("adaptive_headcount_plan")
            if row.get("source_department_id") == department_id and self._status_key(row.get("record_status", "active")) == "active"
        ]
        return sum(self._parse_int(row.get("planned_headcount")) or 0 for row in generated)

    def _baseline_labor_cost_for_department(self, department_id: str) -> float:
        return self._baseline_labor_costs_by_department().get(department_id, 0.0)

    def _baseline_labor_costs_by_department(self) -> dict[str, float]:
        department_map = self._adaptive_department_source_map()
        totals: dict[str, float] = {}
        for row in self._read_adaptive_rows("adaptive_labor_budget"):
            if self._status_key(row.get("record_status", "active")) != "active":
                continue
            department_id = self._source_department_from_adaptive(row, department_map)
            if not department_id:
                continue
            totals[department_id] = totals.get(department_id, 0.0) + (self._parse_float(row.get("budget_amount")) or 0.0)
        return totals

    def _baseline_planning_departments(self) -> list[dict[str, str]]:
        departments = self._active_departments()
        labor_cost_by_department = self._baseline_labor_costs_by_department()
        rows: list[dict[str, str]] = []
        for department in departments:
            department_id = department.get("department_id", "")
            rows.append(
                {
                    "department_id": department_id,
                    "department_name": department.get("department_name", department_id),
                    "baseline_headcount": str(self._baseline_headcount_for_department(department_id)),
                    "baseline_labor_cost": self._money(labor_cost_by_department.get(department_id, 0.0)),
                }
            )
        return rows

    def _adaptive_department_source_map(self) -> dict[str, str]:
        return {
            row.get("adaptive_department_id", ""): row.get("source_department_id", "")
            for row in self._read_adaptive_rows("adaptive_departments")
            if row.get("adaptive_department_id")
        }

    def _source_department_from_adaptive(self, row: dict[str, str], department_map: dict[str, str] | None = None) -> str:
        source_department_id = row.get("source_department_id", "")
        if source_department_id:
            return source_department_id
        adaptive_department_id = row.get("adaptive_department_id", "")
        if department_map is None:
            department_map = self._adaptive_department_source_map()
        return department_map.get(adaptive_department_id, "")

    def _headcount_line_for_department(self, plan_id: str, department_id: str) -> dict[str, str] | None:
        for row in self.repository.read_rows("headcount_plan_lines"):
            if row.get("plan_id") == plan_id and row.get("department_id") == department_id:
                return row
        return None

    def _labor_line_for_department(self, budget_id: str, department_id: str) -> dict[str, str] | None:
        for row in self.repository.read_rows("labor_budget_lines"):
            if row.get("budget_id") == budget_id and row.get("department_id") == department_id:
                return row
        return None

    def _outputs_for_scenario(self, scenario_id: str) -> list[dict[str, str]]:
        return [row for row in self.repository.read_rows("forecast_outputs") if row.get("scenario_id") == scenario_id]

    def _find_scenario_any(self, scenario_id: str) -> dict[str, str] | None:
        return self.repository.find_forecast_scenario(scenario_id) or next(
            (row for row in self._read_adaptive_rows("adaptive_scenarios") if row.get("scenario_id") == scenario_id),
            None,
        )

    def _scenario_summary(self, scenario_id: str, scenario: dict[str, str]) -> dict[str, Any]:
        outputs = self._outputs_for_scenario(scenario_id)
        if not outputs and scenario_id.startswith("SCN-"):
            generated_rows = [row for row in self._read_adaptive_rows("adaptive_headcount_plan") if row.get("scenario_id") == scenario_id]
            total_headcount = sum(self._parse_int(row.get("planned_headcount")) or 0 for row in generated_rows)
            total_cost = sum(
                self._parse_float(row.get("budget_amount")) or 0
                for row in self._read_adaptive_rows("adaptive_labor_budget")
                if row.get("scenario_id") == scenario_id
            )
        else:
            total_headcount = sum(self._parse_int(row.get("forecast_headcount")) or 0 for row in outputs)
            total_cost = sum(self._parse_float(row.get("forecast_labor_cost")) or 0 for row in outputs)
        return {
            "scenario_id": scenario_id,
            "scenario_name": scenario.get("scenario_name", scenario_id),
            "total_headcount": total_headcount,
            "total_labor_cost": total_cost,
            "output_count": len(outputs),
        }

    def _plan_actual_report_rows(self, request: PlanVsActualReportRequest) -> list[dict[str, Any]]:
        departments = set(self._normalized_ids(request.departments))
        rows: list[dict[str, Any]] = []
        group_by = self._canonical_group_by(request.group_by) or "Department"
        buckets: dict[str, dict[str, Any]] = {}
        for row in self._read_adaptive_rows("adaptive_plan_actual_bridge"):
            period = row.get("planning_period_id", "")
            department_id = row.get("source_department_id", "")
            if departments and department_id not in departments:
                continue
            # Adaptive periods use PER-YYYY-MM labels. Keep filtering permissive for generated sample data.
            if group_by == "Department":
                key = department_id or row.get("adaptive_department_id", "Unknown")
                label = self._department_name(department_id)
            elif group_by == "Site":
                key = row.get("site_id", "Unknown")
                label = key
            else:
                key = period
                label = period
            bucket = buckets.setdefault(
                key,
                {
                    "group_key": key,
                    "group_label": label,
                    "planned_headcount": 0,
                    "actual_headcount": 0,
                    "planned_labor_cost": 0.0,
                    "actual_labor_cost": 0.0,
                },
            )
            if request.include_headcount:
                bucket["planned_headcount"] += self._parse_int(row.get("planned_headcount")) or 0
                bucket["actual_headcount"] += self._parse_int(row.get("actual_headcount")) or 0
            if request.include_compensation or request.include_benefits or request.include_overtime:
                bucket["planned_labor_cost"] += self._parse_float(row.get("planned_labor_cost")) or 0
                bucket["actual_labor_cost"] += self._parse_float(row.get("actual_labor_cost")) or 0
        for bucket in buckets.values():
            variance = bucket["actual_labor_cost"] - bucket["planned_labor_cost"]
            denominator = bucket["planned_labor_cost"] or 1
            rows.append(
                {
                    **bucket,
                    "planned_labor_cost": self._money(bucket["planned_labor_cost"]),
                    "actual_labor_cost": self._money(bucket["actual_labor_cost"]),
                    "variance_amount": self._money(variance),
                    "variance_pct": f"{variance / denominator:.4f}",
                }
            )
        rows.sort(key=lambda row: row.get("group_label", ""))
        return rows

    @staticmethod
    def _plan_actual_totals(rows: list[dict[str, Any]]) -> dict[str, Any]:
        planned_headcount = sum(int(row.get("planned_headcount") or 0) for row in rows)
        actual_headcount = sum(int(row.get("actual_headcount") or 0) for row in rows)
        planned_cost = sum(float(row.get("planned_labor_cost") or 0) for row in rows)
        actual_cost = sum(float(row.get("actual_labor_cost") or 0) for row in rows)
        variance = actual_cost - planned_cost
        return {
            "planned_headcount": planned_headcount,
            "actual_headcount": actual_headcount,
            "planned_labor_cost": planned_cost,
            "actual_labor_cost": actual_cost,
            "variance_amount": variance,
            "variance_pct": variance / (planned_cost or 1),
        }

    def _department_name(self, department_id: str) -> str:
        department = self.repository.find_department(department_id)
        return (department or {}).get("department_name", department_id or "Unknown")

    def _read_adaptive_rows(self, table_name: str) -> list[dict[str, str]]:
        path = self.repository.data_root / "workday_adaptive" / f"{table_name}.csv"
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def _list_payload(self, table_name: str, rows: list[dict[str, Any]], *, limit: int, offset: int) -> dict[str, Any]:
        path = self.repository.table_path(table_name)
        if rows:
            status = "ok"
        elif path.exists():
            status = "no_data"
        else:
            status = "missing"
        return {
            "domain": "adp",
            "table_name": table_name,
            "status": status,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def _append_audit(
        self,
        *,
        operation_id: str,
        operation_type: str,
        audit_event_type: str,
        request: Any,
        timestamp: str,
        effective_date: str | None,
        affected_entities: tuple[AffectedEntityRef, ...],
        before_refs: tuple[AffectedEntityRef, ...] = (),
        after_refs: tuple[AffectedEntityRef, ...] = (),
        metadata: dict[str, Any] | None = None,
    ) -> tuple[AffectedEntityRef, Path]:
        audit_ref = AffectedEntityRef("workforce_operation", operation_id, "workforce_operations", domain="metadata")
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type=operation_type,
            status="completed",
            trigger=getattr(request, "trigger", "human_admin"),
            source=getattr(request, "source", "api"),
            occurred_at=timestamp,
            effective_date=effective_date,
            actor_label=getattr(request, "actor_label", None),
            request_id=getattr(request, "request_id", None),
            affected_entities=affected_entities,
            before_refs=before_refs,
            after_refs=after_refs,
            metadata={"audit_event_type": audit_event_type, **(metadata or {})},
        )
        return audit_ref, self.repository.append_workforce_operation_audit(audit)

    def _mark_workflow_freshness(self, operation_id: str, timestamp: str, operation_type: str, table_names: list[str]) -> None:
        inventory = [
            {
                "source_system": "adp_like",
                "domain": "adp",
                "table_name": table_name,
                "row_count": len(self.repository.read_rows(table_name)),
            }
            for table_name in table_names
        ]
        payload = {
            "generation_run_id": operation_id,
            "generation_mode": "workflow",
            "status": "completed",
            "generated_at": timestamp,
            "source_systems": ["adp_like"],
            "tables_written": inventory,
            "row_counts": {row["table_name"]: row["row_count"] for row in inventory},
            "data_root": str(self.repository.data_root),
            "workflow": {"operation_type": operation_type, "operation_id": operation_id, "validation_status": "not_run"},
        }
        for file_name in ["generation_status.json", "source_freshness.json"]:
            current = self.repository.read_metadata(file_name)
            current.update(payload)
            self.repository.write_metadata(file_name, current)

    @staticmethod
    def _with_source_metadata(
        row: dict[str, str],
        *,
        source_record_id: str,
        operation_id: str,
        timestamp: str,
        record_status: str,
    ) -> dict[str, str]:
        enriched = dict(row)
        enriched.setdefault("source_system", "adp_like")
        enriched.setdefault("source_record_id", source_record_id)
        enriched.setdefault("created_at", timestamp)
        enriched.setdefault("updated_at", timestamp)
        enriched.setdefault("source_created_at", timestamp)
        enriched.setdefault("source_updated_at", timestamp)
        enriched.setdefault("extracted_at", timestamp)
        enriched.setdefault("ingestion_batch_id", operation_id)
        enriched.setdefault("extraction_batch_id", operation_id)
        enriched.setdefault("generated_at", timestamp)
        enriched.setdefault("record_status", record_status)
        return enriched

    @staticmethod
    def _with_update_metadata(row: dict[str, str], *, operation_id: str, timestamp: str) -> dict[str, str]:
        updated = dict(row)
        for field in ["updated_at", "source_updated_at", "extracted_at", "generated_at"]:
            if field in updated:
                updated[field] = timestamp
        for field in ["ingestion_batch_id", "extraction_batch_id"]:
            if field in updated:
                updated[field] = operation_id
        return updated

    @staticmethod
    def _replace_row(rows: list[dict[str, str]], id_field: str, id_value: str, replacement: dict[str, str]) -> bool:
        for index, row in enumerate(rows):
            if row.get(id_field) == id_value:
                rows[index] = replacement
                return True
        return False

    @staticmethod
    def _normalized_ids(values: tuple[str, ...] | list[str] | str) -> list[str]:
        if isinstance(values, str):
            raw_values = values.split("|") if "|" in values else values.split(",")
        else:
            raw_values = values or []
        seen: set[str] = set()
        normalized: list[str] = []
        for value in raw_values:
            text = str(value or "").strip()
            if text and text not in seen:
                seen.add(text)
                normalized.append(text)
        return normalized

    @staticmethod
    def _sequential_ids(first_id: str, prefix: str, count: int) -> list[str]:
        suffix = first_id[len(prefix) :]
        width = len(suffix)
        start = int(suffix) if suffix.isdigit() else 1
        return [f"{prefix}{number:0{width}d}" for number in range(start, start + count)]

    @classmethod
    def _canonical_plan_period(cls, value: str | None) -> str | None:
        return cls.PLAN_PERIODS.get(cls._status_key(value))

    @classmethod
    def _canonical_baseline_method(cls, value: str | None) -> str | None:
        return cls.BASELINE_METHODS.get(cls._status_key(value))

    @classmethod
    def _canonical_plan_status(cls, value: str | None) -> str | None:
        return cls.PLAN_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_budget_status(cls, value: str | None) -> str | None:
        return cls.BUDGET_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_forecast_status(cls, value: str | None) -> str | None:
        return cls.FORECAST_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_group_by(cls, value: str | None) -> str | None:
        return cls.GROUP_BY.get(cls._status_key(value))

    @classmethod
    def _canonical_export_format(cls, value: str | None) -> str | None:
        return cls.EXPORT_FORMATS.get(cls._status_key(value))

    @staticmethod
    def _fiscal_year_from_period(value: str | None) -> str:
        text = str(value or "").strip()
        for token in text.replace("-", " ").split():
            if token.isdigit() and len(token) == 4:
                return token
        current_year = datetime.now(timezone.utc).year
        return str(current_year)

    @staticmethod
    def _parse_iso_date(value: str | None) -> date | None:
        text = str(value or "").strip()
        if not text:
            return None
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None

    @staticmethod
    def _parse_int(value: str | int | None) -> int | None:
        if value is None or value == "":
            return None
        try:
            return int(float(str(value)))
        except ValueError:
            return None

    @classmethod
    def _parse_non_negative_int(cls, value: str | int | None) -> int | None:
        parsed = cls._parse_int(value)
        if parsed is None or parsed < 0:
            return None
        return parsed

    @staticmethod
    def _parse_float(value: str | float | None) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(str(value))
        except ValueError:
            return None

    @classmethod
    def _parse_non_negative_float(cls, value: str | float | None) -> float | None:
        parsed = cls._parse_float(value)
        if parsed is None or parsed < 0:
            return None
        return parsed

    @staticmethod
    def _money(value: float) -> str:
        return f"{value:.2f}"

    @classmethod
    def _decimal_text(cls, value: str | float | None) -> str:
        parsed = cls._parse_float(value) or 0
        return f"{parsed:.4f}"

    @staticmethod
    def _status_key(value: str | None) -> str:
        return " ".join(str(value or "").replace("_", " ").strip().lower().split())

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    @classmethod
    def _compact_timestamp(cls) -> str:
        return cls._now_utc_iso().replace("-", "").replace(":", "").replace("T", "_").replace("Z", "")
