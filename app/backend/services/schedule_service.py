"""Schedule Builder foundation for dated employee shift blocks."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timezone
from typing import Any

from .control_plane_service import ActorContext, ControlPlaneService, ControlPlaneValidationError
from .workforce_repository import WorkforceCsvRepository


@dataclass(frozen=True)
class ScheduleBlockRequest:
    employee_id: str
    date: str
    start_time: str
    end_time: str
    location: str
    department: str
    role_or_job: str
    status: str = "scheduled"
    created_by: str = "USR_HR_ADMIN"
    updated_by: str = ""
    schedule_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ScheduleBlockCancelRequest:
    updated_by: str = "USR_HR_ADMIN"
    cancel_reason: str = ""


class ScheduleBuilderService:
    """CSV-backed schedule block operations for weekly calendar UI workflows."""

    TABLE_NAME = "employee_schedule_blocks"
    ACTIVE_STATUSES = {"scheduled", "confirmed", "draft"}
    VALID_STATUSES = {"draft", "scheduled", "confirmed", "cancelled"}

    def __init__(
        self,
        repository: WorkforceCsvRepository | None = None,
        control_plane: ControlPlaneService | None = None,
    ) -> None:
        self.repository = repository or WorkforceCsvRepository()
        self.control_plane = control_plane or ControlPlaneService()

    def list_schedule_blocks(
        self,
        *,
        start_date: str | None = None,
        end_date: str | None = None,
        employee_id: str | None = None,
        department: str | None = None,
        location: str | None = None,
        limit: int = 250,
        offset: int = 0,
    ) -> dict[str, Any]:
        rows = self.repository.read_rows(self.TABLE_NAME)
        start = self._parse_date(start_date) if start_date else None
        end = self._parse_date(end_date) if end_date else None
        filtered: list[dict[str, str]] = []
        for row in rows:
            row_date = self._parse_date(row.get("date"))
            if start and row_date and row_date < start:
                continue
            if end and row_date and row_date > end:
                continue
            if employee_id and row.get("employee_id") != employee_id:
                continue
            if department and row.get("department") != department:
                continue
            if location and row.get("location") != location:
                continue
            filtered.append(row)
        filtered.sort(key=lambda item: (item.get("date", ""), item.get("start_time", ""), item.get("employee_id", "")))
        return {
            "status": "ok",
            "table": self.TABLE_NAME,
            "count": len(filtered),
            "limit": limit,
            "offset": offset,
            "rows": filtered[offset : offset + limit],
        }

    def create_schedule_block(
        self,
        request: ScheduleBlockRequest,
        *,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        schedule_id = request.schedule_id.strip() or self.repository.generate_next_employee_schedule_block_id()
        existing = self.repository.find_employee_schedule_block(schedule_id)
        if existing is not None:
            requested = {
                "employee_id": request.employee_id.strip(),
                "date": request.date.strip(),
                "start_time": request.start_time.strip(),
                "end_time": request.end_time.strip(),
                "location": request.location.strip(),
                "department": request.department.strip(),
                "role_or_job": request.role_or_job.strip(),
                "status": self._status_key(request.status),
            }
            existing_projection = {key: existing.get(key, "") for key in requested}
            if existing_projection == requested:
                return {
                    "status": "completed",
                    "operation_type": "schedule_created",
                    "schedule_id": schedule_id,
                    "created_schedule": existing,
                    "blocking_errors": [],
                    "warnings": [],
                    "idempotent_replay": True,
                }
            return self._blocked_payload("schedule_create", ["schedule_id already exists with different values."], {"existing_schedule": existing})
        errors, context = self._validate_request(request)
        if errors:
            return self._blocked_payload("schedule_create", errors, context)
        timestamp = self._now_utc_iso()
        row = self._with_source_metadata(
            {
                "schedule_id": schedule_id,
                "employee_id": request.employee_id.strip(),
                "date": request.date.strip(),
                "start_time": request.start_time.strip(),
                "end_time": request.end_time.strip(),
                "location": request.location.strip(),
                "department": request.department.strip(),
                "role_or_job": request.role_or_job.strip(),
                "status": self._status_key(request.status),
                "created_by": request.created_by.strip(),
                "updated_by": (request.updated_by or request.created_by).strip(),
                "created_at": timestamp,
                "updated_at": timestamp,
            },
            source_record_id=schedule_id,
            operation_id=f"schedule_create_{schedule_id}",
            timestamp=timestamp,
        )
        self.repository.append_rows(self.TABLE_NAME, [row])
        self._audit("SCHEDULE_BLOCK_CREATED", actor, schedule_id, None, row)
        self._emit_schedule_event(row, actor, "created")
        return {
            "status": "completed",
            "operation_type": "schedule_created",
            "schedule_id": schedule_id,
            "created_schedule": row,
            "blocking_errors": [],
            "warnings": [],
        }

    def update_schedule_block(
        self,
        schedule_id: str,
        request: ScheduleBlockRequest,
        *,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        existing = self.repository.find_employee_schedule_block(schedule_id)
        if existing is None:
            raise ControlPlaneValidationError(f"schedule_id {schedule_id} was not found.")
        if self._status_key(existing.get("status")) == "cancelled":
            return self._blocked_payload("schedule_update", ["cancelled schedule blocks cannot be edited."], {"existing_schedule": existing})
        errors, context = self._validate_request(request, existing_schedule_id=schedule_id)
        if errors:
            return self._blocked_payload("schedule_update", errors, {**context, "existing_schedule": existing})
        before = dict(existing)
        timestamp = self._now_utc_iso()
        updated = {
            **existing,
            "employee_id": request.employee_id.strip(),
            "date": request.date.strip(),
            "start_time": request.start_time.strip(),
            "end_time": request.end_time.strip(),
            "location": request.location.strip(),
            "department": request.department.strip(),
            "role_or_job": request.role_or_job.strip(),
            "status": self._status_key(request.status),
            "updated_by": (request.updated_by or request.created_by).strip(),
        }
        self._touch(updated, operation_id=f"schedule_update_{schedule_id}", timestamp=timestamp)
        rows = self.repository.read_rows(self.TABLE_NAME)
        for index, row in enumerate(rows):
            if row.get("schedule_id") == schedule_id:
                rows[index] = updated
                break
        self.repository.write_rows(self.TABLE_NAME, rows)
        self._audit("SCHEDULE_BLOCK_UPDATED", actor, schedule_id, before, updated)
        self._emit_schedule_event(updated, actor, "updated")
        return {
            "status": "completed",
            "operation_type": "schedule_updated",
            "schedule_id": schedule_id,
            "updated_schedule": updated,
            "blocking_errors": [],
            "warnings": [],
        }

    def cancel_schedule_block(
        self,
        schedule_id: str,
        request: ScheduleBlockCancelRequest,
        *,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        existing = self.repository.find_employee_schedule_block(schedule_id)
        if existing is None:
            raise ControlPlaneValidationError(f"schedule_id {schedule_id} was not found.")
        if self._status_key(existing.get("status")) == "cancelled":
            return self._blocked_payload("schedule_cancel", ["schedule block is already cancelled."], {"existing_schedule": existing})
        before = dict(existing)
        timestamp = self._now_utc_iso()
        updated = {
            **existing,
            "status": "cancelled",
            "cancel_reason": request.cancel_reason.strip(),
            "updated_by": request.updated_by.strip(),
        }
        self._touch(updated, operation_id=f"schedule_cancel_{schedule_id}", timestamp=timestamp)
        rows = self.repository.read_rows(self.TABLE_NAME)
        for index, row in enumerate(rows):
            if row.get("schedule_id") == schedule_id:
                rows[index] = updated
                break
        self.repository.write_rows(self.TABLE_NAME, rows)
        self._audit("SCHEDULE_BLOCK_CANCELLED", actor, schedule_id, before, updated)
        self._emit_schedule_event(updated, actor, "cancelled")
        return {
            "status": "completed",
            "operation_type": "schedule_cancelled",
            "schedule_id": schedule_id,
            "updated_schedule": updated,
            "blocking_errors": [],
            "warnings": [],
        }

    def _validate_request(
        self,
        request: ScheduleBlockRequest,
        *,
        existing_schedule_id: str | None = None,
    ) -> tuple[list[str], dict[str, Any]]:
        errors: list[str] = []
        employee = self.repository.find_worker(request.employee_id)
        department = self.repository.find_department(request.department)
        location = self.repository.find_site(request.location)
        schedule_date = self._parse_date(request.date)
        start_time = self._parse_time(request.start_time)
        end_time = self._parse_time(request.end_time)
        status = self._status_key(request.status)
        if employee is None:
            errors.append("employee_id was not found.")
        elif employee.get("current_status") != "active":
            errors.append("employee must be active.")
        if schedule_date is None:
            errors.append("date must be an ISO date.")
        if start_time is None:
            errors.append("start_time must be HH:MM.")
        if end_time is None:
            errors.append("end_time must be HH:MM.")
        if start_time and end_time and start_time >= end_time:
            errors.append("start_time must be before end_time.")
        if department is None:
            errors.append("department must reference an existing department_id.")
        if location is None:
            errors.append("location must reference an existing site_id.")
        if not request.role_or_job.strip():
            errors.append("role_or_job is required.")
        if status not in self.VALID_STATUSES:
            errors.append("status must be draft, scheduled, confirmed, or cancelled.")
        if (
            request.employee_id.strip()
            and schedule_date
            and start_time
            and end_time
            and status in self.ACTIVE_STATUSES
            and self._has_overlap(
                request.employee_id.strip(),
                schedule_date,
                start_time,
                end_time,
                existing_schedule_id=existing_schedule_id,
            )
        ):
            errors.append("employee already has an overlapping schedule block.")
        return errors, {
            "employee": employee,
            "department": department,
            "location": location,
            "schedule_date": request.date,
        }

    def _has_overlap(
        self,
        employee_id: str,
        schedule_date: date,
        start_time: time,
        end_time: time,
        *,
        existing_schedule_id: str | None = None,
    ) -> bool:
        for row in self.repository.read_rows(self.TABLE_NAME):
            if existing_schedule_id and row.get("schedule_id") == existing_schedule_id:
                continue
            if row.get("employee_id") != employee_id:
                continue
            if self._status_key(row.get("status")) not in self.ACTIVE_STATUSES:
                continue
            row_date = self._parse_date(row.get("date"))
            row_start = self._parse_time(row.get("start_time"))
            row_end = self._parse_time(row.get("end_time"))
            if row_date != schedule_date or row_start is None or row_end is None:
                continue
            if start_time < row_end and end_time > row_start:
                return True
        return False

    def _blocked_payload(self, operation_type: str, errors: list[str], context: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "blocked",
            "operation_type": operation_type,
            "blocking_errors": errors,
            "warnings": [],
            "context": context,
        }

    def _audit(
        self,
        event_type: str,
        actor: ActorContext | None,
        schedule_id: str,
        before: dict[str, Any] | None,
        after: dict[str, Any],
    ) -> None:
        self.control_plane.append_audit_event(
            event_type=event_type,
            actor=actor,
            target_type="schedule_block",
            target_id=schedule_id,
            workflow_id=schedule_id,
            request_id=schedule_id,
            before_snapshot=before,
            after_snapshot=after,
        )

    def _emit_schedule_event(self, schedule: dict[str, Any], actor: ActorContext | None, change_type: str) -> None:
        self.control_plane.emit_data_event(
            event_type="schedule.changed",
            aggregate_type="schedule_block",
            aggregate_id=schedule.get("schedule_id", ""),
            actor=actor,
            request_id=schedule.get("schedule_id", ""),
            payload={
                "schedule_id": schedule.get("schedule_id", ""),
                "employee_id": schedule.get("employee_id", ""),
                "date": schedule.get("date", ""),
                "status": schedule.get("status", ""),
                "change_type": change_type,
            },
            sensitivity_classification="employee_pii",
        )

    def _with_source_metadata(
        self,
        row: dict[str, Any],
        *,
        source_record_id: str,
        operation_id: str,
        timestamp: str,
    ) -> dict[str, str]:
        enriched = {key: str(value) for key, value in row.items()}
        enriched["source_system"] = "adp_like"
        enriched["source_record_id"] = source_record_id
        for field_name in ["created_at", "updated_at", "source_created_at", "source_updated_at", "extracted_at", "generated_at"]:
            enriched[field_name] = timestamp
        enriched["ingestion_batch_id"] = operation_id
        enriched["extraction_batch_id"] = operation_id
        enriched["record_status"] = "active"
        return enriched

    @staticmethod
    def _touch(row: dict[str, str], *, operation_id: str, timestamp: str) -> None:
        for field_name in ["updated_at", "source_updated_at", "extracted_at", "generated_at"]:
            if field_name in row:
                row[field_name] = timestamp
        for field_name in ["ingestion_batch_id", "extraction_batch_id"]:
            if field_name in row:
                row[field_name] = operation_id

    @staticmethod
    def _parse_date(value: str | None) -> date | None:
        try:
            return date.fromisoformat(str(value or "").strip())
        except ValueError:
            return None

    @staticmethod
    def _parse_time(value: str | None) -> time | None:
        try:
            return time.fromisoformat(str(value or "").strip())
        except ValueError:
            return None

    @staticmethod
    def _status_key(value: Any) -> str:
        return " ".join(str(value or "").strip().lower().replace("-", "_").split())

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
