"""Workflow service for Meridian Talent foundation operations."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from .models import (
    AffectedEntityRef,
    OnboardingTaskCompleteRequest,
    OnboardingTaskReminderRequest,
    OnboardingTaskRequest,
    OnboardingTaskResult,
    TalentCandidatePreview,
    TalentCandidateRejectRequest,
    TalentCandidateRejectResult,
    TalentCandidateRequest,
    TalentCandidateResult,
    TalentCandidateStageRequest,
    TalentCandidateStageResult,
    TalentOfferDecisionRequest,
    TalentOfferDecisionResult,
    TalentOfferPreview,
    TalentOfferRequest,
    TalentOfferResult,
    TalentRequisitionPreview,
    TalentRequisitionRequest,
    TalentRequisitionResult,
    WorkforceOperationAudit,
)
from .workforce_repository import WorkforceCsvRepository


class TalentWorkflowService:
    """Workflow-specific Talent operations backed by local CSV/JSON data."""

    REQUISITION_STATUSES = {
        "draft": "Draft",
        "submitted": "Submitted",
        "pending approval": "Pending Approval",
        "approved": "Approved",
        "open": "Open",
        "closed": "Closed",
    }
    CANDIDATE_STAGES = {
        "applied": "Applied",
        "sourced": "Sourced",
        "screening": "Screening",
        "interviewing": "Interviewing",
        "offer": "Offer",
        "hired": "Hired",
        "rejected": "Rejected",
    }
    CANDIDATE_STAGE_ORDER = ["Applied", "Sourced", "Screening", "Interviewing", "Offer", "Hired", "Rejected"]
    CANDIDATE_STATUSES = {
        "active": "Active",
        "rejected": "Rejected",
        "withdrawn": "Withdrawn",
        "hired": "Hired",
    }
    OFFER_STATUSES = {
        "draft": "Draft",
        "extended": "Extended",
        "accepted": "Accepted",
        "declined": "Declined",
        "expired": "Expired",
    }
    TASK_CATEGORIES = {
        "it setup": "IT Setup",
        "facilities": "Facilities",
        "payroll setup": "Payroll Setup",
        "benefits enrollment": "Benefits Enrollment",
        "policy acknowledgement": "Policy Acknowledgement",
        "training": "Training",
        "manager intro": "Manager Intro",
        "hr orientation": "HR Orientation",
    }
    TASK_STATUSES = {
        "open": "Open",
        "in progress": "In Progress",
        "completed": "Completed",
        "cancelled": "Cancelled",
    }

    def __init__(self, repository: WorkforceCsvRepository | None = None) -> None:
        self.repository = repository or WorkforceCsvRepository()

    def list_requisitions(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        return self._list_table("talent_requisitions", limit=limit, offset=offset)

    def list_candidates(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        return self._list_table("talent_candidates", limit=limit, offset=offset)

    def list_offers(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        return self._list_table("talent_offers", limit=limit, offset=offset)

    def list_onboarding_tasks(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        return self._list_table("onboarding_tasks", limit=limit, offset=offset)

    def preview_requisition(self, request: TalentRequisitionRequest) -> TalentRequisitionPreview:
        requisition_id = self.repository.generate_next_talent_requisition_id()
        operation_id = f"talent_requisition_preview_{requisition_id}"
        errors, warnings, context = self._requisition_errors(request)
        proposed = self._proposed_requisition(request, requisition_id)
        req_ref = AffectedEntityRef("talent_requisition", requisition_id, "talent_requisitions")
        affected = tuple(
            ref
            for ref in (
                req_ref,
                self._optional_ref(context.get("department"), "department", "department_id", "adp_departments"),
                self._optional_ref(context.get("manager"), "worker", "worker_id", "adp_workers"),
                self._optional_ref(context.get("site"), "site", "site_id", "adp_sites"),
                self._optional_ref(context.get("position"), "position", "position_id", "adp_positions"),
            )
            if ref is not None
        )
        return TalentRequisitionPreview(
            operation_id=operation_id,
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref is not req_ref),
            after_refs=affected,
            metadata={
                "operation_type": "talent_requisition_created",
                "can_commit": not errors,
                "blocking_errors": errors,
                "requisition_id": requisition_id,
                "proposed_requisition": proposed,
                "department": context.get("department"),
                "hiring_manager": context.get("manager"),
                "site": context.get("site"),
                "position": context.get("position"),
                "validation_status": "not_run",
            },
        )

    def commit_requisition(self, request: TalentRequisitionRequest) -> TalentRequisitionResult:
        preview = self.preview_requisition(request)
        requisition_id = preview.metadata["requisition_id"]
        req_ref = AffectedEntityRef("talent_requisition", requisition_id, "talent_requisitions")
        if preview.metadata.get("blocking_errors"):
            return TalentRequisitionResult(
                operation_id=f"talent_requisition_create_{requisition_id}",
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={
                    **preview.metadata,
                    "operation_type": "talent_requisition_created",
                    "can_commit": False,
                },
            )

        timestamp = self._now_utc_iso()
        operation_id = f"talent_requisition_create_{requisition_id}"
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_requisition"]),
            source_record_id=requisition_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("talent_requisitions", [row])
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="talent_requisition_created",
            audit_event_type="REQUISITION_CREATED",
            request=request,
            effective_date=request.target_start_date,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            timestamp=timestamp,
            metadata={
                "requisition_id": requisition_id,
                "job_title": request.job_title.strip(),
                "department_id": request.department_id.strip(),
                "status": row["status"],
                "validation_status": "not_run",
            },
        )
        self._mark_workflow_freshness(operation_id, timestamp, "talent_requisition_created", ["talent_requisitions"])
        return TalentRequisitionResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "talent_requisition_created",
                "can_commit": False,
                "blocking_errors": [],
                "requisition_id": requisition_id,
                "created_requisition": row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "REQUISITION_CREATED",
                "validation_status": "not_run",
            },
        )

    def preview_candidate(self, request: TalentCandidateRequest) -> TalentCandidatePreview:
        candidate_id = self.repository.generate_next_talent_candidate_id()
        operation_id = f"talent_candidate_preview_{candidate_id}"
        errors, warnings, context = self._candidate_errors(request)
        proposed = self._proposed_candidate(request, candidate_id)
        candidate_ref = AffectedEntityRef("talent_candidate", candidate_id, "talent_candidates")
        affected = tuple(
            ref
            for ref in (
                candidate_ref,
                self._optional_ref(context.get("requisition"), "talent_requisition", "requisition_id", "talent_requisitions"),
            )
            if ref is not None
        )
        return TalentCandidatePreview(
            operation_id=operation_id,
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref is not candidate_ref),
            after_refs=affected,
            metadata={
                "operation_type": "talent_candidate_added",
                "can_commit": not errors,
                "blocking_errors": errors,
                "candidate_id": candidate_id,
                "proposed_candidate": proposed,
                "requisition": context.get("requisition"),
                "validation_status": "not_run",
            },
        )

    def commit_candidate(self, request: TalentCandidateRequest) -> TalentCandidateResult:
        preview = self.preview_candidate(request)
        candidate_id = preview.metadata["candidate_id"]
        if preview.metadata.get("blocking_errors"):
            return TalentCandidateResult(
                operation_id=f"talent_candidate_create_{candidate_id}",
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        operation_id = f"talent_candidate_create_{candidate_id}"
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_candidate"]),
            source_record_id=candidate_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("talent_candidates", [row])
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="talent_candidate_added",
            audit_event_type="CANDIDATE_ADDED",
            request=request,
            effective_date=row.get("created_at"),
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            timestamp=timestamp,
            metadata={
                "candidate_id": candidate_id,
                "requisition_id": request.requisition_id.strip(),
                "candidate_stage": row["candidate_stage"],
                "status": row["status"],
                "validation_status": "not_run",
            },
        )
        self._mark_workflow_freshness(operation_id, timestamp, "talent_candidate_added", ["talent_candidates"])
        return TalentCandidateResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "talent_candidate_added",
                "can_commit": False,
                "blocking_errors": [],
                "candidate_id": candidate_id,
                "created_candidate": row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "CANDIDATE_ADDED",
                "validation_status": "not_run",
            },
        )

    def advance_candidate_stage(
        self,
        candidate_id: str,
        request: TalentCandidateStageRequest,
    ) -> TalentCandidateStageResult:
        candidate = self.repository.find_talent_candidate(candidate_id)
        if candidate is None:
            return self._candidate_update_blocked(candidate_id, "Candidate was not found.", "candidate_stage_advanced")
        target_stage = self._canonical_candidate_stage(request.candidate_stage)
        errors: list[str] = []
        if target_stage is None:
            errors.append("candidate_stage must be Applied, Sourced, Screening, Interviewing, Offer, Hired, or Rejected.")
        elif target_stage == "Rejected":
            errors.append("Use reject workflow to move a candidate to Rejected.")
        else:
            current_stage = self._canonical_candidate_stage(candidate.get("candidate_stage")) or "Applied"
            if self.CANDIDATE_STAGE_ORDER.index(target_stage) <= self.CANDIDATE_STAGE_ORDER.index(current_stage):
                errors.append("candidate_stage must advance forward in the configured stage order.")
        if self._canonical_candidate_status(candidate.get("status")) in {"Rejected", "Hired", "Withdrawn"}:
            errors.append("Only Active candidates can be advanced.")
        if errors:
            return self._candidate_update_blocked(candidate_id, errors, "candidate_stage_advanced", candidate=candidate)

        timestamp = self._now_utc_iso()
        operation_id = f"talent_candidate_stage_{candidate_id}_{self._compact_timestamp(timestamp)}"
        before = dict(candidate)
        updated = self._with_update_metadata(
            {
                **candidate,
                "candidate_stage": target_stage or request.candidate_stage.strip(),
                "stage_notes": request.notes.strip(),
            },
            operation_id=operation_id,
            timestamp=timestamp,
        )
        rows = self.repository.read_rows("talent_candidates")
        self._replace_row(rows, "candidate_id", candidate_id, updated)
        self.repository.write_rows("talent_candidates", rows)
        candidate_ref = AffectedEntityRef("talent_candidate", candidate_id, "talent_candidates")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="talent_candidate_stage_advanced",
            audit_event_type="CANDIDATE_STAGE_ADVANCED",
            request=request,
            effective_date=timestamp[:10],
            affected_entities=(candidate_ref,),
            before_refs=(candidate_ref,),
            after_refs=(candidate_ref,),
            timestamp=timestamp,
            metadata={
                "candidate_id": candidate_id,
                "from_stage": before.get("candidate_stage"),
                "to_stage": updated.get("candidate_stage"),
                "validation_status": "not_run",
            },
        )
        self._mark_workflow_freshness(operation_id, timestamp, "talent_candidate_stage_advanced", ["talent_candidates"])
        return TalentCandidateStageResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(candidate_ref,),
            before_refs=(candidate_ref,),
            after_refs=(candidate_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "talent_candidate_stage_advanced",
                "blocking_errors": [],
                "candidate_id": candidate_id,
                "updated_candidate": updated,
                "previous_candidate": before,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "CANDIDATE_STAGE_ADVANCED",
                "validation_status": "not_run",
            },
        )

    def reject_candidate(
        self,
        candidate_id: str,
        request: TalentCandidateRejectRequest,
    ) -> TalentCandidateRejectResult:
        candidate = self.repository.find_talent_candidate(candidate_id)
        if candidate is None:
            return self._candidate_reject_blocked(candidate_id, "Candidate was not found.")
        errors: list[str] = []
        if self._canonical_candidate_status(candidate.get("status")) in {"Rejected", "Hired", "Withdrawn"}:
            errors.append("Only Active candidates can be rejected.")
        if not request.rejection_reason.strip():
            errors.append("rejection_reason is required.")
        if errors:
            return self._candidate_reject_blocked(candidate_id, errors, candidate=candidate)

        timestamp = self._now_utc_iso()
        operation_id = f"talent_candidate_reject_{candidate_id}_{self._compact_timestamp(timestamp)}"
        before = dict(candidate)
        updated = self._with_update_metadata(
            {
                **candidate,
                "candidate_stage": "Rejected",
                "status": "Rejected",
                "rejection_reason": request.rejection_reason.strip(),
                "notify_candidate": "true" if request.notify_candidate else "false",
                "rejection_notes": request.notes.strip(),
            },
            operation_id=operation_id,
            timestamp=timestamp,
        )
        rows = self.repository.read_rows("talent_candidates")
        self._replace_row(rows, "candidate_id", candidate_id, updated)
        self.repository.write_rows("talent_candidates", rows)
        candidate_ref = AffectedEntityRef("talent_candidate", candidate_id, "talent_candidates")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="talent_candidate_rejected",
            audit_event_type="CANDIDATE_REJECTED",
            request=request,
            effective_date=timestamp[:10],
            affected_entities=(candidate_ref,),
            before_refs=(candidate_ref,),
            after_refs=(candidate_ref,),
            timestamp=timestamp,
            metadata={
                "candidate_id": candidate_id,
                "rejection_reason": request.rejection_reason.strip(),
                "notification_recorded": request.notify_candidate,
                "validation_status": "not_run",
            },
        )
        self._mark_workflow_freshness(operation_id, timestamp, "talent_candidate_rejected", ["talent_candidates"])
        return TalentCandidateRejectResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(candidate_ref,),
            before_refs=(candidate_ref,),
            after_refs=(candidate_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "talent_candidate_rejected",
                "blocking_errors": [],
                "candidate_id": candidate_id,
                "updated_candidate": updated,
                "previous_candidate": before,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "CANDIDATE_REJECTED",
                "validation_status": "not_run",
            },
        )

    def preview_offer(self, request: TalentOfferRequest) -> TalentOfferPreview:
        offer_id = self.repository.generate_next_talent_offer_id()
        operation_id = f"talent_offer_preview_{offer_id}"
        errors, warnings, context = self._offer_errors(request)
        proposed = self._proposed_offer(request, offer_id)
        offer_ref = AffectedEntityRef("talent_offer", offer_id, "talent_offers")
        affected = tuple(
            ref
            for ref in (
                offer_ref,
                self._optional_ref(context.get("candidate"), "talent_candidate", "candidate_id", "talent_candidates"),
                self._optional_ref(context.get("requisition"), "talent_requisition", "requisition_id", "talent_requisitions"),
            )
            if ref is not None
        )
        return TalentOfferPreview(
            operation_id=operation_id,
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref is not offer_ref),
            after_refs=affected,
            metadata={
                "operation_type": "talent_offer_extended",
                "can_commit": not errors,
                "blocking_errors": errors,
                "offer_id": offer_id,
                "proposed_offer": proposed,
                "candidate": context.get("candidate"),
                "requisition": context.get("requisition"),
                "validation_status": "not_run",
            },
        )

    def commit_offer(self, request: TalentOfferRequest) -> TalentOfferResult:
        preview = self.preview_offer(request)
        offer_id = preview.metadata["offer_id"]
        if preview.metadata.get("blocking_errors"):
            return TalentOfferResult(
                operation_id=f"talent_offer_create_{offer_id}",
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        operation_id = f"talent_offer_create_{offer_id}"
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_offer"]),
            source_record_id=offer_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("talent_offers", [row])
        candidate = preview.metadata.get("candidate") or {}
        updated_candidate = self._update_candidate_for_offer(candidate, operation_id, timestamp)
        offer_ref = AffectedEntityRef("talent_offer", offer_id, "talent_offers")
        candidate_ref = AffectedEntityRef("talent_candidate", request.candidate_id.strip(), "talent_candidates")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="talent_offer_extended",
            audit_event_type="OFFER_EXTENDED",
            request=request,
            effective_date=request.start_date,
            affected_entities=(offer_ref, candidate_ref),
            before_refs=(candidate_ref,),
            after_refs=(offer_ref, candidate_ref),
            timestamp=timestamp,
            metadata={
                "offer_id": offer_id,
                "candidate_id": request.candidate_id.strip(),
                "requisition_id": request.requisition_id.strip(),
                "offer_status": row["offer_status"],
                "validation_status": "not_run",
            },
        )
        self._mark_workflow_freshness(operation_id, timestamp, "talent_offer_extended", ["talent_offers", "talent_candidates"])
        return TalentOfferResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=(offer_ref, candidate_ref),
            before_refs=(candidate_ref,),
            after_refs=(offer_ref, candidate_ref),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "talent_offer_extended",
                "can_commit": False,
                "blocking_errors": [],
                "offer_id": offer_id,
                "created_offer": row,
                "updated_candidate": updated_candidate,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "OFFER_EXTENDED",
                "validation_status": "not_run",
            },
        )

    def accept_offer(self, offer_id: str, request: TalentOfferDecisionRequest) -> TalentOfferDecisionResult:
        return self._decide_offer(offer_id, request, accepted=True)

    def decline_offer(self, offer_id: str, request: TalentOfferDecisionRequest) -> TalentOfferDecisionResult:
        return self._decide_offer(offer_id, request, accepted=False)

    def preview_onboarding_task(self, request: OnboardingTaskRequest) -> OnboardingTaskResult:
        task_id = self.repository.generate_next_onboarding_task_id()
        errors, context = self._onboarding_task_errors(request)
        task_ref = AffectedEntityRef("onboarding_task", task_id, "onboarding_tasks")
        return OnboardingTaskResult(
            operation_id=f"onboarding_task_preview_{task_id}",
            status="ok" if not errors else "blocked",
            affected_entities=(task_ref,),
            after_refs=(task_ref,),
            metadata={
                "operation_type": "onboarding_task_created",
                "can_commit": not errors,
                "blocking_errors": errors,
                "task_id": task_id,
                "proposed_onboarding_task": self._proposed_onboarding_task(request, task_id),
                **context,
                "validation_status": "not_run",
            },
        )

    def commit_onboarding_task(self, request: OnboardingTaskRequest) -> OnboardingTaskResult:
        preview = self.preview_onboarding_task(request)
        task_id = preview.metadata["task_id"]
        task_ref = AffectedEntityRef("onboarding_task", task_id, "onboarding_tasks")
        if preview.metadata.get("blocking_errors"):
            return OnboardingTaskResult(
                operation_id=f"onboarding_task_create_{task_id}",
                status="blocked",
                affected_entities=(task_ref,),
                after_refs=(task_ref,),
                metadata={**preview.metadata, "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        operation_id = f"onboarding_task_create_{task_id}"
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_onboarding_task"]),
            source_record_id=task_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("onboarding_tasks", [row])
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="onboarding_task_created",
            audit_event_type="ONBOARDING_TASK_CREATED",
            request=request,
            effective_date=request.due_date,
            affected_entities=(task_ref,),
            after_refs=(task_ref,),
            timestamp=timestamp,
            metadata={
                "task_id": task_id,
                "task_category": row["task_category"],
                "task_status": row["task_status"],
                "validation_status": "not_run",
            },
        )
        self._mark_workflow_freshness(operation_id, timestamp, "onboarding_task_created", ["onboarding_tasks"])
        return OnboardingTaskResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(task_ref,),
            after_refs=(task_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "onboarding_task_created",
                "can_commit": False,
                "blocking_errors": [],
                "task_id": task_id,
                "created_onboarding_task": row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "ONBOARDING_TASK_CREATED",
                "validation_status": "not_run",
            },
        )

    def complete_onboarding_task(
        self,
        task_id: str,
        request: OnboardingTaskCompleteRequest,
    ) -> OnboardingTaskResult:
        task = self.repository.find_onboarding_task(task_id)
        if task is None:
            return self._onboarding_update_blocked(task_id, "Onboarding task was not found.", "onboarding_task_completed")
        if self._canonical_task_status(task.get("task_status")) in {"Completed", "Cancelled"}:
            return self._onboarding_update_blocked(task_id, "Only Open or In Progress tasks can be completed.", "onboarding_task_completed", task=task)
        timestamp = self._now_utc_iso()
        operation_id = f"onboarding_task_complete_{task_id}_{self._compact_timestamp(timestamp)}"
        before = dict(task)
        updated = self._with_update_metadata(
            {**task, "task_status": "Completed", "completion_notes": request.completion_notes.strip(), "completed_at": timestamp},
            operation_id=operation_id,
            timestamp=timestamp,
        )
        rows = self.repository.read_rows("onboarding_tasks")
        self._replace_row(rows, "task_id", task_id, updated)
        self.repository.write_rows("onboarding_tasks", rows)
        task_ref = AffectedEntityRef("onboarding_task", task_id, "onboarding_tasks")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="onboarding_task_completed",
            audit_event_type="ONBOARDING_TASK_COMPLETED",
            request=request,
            effective_date=timestamp[:10],
            affected_entities=(task_ref,),
            before_refs=(task_ref,),
            after_refs=(task_ref,),
            timestamp=timestamp,
            metadata={"task_id": task_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "onboarding_task_completed", ["onboarding_tasks"])
        return OnboardingTaskResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(task_ref,),
            before_refs=(task_ref,),
            after_refs=(task_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "onboarding_task_completed",
                "blocking_errors": [],
                "task_id": task_id,
                "updated_onboarding_task": updated,
                "previous_onboarding_task": before,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "ONBOARDING_TASK_COMPLETED",
                "validation_status": "not_run",
            },
        )

    def send_onboarding_reminder(
        self,
        task_id: str,
        request: OnboardingTaskReminderRequest,
    ) -> OnboardingTaskResult:
        task = self.repository.find_onboarding_task(task_id)
        if task is None:
            return self._onboarding_update_blocked(task_id, "Onboarding task was not found.", "onboarding_reminder_sent")
        timestamp = self._now_utc_iso()
        operation_id = f"onboarding_task_reminder_{task_id}_{self._compact_timestamp(timestamp)}"
        task_ref = AffectedEntityRef("onboarding_task", task_id, "onboarding_tasks")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="onboarding_reminder_sent",
            audit_event_type="ONBOARDING_REMINDER_SENT",
            request=request,
            effective_date=timestamp[:10],
            affected_entities=(task_ref,),
            before_refs=(task_ref,),
            after_refs=(task_ref,),
            timestamp=timestamp,
            metadata={
                "task_id": task_id,
                "reminder_notes": request.reminder_notes.strip(),
                "notification_delivery": "not_implemented",
                "validation_status": "not_run",
            },
        )
        return OnboardingTaskResult(
            operation_id=operation_id,
            status="reminder_recorded",
            affected_entities=(task_ref,),
            before_refs=(task_ref,),
            after_refs=(task_ref,),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "onboarding_reminder_sent",
                "blocking_errors": [],
                "task_id": task_id,
                "onboarding_task": task,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "ONBOARDING_REMINDER_SENT",
                "notification_note": "Notification delivery infrastructure is not implemented yet; reminder audit was recorded.",
                "validation_status": "not_run",
            },
        )

    def _list_table(self, table_name: str, *, limit: int, offset: int) -> dict[str, Any]:
        rows = self.repository.read_rows(table_name)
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

    def _requisition_errors(
        self,
        request: TalentRequisitionRequest,
    ) -> tuple[list[str], list[str], dict[str, Any]]:
        errors: list[str] = []
        warnings: list[str] = []
        department = self.repository.find_department(request.department_id)
        manager = self.repository.find_worker(request.hiring_manager_worker_id)
        site = self.repository.find_site(request.site_id) if request.site_id.strip() else None
        position = self.repository.find_position(request.position_id or "") if request.position_id else None
        context = {"department": department, "manager": manager, "site": site, "position": position}
        if not request.job_title.strip():
            errors.append("job_title is required.")
        if department is None:
            errors.append(f"department_id {request.department_id} was not found.")
        if manager is None:
            errors.append(f"hiring_manager_worker_id {request.hiring_manager_worker_id} was not found.")
        elif manager.get("current_status") != "active":
            errors.append("hiring_manager_worker_id must reference an active worker.")
        if not request.employment_type.strip():
            errors.append("employment_type is required.")
        openings = self._parse_positive_int(request.number_of_openings)
        if openings is None:
            errors.append("number_of_openings must be an integer greater than 0.")
        salary_min = self._parse_non_negative_money(request.salary_min)
        salary_max = self._parse_non_negative_money(request.salary_max)
        if salary_min is None:
            errors.append("salary_min must be numeric and greater than or equal to 0.")
        if salary_max is None:
            errors.append("salary_max must be numeric and greater than or equal to 0.")
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            errors.append("salary_min must be less than or equal to salary_max.")
        if request.work_arrangement.strip() in {"On-Site", "Hybrid"} and site is None:
            errors.append("site_id must reference an existing site when work_arrangement is On-Site or Hybrid.")
        if request.position_id and position is None:
            errors.append(f"position_id {request.position_id} was not found.")
        if not request.job_description.strip():
            errors.append("job_description is required.")
        if not request.required_qualifications.strip():
            errors.append("required_qualifications is required.")
        if not (request.headcount_plan_reference or "").strip() and not request.justification.strip():
            errors.append("justification is required when headcount_plan_reference is not provided.")
        if self._canonical_requisition_status(request.status) is None:
            errors.append("status must be Draft, Submitted, Pending Approval, Approved, Open, or Closed.")
        duplicate = self.repository.find_duplicate_talent_requisition(
            job_title=request.job_title,
            department_id=request.department_id,
            target_start_date=request.target_start_date,
        )
        if duplicate is not None:
            warnings.append("Potential duplicate open requisition exists for same title, department, and target_start_date.")
        if request.target_start_date.strip() and self._parse_iso_date(request.target_start_date) is None:
            errors.append("target_start_date must be an ISO date in YYYY-MM-DD format.")
        return errors, warnings, context

    def _candidate_errors(
        self,
        request: TalentCandidateRequest,
    ) -> tuple[list[str], list[str], dict[str, Any]]:
        errors: list[str] = []
        warnings: list[str] = []
        requisition = self.repository.find_talent_requisition(request.requisition_id)
        context = {"requisition": requisition}
        if requisition is None:
            errors.append(f"requisition_id {request.requisition_id} was not found.")
        else:
            req_status = self._canonical_requisition_status(requisition.get("status"))
            if req_status not in {"Open", "Approved"}:
                errors.append("requisition_id must reference an Open or Approved requisition.")
        if not request.first_name.strip():
            errors.append("first_name is required.")
        if not request.last_name.strip():
            errors.append("last_name is required.")
        if not self._valid_email(request.email):
            errors.append("email is required and must contain @ and a domain.")
        if not request.source.strip():
            errors.append("source is required.")
        if request.expected_salary not in (None, "") and self._parse_non_negative_money(request.expected_salary) is None:
            errors.append("expected_salary must be numeric and greater than or equal to 0 when provided.")
        if self._canonical_candidate_stage(request.candidate_stage) is None:
            errors.append("candidate_stage must be Applied, Sourced, Screening, Interviewing, Offer, Hired, or Rejected.")
        if self._canonical_candidate_status(request.status) is None:
            errors.append("status must be Active, Rejected, Withdrawn, or Hired.")
        duplicate = self.repository.find_duplicate_talent_candidate_email(
            requisition_id=request.requisition_id,
            email=request.email,
        )
        if duplicate is not None:
            errors.append("email must be unique per requisition among non-rejected candidates.")
        return errors, warnings, context

    def _offer_errors(self, request: TalentOfferRequest) -> tuple[list[str], list[str], dict[str, Any]]:
        errors: list[str] = []
        warnings: list[str] = []
        candidate = self.repository.find_talent_candidate(request.candidate_id)
        requisition = self.repository.find_talent_requisition(request.requisition_id)
        context = {"candidate": candidate, "requisition": requisition}
        if candidate is None:
            errors.append(f"candidate_id {request.candidate_id} was not found.")
        if requisition is None:
            errors.append(f"requisition_id {request.requisition_id} was not found.")
        if candidate is not None and requisition is not None and candidate.get("requisition_id") != request.requisition_id:
            errors.append("candidate_id must belong to requisition_id.")
        candidate_stage = self._canonical_candidate_stage((candidate or {}).get("candidate_stage"))
        if candidate_stage not in {"Interviewing", "Offer"}:
            errors.append("candidate stage should be Interviewing or Offer before extending an offer.")
        salary = self._parse_non_negative_money(request.offer_salary)
        if salary is None:
            errors.append("offer_salary must be numeric and greater than or equal to 0.")
        if not request.start_date.strip():
            errors.append("start_date is required.")
        elif self._parse_iso_date(request.start_date) is None:
            errors.append("start_date must be an ISO date in YYYY-MM-DD format.")
        if not request.offer_expiration_date.strip():
            errors.append("offer_expiration_date is required.")
        elif self._parse_iso_date(request.offer_expiration_date) is None:
            errors.append("offer_expiration_date must be an ISO date in YYYY-MM-DD format.")
        elif self._parse_iso_date(request.start_date) is not None and self._parse_iso_date(request.offer_expiration_date) > self._parse_iso_date(request.start_date):
            errors.append("offer_expiration_date must be before or equal to start_date.")
        if not request.offer_letter_template.strip():
            errors.append("offer_letter_template is required.")
        if self._canonical_offer_status(request.offer_status) is None:
            errors.append("offer_status must be Draft, Extended, Accepted, Declined, or Expired.")
        if salary is not None and requisition is not None:
            req_min = self._parse_non_negative_money(requisition.get("salary_min"))
            req_max = self._parse_non_negative_money(requisition.get("salary_max"))
            if (req_min is not None and salary < req_min) or (req_max is not None and salary > req_max):
                warnings.append("offer_salary is outside the requisition salary range.")
        return errors, warnings, context

    def _onboarding_task_errors(self, request: OnboardingTaskRequest) -> tuple[list[str], dict[str, Any]]:
        errors: list[str] = []
        context: dict[str, Any] = {}
        refs = [request.worker_id, request.candidate_id, request.offer_id]
        if not any(str(ref or "").strip() for ref in refs):
            errors.append("one of worker_id, candidate_id, or offer_id is required.")
        if request.worker_id and self.repository.find_worker(request.worker_id) is None:
            errors.append(f"worker_id {request.worker_id} was not found.")
        if request.candidate_id and self.repository.find_talent_candidate(request.candidate_id) is None:
            errors.append(f"candidate_id {request.candidate_id} was not found.")
        if request.offer_id and self.repository.find_talent_offer(request.offer_id) is None:
            errors.append(f"offer_id {request.offer_id} was not found.")
        if not request.task_name.strip():
            errors.append("task_name is required.")
        if self._canonical_task_category(request.task_category) is None:
            errors.append("task_category is required and must be an allowed onboarding category.")
        if not request.due_date.strip():
            errors.append("due_date is required.")
        elif self._parse_iso_date(request.due_date) is None:
            errors.append("due_date must be an ISO date in YYYY-MM-DD format.")
        if not request.assignee_label.strip():
            errors.append("assignee_label is required.")
        if self._canonical_task_status(request.task_status) is None:
            errors.append("task_status must be Open, In Progress, Completed, or Cancelled.")
        return errors, context

    def _proposed_requisition(self, request: TalentRequisitionRequest, requisition_id: str) -> dict[str, str]:
        return {
            "requisition_id": requisition_id,
            "job_title": request.job_title.strip(),
            "position_id": (request.position_id or "").strip(),
            "department_id": request.department_id.strip(),
            "hiring_manager_worker_id": request.hiring_manager_worker_id.strip(),
            "recruiter_name": request.recruiter_name.strip(),
            "employment_type": request.employment_type.strip(),
            "target_start_date": request.target_start_date.strip(),
            "number_of_openings": str(self._parse_positive_int(request.number_of_openings) or request.number_of_openings).strip(),
            "salary_min": self._money(self._parse_non_negative_money(request.salary_min) or 0),
            "salary_max": self._money(self._parse_non_negative_money(request.salary_max) or 0),
            "work_arrangement": request.work_arrangement.strip(),
            "site_id": request.site_id.strip(),
            "job_description": request.job_description.strip(),
            "required_qualifications": request.required_qualifications.strip(),
            "preferred_qualifications": request.preferred_qualifications.strip(),
            "sourcing_channels": request.sourcing_channels.strip(),
            "priority": request.priority.strip(),
            "headcount_plan_reference": (request.headcount_plan_reference or "").strip(),
            "justification": request.justification.strip(),
            "status": self._canonical_requisition_status(request.status) or request.status.strip(),
        }

    def _proposed_candidate(self, request: TalentCandidateRequest, candidate_id: str) -> dict[str, str]:
        return {
            "candidate_id": candidate_id,
            "requisition_id": request.requisition_id.strip(),
            "first_name": request.first_name.strip(),
            "last_name": request.last_name.strip(),
            "email": request.email.strip().lower(),
            "phone": request.phone.strip(),
            "source": request.source.strip(),
            "resume_ref": (request.resume_ref or "").strip(),
            "linkedin_url": (request.linkedin_url or "").strip(),
            "current_employer": (request.current_employer or "").strip(),
            "current_title": (request.current_title or "").strip(),
            "expected_salary": self._money(self._parse_non_negative_money(request.expected_salary) or 0) if request.expected_salary not in (None, "") else "",
            "candidate_stage": self._canonical_candidate_stage(request.candidate_stage) or request.candidate_stage.strip(),
            "status": self._canonical_candidate_status(request.status) or request.status.strip(),
            "notes": request.notes.strip(),
        }

    def _proposed_offer(self, request: TalentOfferRequest, offer_id: str) -> dict[str, str]:
        return {
            "offer_id": offer_id,
            "candidate_id": request.candidate_id.strip(),
            "requisition_id": request.requisition_id.strip(),
            "offer_salary": self._money(self._parse_non_negative_money(request.offer_salary) or 0),
            "compensation_type": request.compensation_type.strip(),
            "signing_bonus": self._money(self._parse_non_negative_money(request.signing_bonus) or 0),
            "start_date": request.start_date.strip(),
            "offer_expiration_date": request.offer_expiration_date.strip(),
            "benefits_start_date": request.benefits_start_date.strip(),
            "offer_letter_template": request.offer_letter_template.strip(),
            "custom_offer_message": request.custom_offer_message.strip(),
            "offer_status": self._canonical_offer_status(request.offer_status) or request.offer_status.strip(),
        }

    def _proposed_onboarding_task(self, request: OnboardingTaskRequest, task_id: str) -> dict[str, str]:
        return {
            "task_id": task_id,
            "worker_id": (request.worker_id or "").strip(),
            "candidate_id": (request.candidate_id or "").strip(),
            "offer_id": (request.offer_id or "").strip(),
            "task_category": self._canonical_task_category(request.task_category) or request.task_category.strip(),
            "task_name": request.task_name.strip(),
            "assignee_label": request.assignee_label.strip(),
            "due_date": request.due_date.strip(),
            "task_status": self._canonical_task_status(request.task_status) or request.task_status.strip(),
            "notes": request.notes.strip(),
            "completion_notes": "",
            "completed_at": "",
        }

    def _decide_offer(
        self,
        offer_id: str,
        request: TalentOfferDecisionRequest,
        *,
        accepted: bool,
    ) -> TalentOfferDecisionResult:
        offer = self.repository.find_talent_offer(offer_id)
        if offer is None:
            return self._offer_decision_blocked(offer_id, "Offer was not found.", accepted=accepted)
        candidate = self.repository.find_talent_candidate(offer.get("candidate_id", ""))
        errors: list[str] = []
        if self._canonical_offer_status(offer.get("offer_status")) in {"Accepted", "Declined", "Expired"}:
            errors.append("Only Draft or Extended offers can be decided.")
        if candidate is None:
            errors.append("Offer candidate was not found.")
        if errors:
            return self._offer_decision_blocked(offer_id, errors, accepted=accepted, offer=offer)

        timestamp = self._now_utc_iso()
        action = "accept" if accepted else "decline"
        operation_type = "talent_offer_accepted" if accepted else "talent_offer_declined"
        audit_event_type = "OFFER_ACCEPTED" if accepted else "OFFER_DECLINED"
        operation_id = f"talent_offer_{action}_{offer_id}_{self._compact_timestamp(timestamp)}"
        previous_offer = dict(offer)
        previous_candidate = dict(candidate or {})
        updated_offer = self._with_update_metadata(
            {
                **offer,
                "offer_status": "Accepted" if accepted else "Declined",
                "decision_notes": request.decision_notes.strip(),
                "decision_date": timestamp[:10],
            },
            operation_id=operation_id,
            timestamp=timestamp,
        )
        offer_rows = self.repository.read_rows("talent_offers")
        self._replace_row(offer_rows, "offer_id", offer_id, updated_offer)
        self.repository.write_rows("talent_offers", offer_rows)

        updated_candidate = None
        if candidate is not None:
            next_candidate = dict(candidate)
            if accepted:
                next_candidate.update({"candidate_stage": "Hired", "status": "Hired"})
            elif request.close_candidate:
                next_candidate.update({"candidate_stage": "Rejected", "status": "Rejected"})
            else:
                next_candidate.update({"candidate_stage": "Interviewing", "status": "Active"})
            updated_candidate = self._with_update_metadata(
                {**next_candidate, "offer_decision_notes": request.decision_notes.strip()},
                operation_id=operation_id,
                timestamp=timestamp,
            )
            candidate_rows = self.repository.read_rows("talent_candidates")
            self._replace_row(candidate_rows, "candidate_id", candidate.get("candidate_id", ""), updated_candidate)
            self.repository.write_rows("talent_candidates", candidate_rows)

        offer_ref = AffectedEntityRef("talent_offer", offer_id, "talent_offers")
        candidate_ref = AffectedEntityRef("talent_candidate", offer.get("candidate_id", ""), "talent_candidates")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type=operation_type,
            audit_event_type=audit_event_type,
            request=request,
            effective_date=timestamp[:10],
            affected_entities=(offer_ref, candidate_ref),
            before_refs=(offer_ref, candidate_ref),
            after_refs=(offer_ref, candidate_ref),
            timestamp=timestamp,
            metadata={
                "offer_id": offer_id,
                "candidate_id": offer.get("candidate_id", ""),
                "next_action": "start_staffing_workflow" if accepted else "",
                "validation_status": "not_run",
            },
        )
        self._mark_workflow_freshness(operation_id, timestamp, operation_type, ["talent_offers", "talent_candidates"])
        return TalentOfferDecisionResult(
            operation_id=operation_id,
            status="completed",
            affected_entities=(offer_ref, candidate_ref),
            before_refs=(offer_ref, candidate_ref),
            after_refs=(offer_ref, candidate_ref),
            audit_ref=audit_ref,
            metadata={
                "operation_type": operation_type,
                "blocking_errors": [],
                "offer_id": offer_id,
                "updated_offer": updated_offer,
                "previous_offer": previous_offer,
                "updated_candidate": updated_candidate,
                "previous_candidate": previous_candidate,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": audit_event_type,
                "next_action": "start_staffing_workflow" if accepted else "",
                "validation_status": "not_run",
            },
        )

    def _update_candidate_for_offer(
        self,
        candidate: dict[str, str],
        operation_id: str,
        timestamp: str,
    ) -> dict[str, str]:
        updated = self._with_update_metadata(
            {**candidate, "candidate_stage": "Offer", "status": "Active"},
            operation_id=operation_id,
            timestamp=timestamp,
        )
        rows = self.repository.read_rows("talent_candidates")
        self._replace_row(rows, "candidate_id", candidate.get("candidate_id", ""), updated)
        self.repository.write_rows("talent_candidates", rows)
        return updated

    def _candidate_update_blocked(
        self,
        candidate_id: str,
        errors: str | list[str],
        operation_type: str,
        *,
        candidate: dict[str, str] | None = None,
    ) -> TalentCandidateStageResult:
        error_list = [errors] if isinstance(errors, str) else list(errors)
        ref = AffectedEntityRef("talent_candidate", candidate_id, "talent_candidates")
        return TalentCandidateStageResult(
            operation_id=f"{operation_type}_{candidate_id}",
            status="blocked",
            affected_entities=(ref,),
            before_refs=(ref,) if candidate else (),
            after_refs=(ref,),
            metadata={
                "operation_type": operation_type,
                "blocking_errors": error_list,
                "candidate_id": candidate_id,
                "current_candidate": candidate,
                "validation_status": "not_run",
            },
        )

    def _candidate_reject_blocked(
        self,
        candidate_id: str,
        errors: str | list[str],
        *,
        candidate: dict[str, str] | None = None,
    ) -> TalentCandidateRejectResult:
        error_list = [errors] if isinstance(errors, str) else list(errors)
        ref = AffectedEntityRef("talent_candidate", candidate_id, "talent_candidates")
        return TalentCandidateRejectResult(
            operation_id=f"talent_candidate_reject_{candidate_id}",
            status="blocked",
            affected_entities=(ref,),
            before_refs=(ref,) if candidate else (),
            after_refs=(ref,),
            metadata={
                "operation_type": "talent_candidate_rejected",
                "blocking_errors": error_list,
                "candidate_id": candidate_id,
                "current_candidate": candidate,
                "validation_status": "not_run",
            },
        )

    def _offer_decision_blocked(
        self,
        offer_id: str,
        errors: str | list[str],
        *,
        accepted: bool,
        offer: dict[str, str] | None = None,
    ) -> TalentOfferDecisionResult:
        error_list = [errors] if isinstance(errors, str) else list(errors)
        ref = AffectedEntityRef("talent_offer", offer_id, "talent_offers")
        return TalentOfferDecisionResult(
            operation_id=f"talent_offer_{'accept' if accepted else 'decline'}_{offer_id}",
            status="blocked",
            affected_entities=(ref,),
            before_refs=(ref,) if offer else (),
            after_refs=(ref,),
            metadata={
                "operation_type": "talent_offer_accepted" if accepted else "talent_offer_declined",
                "blocking_errors": error_list,
                "offer_id": offer_id,
                "current_offer": offer,
                "validation_status": "not_run",
            },
        )

    def _onboarding_update_blocked(
        self,
        task_id: str,
        errors: str | list[str],
        operation_type: str,
        *,
        task: dict[str, str] | None = None,
    ) -> OnboardingTaskResult:
        error_list = [errors] if isinstance(errors, str) else list(errors)
        ref = AffectedEntityRef("onboarding_task", task_id, "onboarding_tasks")
        return OnboardingTaskResult(
            operation_id=f"{operation_type}_{task_id}",
            status="blocked",
            affected_entities=(ref,),
            before_refs=(ref,) if task else (),
            after_refs=(ref,),
            metadata={
                "operation_type": operation_type,
                "blocking_errors": error_list,
                "task_id": task_id,
                "current_onboarding_task": task,
                "validation_status": "not_run",
            },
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
        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type=operation_type,
            status="completed",
            trigger=getattr(request, "trigger", "human_admin"),
            source=getattr(request, "operation_source", getattr(request, "source", "api")),
            occurred_at=timestamp,
            effective_date=effective_date,
            actor_label=getattr(request, "actor_label", None),
            request_id=getattr(request, "request_id", None),
            affected_entities=affected_entities,
            before_refs=before_refs,
            after_refs=after_refs,
            metadata={
                "audit_event_type": audit_event_type,
                **metadata,
            },
        )
        return audit_ref, self.repository.append_workforce_operation_audit(audit)

    def _mark_workflow_freshness(
        self,
        operation_id: str,
        timestamp: str,
        operation_type: str,
        table_names: list[str],
    ) -> None:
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
            "workflow": {
                "operation_type": operation_type,
                "operation_id": operation_id,
                "validation_status": "not_run",
            },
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
    def _replace_row(rows: list[dict[str, str]], id_field: str, id_value: str, replacement: dict[str, str]) -> bool:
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
    def _parse_positive_int(value: Any) -> int | None:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return None
        if parsed <= 0:
            return None
        return parsed

    @staticmethod
    def _money(value: float) -> str:
        return f"{value:.2f}"

    @staticmethod
    def _valid_email(value: str) -> bool:
        text = str(value or "").strip()
        return "@" in text and "." in text.rsplit("@", 1)[-1]

    @staticmethod
    def _compact_timestamp(timestamp: str) -> str:
        return "".join(character for character in timestamp if character.isdigit())[:14]

    @classmethod
    def _canonical_requisition_status(cls, value: str | None) -> str | None:
        return cls.REQUISITION_STATUSES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_candidate_stage(cls, value: str | None) -> str | None:
        return cls.CANDIDATE_STAGES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_candidate_status(cls, value: str | None) -> str | None:
        return cls.CANDIDATE_STATUSES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_offer_status(cls, value: str | None) -> str | None:
        return cls.OFFER_STATUSES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_task_category(cls, value: str | None) -> str | None:
        return cls.TASK_CATEGORIES.get(str(value or "").strip().lower())

    @classmethod
    def _canonical_task_status(cls, value: str | None) -> str | None:
        return cls.TASK_STATUSES.get(str(value or "").strip().lower())

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
