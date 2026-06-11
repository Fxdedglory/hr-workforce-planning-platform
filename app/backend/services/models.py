"""Lightweight service-layer models for simulator operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

OperationTrigger = Literal["human_admin", "automation", "system"]


@dataclass(frozen=True)
class OperationContext:
    """Caller context shared by human and automated simulator operations."""

    trigger: OperationTrigger
    request_id: str | None = None
    actor_label: str | None = None
    source: str = "api"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OperationResult:
    """Normalized operation result returned by service methods."""

    status: str
    action: str
    payload: dict[str, Any] = field(default_factory=dict)
    message: str | None = None


@dataclass(frozen=True)
class AffectedEntityRef:
    """Reference to a source-system row touched or expected to be touched."""

    entity_type: str
    entity_id: str
    table_name: str
    domain: str = "adp"


@dataclass(frozen=True)
class PositionStaffingRequest:
    """Request to staff an open position with a newly-created worker."""

    position_id: str
    worker_display_name: str
    employee_type: str
    worker_type: str
    home_country: str
    effective_date: str
    trigger: OperationTrigger = "human_admin"
    source: str = "api"
    request_id: str | None = None
    actor_label: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def operation_context(self) -> OperationContext:
        return OperationContext(
            trigger=self.trigger,
            request_id=self.request_id,
            actor_label=self.actor_label,
            source=self.source,
            metadata=self.metadata,
        )


@dataclass(frozen=True)
class PositionStaffingPreview:
    """Dry-run response for the position staffing workflow."""

    operation_id: str
    status: str
    request: PositionStaffingRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PositionStaffingResult:
    """Result envelope for a committed position staffing workflow."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkerTransferRequest:
    """Request to transfer a worker to a target department or position."""

    worker_id: str
    target_department_id: str
    effective_date: str
    transfer_reason: str
    target_position_id: str | None = None
    create_position: bool = False
    trigger: OperationTrigger = "human_admin"
    source: str = "api"
    request_id: str | None = None
    actor_label: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def operation_context(self) -> OperationContext:
        return OperationContext(
            trigger=self.trigger,
            request_id=self.request_id,
            actor_label=self.actor_label,
            source=self.source,
            metadata=self.metadata,
        )


@dataclass(frozen=True)
class WorkerTransferPreview:
    """Dry-run response for the worker transfer workflow."""

    operation_id: str
    status: str
    request: WorkerTransferRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkerTransferResult:
    """Result envelope for a committed worker transfer workflow."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkerTerminationRequest:
    """Request to terminate an active worker."""

    worker_id: str
    effective_date: str
    last_day_worked: str
    termination_type: str
    termination_reason: str
    eligible_for_rehire: bool
    trigger: OperationTrigger = "human_admin"
    source: str = "api"
    request_id: str | None = None
    actor_label: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def operation_context(self) -> OperationContext:
        return OperationContext(
            trigger=self.trigger,
            request_id=self.request_id,
            actor_label=self.actor_label,
            source=self.source,
            metadata=self.metadata,
        )


@dataclass(frozen=True)
class WorkerTerminationPreview:
    """Dry-run response for the worker termination workflow."""

    operation_id: str
    status: str
    request: WorkerTerminationRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkerTerminationResult:
    """Result envelope for a committed worker termination workflow."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PtoAbsenceRequest:
    """Request to create a source-system absence request row."""

    worker_id: str
    absence_type: str
    absence_start_date: str
    absence_end_date: str
    hours_requested: str
    reason_notes: str = ""
    request_date: str | None = None
    trigger: OperationTrigger = "human_admin"
    source: str = "api"
    request_id: str | None = None
    actor_label: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def operation_context(self) -> OperationContext:
        return OperationContext(
            trigger=self.trigger,
            request_id=self.request_id,
            actor_label=self.actor_label,
            source=self.source,
            metadata=self.metadata,
        )


@dataclass(frozen=True)
class PtoAbsenceDecisionRequest:
    """Request to approve or deny a pending source-system absence request."""

    absence_request_id: str
    decision: Literal["approved", "denied"]
    decision_date: str
    decision_notes: str = ""
    trigger: OperationTrigger = "human_admin"
    source: str = "api"
    request_id: str | None = None
    actor_label: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def operation_context(self) -> OperationContext:
        return OperationContext(
            trigger=self.trigger,
            request_id=self.request_id,
            actor_label=self.actor_label,
            source=self.source,
            metadata=self.metadata,
        )


@dataclass(frozen=True)
class PtoAbsenceResult:
    """Result envelope for a committed PTO / absence workflow."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkforceOperationAudit:
    """CSV/JSON operation audit entry shared by human and simulator workflows."""

    operation_id: str
    operation_type: str
    status: str
    trigger: OperationTrigger
    source: str
    occurred_at: str
    effective_date: str | None = None
    actor_label: str | None = None
    request_id: str | None = None
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ContinuousOptions:
    """Options for bounded or explicit continuous simulator runs."""

    interval_seconds: int = 5
    cycles: int = 1
    seed: int = 20260529
    scale: int = 1
    infinite: bool = False


@dataclass(frozen=True)
class ReadinessSnapshot:
    """Small operational readiness projection for UI and automation callers."""

    api_connected: bool
    storage_backend: str
    service_status: str = "unknown"
    data_root: str | None = None
    export_root: str | None = None
    generation_status: str = "unknown"
    latest_generation_at: str | None = None
    validation_status: str = "not_run"
    latest_validation_at: str | None = None
    validation_freshness: str = "unknown"
    export_status: str = "no_data"
    latest_export_batch: str | None = None
    latest_export_at: str | None = None
    latest_export_file_count: int = 0
    latest_export_row_count: int = 0
    export_freshness: str = "unknown"
    warning_count: int = 0
    warnings: tuple[str, ...] = ()
    details: dict[str, Any] = field(default_factory=dict)
