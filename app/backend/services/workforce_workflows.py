"""Workflow service scaffolding for worker and position operations."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from .models import (
    AffectedEntityRef,
    PositionStaffingPreview,
    PositionStaffingRequest,
    PositionStaffingResult,
    PtoAbsenceDecisionRequest,
    PtoAbsenceRequest,
    PtoAbsenceResult,
    WorkforceOperationAudit,
    WorkerTerminationPreview,
    WorkerTerminationRequest,
    WorkerTerminationResult,
    WorkerTransferPreview,
    WorkerTransferRequest,
    WorkerTransferResult,
)
from .workforce_repository import WorkforceCsvRepository


class WorkforceContextNotFoundError(ValueError):
    """Raised when a read-only workforce context lookup cannot find its root row."""


class WorkforceWorkflowService:
    """Shared facade for future human and simulator staffing workflows."""

    def __init__(self, repository: WorkforceCsvRepository | None = None) -> None:
        self.repository = repository or WorkforceCsvRepository()

    def get_lookups(self) -> dict[str, Any]:
        sites = [self._compact_site(row) for row in self.repository.read_rows("adp_sites")]
        departments = [self._compact_department(row) for row in self.repository.read_rows("adp_departments")]
        job_profiles = [self._compact_job_profile(row) for row in self.repository.read_rows("adp_job_profiles")]
        open_positions = [
            self._compact_position(row)
            for row in self.repository.read_rows("adp_positions")
            if row.get("position_status") == "open"
        ]
        return {
            "status": "ok" if sites or departments or job_profiles or open_positions else "no_data",
            "counts": {
                "sites": len(sites),
                "departments": len(departments),
                "job_profiles": len(job_profiles),
                "open_positions": len(open_positions),
            },
            "sites": sites,
            "departments": departments,
            "job_profiles": job_profiles,
            "open_positions": open_positions,
        }

    def list_open_positions(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        open_positions = [
            self._position_summary(row)
            for row in self.repository.read_rows("adp_positions")
            if row.get("position_status") == "open"
        ]
        return {
            "status": "ok" if open_positions else "no_data",
            "count": len(open_positions),
            "limit": limit,
            "offset": offset,
            "rows": open_positions[offset : offset + limit],
        }

    def get_position_context(self, position_id: str) -> dict[str, Any]:
        position = self.repository.find_position(position_id)
        if position is None:
            raise WorkforceContextNotFoundError(f"Position not found: {position_id}")
        return self._position_context(position)

    def get_worker_assignment_context(self, worker_id: str) -> dict[str, Any]:
        worker = self.repository.find_worker(worker_id)
        if worker is None:
            raise WorkforceContextNotFoundError(f"Worker not found: {worker_id}")

        warnings: list[str] = []
        current_assignment = self.repository.find_current_assignment_by_worker(worker_id)
        if current_assignment is None and worker.get("current_status") == "active":
            warnings.append("Active worker has no current assignment.")

        position = None
        department = None
        site = None
        job_profile = None
        if current_assignment is not None:
            position = self.repository.find_position(current_assignment.get("position_id", ""))
            if position is None:
                warnings.append("Current assignment references missing position.")
            department = self.repository.find_department(current_assignment.get("department_id", ""))
            if department is None:
                warnings.append("Current assignment references missing department.")
            site = self.repository.find_site(current_assignment.get("site_id", ""))
            if site is None:
                warnings.append("Current assignment references missing site.")
            job_profile = self.repository.find_job_profile(current_assignment.get("job_profile_id", ""))
            if job_profile is None:
                warnings.append("Current assignment references missing job profile.")

        return {
            "status": "ok",
            "worker": worker,
            "current_assignment": current_assignment,
            "position": position,
            "department": department,
            "site": site,
            "job_profile": job_profile,
            "warnings": warnings,
        }

    def preview_worker_transfer(self, request: WorkerTransferRequest) -> WorkerTransferPreview:
        worker = self.repository.find_worker(request.worker_id)
        if worker is None:
            raise WorkforceContextNotFoundError(f"Worker not found: {request.worker_id}")

        context = self.get_worker_assignment_context(request.worker_id)
        current_assignments = self._current_assignments_for_worker(request.worker_id)
        current_assignment = current_assignments[0] if current_assignments else None
        current_position = context["position"]
        current_job_profile = context["job_profile"]
        target_department = self.repository.find_department(request.target_department_id)
        target_position = (
            self.repository.find_position(request.target_position_id)
            if request.target_position_id
            else None
        )
        target_site = None
        if target_position is not None:
            target_site = self.repository.find_site(target_position.get("site_id", ""))
        elif target_department is not None:
            target_site = self.repository.find_site(target_department.get("site_id", ""))

        blocking_errors = self._worker_transfer_errors(
            request=request,
            worker=worker,
            current_assignments=current_assignments,
            current_assignment=current_assignment,
            current_position=current_position,
            current_job_profile=current_job_profile,
            target_department=target_department,
            target_position=target_position,
            target_site=target_site,
        )
        warnings = list(context["warnings"])
        effective_date = request.effective_date.strip()
        assignment_id = self.repository.generate_next_assignment_id()
        transfer_event_id = self.repository.generate_next_transfer_event_id()
        proposed_position_id = (
            request.target_position_id
            if request.target_position_id
            else self.repository.generate_next_position_id()
        )
        target_company_id = self._resolved_company_id(target_department, target_position, current_assignment, current_position)
        target_site_id = (
            (target_position or {}).get("site_id")
            or (target_department or {}).get("site_id")
            or (current_assignment or {}).get("site_id", "")
        )
        target_job_profile_id = (
            (target_position or {}).get("job_profile_id")
            or (current_assignment or {}).get("job_profile_id")
            or (current_position or {}).get("job_profile_id", "")
        )
        proposed_current_assignment = self._proposed_closed_assignment(
            current_assignment,
            effective_date=effective_date,
            end_date=self._day_before_iso(effective_date),
        )
        proposed_current_position = self._proposed_open_position(current_position, effective_date=effective_date)
        proposed_position = self._proposed_transfer_position(
            request=request,
            target_position=target_position,
            position_id=proposed_position_id,
            target_company_id=target_company_id,
            target_site_id=target_site_id,
            target_job_profile_id=target_job_profile_id,
            effective_date=effective_date,
        )
        proposed_assignment = {
            "assignment_id": assignment_id,
            "worker_id": request.worker_id,
            "company_id": target_company_id,
            "site_id": target_site_id,
            "department_id": request.target_department_id,
            "position_id": proposed_position_id,
            "job_profile_id": target_job_profile_id,
            "assignment_status": "active",
            "effective_start_date": effective_date,
            "effective_end_date": "",
            "is_current": "true",
            "fte": (current_assignment or {}).get("fte") or (current_position or {}).get("planned_fte") or "1.00",
        }
        proposed_transfer_event = {
            "transfer_event_id": transfer_event_id,
            "worker_id": request.worker_id,
            "event_date": effective_date,
            "from_site_id": (current_assignment or {}).get("site_id", ""),
            "from_department_id": (current_assignment or {}).get("department_id", ""),
            "to_site_id": target_site_id,
            "to_department_id": request.target_department_id,
            "reason": request.transfer_reason.strip(),
        }

        worker_ref = AffectedEntityRef("worker", request.worker_id, "adp_workers")
        current_assignment_ref = self._optional_ref(
            current_assignment,
            entity_type="worker_assignment",
            field_name="assignment_id",
            table_name="adp_worker_assignments",
        )
        current_position_ref = self._optional_ref(
            current_position,
            entity_type="position",
            field_name="position_id",
            table_name="adp_positions",
        )
        proposed_position_ref = AffectedEntityRef("position", proposed_position_id, "adp_positions")
        proposed_assignment_ref = AffectedEntityRef("worker_assignment", assignment_id, "adp_worker_assignments")
        transfer_event_ref = AffectedEntityRef("transfer_event", transfer_event_id, "adp_transfer_events")
        before_refs = tuple(ref for ref in (worker_ref, current_assignment_ref, current_position_ref) if ref is not None)
        after_refs = tuple(
            ref
            for ref in (
                worker_ref,
                current_assignment_ref,
                current_position_ref,
                proposed_position_ref,
                proposed_assignment_ref,
                transfer_event_ref,
            )
            if ref is not None
        )

        return WorkerTransferPreview(
            operation_id=f"preview-worker-transfer-{request.worker_id}-{proposed_position_id}-{assignment_id}",
            status="blocked" if blocking_errors else "ok",
            request=request,
            warnings=tuple(warnings),
            affected_entities=after_refs,
            before_refs=before_refs,
            after_refs=after_refs,
            metadata={
                "operation_type": "worker_transfer",
                "can_commit": not blocking_errors,
                "blocking_errors": blocking_errors,
                "worker_context": context,
                "target_context": {
                    "target_department": target_department,
                    "target_site": target_site,
                    "target_position": target_position,
                    "create_position": request.create_position,
                },
                "proposed_current_assignment": proposed_current_assignment,
                "proposed_current_position": proposed_current_position,
                "proposed_position": proposed_position,
                "proposed_assignment": proposed_assignment,
                "proposed_transfer_event": proposed_transfer_event,
            },
        )

    def preview_worker_termination(self, request: WorkerTerminationRequest) -> WorkerTerminationPreview:
        worker = self.repository.find_worker(request.worker_id)
        if worker is None:
            raise WorkforceContextNotFoundError(f"Worker not found: {request.worker_id}")

        context = self.get_worker_assignment_context(request.worker_id)
        current_assignments = self._current_assignments_for_worker(request.worker_id)
        current_assignment = current_assignments[0] if current_assignments else None
        current_position = context["position"]
        manager_relationships = self._current_manager_relationships(request.worker_id)
        blocking_errors = self._worker_termination_errors(
            request=request,
            worker=worker,
            current_assignments=current_assignments,
            current_assignment=current_assignment,
            current_position=current_position,
        )
        warnings = list(context["warnings"])
        if manager_relationships:
            warnings.append("Current manager relationship will be closed on commit.")

        effective_date = request.effective_date.strip()
        termination_event_id = self.repository.generate_next_termination_event_id()
        status_history_id = self.repository.generate_next_employment_status_history_id()
        proposed_worker = dict(worker)
        proposed_worker["current_status"] = "terminated"
        proposed_worker["termination_date"] = effective_date
        proposed_assignment = self._proposed_closed_assignment(
            current_assignment,
            effective_date=effective_date,
            end_date=effective_date,
        )
        proposed_position = self._proposed_open_position(current_position, effective_date=effective_date)
        proposed_status_history = {
            "employment_status_history_id": status_history_id,
            "worker_id": request.worker_id,
            "employment_status": "terminated",
            "status_reason": request.termination_reason.strip(),
            "effective_start_date": effective_date,
            "effective_end_date": "",
            "is_current": "true",
        }
        proposed_termination_event = {
            "termination_event_id": termination_event_id,
            "worker_id": request.worker_id,
            "event_date": effective_date,
            "last_day_worked": request.last_day_worked.strip(),
            "termination_type": request.termination_type.strip(),
            "termination_reason": request.termination_reason.strip(),
            "eligible_for_rehire": str(request.eligible_for_rehire).lower(),
        }
        proposed_manager_relationships = [
            self._proposed_closed_manager_relationship(row, effective_date=effective_date)
            for row in manager_relationships
        ]

        worker_ref = AffectedEntityRef("worker", request.worker_id, "adp_workers")
        current_assignment_ref = self._optional_ref(
            current_assignment,
            entity_type="worker_assignment",
            field_name="assignment_id",
            table_name="adp_worker_assignments",
        )
        current_position_ref = self._optional_ref(
            current_position,
            entity_type="position",
            field_name="position_id",
            table_name="adp_positions",
        )
        status_history_ref = AffectedEntityRef(
            "employment_status_history",
            status_history_id,
            "adp_employment_status_history",
        )
        termination_event_ref = AffectedEntityRef(
            "termination_event",
            termination_event_id,
            "adp_termination_events",
        )
        manager_refs = tuple(
            AffectedEntityRef(
                "manager_relationship",
                row.get("manager_relationship_id", ""),
                "adp_managers",
            )
            for row in manager_relationships
            if row.get("manager_relationship_id")
        )
        before_refs = tuple(ref for ref in (worker_ref, current_assignment_ref, current_position_ref, *manager_refs) if ref)
        after_refs = tuple(
            ref
            for ref in (
                worker_ref,
                current_assignment_ref,
                current_position_ref,
                *manager_refs,
                status_history_ref,
                termination_event_ref,
            )
            if ref
        )

        return WorkerTerminationPreview(
            operation_id=f"preview-worker-termination-{request.worker_id}-{termination_event_id}",
            status="blocked" if blocking_errors else "ok",
            request=request,
            warnings=tuple(warnings),
            affected_entities=after_refs,
            before_refs=before_refs,
            after_refs=after_refs,
            metadata={
                "operation_type": "worker_termination",
                "can_commit": not blocking_errors,
                "blocking_errors": blocking_errors,
                "worker_context": context,
                "proposed_worker": proposed_worker,
                "proposed_assignment": proposed_assignment,
                "proposed_position": proposed_position,
                "proposed_employment_status_history": proposed_status_history,
                "proposed_termination_event": proposed_termination_event,
                "proposed_manager_relationships": proposed_manager_relationships,
            },
        )

    def preview_position_staffing(self, request: PositionStaffingRequest) -> PositionStaffingPreview:
        position = self.repository.find_position(request.position_id)
        if position is None:
            raise WorkforceContextNotFoundError(f"Position not found: {request.position_id}")

        context = self._position_context(position)
        blocking_errors = self._position_staffing_errors(request, context)
        warnings = self._position_staffing_warnings(context)
        worker_id = self.repository.generate_next_worker_id()
        employee_number = self.repository.generate_next_employee_number()
        assignment_id = self.repository.generate_next_assignment_id()
        proposed_worker = self._proposed_worker(request, worker_id, employee_number)
        proposed_assignment = self._proposed_assignment(request, position, worker_id, assignment_id)
        position_ref = AffectedEntityRef("position", request.position_id, "adp_positions")
        worker_ref = AffectedEntityRef("worker", worker_id, "adp_workers")
        assignment_ref = AffectedEntityRef("worker_assignment", assignment_id, "adp_worker_assignments")
        status = "blocked" if blocking_errors else "ok"

        return PositionStaffingPreview(
            operation_id=f"preview-position-staffing-{request.position_id}-{worker_id}-{assignment_id}",
            status=status,
            request=request,
            warnings=tuple(warnings),
            affected_entities=(position_ref, worker_ref, assignment_ref),
            before_refs=(position_ref,),
            after_refs=(position_ref, worker_ref, assignment_ref),
            metadata={
                "operation_type": "position_staffing",
                "can_commit": not blocking_errors,
                "blocking_errors": blocking_errors,
                "proposed_worker": proposed_worker,
                "proposed_assignment": proposed_assignment,
                "position_context": context,
            },
        )

    def commit_position_staffing(self, request: PositionStaffingRequest) -> PositionStaffingResult:
        preview = self.preview_position_staffing(request)
        blocking_errors = list(preview.metadata.get("blocking_errors", []))
        if blocking_errors:
            return PositionStaffingResult(
                operation_id=self._commit_operation_id(preview),
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.before_refs,
                before_refs=preview.before_refs,
                after_refs=(),
                metadata={
                    "operation_type": "position_staffing",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "position_id": request.position_id,
                    "validation_status": "not_run",
                    "preview": preview.metadata,
                },
            )

        operation_id = self._commit_operation_id(preview)
        timestamp = self._now_utc_iso()
        proposed_worker = dict(preview.metadata["proposed_worker"])
        proposed_assignment = dict(preview.metadata["proposed_assignment"])
        worker_row = self._with_source_metadata(
            proposed_worker,
            source_record_id=proposed_worker["worker_id"],
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        assignment_row = self._with_source_metadata(
            proposed_assignment,
            source_record_id=proposed_assignment["assignment_id"],
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )

        positions = self.repository.read_rows("adp_positions")
        position_updated = False
        for position in positions:
            if position.get("position_id") == request.position_id:
                position["position_status"] = "filled"
                if "opened_date" in position:
                    position["opened_date"] = ""
                if "worker_id" in position:
                    position["worker_id"] = proposed_worker["worker_id"]
                self._touch_row(position, operation_id, timestamp)
                position_updated = True
                break
        if not position_updated:
            raise WorkforceContextNotFoundError(f"Position not found: {request.position_id}")

        workers = self.repository.read_rows("adp_workers")
        assignments = self.repository.read_rows("adp_worker_assignments")
        workers.append(worker_row)
        assignments.append(assignment_row)

        self.repository.write_rows("adp_workers", workers)
        self.repository.write_rows("adp_worker_assignments", assignments)
        self.repository.write_rows("adp_positions", positions)

        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="position_staffing",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.effective_date,
            actor_label=request.actor_label,
            request_id=request.request_id,
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={
                "worker_id": proposed_worker["worker_id"],
                "assignment_id": proposed_assignment["assignment_id"],
                "position_id": request.position_id,
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(operation_id, timestamp)

        return PositionStaffingResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "position_staffing",
                "can_commit": False,
                "blocking_errors": [],
                "worker_id": proposed_worker["worker_id"],
                "assignment_id": proposed_assignment["assignment_id"],
                "position_id": request.position_id,
                "created_worker": worker_row,
                "created_assignment": assignment_row,
                "audit_metadata_path": str(audit_path),
                "validation_status": "not_run",
                "preview": preview.metadata,
            },
        )

    def commit_worker_transfer(self, request: WorkerTransferRequest) -> WorkerTransferResult:
        preview = self.preview_worker_transfer(request)
        blocking_errors = list(preview.metadata.get("blocking_errors", []))
        operation_id = self._worker_transfer_operation_id(preview)
        if blocking_errors:
            return WorkerTransferResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.before_refs,
                before_refs=preview.before_refs,
                after_refs=(),
                metadata={
                    "operation_type": "worker_transfer",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "worker_id": request.worker_id,
                    "validation_status": "not_run",
                    "preview": preview.metadata,
                },
            )

        timestamp = self._now_utc_iso()
        proposed_current_assignment = self._with_update_metadata(
            dict(preview.metadata["proposed_current_assignment"]),
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="inactive",
        )
        proposed_current_position = self._with_update_metadata(
            dict(preview.metadata["proposed_current_position"]),
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        proposed_position = dict(preview.metadata["proposed_position"])
        proposed_assignment = dict(preview.metadata["proposed_assignment"])
        proposed_transfer_event = dict(preview.metadata["proposed_transfer_event"])
        position_row = self._with_source_metadata(
            proposed_position,
            source_record_id=proposed_position["position_id"],
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        assignment_row = self._with_source_metadata(
            proposed_assignment,
            source_record_id=proposed_assignment["assignment_id"],
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        transfer_event_row = self._with_source_metadata(
            proposed_transfer_event,
            source_record_id=proposed_transfer_event["transfer_event_id"],
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )

        assignments = self.repository.read_rows("adp_worker_assignments")
        positions = self.repository.read_rows("adp_positions")
        transfer_events = self.repository.read_rows("adp_transfer_events")
        if not self._replace_row(
            assignments,
            "assignment_id",
            proposed_current_assignment["assignment_id"],
            proposed_current_assignment,
        ):
            raise WorkforceContextNotFoundError(
                f"Current assignment not found: {proposed_current_assignment['assignment_id']}"
            )
        if not self._replace_row(
            positions,
            "position_id",
            proposed_current_position["position_id"],
            proposed_current_position,
        ):
            raise WorkforceContextNotFoundError(
                f"Current position not found: {proposed_current_position['position_id']}"
            )
        if request.target_position_id:
            if not self._replace_row(positions, "position_id", request.target_position_id, position_row):
                raise WorkforceContextNotFoundError(f"Target position not found: {request.target_position_id}")
        else:
            positions.append(position_row)
        assignments.append(assignment_row)
        transfer_events.append(transfer_event_row)

        self.repository.write_rows("adp_worker_assignments", assignments)
        self.repository.write_rows("adp_positions", positions)
        self.repository.write_rows("adp_transfer_events", transfer_events)

        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="worker_transfer",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.effective_date,
            actor_label=request.actor_label,
            request_id=request.request_id,
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={
                "worker_id": request.worker_id,
                "from_assignment_id": proposed_current_assignment["assignment_id"],
                "assignment_id": proposed_assignment["assignment_id"],
                "position_id": proposed_position["position_id"],
                "transfer_event_id": proposed_transfer_event["transfer_event_id"],
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            operation_type="worker_transfer",
            table_names=[
                "adp_worker_assignments",
                "adp_positions",
                "adp_transfer_events",
            ],
        )

        return WorkerTransferResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "worker_transfer",
                "can_commit": False,
                "blocking_errors": [],
                "worker_id": request.worker_id,
                "from_assignment_id": proposed_current_assignment["assignment_id"],
                "assignment_id": proposed_assignment["assignment_id"],
                "position_id": proposed_position["position_id"],
                "transfer_event_id": proposed_transfer_event["transfer_event_id"],
                "updated_current_assignment": proposed_current_assignment,
                "updated_current_position": proposed_current_position,
                "created_or_updated_position": position_row,
                "created_assignment": assignment_row,
                "created_transfer_event": transfer_event_row,
                "audit_metadata_path": str(audit_path),
                "validation_status": "not_run",
                "preview": preview.metadata,
            },
        )

    def commit_worker_termination(self, request: WorkerTerminationRequest) -> WorkerTerminationResult:
        preview = self.preview_worker_termination(request)
        blocking_errors = list(preview.metadata.get("blocking_errors", []))
        operation_id = self._worker_termination_operation_id(preview)
        if blocking_errors:
            return WorkerTerminationResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.before_refs,
                before_refs=preview.before_refs,
                after_refs=(),
                metadata={
                    "operation_type": "worker_termination",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "worker_id": request.worker_id,
                    "validation_status": "not_run",
                    "preview": preview.metadata,
                },
            )

        timestamp = self._now_utc_iso()
        proposed_worker = self._with_update_metadata(
            dict(preview.metadata["proposed_worker"]),
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="inactive",
        )
        proposed_assignment = self._with_update_metadata(
            dict(preview.metadata["proposed_assignment"]),
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="inactive",
        )
        proposed_position = self._with_update_metadata(
            dict(preview.metadata["proposed_position"]),
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        proposed_status_history = dict(preview.metadata["proposed_employment_status_history"])
        proposed_termination_event = dict(preview.metadata["proposed_termination_event"])
        status_history_row = self._with_source_metadata(
            proposed_status_history,
            source_record_id=proposed_status_history["employment_status_history_id"],
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="inactive",
        )
        termination_event_row = self._with_source_metadata(
            proposed_termination_event,
            source_record_id=proposed_termination_event["termination_event_id"],
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="inactive",
        )
        proposed_manager_relationships = [
            self._with_update_metadata(
                dict(row),
                operation_id=operation_id,
                timestamp=timestamp,
                record_status="inactive",
            )
            for row in preview.metadata.get("proposed_manager_relationships", [])
        ]

        workers = self.repository.read_rows("adp_workers")
        assignments = self.repository.read_rows("adp_worker_assignments")
        positions = self.repository.read_rows("adp_positions")
        managers = self.repository.read_rows("adp_managers")
        status_history = self.repository.read_rows("adp_employment_status_history")
        termination_events = self.repository.read_rows("adp_termination_events")
        if not self._replace_row(workers, "worker_id", request.worker_id, proposed_worker):
            raise WorkforceContextNotFoundError(f"Worker not found: {request.worker_id}")
        if not self._replace_row(assignments, "assignment_id", proposed_assignment["assignment_id"], proposed_assignment):
            raise WorkforceContextNotFoundError(f"Current assignment not found: {proposed_assignment['assignment_id']}")
        if not self._replace_row(positions, "position_id", proposed_position["position_id"], proposed_position):
            raise WorkforceContextNotFoundError(f"Current position not found: {proposed_position['position_id']}")
        for manager_row in proposed_manager_relationships:
            if not self._replace_row(
                managers,
                "manager_relationship_id",
                manager_row["manager_relationship_id"],
                manager_row,
            ):
                raise WorkforceContextNotFoundError(
                    f"Manager relationship not found: {manager_row['manager_relationship_id']}"
                )
        status_history.append(status_history_row)
        termination_events.append(termination_event_row)

        self.repository.write_rows("adp_workers", workers)
        self.repository.write_rows("adp_worker_assignments", assignments)
        self.repository.write_rows("adp_positions", positions)
        if proposed_manager_relationships:
            self.repository.write_rows("adp_managers", managers)
        self.repository.write_rows("adp_employment_status_history", status_history)
        self.repository.write_rows("adp_termination_events", termination_events)

        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="worker_termination",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.effective_date,
            actor_label=request.actor_label,
            request_id=request.request_id,
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={
                "worker_id": request.worker_id,
                "assignment_id": proposed_assignment["assignment_id"],
                "position_id": proposed_position["position_id"],
                "employment_status_history_id": proposed_status_history["employment_status_history_id"],
                "termination_event_id": proposed_termination_event["termination_event_id"],
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            operation_type="worker_termination",
            table_names=[
                "adp_workers",
                "adp_worker_assignments",
                "adp_positions",
                "adp_managers",
                "adp_employment_status_history",
                "adp_termination_events",
            ],
        )

        return WorkerTerminationResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "worker_termination",
                "can_commit": False,
                "blocking_errors": [],
                "worker_id": request.worker_id,
                "assignment_id": proposed_assignment["assignment_id"],
                "position_id": proposed_position["position_id"],
                "employment_status_history_id": proposed_status_history["employment_status_history_id"],
                "termination_event_id": proposed_termination_event["termination_event_id"],
                "updated_worker": proposed_worker,
                "updated_assignment": proposed_assignment,
                "updated_position": proposed_position,
                "updated_manager_relationships": proposed_manager_relationships,
                "created_employment_status_history": status_history_row,
                "created_termination_event": termination_event_row,
                "audit_metadata_path": str(audit_path),
                "validation_status": "not_run",
                "preview": preview.metadata,
            },
        )

    def commit_pto_absence_request(self, request: PtoAbsenceRequest) -> PtoAbsenceResult:
        worker = self.repository.find_worker(request.worker_id)
        if worker is None:
            raise WorkforceContextNotFoundError(f"Worker not found: {request.worker_id}")

        absence_request_id = self.repository.generate_next_absence_request_id()
        request_date = (request.request_date or self._today_utc_iso()).strip()
        blocking_errors = self._pto_absence_request_errors(request, worker=worker, request_date=request_date)
        operation_id = f"pto_absence_request_{absence_request_id}"
        absence_ref = AffectedEntityRef("absence_request", absence_request_id, "adp_absence_requests")
        worker_ref = AffectedEntityRef("worker", request.worker_id, "adp_workers")
        warnings = ("PTO balance is not changed until a pending PTO request is approved.",)
        if blocking_errors:
            return PtoAbsenceResult(
                operation_id=operation_id,
                status="blocked",
                warnings=warnings,
                affected_entities=(worker_ref, absence_ref),
                before_refs=(worker_ref,),
                after_refs=(worker_ref, absence_ref),
                metadata={
                    "operation_type": "pto_absence_request",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "pto_balance_updated": False,
                    "validation_status": "not_run",
                },
            )

        timestamp = self._now_utc_iso()
        row = self._with_source_metadata(
            {
                "absence_request_id": absence_request_id,
                "worker_id": request.worker_id.strip(),
                "absence_type": request.absence_type.strip(),
                "request_date": request_date,
                "absence_start_date": request.absence_start_date.strip(),
                "absence_end_date": request.absence_end_date.strip(),
                "hours_requested": self._hours(self._float_value(request.hours_requested)),
                "approval_status": "pending",
            },
            source_record_id=absence_request_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("adp_absence_requests", [row])
        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="pto_absence_request",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.absence_start_date,
            actor_label=request.actor_label,
            request_id=request.request_id,
            warnings=warnings,
            affected_entities=(worker_ref, absence_ref),
            before_refs=(worker_ref,),
            after_refs=(worker_ref, absence_ref),
            metadata={
                "worker_id": request.worker_id,
                "absence_request_id": absence_request_id,
                "absence_type": request.absence_type,
                "reason_notes": request.reason_notes,
                "pto_balance_updated": False,
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            operation_type="pto_absence_request",
            table_names=["adp_absence_requests"],
        )
        return PtoAbsenceResult(
            operation_id=operation_id,
            status="completed",
            warnings=warnings,
            affected_entities=(worker_ref, absence_ref),
            before_refs=(worker_ref,),
            after_refs=(worker_ref, absence_ref),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "pto_absence_request",
                "can_commit": False,
                "blocking_errors": [],
                "created_absence_request": row,
                "absence_request_id": absence_request_id,
                "audit_metadata_path": str(audit_path),
                "pto_balance_updated": False,
                "validation_status": "not_run",
            },
        )

    def commit_pto_absence_decision(self, request: PtoAbsenceDecisionRequest) -> PtoAbsenceResult:
        absence_request = self.repository.find_absence_request(request.absence_request_id)
        if absence_request is None:
            raise WorkforceContextNotFoundError(f"Absence request not found: {request.absence_request_id}")
        worker = self.repository.find_worker(absence_request.get("worker_id", ""))
        if worker is None:
            raise WorkforceContextNotFoundError(f"Worker not found: {absence_request.get('worker_id', '')}")

        decision = request.decision.strip().lower()
        pto_balance = self.repository.find_pto_balance_by_worker(absence_request.get("worker_id", ""))
        blocking_errors = self._pto_absence_decision_errors(request, absence_request, pto_balance)
        operation_id = f"pto_absence_decision_{request.absence_request_id}_{decision}"
        absence_ref = AffectedEntityRef("absence_request", request.absence_request_id, "adp_absence_requests")
        worker_ref = AffectedEntityRef("worker", absence_request.get("worker_id", ""), "adp_workers")
        pto_ref = self._optional_ref(
            pto_balance,
            entity_type="pto_balance",
            field_name="pto_balance_id",
            table_name="adp_pto_balances",
        )
        affected_refs = tuple(ref for ref in (worker_ref, absence_ref, pto_ref) if ref is not None)
        if blocking_errors:
            return PtoAbsenceResult(
                operation_id=operation_id,
                status="blocked",
                affected_entities=affected_refs,
                before_refs=affected_refs,
                after_refs=affected_refs,
                metadata={
                    "operation_type": "pto_absence_decision",
                    "can_commit": False,
                    "blocking_errors": blocking_errors,
                    "pto_balance_updated": False,
                    "validation_status": "not_run",
                },
            )

        timestamp = self._now_utc_iso()
        updated_absence = self._with_update_metadata(
            {
                **absence_request,
                "approval_status": decision,
            },
            operation_id=operation_id,
            timestamp=timestamp,
        )
        absence_rows = self.repository.read_rows("adp_absence_requests")
        self._replace_row(absence_rows, "absence_request_id", request.absence_request_id, updated_absence)

        updated_pto_balance = None
        pto_balance_updated = False
        if decision == "approved" and absence_request.get("absence_type") == "pto" and pto_balance is not None:
            hours_requested = self._float_value(absence_request.get("hours_requested"))
            used = self._float_value(pto_balance.get("hours_used_ytd")) + hours_requested
            ending = (
                self._float_value(pto_balance.get("hours_accrued_ytd"))
                - used
                + self._float_value(pto_balance.get("hours_adjusted_ytd"))
            )
            updated_pto_balance = self._with_update_metadata(
                {
                    **pto_balance,
                    "hours_used_ytd": self._hours(used),
                    "ending_balance_hours": self._hours(ending),
                    "balance_as_of_date": request.decision_date.strip(),
                },
                operation_id=operation_id,
                timestamp=timestamp,
            )
            pto_rows = self.repository.read_rows("adp_pto_balances")
            self._replace_row(pto_rows, "pto_balance_id", pto_balance["pto_balance_id"], updated_pto_balance)
            self.repository.write_rows("adp_pto_balances", pto_rows)
            pto_balance_updated = True

        self.repository.write_rows("adp_absence_requests", absence_rows)
        audit_ref = AffectedEntityRef(
            "workforce_operation",
            operation_id,
            "workforce_operations",
            domain="metadata",
        )
        warnings: tuple[str, ...] = ()
        if decision == "approved" and absence_request.get("absence_type") != "pto":
            warnings = ("PTO balance was not updated for non-PTO absence type.",)
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type="pto_absence_decision",
            status="completed",
            trigger=request.trigger,
            source=request.source,
            occurred_at=timestamp,
            effective_date=request.decision_date,
            actor_label=request.actor_label,
            request_id=request.request_id,
            warnings=warnings,
            affected_entities=affected_refs,
            before_refs=affected_refs,
            after_refs=affected_refs,
            metadata={
                "absence_request_id": request.absence_request_id,
                "worker_id": absence_request.get("worker_id"),
                "decision": decision,
                "decision_date": request.decision_date,
                "decision_notes": request.decision_notes,
                "pto_balance_updated": pto_balance_updated,
                "pto_balance_id": (pto_balance or {}).get("pto_balance_id"),
                "validation_status": "not_run",
            },
        )
        audit_path = self.repository.append_workforce_operation_audit(audit)
        table_names = ["adp_absence_requests"]
        if pto_balance_updated:
            table_names.append("adp_pto_balances")
        self._mark_workflow_freshness(
            operation_id,
            timestamp,
            operation_type="pto_absence_decision",
            table_names=table_names,
        )
        return PtoAbsenceResult(
            operation_id=operation_id,
            status="completed",
            warnings=warnings,
            affected_entities=affected_refs,
            before_refs=affected_refs,
            after_refs=affected_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "pto_absence_decision",
                "can_commit": False,
                "blocking_errors": [],
                "updated_absence_request": updated_absence,
                "updated_pto_balance": updated_pto_balance,
                "absence_request_id": request.absence_request_id,
                "decision": decision,
                "audit_metadata_path": str(audit_path),
                "pto_balance_updated": pto_balance_updated,
                "validation_status": "not_run",
            },
        )

    def _pto_absence_request_errors(
        self,
        request: PtoAbsenceRequest,
        *,
        worker: dict[str, str],
        request_date: str,
    ) -> list[str]:
        errors: list[str] = []
        if worker.get("current_status") != "active":
            errors.append(f"Worker status must be active; found {worker.get('current_status') or 'unknown'}.")
        if not request.absence_type.strip():
            errors.append("absence_type is required.")
        if not request.absence_start_date.strip():
            errors.append("absence_start_date is required.")
        start_date = self._parse_iso_date(request.absence_start_date)
        if request.absence_start_date.strip() and start_date is None:
            errors.append("absence_start_date must be an ISO date in YYYY-MM-DD format.")
        if not request.absence_end_date.strip():
            errors.append("absence_end_date is required.")
        end_date = self._parse_iso_date(request.absence_end_date)
        if request.absence_end_date.strip() and end_date is None:
            errors.append("absence_end_date must be an ISO date in YYYY-MM-DD format.")
        if start_date is not None and end_date is not None and end_date < start_date:
            errors.append("absence_end_date cannot be before absence_start_date.")
        if self._parse_iso_date(request_date) is None:
            errors.append("request_date must be an ISO date in YYYY-MM-DD format.")
        if self._float_value(request.hours_requested) <= 0:
            errors.append("hours_requested must be greater than 0.")
        return errors

    def _pto_absence_decision_errors(
        self,
        request: PtoAbsenceDecisionRequest,
        absence_request: dict[str, str],
        pto_balance: dict[str, str] | None,
    ) -> list[str]:
        errors: list[str] = []
        decision = request.decision.strip().lower()
        if decision not in {"approved", "denied"}:
            errors.append("decision must be approved or denied.")
        if absence_request.get("approval_status") != "pending":
            errors.append(
                f"Absence request status must be pending; found {absence_request.get('approval_status') or 'unknown'}."
            )
        if not request.decision_date.strip():
            errors.append("decision_date is required.")
        elif self._parse_iso_date(request.decision_date) is None:
            errors.append("decision_date must be an ISO date in YYYY-MM-DD format.")
        if decision == "approved" and absence_request.get("absence_type") == "pto":
            if pto_balance is None:
                errors.append("PTO approval requires an active PTO balance row for the worker.")
            else:
                ending = self._float_value(pto_balance.get("ending_balance_hours"))
                requested = self._float_value(absence_request.get("hours_requested"))
                if requested > ending and not self._is_true(pto_balance.get("allow_negative_flag")):
                    errors.append("PTO request exceeds available balance and negative balances are not allowed.")
        return errors

    def _worker_transfer_errors(
        self,
        *,
        request: WorkerTransferRequest,
        worker: dict[str, str],
        current_assignments: list[dict[str, str]],
        current_assignment: dict[str, str] | None,
        current_position: dict[str, str] | None,
        current_job_profile: dict[str, str] | None,
        target_department: dict[str, str] | None,
        target_position: dict[str, str] | None,
        target_site: dict[str, str] | None,
    ) -> list[str]:
        errors: list[str] = []
        if worker.get("current_status") != "active":
            errors.append(f"Worker status must be active; found {worker.get('current_status') or 'unknown'}.")
        if len(current_assignments) == 0:
            errors.append("Worker must have exactly one current assignment; found 0.")
        elif len(current_assignments) > 1:
            errors.append(f"Worker must have exactly one current assignment; found {len(current_assignments)}.")
        if target_department is None:
            errors.append("target_department_id was not found.")
        elif current_assignment is not None and target_department.get("department_id") == current_assignment.get("department_id"):
            errors.append("Target department must differ from current department.")
        if current_position is None:
            errors.append("Current assignment references missing position.")
        if current_job_profile is None:
            errors.append("Current assignment references missing job profile.")
        if not request.transfer_reason.strip():
            errors.append("transfer_reason is required.")
        if not request.effective_date.strip():
            errors.append("effective_date is required.")
        elif self._parse_iso_date(request.effective_date) is None:
            errors.append("effective_date must be an ISO date in YYYY-MM-DD format.")

        if request.target_position_id and request.create_position:
            errors.append("create_position cannot be true when target_position_id is provided.")
        if request.target_position_id:
            if target_position is None:
                errors.append("target_position_id was not found.")
            else:
                if target_position.get("position_status") != "open":
                    errors.append(
                        f"Target position status must be open; found {target_position.get('position_status') or 'unknown'}."
                    )
                if target_position.get("department_id") != request.target_department_id:
                    errors.append("Target position does not belong to target department.")
                if self.repository.find_current_assignment_by_position(request.target_position_id) is not None:
                    errors.append("Target position already has a current assignment.")
        elif not request.create_position:
            errors.append("target_position_id is required unless create_position is true.")

        if target_department is not None:
            target_site_id = (target_position or {}).get("site_id") or target_department.get("site_id", "")
            if not target_site_id:
                errors.append("Target site could not be resolved.")
            elif target_site is None:
                errors.append("Target department or position references missing site.")
        if not self._resolved_company_id(target_department, target_position, current_assignment, current_position):
            errors.append("Target company could not be resolved.")
        return errors

    def _worker_termination_errors(
        self,
        *,
        request: WorkerTerminationRequest,
        worker: dict[str, str],
        current_assignments: list[dict[str, str]],
        current_assignment: dict[str, str] | None,
        current_position: dict[str, str] | None,
    ) -> list[str]:
        errors: list[str] = []
        if worker.get("current_status") != "active":
            errors.append(f"Worker status must be active; found {worker.get('current_status') or 'unknown'}.")
        if len(current_assignments) == 0:
            errors.append("Worker has no current assignment.")
        elif len(current_assignments) > 1:
            errors.append(f"Worker has multiple current assignments; found {len(current_assignments)}.")
        if current_assignment is not None and current_position is None:
            errors.append("Current assignment references missing position.")
        if not request.effective_date.strip():
            errors.append("effective_date is required.")
        effective_date = self._parse_iso_date(request.effective_date)
        if request.effective_date.strip() and effective_date is None:
            errors.append("effective_date must be an ISO date in YYYY-MM-DD format.")
        if not request.last_day_worked.strip():
            errors.append("last_day_worked is required.")
        last_day_worked = self._parse_iso_date(request.last_day_worked)
        if request.last_day_worked.strip() and last_day_worked is None:
            errors.append("last_day_worked must be an ISO date in YYYY-MM-DD format.")
        if not request.termination_type.strip():
            errors.append("termination_type is required.")
        if not request.termination_reason.strip():
            errors.append("termination_reason is required.")

        hire_date = self._parse_iso_date(worker.get("hire_date", ""))
        if hire_date is not None and effective_date is not None and effective_date < hire_date:
            errors.append("effective_date cannot be before worker hire_date.")
        if hire_date is not None and last_day_worked is not None and last_day_worked < hire_date:
            errors.append("last_day_worked cannot be before worker hire_date.")
        return errors

    def _position_staffing_errors(self, request: PositionStaffingRequest, context: dict[str, Any]) -> list[str]:
        errors: list[str] = []
        position = context["position"]
        if position.get("position_status") != "open":
            errors.append(f"Position status must be open; found {position.get('position_status') or 'unknown'}.")
        if context["current_assignment"] is not None:
            errors.append("Position already has a current assignment.")
        if context["department"] is None:
            errors.append("Position references missing department.")
        if context["site"] is None:
            errors.append("Position references missing site.")
        if context["job_profile"] is None:
            errors.append("Position references missing job profile.")

        required_fields = [
            ("worker_display_name", request.worker_display_name),
            ("employee_type", request.employee_type),
            ("worker_type", request.worker_type),
            ("home_country", request.home_country),
            ("effective_date", request.effective_date),
        ]
        for field_name, value in required_fields:
            if not str(value or "").strip():
                errors.append(f"{field_name} is required.")

        if str(request.effective_date or "").strip():
            try:
                date.fromisoformat(request.effective_date)
            except ValueError:
                errors.append("effective_date must be an ISO date in YYYY-MM-DD format.")
        return errors

    @staticmethod
    def _position_staffing_warnings(context: dict[str, Any]) -> list[str]:
        warnings = [
            warning
            for warning in context["warnings"]
            if warning
            not in {
                "Position references missing department.",
                "Position references missing site.",
                "Position references missing job profile.",
                "Position already has a current assignment.",
            }
            and not warning.startswith("Position status is ")
        ]
        job_profile = context.get("job_profile") or {}
        if job_profile.get("controlled_role_flag") == "true":
            warnings.append("Controlled-role job profile may require training and compliance follow-up.")
        return warnings

    @staticmethod
    def _proposed_worker(
        request: PositionStaffingRequest,
        worker_id: str,
        employee_number: str,
    ) -> dict[str, str]:
        first_name, last_name = WorkforceWorkflowService._split_display_name(request.worker_display_name)
        return {
            "worker_id": worker_id,
            "employee_number": employee_number,
            "first_name": first_name,
            "last_name": last_name,
            "worker_display_name": request.worker_display_name.strip(),
            "worker_type": request.worker_type.strip(),
            "employee_type": request.employee_type.strip(),
            "hire_date": request.effective_date.strip(),
            "termination_date": "",
            "current_status": "active",
            "home_country": request.home_country.strip(),
        }

    @staticmethod
    def _proposed_assignment(
        request: PositionStaffingRequest,
        position: dict[str, str],
        worker_id: str,
        assignment_id: str,
    ) -> dict[str, str]:
        return {
            "assignment_id": assignment_id,
            "worker_id": worker_id,
            "company_id": position.get("company_id", ""),
            "site_id": position.get("site_id", ""),
            "department_id": position.get("department_id", ""),
            "position_id": position.get("position_id", request.position_id),
            "job_profile_id": position.get("job_profile_id", ""),
            "assignment_status": "active",
            "effective_start_date": request.effective_date.strip(),
            "effective_end_date": "",
            "is_current": "true",
            "fte": position.get("planned_fte") or "1.00",
        }

    @staticmethod
    def _split_display_name(value: str) -> tuple[str, str]:
        parts = str(value or "").strip().split()
        if not parts:
            return "", ""
        if len(parts) == 1:
            return parts[0], ""
        return parts[0], " ".join(parts[1:])

    @staticmethod
    def _commit_operation_id(preview: PositionStaffingPreview) -> str:
        worker = preview.metadata.get("proposed_worker") or {}
        assignment = preview.metadata.get("proposed_assignment") or {}
        return f"position_staffing_{preview.request.position_id}_{worker.get('worker_id')}_{assignment.get('assignment_id')}"

    @staticmethod
    def _worker_transfer_operation_id(preview: WorkerTransferPreview) -> str:
        assignment = preview.metadata.get("proposed_assignment") or {}
        position = preview.metadata.get("proposed_position") or {}
        transfer_event = preview.metadata.get("proposed_transfer_event") or {}
        return (
            f"worker_transfer_{preview.request.worker_id}_"
            f"{position.get('position_id')}_{assignment.get('assignment_id')}_{transfer_event.get('transfer_event_id')}"
        )

    @staticmethod
    def _worker_termination_operation_id(preview: WorkerTerminationPreview) -> str:
        termination_event = preview.metadata.get("proposed_termination_event") or {}
        return f"worker_termination_{preview.request.worker_id}_{termination_event.get('termination_event_id')}"

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    @staticmethod
    def _work_email(first_name: str, last_name: str, employee_number: str) -> str:
        first = first_name.strip().lower() or "worker"
        last = last_name.strip().lower() or employee_number.lower()
        return f"{first}.{last}.{employee_number.lower()}@example.local"

    @classmethod
    def _with_source_metadata(
        cls,
        row: dict[str, str],
        *,
        source_record_id: str,
        operation_id: str,
        timestamp: str,
        record_status: str,
    ) -> dict[str, str]:
        enriched = dict(row)
        if "work_email" not in enriched and {"first_name", "last_name", "employee_number"}.issubset(enriched):
            enriched["work_email"] = cls._work_email(
                enriched["first_name"],
                enriched["last_name"],
                enriched["employee_number"],
            )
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
    def _touch_row(row: dict[str, str], operation_id: str, timestamp: str) -> None:
        for field in ["updated_at", "source_updated_at", "extracted_at", "generated_at"]:
            if field in row:
                row[field] = timestamp
        for field in ["ingestion_batch_id", "extraction_batch_id"]:
            if field in row:
                row[field] = operation_id

    @classmethod
    def _with_update_metadata(
        cls,
        row: dict[str, str],
        *,
        operation_id: str,
        timestamp: str,
        record_status: str | None = None,
    ) -> dict[str, str]:
        updated = dict(row)
        cls._touch_row(updated, operation_id, timestamp)
        if record_status is not None and "record_status" in updated:
            updated["record_status"] = record_status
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

    def _mark_workflow_freshness(
        self,
        operation_id: str,
        timestamp: str,
        *,
        operation_type: str = "position_staffing",
        table_names: list[str] | None = None,
    ) -> None:
        inventory = self._target_inventory(table_names=table_names)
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

    def _target_inventory(self, *, table_names: list[str] | None = None) -> list[dict[str, Any]]:
        target_tables = table_names or [
            "adp_workers",
            "adp_worker_assignments",
            "adp_positions",
        ]
        return [
            {
                "source_system": "adp_like",
                "domain": "adp",
                "table_name": table_name,
                "row_count": len(self.repository.read_rows(table_name)),
            }
            for table_name in target_tables
        ]

    def _current_assignments_for_worker(self, worker_id: str) -> list[dict[str, str]]:
        return [
            row
            for row in self.repository.read_rows("adp_worker_assignments")
            if row.get("worker_id") == worker_id and self._is_true(row.get("is_current"))
        ]

    def _current_manager_relationships(self, worker_id: str) -> list[dict[str, str]]:
        return [
            row
            for row in self.repository.read_rows("adp_managers")
            if row.get("worker_id") == worker_id and self._is_true(row.get("is_current"))
        ]

    @staticmethod
    def _is_true(value: str | None) -> bool:
        return str(value or "").strip().lower() == "true"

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
    def _today_utc_iso() -> str:
        return datetime.now(timezone.utc).date().isoformat()

    @staticmethod
    def _float_value(value: Any) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _hours(value: float) -> str:
        return f"{value:.2f}"

    @classmethod
    def _day_before_iso(cls, value: str) -> str:
        parsed = cls._parse_iso_date(value)
        if parsed is None:
            return value
        return (parsed - timedelta(days=1)).isoformat()

    @staticmethod
    def _resolved_company_id(
        target_department: dict[str, str] | None,
        target_position: dict[str, str] | None,
        current_assignment: dict[str, str] | None,
        current_position: dict[str, str] | None,
    ) -> str:
        return (
            (target_position or {}).get("company_id")
            or (target_department or {}).get("company_id")
            or (current_assignment or {}).get("company_id")
            or (current_position or {}).get("company_id")
            or ""
        )

    @staticmethod
    def _optional_ref(
        row: dict[str, str] | None,
        *,
        entity_type: str,
        field_name: str,
        table_name: str,
    ) -> AffectedEntityRef | None:
        entity_id = (row or {}).get(field_name, "")
        if not entity_id:
            return None
        return AffectedEntityRef(entity_type, entity_id, table_name)

    @staticmethod
    def _proposed_closed_assignment(
        assignment: dict[str, str] | None,
        *,
        effective_date: str,
        end_date: str,
    ) -> dict[str, str] | None:
        if assignment is None:
            return None
        proposed = dict(assignment)
        proposed["assignment_status"] = "closed"
        proposed["effective_end_date"] = end_date or effective_date
        proposed["is_current"] = "false"
        return proposed

    @staticmethod
    def _proposed_open_position(position: dict[str, str] | None, *, effective_date: str) -> dict[str, str] | None:
        if position is None:
            return None
        proposed = dict(position)
        proposed["position_status"] = "open"
        if "opened_date" in proposed:
            proposed["opened_date"] = effective_date
        if "worker_id" in proposed:
            proposed["worker_id"] = ""
        return proposed

    @staticmethod
    def _proposed_closed_manager_relationship(
        relationship: dict[str, str],
        *,
        effective_date: str,
    ) -> dict[str, str]:
        proposed = dict(relationship)
        proposed["effective_end_date"] = effective_date
        proposed["is_current"] = "false"
        return proposed

    @staticmethod
    def _proposed_transfer_position(
        *,
        request: WorkerTransferRequest,
        target_position: dict[str, str] | None,
        position_id: str,
        target_company_id: str,
        target_site_id: str,
        target_job_profile_id: str,
        effective_date: str,
    ) -> dict[str, str]:
        if target_position is not None:
            proposed = dict(target_position)
            proposed["position_status"] = "filled"
            if "opened_date" in proposed:
                proposed["opened_date"] = ""
            if "worker_id" in proposed:
                proposed["worker_id"] = request.worker_id
            return proposed
        return {
            "position_id": position_id,
            "company_id": target_company_id,
            "site_id": target_site_id,
            "department_id": request.target_department_id,
            "job_profile_id": target_job_profile_id,
            "position_code": f"P-{position_id[-5:]}",
            "position_title": "Transfer Seat",
            "position_status": "filled",
            "planned_fte": "1.00",
            "standard_hours_per_week": "40.00",
            "opened_date": "",
            "closed_date": "",
            "worker_id": request.worker_id,
            "effective_date": effective_date,
        }

    def _position_summary(self, position: dict[str, str]) -> dict[str, Any]:
        context = self._position_context(position)
        return {
            "position": self._compact_position(position),
            "department": self._compact_department(context["department"]) if context["department"] else None,
            "site": self._compact_site(context["site"]) if context["site"] else None,
            "job_profile": self._compact_job_profile(context["job_profile"]) if context["job_profile"] else None,
            "staffing_eligible": context["staffing_eligible"],
            "warnings": context["warnings"],
        }

    def _position_context(self, position: dict[str, str]) -> dict[str, Any]:
        warnings: list[str] = []
        department = self.repository.find_department(position.get("department_id", ""))
        if department is None:
            warnings.append("Position references missing department.")
        site = self.repository.find_site(position.get("site_id", ""))
        if site is None:
            warnings.append("Position references missing site.")
        job_profile = self.repository.find_job_profile(position.get("job_profile_id", ""))
        if job_profile is None:
            warnings.append("Position references missing job profile.")

        current_assignment = self.repository.find_current_assignment_by_position(position.get("position_id", ""))
        current_worker = None
        if current_assignment is not None:
            current_worker = self.repository.find_worker(current_assignment.get("worker_id", ""))
            if current_worker is None:
                warnings.append("Current assignment references missing worker.")

        if position.get("position_status") != "open":
            warnings.append(f"Position status is {position.get('position_status') or 'unknown'}.")
        if current_assignment is not None:
            warnings.append("Position already has a current assignment.")

        staffing_eligible = position.get("position_status") == "open" and current_assignment is None
        return {
            "status": "ok",
            "position": position,
            "department": department,
            "site": site,
            "job_profile": job_profile,
            "current_assignment": current_assignment,
            "current_worker": current_worker,
            "staffing_eligible": staffing_eligible,
            "warnings": warnings,
        }

    @staticmethod
    def _compact_position(row: dict[str, str]) -> dict[str, str]:
        return WorkforceWorkflowService._select(
            row,
            [
                "position_id",
                "position_code",
                "position_title",
                "position_status",
                "site_id",
                "department_id",
                "job_profile_id",
                "planned_fte",
                "standard_hours_per_week",
                "opened_date",
            ],
        )

    @staticmethod
    def _compact_department(row: dict[str, str]) -> dict[str, str]:
        return WorkforceWorkflowService._select(
            row,
            [
                "department_id",
                "department_code",
                "department_name",
                "site_id",
                "primary_job_family_id",
                "cost_center",
                "is_active",
            ],
        )

    @staticmethod
    def _compact_site(row: dict[str, str]) -> dict[str, str]:
        return WorkforceWorkflowService._select(
            row,
            ["site_id", "site_name", "city", "region", "country", "timezone", "currency", "site_type", "is_active"],
        )

    @staticmethod
    def _compact_job_profile(row: dict[str, str]) -> dict[str, str]:
        return WorkforceWorkflowService._select(
            row,
            [
                "job_profile_id",
                "job_title",
                "job_family_id",
                "job_level",
                "pay_type",
                "controlled_role_flag",
            ],
        )

    @staticmethod
    def _select(row: dict[str, str], fields: list[str]) -> dict[str, str]:
        return {field: row.get(field, "") for field in fields if field in row}
