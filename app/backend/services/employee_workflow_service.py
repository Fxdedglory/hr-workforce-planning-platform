"""Approval-backed employee workflows for Sprint 16 HR operations."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .control_plane_service import (
    ActorContext,
    ApprovalRequestCreate,
    ApprovalRuleRequest,
    ControlPlaneNotFoundError,
    ControlPlaneService,
    ControlPlaneValidationError,
)
from .workforce_repository import WorkforceCsvRepository


@dataclass(frozen=True)
class ManagerChangeRequest:
    employee_id: str
    current_manager_id: str
    proposed_manager_id: str
    effective_date: str
    business_reason: str
    submitted_by: str
    approval_request_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PromotionRequest:
    employee_id: str
    current_job_id: str
    proposed_job_id: str
    current_title: str
    proposed_title: str
    current_level: str
    proposed_level: str
    effective_date: str
    business_reason: str
    compensation_change_included: bool = False
    submitted_by: str = ""
    approval_request_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CompensationChangeRequest:
    employee_id: str
    current_compensation: str
    proposed_compensation: str
    currency: str
    pay_frequency: str
    effective_date: str
    reason_code: str
    business_justification: str
    submitted_by: str
    approval_request_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class EmployeeWorkflowService:
    """Workflows that bridge control-plane approval state and ADP-like source rows."""

    WORKFLOW_COLLECTION = "employee_workflow_requests"

    def __init__(
        self,
        repository: WorkforceCsvRepository | None = None,
        control_plane: ControlPlaneService | None = None,
    ) -> None:
        self.repository = repository or WorkforceCsvRepository()
        self.control_plane = control_plane or ControlPlaneService()

    def list_requests(self, *, include_sensitive: bool = False) -> dict[str, Any]:
        rows = self.control_plane.repository.read_collection(self.WORKFLOW_COLLECTION)
        return {
            "status": "ok",
            "count": len(rows),
            "rows": [self._public_workflow_row(row, include_sensitive=include_sensitive) for row in rows],
        }

    def submit_manager_change(self, request: ManagerChangeRequest, actor: ActorContext | None = None) -> dict[str, Any]:
        self._ensure_default_approval_rules()
        errors, context = self._manager_change_errors(request)
        if errors:
            return self._blocked_payload("manager_change", errors, context)
        workflow_id = self._next_workflow_id()
        approval = self._create_approval_request(
            workflow_id=workflow_id,
            workflow_type="manager_change",
            target_type="worker",
            target_id=request.employee_id,
            requested_by_user_id=request.submitted_by,
            title=f"Manager change for {request.employee_id}",
            request_payload=asdict(request),
            actor=actor,
        )
        row = self._workflow_row(
            workflow_id,
            "manager_change",
            "in_review",
            request.employee_id,
            request.submitted_by,
            request.effective_date,
            asdict(request),
            approval["approval_request_id"],
        )
        self.control_plane.repository.append_row(self.WORKFLOW_COLLECTION, row)
        self._audit("MANAGER_CHANGE_SUBMITTED", actor, workflow_id, None, row)
        self._notify_approval_required(approval)
        return self._public_workflow_row({**row, "approval": approval})

    def submit_promotion(self, request: PromotionRequest, actor: ActorContext | None = None) -> dict[str, Any]:
        self._ensure_default_approval_rules()
        errors, context = self._promotion_errors(request)
        if errors:
            return self._blocked_payload("promotion", errors, context)
        workflow_id = self._next_workflow_id()
        approval = self._create_approval_request(
            workflow_id=workflow_id,
            workflow_type="promotion",
            target_type="worker",
            target_id=request.employee_id,
            requested_by_user_id=request.submitted_by,
            title=f"Promotion for {request.employee_id}",
            request_payload=asdict(request),
            actor=actor,
        )
        row = self._workflow_row(
            workflow_id,
            "promotion",
            "in_review",
            request.employee_id,
            request.submitted_by,
            request.effective_date,
            asdict(request),
            approval["approval_request_id"],
        )
        self.control_plane.repository.append_row(self.WORKFLOW_COLLECTION, row)
        self._audit("PROMOTION_SUBMITTED", actor, workflow_id, None, row)
        self._notify_approval_required(approval)
        return self._public_workflow_row({**row, "approval": approval})

    def submit_compensation_change(
        self,
        request: CompensationChangeRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self._ensure_default_approval_rules()
        errors, context = self._compensation_change_errors(request)
        if errors:
            return self._blocked_payload("compensation_change", errors, context, include_sensitive=False)
        workflow_id = self._next_workflow_id()
        approval = self._create_approval_request(
            workflow_id=workflow_id,
            workflow_type="compensation_change",
            target_type="worker",
            target_id=request.employee_id,
            requested_by_user_id=request.submitted_by,
            title=f"Compensation change for {request.employee_id}",
            request_payload=asdict(request),
            actor=actor,
        )
        row = self._workflow_row(
            workflow_id,
            "compensation_change",
            "in_review",
            request.employee_id,
            request.submitted_by,
            request.effective_date,
            asdict(request),
            approval["approval_request_id"],
            sensitive=True,
        )
        self.control_plane.repository.append_row(self.WORKFLOW_COLLECTION, row)
        self._audit("COMPENSATION_CHANGE_SUBMITTED", actor, workflow_id, None, row)
        self._notify_approval_required(approval)
        return self._public_workflow_row({**row, "approval": approval}, include_sensitive=False)

    def complete_approved_workflow(self, approval_request_id: str, actor: ActorContext | None = None) -> dict[str, Any] | None:
        row = self._workflow_by_approval(approval_request_id)
        if row is None:
            return None
        approval = self.control_plane.approval_request_detail(approval_request_id)
        if approval.get("state") != "approved":
            return self._public_workflow_row(row, include_sensitive=self._actor_can_read_sensitive(actor))
        if row.get("state") == "completed":
            return self._public_workflow_row(row, include_sensitive=self._actor_can_read_sensitive(actor))
        before = dict(row)
        request_payload = row.get("request_payload", {})
        if row.get("workflow_type") == "manager_change":
            after_payload = self._complete_manager_change(row, request_payload)
            event_type = "MANAGER_CHANGE_COMPLETED"
        elif row.get("workflow_type") == "promotion":
            after_payload = self._complete_promotion(row, request_payload)
            event_type = "PROMOTION_COMPLETED"
        elif row.get("workflow_type") == "compensation_change":
            if actor and "compensation.approve" not in actor.permissions and "compensation.manage" not in actor.permissions:
                raise ControlPlaneValidationError("compensation.approve is required to complete compensation changes.")
            after_payload = self._complete_compensation_change(row, request_payload)
            event_type = "COMPENSATION_CHANGE_COMPLETED"
        else:
            return None
        updated = {
            **row,
            "state": "completed",
            "completed_at": self._now_utc_iso(),
            "updated_at": self._now_utc_iso(),
            "completion_payload": after_payload,
        }
        self.control_plane.repository.replace_row(self.WORKFLOW_COLLECTION, "workflow_id", row["workflow_id"], updated)
        try:
            self.control_plane.complete_approval_request(approval_request_id, actor=actor)
        except ControlPlaneValidationError:
            pass
        self._audit(event_type, actor, row["workflow_id"], before, updated)
        self._notify_terminal(updated, "workflow_completed")
        self._emit_domain_event_hook(updated)
        return self._public_workflow_row(updated, include_sensitive=self._actor_can_read_sensitive(actor))

    def mark_rejected_workflow(self, approval_request_id: str, actor: ActorContext | None = None) -> dict[str, Any] | None:
        row = self._workflow_by_approval(approval_request_id)
        if row is None or row.get("state") == "rejected":
            return None if row is None else self._public_workflow_row(row, include_sensitive=self._actor_can_read_sensitive(actor))
        before = dict(row)
        updated = {
            **row,
            "state": "rejected",
            "rejected_at": self._now_utc_iso(),
            "updated_at": self._now_utc_iso(),
        }
        self.control_plane.repository.replace_row(self.WORKFLOW_COLLECTION, "workflow_id", row["workflow_id"], updated)
        event_type = f"{str(row.get('workflow_type', '')).upper()}_REJECTED"
        self._audit(event_type, actor, row["workflow_id"], before, updated)
        self._notify_terminal(updated, "workflow_rejected")
        return self._public_workflow_row(updated, include_sensitive=self._actor_can_read_sensitive(actor))

    def _manager_change_errors(self, request: ManagerChangeRequest) -> tuple[list[str], dict[str, Any]]:
        errors: list[str] = []
        employee = self.repository.find_worker(request.employee_id)
        proposed_manager = self.repository.find_worker(request.proposed_manager_id)
        current_manager = self.repository.find_worker(request.current_manager_id)
        manager_row = self._current_manager_row(request.employee_id)
        if employee is None:
            errors.append("employee_id was not found.")
        elif employee.get("current_status") != "active":
            errors.append("employee must be active.")
        if current_manager is None:
            errors.append("current_manager_id was not found.")
        if manager_row and manager_row.get("manager_worker_id") != request.current_manager_id:
            errors.append("current_manager_id does not match the current primary manager relationship.")
        if proposed_manager is None:
            errors.append("proposed_manager_id was not found.")
        elif proposed_manager.get("current_status") != "active":
            errors.append("proposed manager must be active.")
        if request.employee_id == request.proposed_manager_id:
            errors.append("employee cannot manage themselves.")
        if self._parse_iso_date(request.effective_date) is None:
            errors.append("effective_date must be an ISO date.")
        if not request.business_reason.strip():
            errors.append("business_reason is required.")
        if not request.submitted_by.strip():
            errors.append("submitted_by is required.")
        if not errors and self._would_create_manager_cycle(request.employee_id, request.proposed_manager_id):
            errors.append("circular manager relationship is not allowed.")
        return errors, {
            "employee": employee,
            "current_manager": current_manager,
            "proposed_manager": proposed_manager,
            "manager_relationship": manager_row,
        }

    def _promotion_errors(self, request: PromotionRequest) -> tuple[list[str], dict[str, Any]]:
        errors: list[str] = []
        employee = self.repository.find_worker(request.employee_id)
        assignment = self.repository.find_current_assignment_by_worker(request.employee_id)
        current_job = self.repository.find_job_profile(request.current_job_id)
        proposed_job = self.repository.find_job_profile(request.proposed_job_id)
        if employee is None:
            errors.append("employee_id was not found.")
        elif employee.get("current_status") != "active":
            errors.append("employee must be active.")
        if assignment is None:
            errors.append("current assignment was not found.")
        elif assignment.get("job_profile_id") != request.current_job_id:
            errors.append("current_job_id does not match the current assignment.")
        if current_job is None:
            errors.append("current_job_id was not found.")
        if proposed_job is None:
            errors.append("proposed_job_id was not found.")
        if self._parse_iso_date(request.effective_date) is None:
            errors.append("effective_date must be an ISO date.")
        if not request.business_reason.strip():
            errors.append("business_reason is required.")
        return errors, {
            "employee": employee,
            "assignment": assignment,
            "current_job": current_job,
            "proposed_job": proposed_job,
        }

    def _compensation_change_errors(self, request: CompensationChangeRequest) -> tuple[list[str], dict[str, Any]]:
        errors: list[str] = []
        employee = self.repository.find_worker(request.employee_id)
        assignment = self.repository.find_current_assignment_by_worker(request.employee_id)
        current_comp = self._current_compensation_row(request.employee_id)
        current_value = self._parse_money(request.current_compensation)
        proposed_value = self._parse_money(request.proposed_compensation)
        if employee is None:
            errors.append("employee_id was not found.")
        elif employee.get("current_status") != "active":
            errors.append("employee must be active.")
        if assignment is None:
            errors.append("current assignment was not found.")
        if current_comp is None:
            errors.append("current compensation row was not found.")
        if current_value is None or current_value < 0:
            errors.append("current_compensation must be numeric and greater than or equal to 0.")
        if proposed_value is None or proposed_value <= 0:
            errors.append("proposed_compensation must be numeric and greater than 0.")
        if not request.currency.strip():
            errors.append("currency is required.")
        if not request.pay_frequency.strip():
            errors.append("pay_frequency is required.")
        if self._parse_iso_date(request.effective_date) is None:
            errors.append("effective_date must be an ISO date.")
        if not request.reason_code.strip():
            errors.append("reason_code is required.")
        if not request.business_justification.strip():
            errors.append("business_justification is required.")
        return errors, {
            "employee": employee,
            "assignment": assignment,
            "current_compensation": current_comp,
        }

    def _complete_manager_change(self, row: dict[str, Any], request_payload: dict[str, Any]) -> dict[str, Any]:
        timestamp = self._now_utc_iso()
        operation_id = row["workflow_id"]
        effective_date = request_payload["effective_date"]
        end_date = self._day_before(effective_date)
        manager_rows = self.repository.read_rows("adp_managers")
        current = self._current_manager_row(request_payload["employee_id"])
        before = dict(current or {})
        if current:
            for item in manager_rows:
                if item.get("manager_relationship_id") == current.get("manager_relationship_id"):
                    item["effective_end_date"] = end_date
                    item["is_current"] = "false"
                    self._touch(item, operation_id, timestamp, "inactive")
                    break
        new_id = self.repository.generate_next_manager_relationship_id()
        new_row = self._meta(
            {
                "manager_relationship_id": new_id,
                "worker_id": request_payload["employee_id"],
                "manager_worker_id": request_payload["proposed_manager_id"],
                "relationship_type": (current or {}).get("relationship_type", "primary"),
                "effective_start_date": effective_date,
                "effective_end_date": "",
                "is_current": "true",
            },
            source_record_id=new_id,
            operation_id=operation_id,
            timestamp=timestamp,
        )
        manager_rows.append(new_row)
        self.repository.write_rows("adp_managers", manager_rows)
        return {"before_manager_relationship": before, "created_manager_relationship": new_row}

    def _complete_promotion(self, row: dict[str, Any], request_payload: dict[str, Any]) -> dict[str, Any]:
        timestamp = self._now_utc_iso()
        operation_id = row["workflow_id"]
        effective_date = request_payload["effective_date"]
        end_date = self._day_before(effective_date)
        assignment = self.repository.find_current_assignment_by_worker(request_payload["employee_id"])
        if assignment is None:
            raise ControlPlaneValidationError("current assignment was not found.")
        assignment_rows = self.repository.read_rows("adp_worker_assignments")
        for item in assignment_rows:
            if item.get("assignment_id") == assignment.get("assignment_id"):
                item["effective_end_date"] = end_date
                item["is_current"] = "false"
                self._touch(item, operation_id, timestamp, "inactive")
                break
        new_assignment_id = self.repository.generate_next_assignment_id()
        new_assignment = dict(assignment)
        new_assignment.update(
            {
                "assignment_id": new_assignment_id,
                "job_profile_id": request_payload["proposed_job_id"],
                "assignment_status": "active",
                "effective_start_date": effective_date,
                "effective_end_date": "",
                "is_current": "true",
            }
        )
        new_assignment = self._meta(
            new_assignment,
            source_record_id=new_assignment_id,
            operation_id=operation_id,
            timestamp=timestamp,
        )
        assignment_rows.append(new_assignment)
        self.repository.write_rows("adp_worker_assignments", assignment_rows)
        promotion_id = self.repository.generate_next_promotion_event_id()
        promotion_row = self._meta(
            {
                "promotion_event_id": promotion_id,
                "worker_id": request_payload["employee_id"],
                "event_date": effective_date,
                "from_job_profile_id": request_payload["current_job_id"],
                "to_job_profile_id": request_payload["proposed_job_id"],
                "compensation_change_pct": "0.0000",
                "reason": request_payload["business_reason"],
            },
            source_record_id=promotion_id,
            operation_id=operation_id,
            timestamp=timestamp,
        )
        self.repository.append_rows("adp_promotion_events", [promotion_row])
        return {
            "closed_assignment": assignment,
            "created_assignment": new_assignment,
            "promotion_event": promotion_row,
        }

    def _complete_compensation_change(self, row: dict[str, Any], request_payload: dict[str, Any]) -> dict[str, Any]:
        timestamp = self._now_utc_iso()
        operation_id = row["workflow_id"]
        effective_date = request_payload["effective_date"]
        end_date = self._day_before(effective_date)
        current = self._current_compensation_row(request_payload["employee_id"])
        assignment = self.repository.find_current_assignment_by_worker(request_payload["employee_id"])
        if current is None or assignment is None:
            raise ControlPlaneValidationError("current compensation and assignment are required.")
        comp_rows = self.repository.read_rows("adp_compensation")
        for item in comp_rows:
            if item.get("compensation_id") == current.get("compensation_id"):
                item["effective_end_date"] = end_date
                item["is_current"] = "false"
                self._touch(item, operation_id, timestamp, "inactive")
                break
        new_comp_id = self.repository.generate_next_compensation_id()
        proposed = self._parse_money(request_payload["proposed_compensation"]) or 0.0
        current_pay_type = current.get("pay_type", "salary")
        if current_pay_type == "hourly":
            hourly_rate = proposed
            annual_salary = proposed * 2080
        else:
            annual_salary = proposed
            hourly_rate = proposed / 2080
        new_row = self._meta(
            {
                "compensation_id": new_comp_id,
                "worker_id": request_payload["employee_id"],
                "job_profile_id": assignment.get("job_profile_id", current.get("job_profile_id", "")),
                "pay_type": current_pay_type,
                "currency": request_payload["currency"],
                "hourly_rate": f"{hourly_rate:.2f}",
                "annual_salary": f"{annual_salary:.2f}",
                "pay_frequency": request_payload["pay_frequency"],
                "effective_start_date": effective_date,
                "effective_end_date": "",
                "is_current": "true",
            },
            source_record_id=new_comp_id,
            operation_id=operation_id,
            timestamp=timestamp,
        )
        comp_rows.append(new_row)
        self.repository.write_rows("adp_compensation", comp_rows)
        return {"closed_compensation": current, "created_compensation": new_row}

    def _create_approval_request(
        self,
        *,
        workflow_id: str,
        workflow_type: str,
        target_type: str,
        target_id: str,
        requested_by_user_id: str,
        title: str,
        request_payload: dict[str, Any],
        actor: ActorContext | None,
    ) -> dict[str, Any]:
        return self.control_plane.create_approval_request(
            ApprovalRequestCreate(
                workflow_type=workflow_type,
                target_type=target_type,
                target_id=target_id,
                target_employee_id=target_id,
                requested_by_user_id=requested_by_user_id,
                title=title,
                request_payload=request_payload,
                request_id=workflow_id,
                correlation_id=workflow_id,
                auto_submit=True,
                metadata={"employee_workflow_id": workflow_id},
            ),
            actor=actor,
        )

    def _ensure_default_approval_rules(self) -> None:
        self.control_plane.ensure_seed_data()
        existing = self.control_plane.repository.read_collection("approval_rules")
        active_by_type = {row.get("workflow_type") for row in existing if row.get("status", "active") == "active"}
        for workflow_type, step_name, approver_user_id in [
            ("manager_change", "HR manager-change review", "USR_HR_ADMIN"),
            ("promotion", "HR promotion review", "USR_HR_ADMIN"),
            ("compensation_change", "Compensation review", "USR_HR_ADMIN"),
        ]:
            if workflow_type in active_by_type:
                continue
            self.control_plane.upsert_approval_rule(
                ApprovalRuleRequest(
                    workflow_type=workflow_type,
                    approver_type="static_user",
                    approver_user_id=approver_user_id,
                    step_name=step_name,
                )
            )

    def _notify_approval_required(self, approval: dict[str, Any]) -> None:
        title = approval.get("title", approval.get("approval_request_id", "workflow"))
        values = {"workflow_type": approval.get("workflow_type", "workflow"), "title": title}
        for user_id in approval.get("current_approver_user_ids", []):
            self.control_plane.enqueue_from_template(
                template_key="approval_required",
                recipient_user_id=user_id,
                values=values,
                idempotency_key=f"approval-required-{approval.get('approval_request_id')}-{user_id}",
                workflow_id=approval.get("approval_request_id"),
                request_id=approval.get("approval_request_id"),
            )

    def _notify_terminal(self, row: dict[str, Any], template_key: str) -> None:
        submitted_by = row.get("submitted_by", "")
        if not submitted_by:
            return
        try:
            self.control_plane.enqueue_from_template(
                template_key=template_key,
                recipient_user_id=submitted_by,
                values={"workflow_type": row.get("workflow_type", "workflow"), "title": row.get("workflow_id", "workflow")},
                idempotency_key=f"{template_key}-{row.get('workflow_id')}-{submitted_by}",
                workflow_id=row.get("approval_request_id"),
                request_id=row.get("workflow_id"),
            )
        except ControlPlaneNotFoundError:
            return

    def _workflow_row(
        self,
        workflow_id: str,
        workflow_type: str,
        state: str,
        employee_id: str,
        submitted_by: str,
        effective_date: str,
        request_payload: dict[str, Any],
        approval_request_id: str,
        *,
        sensitive: bool = False,
    ) -> dict[str, Any]:
        timestamp = self._now_utc_iso()
        return {
            "workflow_id": workflow_id,
            "workflow_type": workflow_type,
            "state": state,
            "employee_id": employee_id,
            "submitted_by": submitted_by,
            "effective_date": effective_date,
            "approval_request_id": approval_request_id,
            "request_payload": request_payload,
            "completion_payload": {},
            "sensitive": sensitive,
            "created_at": timestamp,
            "updated_at": timestamp,
        }

    def _public_workflow_row(self, row: dict[str, Any], *, include_sensitive: bool = False) -> dict[str, Any]:
        payload = dict(row)
        if payload.get("sensitive") and not include_sensitive:
            payload["request_payload"] = self.control_plane._redacted(payload.get("request_payload", {}))
            payload["completion_payload"] = self.control_plane._redacted(payload.get("completion_payload", {}))
        return payload

    def _blocked_payload(
        self,
        workflow_type: str,
        errors: list[str],
        context: dict[str, Any],
        *,
        include_sensitive: bool = True,
    ) -> dict[str, Any]:
        payload = {
            "status": "blocked",
            "workflow_type": workflow_type,
            "blocking_errors": errors,
            "context": context,
        }
        return payload if include_sensitive else self.control_plane._redacted(payload)

    def _workflow_by_approval(self, approval_request_id: str) -> dict[str, Any] | None:
        for row in self.control_plane.repository.read_collection(self.WORKFLOW_COLLECTION):
            if row.get("approval_request_id") == approval_request_id:
                return row
        return None

    def _current_manager_row(self, worker_id: str) -> dict[str, str] | None:
        for row in self.repository.read_rows("adp_managers"):
            if row.get("worker_id") == worker_id and row.get("is_current") == "true":
                return row
        return None

    def _current_compensation_row(self, worker_id: str) -> dict[str, str] | None:
        for row in self.repository.read_rows("adp_compensation"):
            if row.get("worker_id") == worker_id and row.get("is_current") == "true":
                return row
        return None

    def _would_create_manager_cycle(self, employee_id: str, proposed_manager_id: str) -> bool:
        manager_by_worker = {
            row.get("worker_id"): row.get("manager_worker_id")
            for row in self.repository.read_rows("adp_managers")
            if row.get("is_current") == "true"
        }
        manager_by_worker[employee_id] = proposed_manager_id
        seen: set[str] = set()
        cursor = proposed_manager_id
        while cursor:
            if cursor == employee_id:
                return True
            if cursor in seen:
                return True
            seen.add(cursor)
            cursor = manager_by_worker.get(cursor, "")
        return False

    def _audit(
        self,
        event_type: str,
        actor: ActorContext | None,
        workflow_id: str,
        before: Any,
        after: Any,
    ) -> None:
        self.control_plane.append_audit_event(
            event_type=event_type,
            actor=actor,
            target_type="employee_workflow",
            target_id=workflow_id,
            workflow_id=workflow_id,
            request_id=workflow_id,
            before_snapshot=before,
            after_snapshot=after,
        )

    def _emit_domain_event_hook(self, row: dict[str, Any]) -> None:
        """Placeholder for Sprint 19 event hooks without introducing an event bus now."""

    def _next_workflow_id(self) -> str:
        max_number = 0
        for row in self.control_plane.repository.read_collection(self.WORKFLOW_COLLECTION):
            value = str(row.get("workflow_id", ""))
            if value.startswith("EWF") and value[3:].isdigit():
                max_number = max(max_number, int(value[3:]))
        return f"EWF{max_number + 1:06d}"

    def _actor_can_read_sensitive(self, actor: ActorContext | None) -> bool:
        permissions = actor.permissions if actor else ()
        return "compensation.read" in permissions or "compensation.manage" in permissions

    def _meta(
        self,
        row: dict[str, Any],
        *,
        source_record_id: str,
        operation_id: str,
        timestamp: str,
        record_status: str = "active",
    ) -> dict[str, str]:
        enriched = {key: str(value) for key, value in row.items()}
        enriched["source_system"] = "adp_like"
        enriched["source_record_id"] = source_record_id
        for field_name in ["created_at", "updated_at", "source_created_at", "source_updated_at", "extracted_at", "generated_at"]:
            enriched[field_name] = timestamp
        enriched["ingestion_batch_id"] = operation_id
        enriched["extraction_batch_id"] = operation_id
        enriched["record_status"] = record_status
        return enriched

    @staticmethod
    def _touch(row: dict[str, Any], operation_id: str, timestamp: str, record_status: str = "active") -> None:
        for field_name in ["updated_at", "source_updated_at", "extracted_at", "generated_at"]:
            if field_name in row:
                row[field_name] = timestamp
        for field_name in ["ingestion_batch_id", "extraction_batch_id"]:
            if field_name in row:
                row[field_name] = operation_id
        if "record_status" in row:
            row["record_status"] = record_status

    @staticmethod
    def _parse_iso_date(value: str | None) -> date | None:
        try:
            return date.fromisoformat(str(value or "").strip())
        except ValueError:
            return None

    @staticmethod
    def _parse_money(value: Any) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _day_before(cls, value: str) -> str:
        parsed = cls._parse_iso_date(value)
        if parsed is None:
            return ""
        return (parsed - timedelta(days=1)).isoformat()

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

