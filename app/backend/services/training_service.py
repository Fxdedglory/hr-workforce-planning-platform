"""Workflow service for Meridian Training and Compliance foundation operations."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from .models import (
    AffectedEntityRef,
    CertificationRenewalRequest,
    CertificationRenewalResult,
    EmployeeCertificationPreview,
    EmployeeCertificationRequest,
    EmployeeCertificationResult,
    TrainingAssignmentPreview,
    TrainingAssignmentRequest,
    TrainingAssignmentResult,
    TrainingCompletionRequest,
    TrainingCompletionResult,
    TrainingCoursePreview,
    TrainingCourseRequest,
    TrainingCourseResult,
    TrainingReminderRequest,
    TrainingReminderResult,
    WorkforceOperationAudit,
)
from .workforce_repository import WorkforceCsvRepository


class TrainingWorkflowService:
    """Workflow-specific Training and Compliance operations backed by CSV/JSON data."""

    COURSE_TYPES = {
        "compliance": "Compliance",
        "professional development": "Professional Development",
        "technical": "Technical",
        "onboarding": "Onboarding",
        "safety": "Safety",
        "leadership": "Leadership",
    }
    DELIVERY_METHODS = {
        "online self-paced": "Online Self-Paced",
        "instructor-led": "Instructor-Led",
        "instructor led": "Instructor-Led",
        "blended": "Blended",
        "external provider": "External Provider",
    }
    FREQUENCIES = {
        "once": "Once",
        "annual": "Annual",
        "bi-annual": "Bi-Annual",
        "bi annual": "Bi-Annual",
        "every 3 years": "Every 3 Years",
        "as assigned": "As Assigned",
    }
    COURSE_STATUSES = {
        "active": "Active",
        "inactive": "Inactive",
        "draft": "Draft",
    }
    ASSIGNMENT_STATUSES = {
        "assigned": "Assigned",
        "in progress": "In Progress",
        "in_progress": "In Progress",
        "completed": "Completed",
        "overdue": "Overdue",
        "cancelled": "Cancelled",
    }
    CERTIFICATION_STATUSES = {
        "active": "Active",
        "expiring": "Expiring",
        "expired": "Expired",
        "renewed": "Renewed",
        "revoked": "Revoked",
    }
    REMINDER_CHANNELS = {
        "in-app": "In-App",
        "in app": "In-App",
        "email": "Email",
        "manager": "Manager",
    }

    def __init__(self, repository: WorkforceCsvRepository | None = None) -> None:
        self.repository = repository or WorkforceCsvRepository()

    def list_courses(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = [self._course_row(row, source_kind="workflow") for row in self.repository.read_rows("training_courses")]
        existing_codes = {self._status_key(row.get("course_code")) for row in rows}
        derived = [
            row
            for row in self._derived_courses_from_training_records()
            if self._status_key(row.get("course_code")) not in existing_codes
        ]
        all_rows = [*rows, *derived]
        all_rows.sort(key=lambda row: (row.get("source_kind") != "workflow", row.get("course_title", "")))
        return self._list_payload("training_courses", all_rows, limit=limit, offset=offset)

    def list_assignments(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self.repository.read_rows("training_course_assignments")
        return self._list_payload("training_course_assignments", rows, limit=limit, offset=offset)

    def list_reminders(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self.repository.read_rows("training_reminder_events")
        rows.sort(key=lambda row: row.get("reminder_timestamp", ""), reverse=True)
        return self._list_payload("training_reminder_events", rows, limit=limit, offset=offset)

    def list_certifications(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = [self._certification_row(row, source_kind="workflow") for row in self.repository.read_rows("employee_certifications")]
        rows.extend(self._derived_certifications_from_adp())
        rows.sort(key=lambda row: (row.get("expiration_date", ""), row.get("certification_name", "")))
        return self._list_payload("employee_certifications", rows, limit=limit, offset=offset)

    def preview_course(self, request: TrainingCourseRequest) -> TrainingCoursePreview:
        course_id = self.repository.generate_next_training_course_id()
        errors, warnings, assignments = self._course_errors_and_assignments(request, course_id)
        course_ref = AffectedEntityRef("training_course", course_id, "training_courses")
        assignment_refs = tuple(
            AffectedEntityRef("training_assignment", row["assignment_id"], "training_course_assignments")
            for row in assignments
        )
        can_commit = not errors
        return TrainingCoursePreview(
            operation_id=f"training_course_preview_{course_id}",
            status="ok" if can_commit else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=(course_ref, *assignment_refs),
            after_refs=(course_ref, *assignment_refs),
            metadata={
                "operation_type": "training_course_created",
                "can_commit": can_commit,
                "blocking_errors": errors,
                "course_id": course_id,
                "proposed_course": self._proposed_course(request, course_id),
                "proposed_assignments": assignments,
                "assignment_count": len(assignments),
                "validation_status": "not_run",
            },
        )

    def commit_course(self, request: TrainingCourseRequest) -> TrainingCourseResult:
        preview = self.preview_course(request)
        course_id = preview.metadata["course_id"]
        operation_id = f"training_course_create_{course_id}"
        if preview.metadata["blocking_errors"]:
            return TrainingCourseResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        course = self._with_source_metadata(
            dict(preview.metadata["proposed_course"]),
            source_record_id=course_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        assignments = [
            self._with_source_metadata(
                dict(row),
                source_record_id=row["assignment_id"],
                operation_id=operation_id,
                timestamp=timestamp,
                record_status="active",
            )
            for row in preview.metadata["proposed_assignments"]
        ]
        self.repository.append_rows("training_courses", [course])
        if assignments:
            self.repository.append_rows("training_course_assignments", assignments)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="training_course_created",
            audit_event_type="COURSE_CREATED",
            request=request,
            effective_date=timestamp[:10],
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            metadata={"course_id": course_id, "assignment_count": len(assignments), "validation_status": "not_run"},
        )
        if assignments:
            self._append_audit(
                operation_id=f"{operation_id}_assignments",
                operation_type="training_course_assignments_generated",
                audit_event_type="COURSE_ASSIGNMENTS_GENERATED",
                request=request,
                effective_date=timestamp[:10],
                timestamp=timestamp,
                affected_entities=tuple(
                    AffectedEntityRef("training_assignment", row["assignment_id"], "training_course_assignments")
                    for row in assignments
                ),
                after_refs=tuple(
                    AffectedEntityRef("training_assignment", row["assignment_id"], "training_course_assignments")
                    for row in assignments
                ),
                metadata={"course_id": course_id, "assignment_count": len(assignments), "validation_status": "not_run"},
            )
        table_names = ["training_courses"]
        if assignments:
            table_names.append("training_course_assignments")
        self._mark_workflow_freshness(operation_id, timestamp, "training_course_created", table_names)
        return TrainingCourseResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "training_course_created",
                "can_commit": False,
                "blocking_errors": [],
                "course_id": course_id,
                "created_course": course,
                "created_assignments": assignments,
                "assignment_count": len(assignments),
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "COURSE_CREATED",
                "validation_status": "not_run",
            },
        )

    def preview_assignment(self, request: TrainingAssignmentRequest) -> TrainingAssignmentPreview:
        errors, warnings, context = self._assignment_errors(request)
        assignments = self._proposed_assignments(
            request,
            course=context.get("course"),
            workers=context.get("workers", []),
        ) if not errors else []
        assignment_refs = tuple(
            AffectedEntityRef("training_assignment", row["assignment_id"], "training_course_assignments")
            for row in assignments
        )
        course_ref = self._optional_ref(context.get("course"), "training_course", "course_id", "training_courses")
        worker_refs = tuple(
            self._optional_ref(row, "worker", "worker_id", "adp_workers")
            for row in context.get("workers", [])
        )
        affected = tuple(ref for ref in (course_ref, *worker_refs, *assignment_refs) if ref is not None)
        can_commit = not errors
        return TrainingAssignmentPreview(
            operation_id=f"training_assignment_preview_{self._compact_timestamp()}",
            status="ok" if can_commit else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in (course_ref, *worker_refs) if ref is not None),
            after_refs=affected,
            metadata={
                "operation_type": "training_course_assigned",
                "can_commit": can_commit,
                "blocking_errors": errors,
                "proposed_assignments": assignments,
                "assignment_count": len(assignments),
                "course": context.get("course"),
                "workers": context.get("workers", []),
                "validation_status": "not_run",
            },
        )

    def commit_assignment(self, request: TrainingAssignmentRequest) -> TrainingAssignmentResult:
        preview = self.preview_assignment(request)
        operation_id = f"training_assignment_create_{self._compact_timestamp()}"
        if preview.metadata["blocking_errors"]:
            return TrainingAssignmentResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        assignments = [
            self._with_source_metadata(
                dict(row),
                source_record_id=row["assignment_id"],
                operation_id=operation_id,
                timestamp=timestamp,
                record_status="active",
            )
            for row in preview.metadata["proposed_assignments"]
        ]
        self.repository.append_rows("training_course_assignments", assignments)
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="training_course_assigned",
            audit_event_type="COURSE_ASSIGNED",
            request=request,
            effective_date=request.due_date,
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={"course_id": request.course_id, "assignment_count": len(assignments), "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "training_course_assigned", ["training_course_assignments"])
        return TrainingAssignmentResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "training_course_assigned",
                "can_commit": False,
                "blocking_errors": [],
                "created_assignments": assignments,
                "assignment_count": len(assignments),
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "COURSE_ASSIGNED",
                "validation_status": "not_run",
            },
        )

    def complete_assignment(self, assignment_id: str, request: TrainingCompletionRequest) -> TrainingCompletionResult:
        assignment = self.repository.find_training_assignment(assignment_id)
        errors, warnings = self._completion_errors(assignment, request)
        operation_id = f"training_completion_{assignment_id}_{self._compact_timestamp()}"
        assignment_ref = AffectedEntityRef("training_assignment", assignment_id, "training_course_assignments")
        if errors:
            return TrainingCompletionResult(
                operation_id=operation_id,
                status="blocked",
                warnings=tuple(warnings),
                affected_entities=(assignment_ref,),
                before_refs=(assignment_ref,),
                metadata={
                    "operation_type": "training_course_completed",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "assignment_id": assignment_id,
                    "current_assignment": assignment,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        assert assignment is not None
        rows = self.repository.read_rows("training_course_assignments")
        updated_assignment = self._with_update_metadata(
            {
                **assignment,
                "assignment_status": "Completed",
                "completion_date": request.completion_date.strip(),
                "score": request.score.strip(),
                "certificate_ref": request.certificate_ref.strip(),
                "completion_notes": request.notes.strip(),
            },
            operation_id=operation_id,
            timestamp=timestamp,
        )
        self._replace_row(rows, "assignment_id", assignment_id, updated_assignment)
        self.repository.write_rows("training_course_assignments", rows)
        training_record = self._training_record_for_completion(updated_assignment, operation_id, timestamp)
        self.repository.append_rows("adp_training_records", [training_record])
        training_ref = AffectedEntityRef("training_record", training_record["training_record_id"], "adp_training_records")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="training_course_completed",
            audit_event_type="COURSE_COMPLETED_MANUAL",
            request=request,
            effective_date=request.completion_date,
            timestamp=timestamp,
            affected_entities=(assignment_ref, training_ref),
            before_refs=(assignment_ref,),
            after_refs=(assignment_ref, training_ref),
            metadata={"assignment_id": assignment_id, "training_record_id": training_record["training_record_id"], "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "training_course_completed", ["training_course_assignments", "adp_training_records"])
        return TrainingCompletionResult(
            operation_id=operation_id,
            status="completed",
            warnings=tuple(warnings),
            affected_entities=(assignment_ref, training_ref),
            before_refs=(assignment_ref,),
            after_refs=(assignment_ref, training_ref),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "training_course_completed",
                "can_commit": False,
                "blocking_errors": [],
                "assignment_id": assignment_id,
                "updated_assignment": updated_assignment,
                "created_training_record": training_record,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "COURSE_COMPLETED_MANUAL",
                "validation_status": "not_run",
            },
        )

    def send_reminder(self, assignment_id: str, request: TrainingReminderRequest) -> TrainingReminderResult:
        assignment = self.repository.find_training_assignment(assignment_id)
        errors: list[str] = []
        if not assignment:
            errors.append("assignment_id was not found.")
        if request.reminder_channel.strip() and self._canonical_reminder_channel(request.reminder_channel) is None:
            errors.append("reminder_channel must be In-App, Email, or Manager.")
        operation_id = f"training_reminder_{assignment_id}_{self._compact_timestamp()}"
        assignment_ref = AffectedEntityRef("training_assignment", assignment_id, "training_course_assignments")
        if errors:
            return TrainingReminderResult(
                operation_id=operation_id,
                status="blocked",
                affected_entities=(assignment_ref,),
                before_refs=(assignment_ref,),
                metadata={
                    "operation_type": "training_reminder_sent",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "assignment_id": assignment_id,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        reminder_id = self.repository.generate_next_training_reminder_event_id()
        event = self._with_source_metadata(
            {
                "reminder_event_id": reminder_id,
                "assignment_id": assignment_id,
                "course_id": assignment.get("course_id", ""),
                "worker_id": assignment.get("worker_id", ""),
                "reminder_timestamp": timestamp,
                "reminder_message": request.reminder_message.strip(),
                "cc_manager": "true" if request.cc_manager else "false",
                "reminder_channel": self._canonical_reminder_channel(request.reminder_channel) or "In-App",
                "delivery_status": "recorded_not_sent",
                "delivery_note": "Notification delivery infrastructure is not implemented.",
            },
            source_record_id=reminder_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("training_reminder_events", [event])
        reminder_ref = AffectedEntityRef("training_reminder", reminder_id, "training_reminder_events")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="training_reminder_sent",
            audit_event_type="COMPLIANCE_REMINDER_SENT",
            request=request,
            effective_date=timestamp[:10],
            timestamp=timestamp,
            affected_entities=(assignment_ref, reminder_ref),
            before_refs=(assignment_ref,),
            after_refs=(assignment_ref, reminder_ref),
            metadata={"assignment_id": assignment_id, "reminder_event_id": reminder_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "training_reminder_sent", ["training_reminder_events"])
        return TrainingReminderResult(
            operation_id=operation_id,
            status="reminder_recorded",
            warnings=("Notification delivery infrastructure is not implemented; reminder event was recorded only.",),
            affected_entities=(assignment_ref, reminder_ref),
            before_refs=(assignment_ref,),
            after_refs=(assignment_ref, reminder_ref),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "training_reminder_sent",
                "can_commit": False,
                "blocking_errors": [],
                "assignment_id": assignment_id,
                "reminder_event_id": reminder_id,
                "created_reminder": event,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "COMPLIANCE_REMINDER_SENT",
                "validation_status": "not_run",
                "message": "Notification delivery infrastructure is not implemented; reminder event was recorded only.",
            },
        )

    def preview_certification(self, request: EmployeeCertificationRequest) -> EmployeeCertificationPreview:
        certification_id = self.repository.generate_next_employee_certification_id()
        errors, warnings, worker = self._certification_errors(request)
        cert_ref = AffectedEntityRef("employee_certification", certification_id, "employee_certifications")
        worker_ref = self._optional_ref(worker, "worker", "worker_id", "adp_workers")
        affected = tuple(ref for ref in (cert_ref, worker_ref) if ref is not None)
        can_commit = not errors
        return EmployeeCertificationPreview(
            operation_id=f"employee_certification_preview_{certification_id}",
            status="ok" if can_commit else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in (worker_ref,) if ref is not None),
            after_refs=affected,
            metadata={
                "operation_type": "employee_certification_recorded",
                "can_commit": can_commit,
                "blocking_errors": errors,
                "certification_id": certification_id,
                "proposed_certification": self._proposed_certification(request, certification_id),
                "worker": worker,
                "validation_status": "not_run",
            },
        )

    def commit_certification(self, request: EmployeeCertificationRequest) -> EmployeeCertificationResult:
        preview = self.preview_certification(request)
        certification_id = preview.metadata["certification_id"]
        operation_id = f"employee_certification_create_{certification_id}"
        if preview.metadata["blocking_errors"]:
            return EmployeeCertificationResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_certification"]),
            source_record_id=certification_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("employee_certifications", [row])
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="employee_certification_recorded",
            audit_event_type="CERTIFICATION_RECORDED",
            request=request,
            effective_date=request.issue_date,
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={"certification_id": certification_id, "worker_id": request.worker_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "employee_certification_recorded", ["employee_certifications"])
        return EmployeeCertificationResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "employee_certification_recorded",
                "can_commit": False,
                "blocking_errors": [],
                "certification_id": certification_id,
                "created_certification": row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "CERTIFICATION_RECORDED",
                "validation_status": "not_run",
            },
        )

    def renew_certification(self, certification_id: str, request: CertificationRenewalRequest) -> CertificationRenewalResult:
        existing = self.repository.find_employee_certification(certification_id)
        generated = None if existing else self.repository.find_adp_compliance_certification(certification_id)
        errors, warnings = self._renewal_errors(existing or generated, request)
        operation_id = f"employee_certification_renew_{certification_id}_{self._compact_timestamp()}"
        before_ref = AffectedEntityRef("employee_certification", certification_id, "employee_certifications" if existing else "adp_compliance_certifications")
        if errors:
            return CertificationRenewalResult(
                operation_id=operation_id,
                status="blocked",
                warnings=tuple(warnings),
                affected_entities=(before_ref,),
                before_refs=(before_ref,),
                metadata={
                    "operation_type": "employee_certification_renewed",
                    "can_commit": False,
                    "blocking_errors": errors,
                    "certification_id": certification_id,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        old = existing or generated or {}
        new_certification_id = self.repository.generate_next_employee_certification_id()
        updated_old = None
        if existing:
            rows = self.repository.read_rows("employee_certifications")
            updated_old = self._with_update_metadata({**existing, "status": "Renewed"}, operation_id=operation_id, timestamp=timestamp)
            self._replace_row(rows, "certification_id", certification_id, updated_old)
            self.repository.write_rows("employee_certifications", rows)
        else:
            warnings.append("Generated source certification is read-only; renewal was recorded as a linked employee_certifications row.")
        new_row = self._with_source_metadata(
            {
                "certification_id": new_certification_id,
                "worker_id": old.get("worker_id", ""),
                "certification_name": old.get("certification_name", ""),
                "issuing_body": old.get("issuing_body") or old.get("certification_code") or "Generated Source",
                "issue_date": request.issue_date.strip(),
                "expiration_date": request.expiration_date.strip(),
                "certificate_number": request.certificate_number.strip() or old.get("certificate_number", "") or old.get("certification_code", ""),
                "document_ref": request.document_ref.strip(),
                "status": self._canonical_certification_status(request.status) or request.status.strip(),
                "linked_previous_certification_id": certification_id,
                "renewal_notes": request.notes.strip(),
            },
            source_record_id=new_certification_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("employee_certifications", [new_row])
        new_ref = AffectedEntityRef("employee_certification", new_certification_id, "employee_certifications")
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="employee_certification_renewed",
            audit_event_type="CERTIFICATION_RENEWED",
            request=request,
            effective_date=request.issue_date,
            timestamp=timestamp,
            affected_entities=(before_ref, new_ref),
            before_refs=(before_ref,),
            after_refs=(before_ref, new_ref),
            metadata={"certification_id": certification_id, "new_certification_id": new_certification_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "employee_certification_renewed", ["employee_certifications"])
        return CertificationRenewalResult(
            operation_id=operation_id,
            status="completed",
            warnings=tuple(warnings),
            affected_entities=(before_ref, new_ref),
            before_refs=(before_ref,),
            after_refs=(before_ref, new_ref),
            audit_ref=audit_ref,
            metadata={
                "operation_type": "employee_certification_renewed",
                "can_commit": False,
                "blocking_errors": [],
                "certification_id": certification_id,
                "new_certification_id": new_certification_id,
                "updated_certification": updated_old,
                "created_certification": new_row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "CERTIFICATION_RENEWED",
                "validation_status": "not_run",
            },
        )

    def _list_payload(self, table_name: str, rows: list[dict[str, str]], *, limit: int, offset: int) -> dict[str, Any]:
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

    def _course_errors_and_assignments(
        self,
        request: TrainingCourseRequest,
        course_id: str,
    ) -> tuple[list[str], list[str], list[dict[str, str]]]:
        errors: list[str] = []
        warnings: list[str] = []
        if not request.course_title.strip():
            errors.append("course_title is required.")
        if not request.course_code.strip():
            errors.append("course_code is required.")
        elif self.repository.find_duplicate_training_course(course_code=request.course_code):
            errors.append("course_code must be unique among active or draft courses.")
        if self._canonical_course_type(request.course_type) is None:
            errors.append("course_type must be Compliance, Professional Development, Technical, Onboarding, Safety, or Leadership.")
        if self._canonical_delivery_method(request.delivery_method) is None:
            errors.append("delivery_method must be Online Self-Paced, Instructor-Led, Blended, or External Provider.")
        duration = self._parse_int(request.duration_minutes)
        if duration is None or duration <= 0:
            errors.append("duration_minutes must be greater than 0.")
        if self._canonical_frequency(request.frequency) is None:
            errors.append("frequency must be Once, Annual, Bi-Annual, Every 3 Years, or As Assigned.")
        due_days = self._parse_int(request.due_within_days)
        if request.required and (due_days is None or due_days <= 0):
            errors.append("required courses must have due_within_days greater than 0.")
        score = self._parse_float(request.passing_score)
        if str(request.passing_score or "").strip() and (score is None or score < 0 or score > 100):
            errors.append("passing_score must be 0-100 if provided.")
        validity = self._parse_int(request.certificate_validity_months)
        if request.certificate_issued and (validity is None or validity <= 0):
            errors.append("certificate_validity_months is required when certificate_issued is true.")
        lead_days = self._parse_int(request.expiration_reminder_lead_days)
        if lead_days is None or lead_days < 0:
            errors.append("expiration_reminder_lead_days must be greater than or equal to 0.")
        if self._canonical_course_status(request.status) is None:
            errors.append("status must be Active, Inactive, or Draft.")
        assignments = [] if errors else self._assignments_for_course_scope(request, course_id)
        if assignments:
            warnings.append(f"{len(assignments)} assignment row(s) will be generated from assign_to_scope.")
        elif request.assign_to_scope.strip() and self._status_key(request.assign_to_scope) not in {"none", "manual only", "manual"}:
            warnings.append("assign_to_scope did not match a safe assignment scope; no assignment rows will be generated.")
        return errors, warnings, assignments

    def _assignments_for_course_scope(self, request: TrainingCourseRequest, course_id: str) -> list[dict[str, str]]:
        scope = self._status_key(request.assign_to_scope)
        if scope not in {"all active workers", "all employees", "active employees", "controlled role workers"}:
            return []
        due_days = self._parse_int(request.due_within_days) or 0
        due_date = (date.today() + timedelta(days=due_days)).isoformat()
        workers = [
            row
            for row in self.repository.read_rows("adp_workers")
            if self._status_key(row.get("current_status")) == "active"
        ]
        first_id = self.repository.generate_next_training_assignment_id()
        ids = self._sequential_ids(first_id, "TCA", len(workers))
        return [
            {
                "assignment_id": assignment_id,
                "course_id": course_id,
                "course_code": request.course_code.strip(),
                "course_title": request.course_title.strip(),
                "worker_id": worker.get("worker_id", ""),
                "assigned_date": date.today().isoformat(),
                "due_date": due_date,
                "assignment_notes": f"Generated from course scope: {request.assign_to_scope.strip()}",
                "assignment_status": "Assigned",
                "completion_date": "",
                "score": "",
                "certificate_ref": "",
                "completion_notes": "",
            }
            for assignment_id, worker in zip(ids, workers)
        ]

    def _assignment_errors(self, request: TrainingAssignmentRequest) -> tuple[list[str], list[str], dict[str, Any]]:
        errors: list[str] = []
        warnings: list[str] = []
        course = self.repository.find_training_course(request.course_id)
        workers: list[dict[str, str]] = []
        if course is None:
            errors.append("course_id was not found.")
        elif self._status_key(course.get("status")) not in {"active", "draft"}:
            errors.append("course must be Active or Draft for assignment.")
        worker_ids = self._normalized_worker_ids(request.worker_ids)
        if not worker_ids:
            errors.append("at least one worker_id is required.")
        for worker_id in worker_ids:
            worker = self.repository.find_worker(worker_id)
            if worker is None:
                errors.append(f"worker_id {worker_id} was not found.")
            elif self._status_key(worker.get("current_status")) != "active":
                errors.append(f"worker_id {worker_id} must be active.")
            else:
                workers.append(worker)
        if self._parse_iso_date(request.due_date) is None:
            errors.append("due_date is required and must be an ISO date.")
        if self._canonical_assignment_status(request.assignment_status) is None:
            errors.append("assignment_status must be Assigned, In Progress, Completed, Overdue, or Cancelled.")
        if course and self._parse_iso_date(request.due_date):
            for worker_id in worker_ids:
                if self.repository.find_duplicate_training_assignment(course_id=request.course_id, worker_id=worker_id, due_date=request.due_date):
                    errors.append(f"duplicate active assignment exists for worker_id {worker_id}, course_id, and due_date.")
        return errors, warnings, {"course": course, "workers": workers}

    def _proposed_assignments(
        self,
        request: TrainingAssignmentRequest,
        *,
        course: dict[str, str] | None,
        workers: list[dict[str, str]],
    ) -> list[dict[str, str]]:
        first_id = self.repository.generate_next_training_assignment_id()
        ids = self._sequential_ids(first_id, "TCA", len(workers))
        return [
            {
                "assignment_id": assignment_id,
                "course_id": request.course_id.strip(),
                "course_code": course.get("course_code", "") if course else "",
                "course_title": course.get("course_title", "") if course else "",
                "worker_id": worker.get("worker_id", ""),
                "assigned_date": date.today().isoformat(),
                "due_date": request.due_date.strip(),
                "assignment_notes": request.assignment_notes.strip(),
                "assignment_status": self._canonical_assignment_status(request.assignment_status) or request.assignment_status.strip(),
                "completion_date": "",
                "score": "",
                "certificate_ref": "",
                "completion_notes": "",
            }
            for assignment_id, worker in zip(ids, workers)
        ]

    def _completion_errors(
        self,
        assignment: dict[str, str] | None,
        request: TrainingCompletionRequest,
    ) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        if assignment is None:
            errors.append("assignment_id was not found.")
            return errors, warnings
        status = self._status_key(assignment.get("assignment_status"))
        if status == "cancelled":
            errors.append("cannot complete a cancelled assignment.")
        if status == "completed":
            errors.append("assignment is already completed.")
        if self._parse_iso_date(request.completion_date) is None:
            errors.append("completion_date is required and must be an ISO date.")
        score = self._parse_float(request.score)
        if str(request.score or "").strip() and (score is None or score < 0 or score > 100):
            errors.append("score must be 0-100 if provided.")
        return errors, warnings

    def _certification_errors(
        self,
        request: EmployeeCertificationRequest,
    ) -> tuple[list[str], list[str], dict[str, str] | None]:
        errors: list[str] = []
        warnings: list[str] = []
        worker = self.repository.find_worker(request.worker_id)
        if worker is None:
            errors.append("worker_id was not found.")
        elif self._status_key(worker.get("current_status")) != "active":
            errors.append("worker must be active.")
        if not request.certification_name.strip():
            errors.append("certification_name is required.")
        if not request.issuing_body.strip():
            errors.append("issuing_body is required.")
        issue_date = self._parse_iso_date(request.issue_date)
        expiration_date = self._parse_iso_date(request.expiration_date)
        if issue_date is None:
            errors.append("issue_date is required and must be an ISO date.")
        if expiration_date is None:
            errors.append("expiration_date is required and must be an ISO date.")
        if issue_date and expiration_date and expiration_date <= issue_date:
            errors.append("expiration_date must be after issue_date.")
        if self._canonical_certification_status(request.status) is None:
            errors.append("status must be Active, Expiring, Expired, Renewed, or Revoked.")
        if (
            worker is not None
            and request.certification_name.strip()
            and self.repository.find_duplicate_employee_certification(
                worker_id=request.worker_id,
                certification_name=request.certification_name,
                certificate_number=request.certificate_number,
            )
        ):
            errors.append("duplicate active certification exists for worker/name/number.")
        return errors, warnings, worker

    def _renewal_errors(
        self,
        certification: dict[str, str] | None,
        request: CertificationRenewalRequest,
    ) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        if certification is None:
            errors.append("certification_id was not found.")
        issue_date = self._parse_iso_date(request.issue_date)
        expiration_date = self._parse_iso_date(request.expiration_date)
        if issue_date is None:
            errors.append("issue_date is required and must be an ISO date.")
        if expiration_date is None:
            errors.append("expiration_date is required and must be an ISO date.")
        if issue_date and expiration_date and expiration_date <= issue_date:
            errors.append("expiration_date must be after issue_date.")
        if self._canonical_certification_status(request.status) is None:
            errors.append("status must be Active, Expiring, Expired, Renewed, or Revoked.")
        return errors, warnings

    def _training_record_for_completion(
        self,
        assignment: dict[str, str],
        operation_id: str,
        timestamp: str,
    ) -> dict[str, str]:
        course = self.repository.find_training_course(assignment.get("course_id", "")) or {}
        record_id = self.repository.generate_next_training_record_id()
        expiration = ""
        validity = self._parse_int(course.get("certificate_validity_months"))
        completion_date = self._parse_iso_date(assignment.get("completion_date"))
        if validity and completion_date:
            expiration = (completion_date + timedelta(days=validity * 30)).isoformat()
        return self._with_source_metadata(
            {
                "training_record_id": record_id,
                "worker_id": assignment.get("worker_id", ""),
                "course_code": assignment.get("course_code", "") or course.get("course_code", ""),
                "course_name": assignment.get("course_title", "") or course.get("course_title", ""),
                "completion_date": assignment.get("completion_date", ""),
                "expiration_date": expiration,
                "training_status": "complete",
                "required_for_controlled_role": "true" if self._bool_value(course.get("required")) else "false",
            },
            source_record_id=record_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )

    def _proposed_course(self, request: TrainingCourseRequest, course_id: str) -> dict[str, str]:
        return {
            "course_id": course_id,
            "course_title": request.course_title.strip(),
            "course_code": request.course_code.strip(),
            "course_type": self._canonical_course_type(request.course_type) or request.course_type.strip(),
            "delivery_method": self._canonical_delivery_method(request.delivery_method) or request.delivery_method.strip(),
            "provider": request.provider.strip(),
            "duration_minutes": str(self._parse_int(request.duration_minutes) or 0),
            "passing_score": request.passing_score.strip(),
            "required": "true" if request.required else "false",
            "frequency": self._canonical_frequency(request.frequency) or request.frequency.strip(),
            "due_within_days": request.due_within_days.strip(),
            "assign_to_scope": request.assign_to_scope.strip(),
            "course_content_url": request.course_content_url.strip(),
            "certificate_issued": "true" if request.certificate_issued else "false",
            "certificate_validity_months": request.certificate_validity_months.strip(),
            "expiration_reminder_lead_days": str(self._parse_int(request.expiration_reminder_lead_days) or 0),
            "status": self._canonical_course_status(request.status) or request.status.strip(),
        }

    def _proposed_certification(self, request: EmployeeCertificationRequest, certification_id: str) -> dict[str, str]:
        return {
            "certification_id": certification_id,
            "worker_id": request.worker_id.strip(),
            "certification_name": request.certification_name.strip(),
            "issuing_body": request.issuing_body.strip(),
            "issue_date": request.issue_date.strip(),
            "expiration_date": request.expiration_date.strip(),
            "certificate_number": request.certificate_number.strip(),
            "document_ref": request.document_ref.strip(),
            "status": self._canonical_certification_status(request.status) or request.status.strip(),
            "linked_previous_certification_id": "",
            "renewal_notes": "",
        }

    def _derived_courses_from_training_records(self) -> list[dict[str, str]]:
        courses: dict[str, dict[str, str]] = {}
        for row in self.repository.read_rows("adp_training_records"):
            key = row.get("course_code") or row.get("course_name", "")
            if not key:
                continue
            course = courses.setdefault(
                key,
                {
                    "course_id": f"ADP-{key}",
                    "course_code": row.get("course_code", ""),
                    "course_title": row.get("course_name", "") or key,
                    "course_type": "Compliance" if row.get("required_for_controlled_role") == "true" else "Professional Development",
                    "delivery_method": "Online Self-Paced",
                    "provider": "Generated ADP-like source",
                    "duration_minutes": "",
                    "passing_score": "",
                    "required": row.get("required_for_controlled_role", "false"),
                    "frequency": "As Assigned",
                    "due_within_days": "",
                    "assign_to_scope": "",
                    "course_content_url": "",
                    "certificate_issued": "false",
                    "certificate_validity_months": "",
                    "expiration_reminder_lead_days": "0",
                    "status": "Active",
                    "source_kind": "generated",
                    "record_status": row.get("record_status", "active"),
                    "completion_count": "0",
                    "overdue_count": "0",
                },
            )
            course["completion_count"] = str(int(course["completion_count"]) + (1 if row.get("training_status") == "complete" else 0))
            if self._parse_iso_date(row.get("expiration_date")) and self._parse_iso_date(row.get("expiration_date")) < date.today():
                course["overdue_count"] = str(int(course["overdue_count"]) + 1)
        return list(courses.values())

    def _derived_certifications_from_adp(self) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []
        status_map = {"valid": "Active", "expired": "Expired", "expiring": "Expiring"}
        for row in self.repository.read_rows("adp_compliance_certifications"):
            rows.append(
                {
                    "certification_id": row.get("compliance_certification_id", ""),
                    "worker_id": row.get("worker_id", ""),
                    "certification_name": row.get("certification_name", ""),
                    "issuing_body": row.get("certification_code", ""),
                    "issue_date": row.get("issued_date", ""),
                    "expiration_date": row.get("expiration_date", ""),
                    "certificate_number": row.get("certification_code", ""),
                    "document_ref": "",
                    "status": status_map.get(self._status_key(row.get("certification_status")), row.get("certification_status", "")),
                    "linked_previous_certification_id": "",
                    "renewal_notes": "",
                    "source_kind": "generated",
                    "record_status": row.get("record_status", "active"),
                }
            )
        return rows

    @staticmethod
    def _course_row(row: dict[str, str], *, source_kind: str) -> dict[str, str]:
        result = dict(row)
        result.setdefault("source_kind", source_kind)
        result.setdefault("course_title", row.get("course_name", ""))
        return result

    @staticmethod
    def _certification_row(row: dict[str, str], *, source_kind: str) -> dict[str, str]:
        result = dict(row)
        result.setdefault("source_kind", source_kind)
        return result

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
    def _normalized_worker_ids(worker_ids: tuple[str, ...] | list[str]) -> list[str]:
        seen: set[str] = set()
        normalized: list[str] = []
        for worker_id in worker_ids or []:
            text = str(worker_id or "").strip()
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
    def _canonical_course_type(cls, value: str | None) -> str | None:
        return cls.COURSE_TYPES.get(cls._status_key(value))

    @classmethod
    def _canonical_delivery_method(cls, value: str | None) -> str | None:
        return cls.DELIVERY_METHODS.get(cls._status_key(value))

    @classmethod
    def _canonical_frequency(cls, value: str | None) -> str | None:
        return cls.FREQUENCIES.get(cls._status_key(value))

    @classmethod
    def _canonical_course_status(cls, value: str | None) -> str | None:
        return cls.COURSE_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_assignment_status(cls, value: str | None) -> str | None:
        return cls.ASSIGNMENT_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_certification_status(cls, value: str | None) -> str | None:
        return cls.CERTIFICATION_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_reminder_channel(cls, value: str | None) -> str | None:
        return cls.REMINDER_CHANNELS.get(cls._status_key(value))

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

    @staticmethod
    def _parse_float(value: str | float | None) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(str(value))
        except ValueError:
            return None

    @staticmethod
    def _bool_value(value: str | bool | None) -> bool:
        if isinstance(value, bool):
            return value
        return str(value or "").strip().lower() in {"true", "1", "yes", "y"}

    @staticmethod
    def _status_key(value: str | None) -> str:
        return " ".join(str(value or "").replace("_", " ").strip().lower().split())

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    @classmethod
    def _compact_timestamp(cls) -> str:
        return cls._now_utc_iso().replace("-", "").replace(":", "").replace("T", "").replace("Z", "")
