"""Service-layer foundations for HR workforce simulator operations."""

from .continuous_service import ContinuousService
from .export_service import ExportService
from .generator_gateway import GeneratorGateway
from .models import (
    AffectedEntityRef,
    ContinuousOptions,
    OperationContext,
    OperationResult,
    PositionStaffingPreview,
    PositionStaffingRequest,
    PositionStaffingResult,
    PtoAbsenceDecisionRequest,
    PtoAbsenceRequest,
    PtoAbsenceResult,
    ReadinessSnapshot,
    WorkforceOperationAudit,
    WorkerTerminationPreview,
    WorkerTerminationRequest,
    WorkerTerminationResult,
    WorkerTransferPreview,
    WorkerTransferRequest,
    WorkerTransferResult,
)
from .readiness_service import ReadinessService
from .simulator_lifecycle_adapter import (
    SimulatorTerminationAdapter,
    SimulatorTerminationInput,
    SimulatorTransferAdapter,
    SimulatorTransferInput,
)
from .simulator_staffing_adapter import SimulatorStaffingAdapter, SimulatorStaffingInput
from .validation_service import ValidationService
from .workforce_repository import InMemoryWorkforceBatchRepository, WorkforceCsvRepository
from .workforce_service import WorkforceService
from .workforce_workflows import WorkforceContextNotFoundError, WorkforceWorkflowService

__all__ = [
    "AffectedEntityRef",
    "ContinuousOptions",
    "ContinuousService",
    "ExportService",
    "GeneratorGateway",
    "InMemoryWorkforceBatchRepository",
    "OperationContext",
    "OperationResult",
    "PositionStaffingPreview",
    "PositionStaffingRequest",
    "PositionStaffingResult",
    "PtoAbsenceDecisionRequest",
    "PtoAbsenceRequest",
    "PtoAbsenceResult",
    "ReadinessService",
    "ReadinessSnapshot",
    "SimulatorTerminationAdapter",
    "SimulatorTerminationInput",
    "SimulatorStaffingAdapter",
    "SimulatorStaffingInput",
    "SimulatorTransferAdapter",
    "SimulatorTransferInput",
    "ValidationService",
    "WorkforceCsvRepository",
    "WorkforceContextNotFoundError",
    "WorkforceOperationAudit",
    "WorkforceService",
    "WorkforceWorkflowService",
    "WorkerTerminationPreview",
    "WorkerTerminationRequest",
    "WorkerTerminationResult",
    "WorkerTransferPreview",
    "WorkerTransferRequest",
    "WorkerTransferResult",
]
