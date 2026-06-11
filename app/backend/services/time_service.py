"""Workflow service for Meridian Time & Attendance foundation operations."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from .models import (
    AffectedEntityRef,
    OvertimeDecisionRequest,
    OvertimeDecisionResult,
    OvertimeRequestPreview,
    OvertimeRequestRequest,
    OvertimeRequestResult,
    ScheduleAssignmentRequest,
    ScheduleAssignmentResult,
    TimecardDecisionRequest,
    TimecardDecisionResult,
    TimecardOverridePreview,
    TimecardOverrideRequest,
    TimecardOverrideResult,
    TimecardSubmitPreview,
    TimecardSubmitRequest,
    TimecardSubmitResult,
    WorkforceOperationAudit,
    WorkSchedulePreview,
    WorkScheduleRequest,
    WorkScheduleResult,
)
from .workforce_repository import WorkforceCsvRepository


class TimeWorkflowService:
    """Workflow-specific Time & Attendance operations backed by CSV/JSON data."""

    TIMECARD_SUBMIT_FROM = {"draft", "open", "rejected"}
    TIMECARD_DECIDE_FROM = {"submitted", "pending approval", "pending_approval"}
    OVERTIME_STATUSES = {
        "submitted": "Submitted",
        "approved": "Approved",
        "denied": "Denied",
        "cancelled": "Cancelled",
    }
    SCHEDULE_STATUSES = {
        "active": "Active",
        "inactive": "Inactive",
        "draft": "Draft",
    }
    SCHEDULE_TYPES = {
        "fixed": "Fixed",
        "flexible": "Flexible",
        "rotating": "Rotating",
        "shift": "Shift",
    }

    def __init__(self, repository: WorkforceCsvRepository | None = None) -> None:
        self.repository = repository or WorkforceCsvRepository()

    def list_timecards(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        return self._list_table("adp_timecards", limit=limit, offset=offset)

    def list_attendance_events(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        return self._list_table("adp_attendance_events", limit=limit, offset=offset)

    def list_overtime_requests(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        return self._list_table("overtime_requests", limit=limit, offset=offset)

    def list_work_schedules(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        schedules = self.repository.read_rows("work_schedules")
        assignments = self.repository.read_rows("schedule_assignments")
        assignment_counts: dict[str, int] = {}
        for row in assignments:
            if self._status_key(row.get("assignment_status")) == "active":
                assignment_counts[row.get("schedule_id", "")] = assignment_counts.get(row.get("schedule_id", ""), 0) + 1
        rows = [
            {**row, "active_assignment_count": str(assignment_counts.get(row.get("schedule_id", ""), 0))}
            for row in schedules
        ]
        return self._payload_from_rows("work_schedules", rows, limit=limit, offset=offset)

    def list_schedule_assignments(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        return self._list_table("schedule_assignments", limit=limit, offset=offset)

    def preview_timecard_submit(self, timecard_id: str, request: TimecardSubmitRequest) -> TimecardSubmitPreview:
        timecard = self.repository.find_timecard(timecard_id)
        event_id = self.repository.generate_next_timecard_approval_event_id()
        operation_id = f"timecard_submit_preview_{timecard_id or 'missing'}"
        errors, warnings = self._timecard_transition_errors(timecard, allowed_from=self.TIMECARD_SUBMIT_FROM)
        affected = self._timecard_refs(timecard_id, timecard, event_id)
        proposed = self._proposed_timecard(timecard, "submitted") if timecard else None
        return TimecardSubmitPreview(
            operation_id=operation_id,
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref.entity_type == "timecard"),
            after_refs=affected,
            metadata={
                "operation_type": "timecard_submitted",
                "can_commit": not errors,
                "blocking_errors": errors,
                "event_id": event_id,
                "timecard_id": timecard_id,
                "current_timecard": timecard,
                "proposed_timecard": proposed,
                "validation_status": "not_run",
            },
        )

    def submit_timecard(self, timecard_id: str, request: TimecardSubmitRequest) -> TimecardSubmitResult:
        preview = self.preview_timecard_submit(timecard_id, request)
        operation_id = f"timecard_submit_{timecard_id}_{self._compact_timestamp()}"
        if preview.metadata.get("blocking_errors"):
            return TimecardSubmitResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "operation_type": "timecard_submitted", "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        updated = self._update_timecard_status(
            timecard_id,
            "submitted",
            operation_id=operation_id,
            timestamp=timestamp,
        )
        event = self._append_timecard_event(
            timecard=updated,
            event_id=preview.metadata["event_id"],
            event_type="submit",
            event_status="submitted",
            operation_id=operation_id,
            timestamp=timestamp,
            event_date=request.submitted_date or timestamp[:10],
            notes=request.submission_notes,
        )
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="timecard_submitted",
            audit_event_type="TIMECARD_SUBMITTED",
            request=request,
            effective_date=request.submitted_date or timestamp[:10],
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={"timecard_id": timecard_id, "event_id": event["event_id"], "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "timecard_submitted", ["adp_timecards", "timecard_approval_events"])
        return TimecardSubmitResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "timecard_submitted",
                "can_commit": False,
                "blocking_errors": [],
                "timecard_id": timecard_id,
                "updated_timecard": updated,
                "created_event": event,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "TIMECARD_SUBMITTED",
                "validation_status": "not_run",
            },
        )

    def decide_timecard(
        self,
        timecard_id: str,
        request: TimecardDecisionRequest,
        *,
        decision: str,
    ) -> TimecardDecisionResult:
        target_status = "approved" if decision == "approve" else "rejected"
        audit_event_type = "TIMECARD_APPROVED" if decision == "approve" else "TIMECARD_REJECTED"
        operation_type = "timecard_approved" if decision == "approve" else "timecard_rejected"
        timecard = self.repository.find_timecard(timecard_id)
        event_id = self.repository.generate_next_timecard_approval_event_id()
        errors, warnings = self._timecard_transition_errors(timecard, allowed_from=self.TIMECARD_DECIDE_FROM)
        if decision == "reject" and not request.rejection_reason.strip():
            errors.append("rejection_reason is required when rejecting a timecard.")
        if not self._valid_date(request.decision_date):
            errors.append("decision_date must be an ISO date.")
        affected = self._timecard_refs(timecard_id, timecard, event_id)
        if errors:
            return TimecardDecisionResult(
                operation_id=f"{operation_type}_{timecard_id}",
                status="blocked",
                warnings=tuple(warnings),
                affected_entities=affected,
                before_refs=tuple(ref for ref in affected if ref.entity_type == "timecard"),
                after_refs=affected,
                metadata={
                    "operation_type": operation_type,
                    "can_commit": False,
                    "blocking_errors": errors,
                    "timecard_id": timecard_id,
                    "current_timecard": timecard,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        operation_id = f"{operation_type}_{timecard_id}_{self._compact_timestamp(timestamp)}"
        updated = self._update_timecard_status(
            timecard_id,
            target_status,
            operation_id=operation_id,
            timestamp=timestamp,
        )
        event = self._append_timecard_event(
            timecard=updated,
            event_id=event_id,
            event_type=decision,
            event_status=target_status,
            operation_id=operation_id,
            timestamp=timestamp,
            event_date=request.decision_date,
            notes=request.approval_notes if decision == "approve" else request.rejection_reason,
        )
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type=operation_type,
            audit_event_type=audit_event_type,
            request=request,
            effective_date=request.decision_date,
            timestamp=timestamp,
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref.entity_type == "timecard"),
            after_refs=affected,
            metadata={"timecard_id": timecard_id, "event_id": event_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, operation_type, ["adp_timecards", "timecard_approval_events"])
        return TimecardDecisionResult(
            operation_id=operation_id,
            status="completed",
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref.entity_type == "timecard"),
            after_refs=affected,
            audit_ref=audit_ref,
            metadata={
                "operation_type": operation_type,
                "can_commit": False,
                "blocking_errors": [],
                "timecard_id": timecard_id,
                "updated_timecard": updated,
                "created_event": event,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": audit_event_type,
                "validation_status": "not_run",
            },
        )

    def preview_timecard_override(self, timecard_id: str, request: TimecardOverrideRequest) -> TimecardOverridePreview:
        timecard = self.repository.find_timecard(timecard_id)
        event_id = self.repository.generate_next_timecard_approval_event_id()
        errors, warnings = self._override_errors(timecard, request)
        if timecard:
            warnings.append("Override persistence is event-only; generated timecard lines are not recalculated by this workflow.")
        affected = self._timecard_refs(timecard_id, timecard, event_id)
        return TimecardOverridePreview(
            operation_id=f"timecard_override_preview_{timecard_id or 'missing'}",
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref.entity_type == "timecard"),
            after_refs=affected,
            metadata={
                "operation_type": "timecard_admin_override",
                "can_commit": not errors,
                "blocking_errors": errors,
                "event_id": event_id,
                "timecard_id": timecard_id,
                "current_timecard": timecard,
                "timecard_update_status": "event_only",
                "validation_status": "not_run",
            },
        )

    def override_timecard(self, timecard_id: str, request: TimecardOverrideRequest) -> TimecardOverrideResult:
        preview = self.preview_timecard_override(timecard_id, request)
        operation_id = f"timecard_override_{timecard_id}_{self._compact_timestamp()}"
        if preview.metadata.get("blocking_errors"):
            return TimecardOverrideResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "operation_type": "timecard_admin_override", "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        timecard = self.repository.find_timecard(timecard_id) or {}
        event = self._append_timecard_event(
            timecard=timecard,
            event_id=preview.metadata["event_id"],
            event_type="admin_override",
            event_status="recorded",
            operation_id=operation_id,
            timestamp=timestamp,
            event_date=request.override_date,
            notes=request.override_reason,
            extra={
                "override_date": request.override_date,
                "override_hours": self._format_number(self._float_value(request.override_hours) or 0),
                "override_reason": request.override_reason.strip(),
                "cost_center": request.cost_center.strip(),
                "project_code": request.project_code.strip(),
                "timecard_update_status": "event_only",
            },
        )
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="timecard_admin_override",
            audit_event_type="TIMECARD_ADMIN_OVERRIDE",
            request=request,
            effective_date=request.override_date,
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={"timecard_id": timecard_id, "event_id": event["event_id"], "timecard_update_status": "event_only", "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "timecard_admin_override", ["timecard_approval_events"])
        return TimecardOverrideResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "timecard_admin_override",
                "can_commit": False,
                "blocking_errors": [],
                "timecard_id": timecard_id,
                "created_event": event,
                "timecard_update_status": "event_only",
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "TIMECARD_ADMIN_OVERRIDE",
                "validation_status": "not_run",
            },
        )

    def preview_overtime_request(self, request: OvertimeRequestRequest) -> OvertimeRequestPreview:
        request_id = self.repository.generate_next_overtime_request_id()
        errors, warnings, context = self._overtime_errors(request)
        proposed = self._proposed_overtime_request(request, request_id)
        ref = AffectedEntityRef("overtime_request", request_id, "overtime_requests")
        affected = tuple(ref for ref in (ref, self._optional_ref(context.get("worker"), "worker", "worker_id", "adp_workers")) if ref)
        return OvertimeRequestPreview(
            operation_id=f"overtime_request_preview_{request_id}",
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref.entity_type == "worker"),
            after_refs=affected,
            metadata={
                "operation_type": "overtime_requested",
                "can_commit": not errors,
                "blocking_errors": errors,
                "request_id": request_id,
                "proposed_overtime_request": proposed,
                "worker": context.get("worker"),
                "validation_status": "not_run",
            },
        )

    def commit_overtime_request(self, request: OvertimeRequestRequest) -> OvertimeRequestResult:
        preview = self.preview_overtime_request(request)
        request_id = preview.metadata["request_id"]
        operation_id = f"overtime_request_create_{request_id}"
        if preview.metadata.get("blocking_errors"):
            return OvertimeRequestResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "operation_type": "overtime_requested", "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_overtime_request"]),
            source_record_id=request_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("overtime_requests", [row])
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="overtime_requested",
            audit_event_type="OVERTIME_REQUESTED",
            request=request,
            effective_date=request.request_date,
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={"request_id": request_id, "worker_id": request.worker_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "overtime_requested", ["overtime_requests"])
        return OvertimeRequestResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "overtime_requested",
                "can_commit": False,
                "blocking_errors": [],
                "request_id": request_id,
                "created_overtime_request": row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "OVERTIME_REQUESTED",
                "validation_status": "not_run",
            },
        )

    def decide_overtime_request(
        self,
        request_id: str,
        request: OvertimeDecisionRequest,
        *,
        decision: str,
    ) -> OvertimeDecisionResult:
        row = self.repository.find_overtime_request(request_id)
        target_status = "Approved" if decision == "approve" else "Denied"
        operation_type = "overtime_approved" if decision == "approve" else "overtime_denied"
        audit_event_type = "OVERTIME_APPROVED" if decision == "approve" else "OVERTIME_DENIED"
        errors: list[str] = []
        if not row:
            errors.append(f"overtime request {request_id} was not found.")
        elif self._status_key(row.get("status")) != "submitted":
            errors.append("overtime request can only be decided from Submitted status.")
        if not self._valid_date(request.decision_date):
            errors.append("decision_date must be an ISO date.")
        affected = tuple(
            ref
            for ref in (
                AffectedEntityRef("overtime_request", request_id, "overtime_requests"),
                self._optional_ref(row, "worker", "worker_id", "adp_workers"),
            )
            if ref
        )
        if errors:
            return OvertimeDecisionResult(
                operation_id=f"{operation_type}_{request_id}",
                status="blocked",
                affected_entities=affected,
                before_refs=affected,
                after_refs=affected,
                metadata={
                    "operation_type": operation_type,
                    "can_commit": False,
                    "blocking_errors": errors,
                    "request_id": request_id,
                    "current_overtime_request": row,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        operation_id = f"{operation_type}_{request_id}_{self._compact_timestamp(timestamp)}"
        updated = self._update_overtime_request(
            request_id,
            target_status,
            decision_date=request.decision_date,
            decision_notes=request.decision_notes,
            operation_id=operation_id,
            timestamp=timestamp,
        )
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type=operation_type,
            audit_event_type=audit_event_type,
            request=request,
            effective_date=request.decision_date,
            timestamp=timestamp,
            affected_entities=affected,
            before_refs=affected,
            after_refs=affected,
            metadata={"request_id": request_id, "worker_id": updated.get("worker_id"), "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, operation_type, ["overtime_requests"])
        return OvertimeDecisionResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=affected,
            before_refs=affected,
            after_refs=affected,
            audit_ref=audit_ref,
            metadata={
                "operation_type": operation_type,
                "can_commit": False,
                "blocking_errors": [],
                "request_id": request_id,
                "updated_overtime_request": updated,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": audit_event_type,
                "validation_status": "not_run",
            },
        )

    def preview_work_schedule(self, request: WorkScheduleRequest) -> WorkSchedulePreview:
        schedule_id = self.repository.generate_next_work_schedule_id()
        errors, warnings = self._schedule_errors(request)
        proposed = self._proposed_work_schedule(request, schedule_id)
        ref = AffectedEntityRef("work_schedule", schedule_id, "work_schedules")
        return WorkSchedulePreview(
            operation_id=f"work_schedule_preview_{schedule_id}",
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=(ref,),
            after_refs=(ref,),
            metadata={
                "operation_type": "schedule_created",
                "can_commit": not errors,
                "blocking_errors": errors,
                "schedule_id": schedule_id,
                "proposed_work_schedule": proposed,
                "validation_status": "not_run",
            },
        )

    def commit_work_schedule(self, request: WorkScheduleRequest) -> WorkScheduleResult:
        preview = self.preview_work_schedule(request)
        schedule_id = preview.metadata["schedule_id"]
        operation_id = f"work_schedule_create_{schedule_id}"
        if preview.metadata.get("blocking_errors"):
            return WorkScheduleResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "operation_type": "schedule_created", "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_work_schedule"]),
            source_record_id=schedule_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("work_schedules", [row])
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="schedule_created",
            audit_event_type="SCHEDULE_CREATED",
            request=request,
            effective_date=None,
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={"schedule_id": schedule_id, "schedule_name": row["schedule_name"], "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "schedule_created", ["work_schedules"])
        return WorkScheduleResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "schedule_created",
                "can_commit": False,
                "blocking_errors": [],
                "schedule_id": schedule_id,
                "created_work_schedule": row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "SCHEDULE_CREATED",
                "validation_status": "not_run",
            },
        )

    def commit_schedule_assignment(self, request: ScheduleAssignmentRequest) -> ScheduleAssignmentResult:
        assignment_id = self.repository.generate_next_schedule_assignment_id()
        errors, warnings, context = self._assignment_errors(request)
        assignment_ref = AffectedEntityRef("schedule_assignment", assignment_id, "schedule_assignments")
        affected = tuple(
            ref
            for ref in (
                assignment_ref,
                self._optional_ref(context.get("schedule"), "work_schedule", "schedule_id", "work_schedules"),
                self._optional_ref(context.get("worker"), "worker", "worker_id", "adp_workers"),
            )
            if ref
        )
        if errors:
            return ScheduleAssignmentResult(
                operation_id=f"schedule_assignment_create_{assignment_id}",
                status="blocked",
                warnings=tuple(warnings),
                affected_entities=affected,
                before_refs=tuple(ref for ref in affected if ref.entity_type != "schedule_assignment"),
                after_refs=affected,
                metadata={
                    "operation_type": "schedule_assigned",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "schedule_assignment_id": assignment_id,
                    "schedule": context.get("schedule"),
                    "worker": context.get("worker"),
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        operation_id = f"schedule_assignment_create_{assignment_id}"
        row = self._with_source_metadata(
            {
                "schedule_assignment_id": assignment_id,
                "schedule_id": request.schedule_id.strip(),
                "worker_id": request.worker_id.strip(),
                "effective_date": request.effective_date.strip(),
                "assignment_status": "Active",
            },
            source_record_id=assignment_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("schedule_assignments", [row])
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="schedule_assigned",
            audit_event_type="SCHEDULE_ASSIGNED",
            request=request,
            effective_date=request.effective_date,
            timestamp=timestamp,
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref.entity_type != "schedule_assignment"),
            after_refs=affected,
            metadata={"schedule_assignment_id": assignment_id, "schedule_id": request.schedule_id, "worker_id": request.worker_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "schedule_assigned", ["schedule_assignments"])
        return ScheduleAssignmentResult(
            operation_id=operation_id,
            status="completed",
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref.entity_type != "schedule_assignment"),
            after_refs=affected,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "schedule_assigned",
                "can_commit": False,
                "blocking_errors": [],
                "schedule_assignment_id": assignment_id,
                "created_schedule_assignment": row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "SCHEDULE_ASSIGNED",
                "validation_status": "not_run",
            },
        )

    def _list_table(self, table_name: str, *, limit: int, offset: int) -> dict[str, Any]:
        return self._payload_from_rows(table_name, self.repository.read_rows(table_name), limit=limit, offset=offset)

    @staticmethod
    def _payload_from_rows(table_name: str, rows: list[dict[str, str]], *, limit: int, offset: int) -> dict[str, Any]:
        return {
            "domain": "adp",
            "table_name": table_name,
            "status": "ok" if rows else "missing",
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def _timecard_transition_errors(
        self,
        timecard: dict[str, str] | None,
        *,
        allowed_from: set[str],
    ) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        if not timecard:
            return ["timecard was not found."], warnings
        current_status = self._status_key(timecard.get("approval_status")) or "open"
        if current_status not in allowed_from:
            errors.append(f"timecard status {timecard.get('approval_status') or 'blank'} is not eligible for this action.")
        errors.extend(self._timecard_plausibility_errors(timecard))
        if self._has_future_period(timecard):
            errors.append("timecard period cannot be in the future.")
        return errors, warnings

    def _timecard_plausibility_errors(self, timecard: dict[str, str]) -> list[str]:
        errors: list[str] = []
        total = self._float_value(timecard.get("total_hours"))
        if total is None or total < 0:
            errors.append("total hours must not be negative.")
        for line in self.repository.read_rows("adp_timecard_lines"):
            if line.get("timecard_id") != timecard.get("timecard_id"):
                continue
            hours = self._float_value(line.get("hours"))
            if hours is None or hours < 0 or hours > 24:
                errors.append("line hours must be >= 0 and <= 24 per day.")
                break
        return errors

    def _override_errors(self, timecard: dict[str, str] | None, request: TimecardOverrideRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        if not timecard:
            errors.append("timecard was not found.")
        if not self._valid_date(request.override_date):
            errors.append("override_date must be an ISO date.")
        hours = self._float_value(request.override_hours)
        if hours is None or hours < 0 or hours > 24:
            errors.append("override_hours must be numeric and between 0 and 24.")
        if not request.override_reason.strip():
            errors.append("override_reason is required.")
        return errors, warnings

    def _overtime_errors(self, request: OvertimeRequestRequest) -> tuple[list[str], list[str], dict[str, Any]]:
        errors: list[str] = []
        warnings: list[str] = []
        worker = self.repository.find_worker(request.worker_id)
        if not worker:
            errors.append(f"worker_id {request.worker_id} was not found.")
        elif self._status_key(worker.get("current_status")) != "active":
            errors.append("worker must be active.")
        if not self._valid_date(request.request_date):
            errors.append("request_date must be an ISO date.")
        hours = self._float_value(request.estimated_overtime_hours)
        if hours is None or hours <= 0 or hours > 16:
            errors.append("estimated_overtime_hours must be > 0 and <= 16.")
        if not request.business_justification.strip():
            errors.append("business_justification is required.")
        if self._canonical_overtime_status(request.status) is None:
            errors.append("status must be Submitted, Approved, Denied, or Cancelled.")
        if self.repository.find_duplicate_overtime_request(worker_id=request.worker_id, request_date=request.request_date):
            errors.append("duplicate Submitted or Approved overtime request exists for this worker/date.")
        return errors, warnings, {"worker": worker}

    def _schedule_errors(self, request: WorkScheduleRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        if not request.schedule_name.strip():
            errors.append("schedule_name is required.")
        if self._canonical_schedule_type(request.schedule_type) is None:
            errors.append("schedule_type must be Fixed, Flexible, Rotating, or Shift.")
        days = self._int_value(request.days_per_week)
        if days is None or days < 1 or days > 7:
            errors.append("days_per_week must be an integer between 1 and 7.")
        hours = self._float_value(request.hours_per_day)
        if hours is None or hours <= 0 or hours > 24:
            errors.append("hours_per_day must be > 0 and <= 24.")
        if self._canonical_schedule_status(request.status) is None:
            errors.append("status must be Active, Inactive, or Draft.")
        if self.repository.find_duplicate_active_work_schedule(schedule_name=request.schedule_name):
            errors.append("duplicate active schedule with the same name already exists.")
        return errors, warnings

    def _assignment_errors(self, request: ScheduleAssignmentRequest) -> tuple[list[str], list[str], dict[str, Any]]:
        errors: list[str] = []
        warnings: list[str] = []
        schedule = self.repository.find_work_schedule(request.schedule_id)
        worker = self.repository.find_worker(request.worker_id)
        if not schedule:
            errors.append(f"schedule_id {request.schedule_id} was not found.")
        elif self._status_key(schedule.get("status")) != "active":
            errors.append("schedule must be Active before assignment.")
        if not worker:
            errors.append(f"worker_id {request.worker_id} was not found.")
        elif self._status_key(worker.get("current_status")) != "active":
            errors.append("worker must be active for schedule assignment.")
        if not self._valid_date(request.effective_date):
            errors.append("effective_date must be an ISO date.")
        if self.repository.find_active_schedule_assignment(schedule_id=request.schedule_id, worker_id=request.worker_id):
            errors.append("active schedule assignment already exists for this worker/schedule.")
        return errors, warnings, {"schedule": schedule, "worker": worker}

    def _proposed_timecard(self, timecard: dict[str, str] | None, status: str) -> dict[str, str] | None:
        if not timecard:
            return None
        proposed = dict(timecard)
        proposed["approval_status"] = status
        return proposed

    def _proposed_overtime_request(self, request: OvertimeRequestRequest, request_id: str) -> dict[str, str]:
        return {
            "request_id": request_id,
            "worker_id": request.worker_id.strip(),
            "request_date": request.request_date.strip(),
            "estimated_overtime_hours": self._format_number(self._float_value(request.estimated_overtime_hours) or 0),
            "business_justification": request.business_justification.strip(),
            "project_code": request.project_code.strip(),
            "status": self._canonical_overtime_status(request.status) or request.status.strip(),
        }

    def _proposed_work_schedule(self, request: WorkScheduleRequest, schedule_id: str) -> dict[str, str]:
        return {
            "schedule_id": schedule_id,
            "schedule_name": request.schedule_name.strip(),
            "schedule_type": self._canonical_schedule_type(request.schedule_type) or request.schedule_type.strip(),
            "days_per_week": str(self._int_value(request.days_per_week) or request.days_per_week).strip(),
            "hours_per_day": self._format_number(self._float_value(request.hours_per_day) or 0),
            "break_rule": request.break_rule.strip(),
            "eligibility_group": request.eligibility_group.strip(),
            "status": self._canonical_schedule_status(request.status) or request.status.strip(),
        }

    def _update_timecard_status(
        self,
        timecard_id: str,
        status: str,
        *,
        operation_id: str,
        timestamp: str,
    ) -> dict[str, str]:
        rows = self.repository.read_rows("adp_timecards")
        updated: dict[str, str] | None = None
        for row in rows:
            if row.get("timecard_id") == timecard_id:
                row["approval_status"] = status
                self._apply_update_metadata(row, operation_id=operation_id, timestamp=timestamp)
                updated = dict(row)
                break
        self.repository.write_rows("adp_timecards", rows)
        return updated or {}

    def _update_overtime_request(
        self,
        request_id: str,
        status: str,
        *,
        decision_date: str,
        decision_notes: str,
        operation_id: str,
        timestamp: str,
    ) -> dict[str, str]:
        rows = self.repository.read_rows("overtime_requests")
        updated: dict[str, str] | None = None
        for row in rows:
            if row.get("request_id") == request_id:
                row["status"] = status
                row["decision_date"] = decision_date
                row["decision_notes"] = decision_notes.strip()
                self._apply_update_metadata(row, operation_id=operation_id, timestamp=timestamp)
                updated = dict(row)
                break
        self.repository.write_rows("overtime_requests", rows)
        return updated or {}

    def _append_timecard_event(
        self,
        *,
        timecard: dict[str, str],
        event_id: str,
        event_type: str,
        event_status: str,
        operation_id: str,
        timestamp: str,
        event_date: str,
        notes: str,
        extra: dict[str, str] | None = None,
    ) -> dict[str, str]:
        row = {
            "event_id": event_id,
            "timecard_id": timecard.get("timecard_id", ""),
            "worker_id": timecard.get("worker_id", ""),
            "event_type": event_type,
            "event_status": event_status,
            "event_date": event_date,
            "notes": notes.strip(),
            "source_system": "adp_like",
            "source_record_id": event_id,
            "created_at": timestamp,
            "updated_at": timestamp,
            "source_created_at": timestamp,
            "source_updated_at": timestamp,
            "extracted_at": timestamp,
            "ingestion_batch_id": operation_id,
            "extraction_batch_id": operation_id,
            "generated_at": timestamp,
            "record_status": "active",
        }
        if extra:
            row.update(extra)
        self.repository.append_rows("timecard_approval_events", [row])
        return row

    def _timecard_refs(
        self,
        timecard_id: str,
        timecard: dict[str, str] | None,
        event_id: str,
    ) -> tuple[AffectedEntityRef, ...]:
        return tuple(
            ref
            for ref in (
                AffectedEntityRef("timecard", timecard_id, "adp_timecards"),
                AffectedEntityRef("timecard_event", event_id, "timecard_approval_events"),
                self._optional_ref(timecard, "worker", "worker_id", "adp_workers"),
            )
            if ref is not None
        )

    def _append_audit(
        self,
        *,
        operation_id: str,
        operation_type: str,
        audit_event_type: str,
        request: Any,
        effective_date: str | None,
        timestamp: str,
        metadata: dict[str, Any],
        affected_entities: tuple[AffectedEntityRef, ...] = (),
        before_refs: tuple[AffectedEntityRef, ...] = (),
        after_refs: tuple[AffectedEntityRef, ...] = (),
    ) -> tuple[AffectedEntityRef, Any]:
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
            metadata={"audit_event_type": audit_event_type, **metadata},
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
    def _apply_update_metadata(row: dict[str, str], *, operation_id: str, timestamp: str) -> None:
        for field in ["updated_at", "source_updated_at", "extracted_at", "generated_at"]:
            row[field] = timestamp
        row["ingestion_batch_id"] = operation_id
        row["extraction_batch_id"] = operation_id
        row.setdefault("record_status", "active")

    @staticmethod
    def _optional_ref(
        row: dict[str, Any] | None,
        entity_type: str,
        id_field: str,
        table_name: str,
    ) -> AffectedEntityRef | None:
        if not row or not row.get(id_field):
            return None
        return AffectedEntityRef(entity_type, str(row[id_field]), table_name)

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    @classmethod
    def _compact_timestamp(cls, timestamp: str | None = None) -> str:
        value = timestamp or cls._now_utc_iso()
        return value.replace("-", "").replace(":", "").replace("T", "").replace("Z", "")

    @staticmethod
    def _status_key(value: str | None) -> str:
        return str(value or "").replace("_", " ").strip().lower()

    @staticmethod
    def _float_value(value: Any) -> float | None:
        try:
            if value is None or value == "":
                return None
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _int_value(value: Any) -> int | None:
        try:
            if value is None or value == "":
                return None
            return int(str(value))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _format_number(value: float) -> str:
        return f"{value:.2f}"

    @staticmethod
    def _valid_date(value: str | None) -> bool:
        try:
            if not value:
                return False
            date.fromisoformat(value)
            return True
        except ValueError:
            return False

    @classmethod
    def _has_future_period(cls, timecard: dict[str, str]) -> bool:
        for field_name in ["period_start_date", "period_end_date"]:
            value = timecard.get(field_name)
            if value and cls._valid_date(value) and date.fromisoformat(value) > datetime.now(timezone.utc).date():
                return True
        return False

    @classmethod
    def _canonical_overtime_status(cls, value: str | None) -> str | None:
        return cls.OVERTIME_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_schedule_status(cls, value: str | None) -> str | None:
        return cls.SCHEDULE_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_schedule_type(cls, value: str | None) -> str | None:
        return cls.SCHEDULE_TYPES.get(cls._status_key(value))
