"""Adapters for mapping simulator lifecycle events into workflow requests."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Mapping

from .models import OperationContext, WorkerTerminationRequest, WorkerTransferRequest


@dataclass(frozen=True)
class SimulatorTransferInput:
    """Source data selected by the incremental simulator for a transfer event."""

    selected_worker: Mapping[str, Any]
    current_assignment: Mapping[str, Any]
    current_position: Mapping[str, Any]
    target_department: Mapping[str, Any]
    business_date: date | datetime | str
    batch_id: str
    cycle: int
    seed: int
    transfer_reason: str = "Incremental site staffing balance"
    create_position: bool = True
    target_position: Mapping[str, Any] | None = None
    step: int | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SimulatorTerminationInput:
    """Source data selected by the incremental simulator for a termination event."""

    selected_worker: Mapping[str, Any]
    current_assignment: Mapping[str, Any]
    current_position: Mapping[str, Any]
    business_date: date | datetime | str
    batch_id: str
    cycle: int
    seed: int
    termination_type: str
    termination_reason: str
    eligible_for_rehire: bool | str
    last_day_worked: date | datetime | str | None = None
    manager_relationship: Mapping[str, Any] | None = None
    step: int | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


class SimulatorTransferAdapter:
    """Build shared transfer workflow requests from simulator transfer selections."""

    source = "incremental_mutations"
    trigger = "automation"
    actor_label = "incremental_simulator"

    def to_worker_transfer_request(self, transfer_input: SimulatorTransferInput) -> WorkerTransferRequest:
        worker_id = self._first_nonempty(
            transfer_input.selected_worker.get("worker_id"),
            transfer_input.current_assignment.get("worker_id"),
        )
        if not worker_id:
            raise ValueError("selected_worker.worker_id or current_assignment.worker_id is required")

        target_department_id = str(transfer_input.target_department.get("department_id", "")).strip()
        if not target_department_id:
            raise ValueError("target_department.department_id is required")

        target_position_id = ""
        if transfer_input.target_position is not None:
            target_position_id = str(transfer_input.target_position.get("position_id", "")).strip()
        metadata = self._metadata(transfer_input, worker_id=worker_id, target_department_id=target_department_id)

        return WorkerTransferRequest(
            worker_id=worker_id,
            target_department_id=target_department_id,
            effective_date=self._iso_date(transfer_input.business_date),
            transfer_reason=str(transfer_input.transfer_reason or "").strip(),
            target_position_id=target_position_id or None,
            create_position=bool(transfer_input.create_position),
            trigger=self.trigger,
            source=self.source,
            request_id=transfer_input.batch_id,
            actor_label=self.actor_label,
            metadata=metadata,
        )

    def to_operation_context(self, transfer_input: SimulatorTransferInput) -> OperationContext:
        """Return the operation context implied by the mapped transfer request."""

        return self.to_worker_transfer_request(transfer_input).operation_context()

    def _metadata(
        self,
        transfer_input: SimulatorTransferInput,
        *,
        worker_id: str,
        target_department_id: str,
    ) -> dict[str, Any]:
        current_assignment = dict(transfer_input.current_assignment)
        current_position = dict(transfer_input.current_position)
        target_department = dict(transfer_input.target_department)
        metadata = {
            "batch_id": transfer_input.batch_id,
            "cycle": transfer_input.cycle,
            "seed": transfer_input.seed,
            "step": transfer_input.step,
            "business_date": self._iso_date(transfer_input.business_date),
            "worker_id": worker_id,
            "assignment_id": str(current_assignment.get("assignment_id", "")).strip(),
            "current_position_id": str(current_position.get("position_id", "")).strip(),
            "current_department_id": str(current_assignment.get("department_id", "")).strip(),
            "target_department_id": target_department_id,
            "target_site_id": str(target_department.get("site_id", "")).strip(),
            "target_position_id": str((transfer_input.target_position or {}).get("position_id", "")).strip(),
            "create_position": bool(transfer_input.create_position),
            "selected_worker": dict(transfer_input.selected_worker),
            "current_assignment": current_assignment,
            "current_position": current_position,
            "target_department": target_department,
        }
        if transfer_input.target_position is not None:
            metadata["target_position"] = dict(transfer_input.target_position)
        metadata.update(dict(transfer_input.metadata))
        return metadata

    @staticmethod
    def _first_nonempty(*values: Any) -> str:
        for value in values:
            text = str(value or "").strip()
            if text:
                return text
        return ""

    @staticmethod
    def _iso_date(value: date | datetime | str) -> str:
        if isinstance(value, datetime):
            return value.date().isoformat()
        if isinstance(value, date):
            return value.isoformat()
        return str(value).strip()


class SimulatorTerminationAdapter:
    """Build shared termination workflow requests from simulator termination selections."""

    source = "incremental_mutations"
    trigger = "automation"
    actor_label = "incremental_simulator"

    def to_worker_termination_request(self, termination_input: SimulatorTerminationInput) -> WorkerTerminationRequest:
        worker_id = SimulatorTransferAdapter._first_nonempty(
            termination_input.selected_worker.get("worker_id"),
            termination_input.current_assignment.get("worker_id"),
        )
        if not worker_id:
            raise ValueError("selected_worker.worker_id or current_assignment.worker_id is required")

        business_date = self._iso_date(termination_input.business_date)
        last_day_worked = (
            self._iso_date(termination_input.last_day_worked)
            if termination_input.last_day_worked is not None
            else business_date
        )
        metadata = self._metadata(termination_input, worker_id=worker_id, business_date=business_date)

        return WorkerTerminationRequest(
            worker_id=worker_id,
            effective_date=business_date,
            last_day_worked=last_day_worked,
            termination_type=str(termination_input.termination_type or "").strip(),
            termination_reason=str(termination_input.termination_reason or "").strip(),
            eligible_for_rehire=self._bool_value(termination_input.eligible_for_rehire),
            trigger=self.trigger,
            source=self.source,
            request_id=termination_input.batch_id,
            actor_label=self.actor_label,
            metadata=metadata,
        )

    def to_operation_context(self, termination_input: SimulatorTerminationInput) -> OperationContext:
        """Return the operation context implied by the mapped termination request."""

        return self.to_worker_termination_request(termination_input).operation_context()

    def _metadata(
        self,
        termination_input: SimulatorTerminationInput,
        *,
        worker_id: str,
        business_date: str,
    ) -> dict[str, Any]:
        current_assignment = dict(termination_input.current_assignment)
        current_position = dict(termination_input.current_position)
        metadata = {
            "batch_id": termination_input.batch_id,
            "cycle": termination_input.cycle,
            "seed": termination_input.seed,
            "step": termination_input.step,
            "business_date": business_date,
            "worker_id": worker_id,
            "assignment_id": str(current_assignment.get("assignment_id", "")).strip(),
            "position_id": str(current_position.get("position_id", "")).strip(),
            "department_id": str(current_assignment.get("department_id", "")).strip(),
            "selected_worker": dict(termination_input.selected_worker),
            "current_assignment": current_assignment,
            "current_position": current_position,
        }
        if termination_input.manager_relationship is not None:
            metadata["manager_relationship"] = dict(termination_input.manager_relationship)
        metadata.update(dict(termination_input.metadata))
        return metadata

    @staticmethod
    def _bool_value(value: bool | str) -> bool:
        if isinstance(value, bool):
            return value
        return str(value or "").strip().lower() == "true"

    @staticmethod
    def _iso_date(value: date | datetime | str) -> str:
        if isinstance(value, datetime):
            return value.date().isoformat()
        if isinstance(value, date):
            return value.isoformat()
        return str(value).strip()
