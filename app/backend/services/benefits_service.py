"""Workflow service for Meridian Benefits foundation operations."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from .models import (
    AffectedEntityRef,
    BenefitLifeEventDecisionRequest,
    BenefitLifeEventPreview,
    BenefitLifeEventRequest,
    BenefitLifeEventResult,
    BenefitPlanPreview,
    BenefitPlanRequest,
    BenefitPlanResult,
    EmployeeEnrollmentPreview,
    EmployeeEnrollmentRequest,
    EmployeeEnrollmentResult,
    EnrollmentPeriodPreview,
    EnrollmentPeriodRequest,
    EnrollmentPeriodResult,
    WorkforceOperationAudit,
)
from .workforce_repository import WorkforceCsvRepository


class BenefitsWorkflowService:
    """Workflow-specific Benefits operations backed by local CSV/JSON data."""

    VALID_STATUSES = {"active": "Active", "inactive": "Inactive", "pending": "Pending"}
    ENROLLMENT_PERIOD_STATUSES = {
        "draft": "Draft",
        "open": "Open",
        "closed": "Closed",
        "finalized": "Finalized",
    }
    COVERAGE_TIERS = {
        "employee only": "Employee Only",
        "employee + spouse": "Employee + Spouse",
        "employee + child(ren)": "Employee + Child(ren)",
        "family": "Family",
        "waived": "Waived",
    }
    ELECTION_STATUSES = {
        "draft": "Draft",
        "submitted": "Submitted",
        "finalized": "Finalized",
        "cancelled": "Cancelled",
    }
    LIFE_EVENT_TYPES = {
        "marriage": "Marriage",
        "divorce": "Divorce",
        "birth of child": "Birth of Child",
        "adoption": "Adoption",
        "death of dependent": "Death of Dependent",
        "loss of other coverage": "Loss of Other Coverage",
        "gain of other coverage": "Gain of Other Coverage",
        "child loses dependent status": "Child Loses Dependent Status",
    }
    LIFE_EVENT_STATUSES = {
        "submitted": "Submitted",
        "approved": "Approved",
        "denied": "Denied",
    }

    def __init__(self, repository: WorkforceCsvRepository | None = None) -> None:
        self.repository = repository or WorkforceCsvRepository()

    def list_benefit_plans(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self.repository.read_rows("benefit_plans")
        path = self.repository.table_path("benefit_plans")
        if rows:
            status = "ok"
        elif path.exists():
            status = "no_data"
        else:
            status = "missing"
        return {
            "domain": "adp",
            "table_name": "benefit_plans",
            "status": status,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def list_enrollment_periods(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self.repository.read_rows("enrollment_periods")
        path = self.repository.table_path("enrollment_periods")
        if rows:
            status = "ok"
        elif path.exists():
            status = "no_data"
        else:
            status = "missing"
        return {
            "domain": "adp",
            "table_name": "enrollment_periods",
            "status": status,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def list_employee_enrollments(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self.repository.read_rows("employee_enrollments")
        path = self.repository.table_path("employee_enrollments")
        if rows:
            status = "ok"
        elif path.exists():
            status = "no_data"
        else:
            status = "missing"
        return {
            "domain": "adp",
            "table_name": "employee_enrollments",
            "status": status,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def list_life_events(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self.repository.read_rows("benefit_life_events")
        path = self.repository.table_path("benefit_life_events")
        if rows:
            status = "ok"
        elif path.exists():
            status = "no_data"
        else:
            status = "missing"
        return {
            "domain": "adp",
            "table_name": "benefit_life_events",
            "status": status,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def preview_benefit_plan(self, request: BenefitPlanRequest) -> BenefitPlanPreview:
        plan_id = self.repository.generate_next_benefit_plan_id()
        operation_id = f"benefit_plan_preview_{plan_id}"
        blocking_errors = self._benefit_plan_errors(request)
        proposed_plan = self._proposed_benefit_plan(request, plan_id)
        plan_ref = AffectedEntityRef("benefit_plan", plan_id, "benefit_plans")
        can_commit = not blocking_errors
        return BenefitPlanPreview(
            operation_id=operation_id,
            status="ok" if can_commit else "blocked",
            request=request,
            affected_entities=(plan_ref,),
            after_refs=(plan_ref,),
            metadata={
                "operation_type": "benefit_plan_created",
                "can_commit": can_commit,
                "blocking_errors": blocking_errors,
                "plan_id": plan_id,
                "proposed_plan": proposed_plan,
                "validation_status": "not_run",
            },
        )

    def preview_enrollment_period(self, request: EnrollmentPeriodRequest) -> EnrollmentPeriodPreview:
        enrollment_period_id = self.repository.generate_next_enrollment_period_id()
        operation_id = f"enrollment_period_preview_{enrollment_period_id}"
        blocking_errors, eligible_plans = self._enrollment_period_errors(request)
        proposed_period = self._proposed_enrollment_period(request, enrollment_period_id)
        period_ref = AffectedEntityRef("enrollment_period", enrollment_period_id, "enrollment_periods")
        plan_refs = tuple(
            AffectedEntityRef("benefit_plan", row.get("plan_id", ""), "benefit_plans")
            for row in eligible_plans
            if row.get("plan_id")
        )
        can_commit = not blocking_errors
        return EnrollmentPeriodPreview(
            operation_id=operation_id,
            status="ok" if can_commit else "blocked",
            request=request,
            affected_entities=(period_ref, *plan_refs),
            before_refs=plan_refs,
            after_refs=(period_ref, *plan_refs),
            metadata={
                "operation_type": "enrollment_period_created",
                "can_commit": can_commit,
                "blocking_errors": blocking_errors,
                "enrollment_period_id": enrollment_period_id,
                "proposed_enrollment_period": proposed_period,
                "eligible_plans": eligible_plans,
                "validation_status": "not_run",
            },
        )

    def preview_employee_enrollment(self, request: EmployeeEnrollmentRequest) -> EmployeeEnrollmentPreview:
        enrollment_id = self.repository.generate_next_employee_enrollment_id()
        operation_id = f"employee_enrollment_preview_{enrollment_id}"
        blocking_errors, context = self._employee_enrollment_errors(request)
        proposed_enrollment = self._proposed_employee_enrollment(request, enrollment_id)
        enrollment_ref = AffectedEntityRef("employee_enrollment", enrollment_id, "employee_enrollments")
        affected_refs = tuple(
            ref
            for ref in (
                enrollment_ref,
                self._optional_ref(context.get("worker"), "worker", "worker_id", "adp_workers"),
                self._optional_ref(context.get("enrollment_period"), "enrollment_period", "enrollment_period_id", "enrollment_periods"),
                self._optional_ref(context.get("benefit_plan"), "benefit_plan", "plan_id", "benefit_plans"),
            )
            if ref is not None
        )
        can_commit = not blocking_errors
        return EmployeeEnrollmentPreview(
            operation_id=operation_id,
            status="ok" if can_commit else "blocked",
            request=request,
            affected_entities=affected_refs,
            before_refs=tuple(ref for ref in affected_refs if ref is not enrollment_ref),
            after_refs=affected_refs,
            metadata={
                "operation_type": "employee_enrollment_created",
                "can_commit": can_commit,
                "blocking_errors": blocking_errors,
                "enrollment_id": enrollment_id,
                "proposed_enrollment": proposed_enrollment,
                "worker": context.get("worker"),
                "enrollment_period": context.get("enrollment_period"),
                "benefit_plan": context.get("benefit_plan"),
                "validation_status": "not_run",
            },
        )

    def preview_life_event(self, request: BenefitLifeEventRequest) -> BenefitLifeEventPreview:
        event_id = self.repository.generate_next_life_event_id()
        operation_id = f"benefit_life_event_preview_{event_id}"
        blocking_errors, context = self._life_event_errors(request)
        proposed_event = self._proposed_life_event(request, event_id)
        event_ref = AffectedEntityRef("benefit_life_event", event_id, "benefit_life_events")
        plan_refs = tuple(
            AffectedEntityRef("benefit_plan", row.get("plan_id", ""), "benefit_plans")
            for row in context.get("affected_plans", [])
            if row.get("plan_id")
        )
        worker_ref = self._optional_ref(context.get("worker"), "worker", "worker_id", "adp_workers")
        affected_refs = tuple(ref for ref in (event_ref, worker_ref, *plan_refs) if ref is not None)
        can_commit = not blocking_errors
        return BenefitLifeEventPreview(
            operation_id=operation_id,
            status="ok" if can_commit else "blocked",
            request=request,
            affected_entities=affected_refs,
            before_refs=tuple(ref for ref in affected_refs if ref is not event_ref),
            after_refs=affected_refs,
            metadata={
                "operation_type": "benefit_life_event_reported",
                "can_commit": can_commit,
                "blocking_errors": blocking_errors,
                "event_id": event_id,
                "proposed_life_event": proposed_event,
                "worker": context.get("worker"),
                "affected_plans": context.get("affected_plans", []),
                "validation_status": "not_run",
            },
        )

    def commit_benefit_plan(self, request: BenefitPlanRequest) -> BenefitPlanResult:
        preview = self.preview_benefit_plan(request)
        plan_id = preview.metadata["plan_id"]
        plan_ref = AffectedEntityRef("benefit_plan", plan_id, "benefit_plans")
        blocking_errors = preview.metadata.get("blocking_errors", [])
        if blocking_errors:
            return BenefitPlanResult(
                operation_id=f"benefit_plan_create_{plan_id}",
                status="blocked",
                affected_entities=(plan_ref,),
                after_refs=(plan_ref,),
                metadata={
                    "operation_type": "benefit_plan_created",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "plan_id": plan_id,
                    "proposed_plan": preview.metadata.get("proposed_plan"),
                    "validation_status": "not_run",
                },
            )

        timestamp = self._now_utc_iso()
        operation_id = f"benefit_plan_create_{plan_id}"
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_plan"]),
            source_record_id=plan_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("benefit_plans", [row])
        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="benefit_plan_created",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.plan_year_start,
            actor_label=request.actor_label,
            request_id=request.request_id,
            affected_entities=(plan_ref,),
            after_refs=(plan_ref,),
            metadata={
                "audit_event_type": "BENEFIT_PLAN_CREATED",
                "plan_id": plan_id,
                "plan_name": request.plan_name.strip(),
                "plan_type": request.plan_type.strip(),
                "carrier_name": request.carrier_name.strip(),
                "plan_year_start": request.plan_year_start.strip(),
                "plan_year_end": request.plan_year_end.strip(),
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(operation_id, timestamp)
        return BenefitPlanResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(plan_ref,),
            after_refs=(plan_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "benefit_plan_created",
                "can_commit": False,
                "blocking_errors": [],
                "created_plan": row,
                "plan_id": plan_id,
                "audit_metadata_path": str(audit_path),
                "validation_status": "not_run",
            },
        )

    def commit_enrollment_period(self, request: EnrollmentPeriodRequest) -> EnrollmentPeriodResult:
        preview = self.preview_enrollment_period(request)
        enrollment_period_id = preview.metadata["enrollment_period_id"]
        period_ref = AffectedEntityRef("enrollment_period", enrollment_period_id, "enrollment_periods")
        plan_refs = tuple(
            AffectedEntityRef("benefit_plan", row.get("plan_id", ""), "benefit_plans")
            for row in preview.metadata.get("eligible_plans", [])
            if row.get("plan_id")
        )
        affected_refs = (period_ref, *plan_refs)
        blocking_errors = preview.metadata.get("blocking_errors", [])
        if blocking_errors:
            return EnrollmentPeriodResult(
                operation_id=f"enrollment_period_create_{enrollment_period_id}",
                status="blocked",
                affected_entities=affected_refs,
                before_refs=plan_refs,
                after_refs=affected_refs,
                metadata={
                    "operation_type": "enrollment_period_created",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "enrollment_period_id": enrollment_period_id,
                    "proposed_enrollment_period": preview.metadata.get("proposed_enrollment_period"),
                    "eligible_plans": preview.metadata.get("eligible_plans", []),
                    "validation_status": "not_run",
                },
            )

        timestamp = self._now_utc_iso()
        operation_id = f"enrollment_period_create_{enrollment_period_id}"
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_enrollment_period"]),
            source_record_id=enrollment_period_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("enrollment_periods", [row])
        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="enrollment_period_created",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.enrollment_start_date,
            actor_label=request.actor_label,
            request_id=request.request_id,
            affected_entities=affected_refs,
            before_refs=plan_refs,
            after_refs=affected_refs,
            metadata={
                "audit_event_type": "ENROLLMENT_PERIOD_CREATED",
                "enrollment_period_id": enrollment_period_id,
                "enrollment_period_name": request.enrollment_period_name.strip(),
                "plan_year": request.plan_year.strip(),
                "eligible_plan_ids": self._normalized_plan_ids(request.eligible_plan_ids),
                "status": self._canonical_enrollment_period_status(request.status),
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            operation_type="enrollment_period_created",
            table_names=["enrollment_periods"],
        )
        return EnrollmentPeriodResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=affected_refs,
            before_refs=plan_refs,
            after_refs=affected_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "enrollment_period_created",
                "can_commit": False,
                "blocking_errors": [],
                "created_enrollment_period": row,
                "enrollment_period_id": enrollment_period_id,
                "eligible_plans": preview.metadata.get("eligible_plans", []),
                "audit_metadata_path": str(audit_path),
                "validation_status": "not_run",
            },
        )

    def commit_employee_enrollment(self, request: EmployeeEnrollmentRequest) -> EmployeeEnrollmentResult:
        preview = self.preview_employee_enrollment(request)
        enrollment_id = preview.metadata["enrollment_id"]
        enrollment_ref = AffectedEntityRef("employee_enrollment", enrollment_id, "employee_enrollments")
        affected_refs = preview.affected_entities
        blocking_errors = preview.metadata.get("blocking_errors", [])
        if blocking_errors:
            return EmployeeEnrollmentResult(
                operation_id=f"employee_enrollment_create_{enrollment_id}",
                status="blocked",
                affected_entities=affected_refs,
                before_refs=preview.before_refs,
                after_refs=affected_refs,
                metadata={
                    "operation_type": "employee_enrollment_created",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "enrollment_id": enrollment_id,
                    "proposed_enrollment": preview.metadata.get("proposed_enrollment"),
                    "validation_status": "not_run",
                },
            )

        timestamp = self._now_utc_iso()
        operation_id = f"employee_enrollment_create_{enrollment_id}"
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_enrollment"]),
            source_record_id=enrollment_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("employee_enrollments", [row])
        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        election_status = self._canonical_election_status(request.election_status) or request.election_status.strip()
        audit_event_type = "ENROLLMENT_SUBMITTED" if election_status == "Submitted" else "ENROLLMENT_DRAFT_CREATED"
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="employee_enrollment_created",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.effective_date,
            actor_label=request.actor_label,
            request_id=request.request_id,
            affected_entities=affected_refs,
            before_refs=preview.before_refs,
            after_refs=affected_refs,
            metadata={
                "audit_event_type": audit_event_type,
                "enrollment_id": enrollment_id,
                "worker_id": request.worker_id.strip(),
                "enrollment_period_id": request.enrollment_period_id.strip(),
                "plan_id": request.plan_id.strip(),
                "election_status": election_status,
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            operation_type="employee_enrollment_created",
            table_names=["employee_enrollments"],
        )
        return EmployeeEnrollmentResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=affected_refs,
            before_refs=preview.before_refs,
            after_refs=affected_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "employee_enrollment_created",
                "can_commit": False,
                "blocking_errors": [],
                "created_enrollment": row,
                "enrollment_id": enrollment_id,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": audit_event_type,
                "validation_status": "not_run",
            },
        )

    def commit_life_event(self, request: BenefitLifeEventRequest) -> BenefitLifeEventResult:
        preview = self.preview_life_event(request)
        event_id = preview.metadata["event_id"]
        affected_refs = preview.affected_entities
        blocking_errors = preview.metadata.get("blocking_errors", [])
        if blocking_errors:
            return BenefitLifeEventResult(
                operation_id=f"benefit_life_event_report_{event_id}",
                status="blocked",
                affected_entities=affected_refs,
                before_refs=preview.before_refs,
                after_refs=affected_refs,
                metadata={
                    "operation_type": "benefit_life_event_reported",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "event_id": event_id,
                    "proposed_life_event": preview.metadata.get("proposed_life_event"),
                    "validation_status": "not_run",
                },
            )

        timestamp = self._now_utc_iso()
        operation_id = f"benefit_life_event_report_{event_id}"
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_life_event"]),
            source_record_id=event_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("benefit_life_events", [row])
        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="benefit_life_event_reported",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.event_date,
            actor_label=request.actor_label,
            request_id=request.request_id,
            affected_entities=affected_refs,
            before_refs=preview.before_refs,
            after_refs=affected_refs,
            metadata={
                "audit_event_type": "LIFE_EVENT_REPORTED",
                "event_id": event_id,
                "worker_id": request.worker_id.strip(),
                "life_event_type": self._canonical_life_event_type(request.life_event_type),
                "affected_plan_ids": self._normalized_plan_ids(request.affected_plan_ids),
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            operation_type="benefit_life_event_reported",
            table_names=["benefit_life_events"],
        )
        return BenefitLifeEventResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=affected_refs,
            before_refs=preview.before_refs,
            after_refs=affected_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "benefit_life_event_reported",
                "can_commit": False,
                "blocking_errors": [],
                "created_life_event": row,
                "event_id": event_id,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "LIFE_EVENT_REPORTED",
                "validation_status": "not_run",
            },
        )

    def approve_life_event(
        self,
        event_id: str,
        request: BenefitLifeEventDecisionRequest,
    ) -> BenefitLifeEventResult:
        return self._decide_life_event(event_id, request, decision="Approved")

    def deny_life_event(
        self,
        event_id: str,
        request: BenefitLifeEventDecisionRequest,
    ) -> BenefitLifeEventResult:
        return self._decide_life_event(event_id, request, decision="Denied")

    def _decide_life_event(
        self,
        event_id: str,
        request: BenefitLifeEventDecisionRequest,
        *,
        decision: str,
    ) -> BenefitLifeEventResult:
        life_event = self.repository.find_life_event(event_id)
        event_ref = AffectedEntityRef("benefit_life_event", event_id, "benefit_life_events")
        operation_type = f"benefit_life_event_{decision.lower()}"
        operation_id = f"{operation_type}_{event_id}"
        errors: list[str] = []
        if life_event is None:
            errors.append(f"Life event not found: {event_id}")
        elif self._canonical_life_event_status(life_event.get("verification_status")) != "Submitted":
            errors.append(
                f"Life event status must be Submitted; found {life_event.get('verification_status') or 'unknown'}."
            )
        supporting_document_ref = (request.supporting_document_ref or (life_event or {}).get("supporting_document_ref", "")).strip()
        if decision == "Approved" and not supporting_document_ref:
            errors.append("approval requires supporting_document_ref.")
        if decision == "Denied" and not request.decision_notes.strip():
            errors.append("deny requires decision_notes.")
        if errors:
            return BenefitLifeEventResult(
                operation_id=operation_id,
                status="blocked",
                affected_entities=(event_ref,),
                before_refs=(event_ref,),
                after_refs=(event_ref,),
                metadata={
                    "operation_type": operation_type,
                    "can_commit": False,
                    "blocking_errors": errors,
                    "event_id": event_id,
                    "validation_status": "not_run",
                },
            )

        timestamp = self._now_utc_iso()
        updated_event = self._with_update_metadata(
            {
                **life_event,
                "verification_status": decision,
                "supporting_document_ref": supporting_document_ref,
                "decision_notes": request.decision_notes.strip(),
                "decision_date": timestamp[:10],
            },
            operation_id=operation_id,
            timestamp=timestamp,
        )
        rows = self.repository.read_rows("benefit_life_events")
        self._replace_row(rows, "event_id", event_id, updated_event)
        self.repository.write_rows("benefit_life_events", rows)
        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit_event_type = "LIFE_EVENT_APPROVED" if decision == "Approved" else "LIFE_EVENT_DENIED"
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type=operation_type,
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=updated_event.get("event_date"),
            actor_label=request.actor_label,
            request_id=request.request_id,
            affected_entities=(event_ref,),
            before_refs=(event_ref,),
            after_refs=(event_ref,),
            metadata={
                "audit_event_type": audit_event_type,
                "event_id": event_id,
                "worker_id": updated_event.get("worker_id"),
                "life_event_type": updated_event.get("life_event_type"),
                "decision_notes": request.decision_notes,
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            operation_type=operation_type,
            table_names=["benefit_life_events"],
        )
        return BenefitLifeEventResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(event_ref,),
            before_refs=(event_ref,),
            after_refs=(event_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": operation_type,
                "can_commit": False,
                "blocking_errors": [],
                "updated_life_event": updated_event,
                "event_id": event_id,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": audit_event_type,
                "validation_status": "not_run",
            },
        )

    def _benefit_plan_errors(self, request: BenefitPlanRequest) -> list[str]:
        errors: list[str] = []
        required_fields = [
            ("plan_name", request.plan_name),
            ("plan_type", request.plan_type),
            ("carrier_name", request.carrier_name),
            ("plan_year_start", request.plan_year_start),
            ("plan_year_end", request.plan_year_end),
        ]
        for field_name, value in required_fields:
            if not str(value or "").strip():
                errors.append(f"{field_name} is required.")

        start_date = self._parse_iso_date(request.plan_year_start)
        end_date = self._parse_iso_date(request.plan_year_end)
        if request.plan_year_start.strip() and start_date is None:
            errors.append("plan_year_start must be an ISO date in YYYY-MM-DD format.")
        if request.plan_year_end.strip() and end_date is None:
            errors.append("plan_year_end must be an ISO date in YYYY-MM-DD format.")
        if start_date is not None and end_date is not None and end_date <= start_date:
            errors.append("plan_year_end must be after plan_year_start.")

        money_fields = [
            ("employee_monthly_premium_employee_only", request.employee_monthly_premium_employee_only),
            ("employee_monthly_premium_family", request.employee_monthly_premium_family),
            (
                "employer_monthly_contribution_employee_only",
                request.employer_monthly_contribution_employee_only,
            ),
            ("employer_monthly_contribution_family", request.employer_monthly_contribution_family),
        ]
        for field_name, value in money_fields:
            parsed = self._parse_non_negative_money(value)
            if parsed is None:
                errors.append(f"{field_name} must be numeric and greater than or equal to 0.")

        status_value = self._canonical_status(request.status)
        if status_value is None:
            errors.append("status must be Active, Inactive, or Pending.")
        elif status_value == "Active":
            duplicate = self.repository.find_duplicate_active_benefit_plan(
                plan_name=request.plan_name,
                plan_type=request.plan_type,
                plan_year_start=request.plan_year_start,
                plan_year_end=request.plan_year_end,
            )
            if duplicate is not None:
                errors.append("Duplicate active benefit plan exists for plan_name, plan_type, and plan year.")
        return errors

    def _enrollment_period_errors(
        self,
        request: EnrollmentPeriodRequest,
    ) -> tuple[list[str], list[dict[str, str]]]:
        errors: list[str] = []
        required_fields = [
            ("enrollment_period_name", request.enrollment_period_name),
            ("plan_year", request.plan_year),
            ("enrollment_start_date", request.enrollment_start_date),
            ("enrollment_end_date", request.enrollment_end_date),
            ("coverage_effective_date", request.coverage_effective_date),
        ]
        for field_name, value in required_fields:
            if not str(value or "").strip():
                errors.append(f"{field_name} is required.")

        start_date = self._parse_iso_date(request.enrollment_start_date)
        end_date = self._parse_iso_date(request.enrollment_end_date)
        coverage_date = self._parse_iso_date(request.coverage_effective_date)
        communication_date = self._parse_iso_date(request.communication_date)
        if request.enrollment_start_date.strip() and start_date is None:
            errors.append("enrollment_start_date must be an ISO date in YYYY-MM-DD format.")
        if request.enrollment_end_date.strip() and end_date is None:
            errors.append("enrollment_end_date must be an ISO date in YYYY-MM-DD format.")
        if request.coverage_effective_date.strip() and coverage_date is None:
            errors.append("coverage_effective_date must be an ISO date in YYYY-MM-DD format.")
        if request.communication_date.strip() and communication_date is None:
            errors.append("communication_date must be an ISO date in YYYY-MM-DD format.")
        if start_date is not None and end_date is not None and end_date <= start_date:
            errors.append("enrollment_end_date must be after enrollment_start_date.")
        if end_date is not None and coverage_date is not None and coverage_date < end_date:
            errors.append("coverage_effective_date must be on or after enrollment_end_date.")

        plan_ids = self._normalized_plan_ids(request.eligible_plan_ids)
        eligible_plans: list[dict[str, str]] = []
        if not plan_ids:
            errors.append("at least one eligible plan is required.")
        for plan_id in plan_ids:
            plan = self.repository.find_benefit_plan(plan_id)
            if plan is None:
                errors.append(f"eligible_plan_id {plan_id} was not found.")
                continue
            plan_status = self._canonical_status(plan.get("status"))
            if plan_status == "Inactive":
                errors.append(f"eligible_plan_id {plan_id} is Inactive and cannot be used.")
            elif plan_status not in {"Active", "Pending"}:
                errors.append(f"eligible_plan_id {plan_id} must be Active or Pending.")
            else:
                eligible_plans.append(plan)

        status_value = self._canonical_enrollment_period_status(request.status)
        if status_value is None:
            errors.append("status must be Draft, Open, Closed, or Finalized.")

        duplicate = self.repository.find_duplicate_enrollment_period(
            enrollment_period_name=request.enrollment_period_name,
            plan_year=request.plan_year,
        )
        if duplicate is not None:
            errors.append("Duplicate enrollment period exists for enrollment_period_name and plan_year.")
        return errors, eligible_plans

    def _employee_enrollment_errors(
        self,
        request: EmployeeEnrollmentRequest,
    ) -> tuple[list[str], dict[str, Any]]:
        errors: list[str] = []
        worker = self.repository.find_worker(request.worker_id)
        period = self.repository.find_enrollment_period(request.enrollment_period_id)
        plan = self.repository.find_benefit_plan(request.plan_id)
        context = {
            "worker": worker,
            "enrollment_period": period,
            "benefit_plan": plan,
        }
        if worker is None:
            errors.append(f"worker_id {request.worker_id} was not found.")
        elif worker.get("current_status") != "active":
            errors.append(f"Worker status must be active; found {worker.get('current_status') or 'unknown'}.")
        if period is None:
            errors.append(f"enrollment_period_id {request.enrollment_period_id} was not found.")
        if plan is None:
            errors.append(f"plan_id {request.plan_id} was not found.")

        period_status = self._canonical_enrollment_period_status((period or {}).get("status"))
        election_status = self._canonical_election_status(request.election_status)
        if period is not None and period_status not in {"Draft", "Open"}:
            errors.append("enrollment period status must be Draft or Open for enrollment.")
        if election_status is None:
            errors.append("election_status must be Draft, Submitted, Finalized, or Cancelled.")
        elif election_status == "Submitted" and period_status != "Open":
            errors.append("Submitted election requires Open enrollment period.")
        elif election_status == "Draft" and period_status not in {"Draft", "Open"}:
            errors.append("Draft election requires Draft or Open enrollment period.")

        if period is not None and request.plan_id.strip():
            eligible_plan_ids = self._normalized_plan_ids(period.get("eligible_plan_ids", ""))
            if request.plan_id.strip() not in eligible_plan_ids:
                errors.append("plan_id must be included in enrollment period eligible_plan_ids.")
        if plan is not None:
            plan_status = self._canonical_status(plan.get("status"))
            if plan_status == "Inactive":
                errors.append("plan_id is Inactive and cannot be used.")
            elif plan_status not in {"Active", "Pending"}:
                errors.append("plan_id must be Active or Pending.")

        coverage_tier = self._canonical_coverage_tier(request.coverage_tier)
        if request.waiver_selected:
            if coverage_tier != "Waived":
                errors.append("coverage_tier must be Waived when waiver_selected is true.")
        elif coverage_tier is None:
            errors.append("coverage_tier is required and must be an allowed coverage tier.")
        if not request.waiver_selected and coverage_tier == "Waived":
            errors.append("waiver_selected must be true when coverage_tier is Waived.")

        dependent_count = self._parse_non_negative_int(request.dependent_count)
        if dependent_count is None:
            errors.append("dependent_count must be greater than or equal to 0.")
        if self._parse_non_negative_money(request.per_paycheck_cost) is None:
            errors.append("per_paycheck_cost must be numeric and greater than or equal to 0.")
        if not request.effective_date.strip():
            errors.append("effective_date is required.")
        elif self._parse_iso_date(request.effective_date) is None:
            errors.append("effective_date must be an ISO date in YYYY-MM-DD format.")

        duplicate = self.repository.find_duplicate_employee_enrollment(
            worker_id=request.worker_id,
            enrollment_period_id=request.enrollment_period_id,
            plan_id=request.plan_id,
        )
        if duplicate is not None:
            errors.append("Duplicate active/submitted election exists for worker, enrollment period, and plan.")
        return errors, context

    def _life_event_errors(
        self,
        request: BenefitLifeEventRequest,
    ) -> tuple[list[str], dict[str, Any]]:
        errors: list[str] = []
        worker = self.repository.find_worker(request.worker_id)
        affected_plans: list[dict[str, str]] = []
        context: dict[str, Any] = {"worker": worker, "affected_plans": affected_plans}
        if worker is None:
            errors.append(f"worker_id {request.worker_id} was not found.")
        elif worker.get("current_status") != "active":
            errors.append(f"Worker status must be active; found {worker.get('current_status') or 'unknown'}.")

        if self._canonical_life_event_type(request.life_event_type) is None:
            errors.append("life_event_type must be an allowed life event type.")
        event_date = self._parse_iso_date(request.event_date)
        if not request.event_date.strip():
            errors.append("event_date is required.")
        elif event_date is None:
            errors.append("event_date must be an ISO date in YYYY-MM-DD format.")
        elif event_date > datetime.now(timezone.utc).date():
            errors.append("event_date cannot be in the future.")

        status_value = self._canonical_life_event_status(request.verification_status)
        if status_value is None:
            errors.append("verification_status must be Submitted, Approved, or Denied.")
        elif status_value != "Submitted":
            errors.append("new life event reports must use verification_status Submitted.")
        if status_value == "Approved" and not request.supporting_document_ref.strip():
            errors.append("supporting_document_ref is required for approval.")

        expected_deadline = self._deadline_for_event_date(request.event_date)
        if request.special_enrollment_deadline.strip():
            deadline_date = self._parse_iso_date(request.special_enrollment_deadline)
            if deadline_date is None:
                errors.append("special_enrollment_deadline must be an ISO date in YYYY-MM-DD format.")
            elif expected_deadline and request.special_enrollment_deadline.strip() != expected_deadline:
                errors.append("special_enrollment_deadline should be event_date + 30 days.")

        plan_ids = self._normalized_plan_ids(request.affected_plan_ids)
        if not plan_ids:
            errors.append("at least one affected plan is required.")
        for plan_id in plan_ids:
            plan = self.repository.find_benefit_plan(plan_id)
            if plan is None:
                errors.append(f"affected_plan_id {plan_id} was not found.")
                continue
            plan_status = self._canonical_status(plan.get("status"))
            if plan_status == "Inactive":
                errors.append(f"affected_plan_id {plan_id} is Inactive and cannot be used.")
            elif plan_status not in {"Active", "Pending"}:
                errors.append(f"affected_plan_id {plan_id} must be Active or Pending.")
            else:
                affected_plans.append(plan)

        duplicate = self.repository.find_duplicate_submitted_life_event(
            worker_id=request.worker_id,
            life_event_type=request.life_event_type,
            event_date=request.event_date,
        )
        if duplicate is not None:
            errors.append("Duplicate submitted life event exists for worker, type, and event_date.")
        return errors, context

    def _proposed_benefit_plan(self, request: BenefitPlanRequest, plan_id: str) -> dict[str, str]:
        return {
            "plan_id": plan_id,
            "plan_name": request.plan_name.strip(),
            "plan_type": request.plan_type.strip(),
            "carrier_name": request.carrier_name.strip(),
            "plan_year_start": request.plan_year_start.strip(),
            "plan_year_end": request.plan_year_end.strip(),
            "enrollment_type": request.enrollment_type.strip(),
            "employee_monthly_premium_employee_only": self._money(
                self._parse_non_negative_money(request.employee_monthly_premium_employee_only) or 0
            ),
            "employee_monthly_premium_family": self._money(
                self._parse_non_negative_money(request.employee_monthly_premium_family) or 0
            ),
            "employer_monthly_contribution_employee_only": self._money(
                self._parse_non_negative_money(request.employer_monthly_contribution_employee_only) or 0
            ),
            "employer_monthly_contribution_family": self._money(
                self._parse_non_negative_money(request.employer_monthly_contribution_family) or 0
            ),
            "deduction_frequency": request.deduction_frequency.strip(),
            "pre_tax_eligible": "true" if request.pre_tax_eligible else "false",
            "waiting_period": request.waiting_period.strip(),
            "eligibility_groups": request.eligibility_groups.strip(),
            "status": self._canonical_status(request.status) or request.status.strip(),
        }

    def _proposed_enrollment_period(
        self,
        request: EnrollmentPeriodRequest,
        enrollment_period_id: str,
    ) -> dict[str, str]:
        return {
            "enrollment_period_id": enrollment_period_id,
            "enrollment_period_name": request.enrollment_period_name.strip(),
            "plan_year": request.plan_year.strip(),
            "enrollment_start_date": request.enrollment_start_date.strip(),
            "enrollment_end_date": request.enrollment_end_date.strip(),
            "coverage_effective_date": request.coverage_effective_date.strip(),
            "eligible_plan_ids": "|".join(self._normalized_plan_ids(request.eligible_plan_ids)),
            "eligible_employee_scope": request.eligible_employee_scope.strip(),
            "allow_waiver": "true" if request.allow_waiver else "false",
            "require_re_enrollment": "true" if request.require_re_enrollment else "false",
            "communication_date": request.communication_date.strip(),
            "status": self._canonical_enrollment_period_status(request.status) or request.status.strip(),
        }

    def _proposed_employee_enrollment(
        self,
        request: EmployeeEnrollmentRequest,
        enrollment_id: str,
    ) -> dict[str, str]:
        return {
            "enrollment_id": enrollment_id,
            "worker_id": request.worker_id.strip(),
            "enrollment_period_id": request.enrollment_period_id.strip(),
            "plan_id": request.plan_id.strip(),
            "coverage_tier": self._canonical_coverage_tier(request.coverage_tier) or request.coverage_tier.strip(),
            "waiver_selected": "true" if request.waiver_selected else "false",
            "dependent_count": str(self._parse_non_negative_int(request.dependent_count) or 0),
            "per_paycheck_cost": self._money(self._parse_non_negative_money(request.per_paycheck_cost) or 0),
            "effective_date": request.effective_date.strip(),
            "election_status": self._canonical_election_status(request.election_status) or request.election_status.strip(),
            "notes": request.notes.strip(),
        }

    def _proposed_life_event(
        self,
        request: BenefitLifeEventRequest,
        event_id: str,
    ) -> dict[str, str]:
        deadline = request.special_enrollment_deadline.strip() or self._deadline_for_event_date(request.event_date)
        return {
            "event_id": event_id,
            "worker_id": request.worker_id.strip(),
            "life_event_type": self._canonical_life_event_type(request.life_event_type) or request.life_event_type.strip(),
            "event_date": request.event_date.strip(),
            "affected_plan_ids": "|".join(self._normalized_plan_ids(request.affected_plan_ids)),
            "supporting_document_ref": request.supporting_document_ref.strip(),
            "notes": request.notes.strip(),
            "verification_status": self._canonical_life_event_status(request.verification_status) or request.verification_status.strip(),
            "special_enrollment_deadline": deadline or "",
            "decision_notes": "",
            "decision_date": "",
        }

    def _mark_workflow_freshness(
        self,
        operation_id: str,
        timestamp: str,
        *,
        operation_type: str = "benefit_plan_created",
        table_names: list[str] | None = None,
    ) -> None:
        target_tables = table_names or ["benefit_plans"]
        inventory = [
            {
                "source_system": "adp_like",
                "domain": "adp",
                "table_name": table_name,
                "row_count": len(self.repository.read_rows(table_name)),
            }
            for table_name in target_tables
        ]
        base_payload = {
            "generation_run_id": operation_id,
            "generation_mode": "workflow",
            "status": "completed",
            "generated_at": timestamp,
            "source_systems": ["adp_like"],
            "tables_written": inventory,
            "row_counts": {row["table_name"]: row["row_count"] for row in inventory},
            "data_root": str(self.repository.data_root),
            "workflow": {
                "operation_type": operation_type,
                "operation_id": operation_id,
                "validation_status": "not_run",
            },
        }
        for file_name in ["generation_status.json", "source_freshness.json"]:
            current = self.repository.read_metadata(file_name)
            current.update(base_payload)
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

    @classmethod
    def _with_update_metadata(
        cls,
        row: dict[str, str],
        *,
        operation_id: str,
        timestamp: str,
    ) -> dict[str, str]:
        updated = dict(row)
        for field in ["updated_at", "source_updated_at", "extracted_at", "generated_at"]:
            if field in updated:
                updated[field] = timestamp
        for field in ["ingestion_batch_id", "extraction_batch_id"]:
            if field in updated:
                updated[field] = operation_id
        return updated

    @staticmethod
    def _replace_row(
        rows: list[dict[str, str]],
        id_field: str,
        id_value: str,
        replacement: dict[str, str],
    ) -> bool:
        for index, row in enumerate(rows):
            if row.get(id_field) == id_value:
                rows[index] = dict(replacement)
                return True
        return False

    @staticmethod
    def _optional_ref(
        row: dict[str, str] | None,
        entity_type: str,
        id_field: str,
        table_name: str,
    ) -> AffectedEntityRef | None:
        entity_id = (row or {}).get(id_field, "")
        if not entity_id:
            return None
        return AffectedEntityRef(entity_type, entity_id, table_name)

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
    def _parse_non_negative_money(value: Any) -> float | None:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            return None
        if parsed < 0:
            return None
        return parsed

    @staticmethod
    def _parse_non_negative_int(value: Any) -> int | None:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return None
        if parsed < 0:
            return None
        return parsed

    @staticmethod
    def _money(value: float) -> str:
        return f"{value:.2f}"

    @classmethod
    def _canonical_status(cls, value: str | None) -> str | None:
        return cls.VALID_STATUSES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_enrollment_period_status(cls, value: str | None) -> str | None:
        return cls.ENROLLMENT_PERIOD_STATUSES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_coverage_tier(cls, value: str | None) -> str | None:
        return cls.COVERAGE_TIERS.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_election_status(cls, value: str | None) -> str | None:
        return cls.ELECTION_STATUSES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_life_event_type(cls, value: str | None) -> str | None:
        return cls.LIFE_EVENT_TYPES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_life_event_status(cls, value: str | None) -> str | None:
        return cls.LIFE_EVENT_STATUSES.get(str(value or "").strip().lower())

    @staticmethod
    def _normalized_plan_ids(values: tuple[str, ...] | list[str] | str) -> list[str]:
        if isinstance(values, str):
            raw_values = values.replace(",", "|").split("|")
        else:
            raw_values = list(values or [])
        plan_ids: list[str] = []
        seen: set[str] = set()
        for value in raw_values:
            plan_id = str(value or "").strip()
            if plan_id and plan_id not in seen:
                seen.add(plan_id)
                plan_ids.append(plan_id)
        return plan_ids

    @classmethod
    def _deadline_for_event_date(cls, value: str) -> str:
        event_date = cls._parse_iso_date(value)
        if event_date is None:
            return ""
        return (event_date + timedelta(days=30)).isoformat()

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
