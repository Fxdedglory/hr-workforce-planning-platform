"""FastAPI scaffold for the HR workforce source-system simulator."""

from __future__ import annotations

import os
import copy
import logging
import time
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .accepted_output import load_accepted_output_state
from .adls_smoke import CONFIRMATION_PHRASE, run_adls_smoke_upload
from .config import settings
from .services import (
    BenefitLifeEventDecisionRequest,
    BenefitLifeEventPreview,
    BenefitLifeEventRequest,
    BenefitLifeEventResult,
    BenefitPlanPreview,
    BenefitPlanRequest,
    BenefitPlanResult,
    BenefitsWorkflowService,
    ContinuousOptions,
    CompensationChangeRequest,
    ApprovalDecisionRequest,
    ApprovalRequestCreate,
    ApprovalRuleRequest,
    AuthenticationRequired,
    ControlPlaneNotFoundError,
    ControlPlaneRepository,
    ControlPlaneService,
    ControlPlaneValidationError,
    DataEventReplayRequest,
    IntegrationConnectionRequest,
    IntegrationEventMappingRequest,
    IntegrationStatusRequest,
    IntegrationSyncJobRequest,
    IntegrationSyncRunRequest,
    EmployeeWorkflowService,
    EmployeeEnrollmentPreview,
    EmployeeEnrollmentRequest,
    EmployeeEnrollmentResult,
    EnrollmentPeriodPreview,
    EnrollmentPeriodRequest,
    EnrollmentPeriodResult,
    ForecastScenarioCompareRequest,
    ForecastScenarioPreview,
    ForecastScenarioPromoteRequest,
    ForecastScenarioRequest,
    ForecastScenarioResult,
    HeadcountPlanApprovalRequest,
    HeadcountPlanLineUpdateRequest,
    HeadcountPlanPreview,
    HeadcountPlanRequest,
    HeadcountPlanResult,
    HeadcountPlanSubmitRequest,
    LaborBudgetApprovalRequest,
    LaborBudgetLineUpdateRequest,
    LaborBudgetPreview,
    LaborBudgetRequest,
    LaborBudgetResult,
    LaborBudgetSubmitRequest,
    LeaveOfAbsenceRequest,
    LeaveReturnRequest,
    ManagerChangeRequest,
    OperationContext,
    OnboardingTaskCompleteRequest,
    OnboardingTaskReminderRequest,
    OnboardingTaskRequest,
    OnboardingTaskResult,
    NotificationDeliveryRequest,
    NotificationEnqueueRequest,
    NotificationTemplateRequest,
    PayrollAdjustmentPreview,
    PayrollAdjustmentRequest,
    PayrollAdjustmentResult,
    PayrollRunActionRequest,
    PayrollRunPreview,
    PayrollRunRequest,
    PayrollRunResult,
    PermissionDenied,
    PayrollWorkflowService,
    PlanVsActualExportRequest,
    PlanVsActualReportRequest,
    PlanVsActualReportResult,
    PromotionRequest,
    PlanningWorkflowService,
    RehireRequest,
    RolePermissionRequest,
    RoleUpsertRequest,
    CertificationRenewalRequest,
    CertificationRenewalResult,
    EmployeeCertificationPreview,
    EmployeeCertificationRequest,
    EmployeeCertificationResult,
    OvertimeDecisionRequest,
    OvertimeDecisionResult,
    OvertimeRequestPreview,
    OvertimeRequestRequest,
    OvertimeRequestResult,
    PositionStaffingPreview,
    PositionStaffingRequest,
    PositionStaffingResult,
    PtoAbsenceDecisionRequest,
    PtoAbsenceRequest,
    PtoAbsenceResult,
    ReportExportRequest,
    ReportQueryRequest,
    ScheduleAssignmentRequest,
    ScheduleAssignmentResult,
    ScheduleBlockCancelRequest,
    ScheduleBlockRequest,
    ScheduleBuilderService,
    SecuritySettingsRequest,
    SavedReportRequest,
    UserEmployeeLinkRequest,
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
    TalentWorkflowService,
    TimecardDecisionRequest,
    TimecardDecisionResult,
    TimecardOverridePreview,
    TimecardOverrideRequest,
    TimecardOverrideResult,
    TimecardSubmitPreview,
    TimecardSubmitRequest,
    TimecardSubmitResult,
    TimeWorkflowService,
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
    TrainingWorkflowService,
    UserRoleAssignmentRequest,
    UserStatusRequest,
    UserUpsertRequest,
    WorkforceContextNotFoundError,
    WorkforceCsvRepository,
    WorkforceService,
    WorkforceWorkflowService,
    WorkerTerminationPreview,
    WorkerTerminationRequest,
    WorkerTerminationResult,
    WorkerTransferPreview,
    WorkerTransferRequest,
    WorkerTransferResult,
    WorkflowDefinitionRequest,
    WorkflowVersionRequest,
    WorkSchedulePreview,
    WorkScheduleRequest,
    WorkScheduleResult,
)
from .services.continuous_service import ContinuousStartError
from .storage import SourceStorage
from .version import build_metadata

app = FastAPI(
    title="HR Workforce Planning Platform Simulator",
    version="0.1.0",
    description="ADP-like and Workday Adaptive-like source-system simulator scaffold.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

storage = SourceStorage(settings)
storage.ensure_roots()

APP_NAME = "hr-workforce-platform"
STALE_THRESHOLD_MINUTES = 24 * 60
APP_STARTED_MONOTONIC = time.monotonic()
DASHBOARD_SUMMARY_CACHE_TTL_SECONDS = int(os.getenv("HR_DASHBOARD_SUMMARY_CACHE_TTL_SECONDS", "60"))
PERFORMANCE_LOGGER = logging.getLogger("hr.performance")

_dashboard_summary_cache_lock = RLock()
_dashboard_summary_cache: dict[str, Any] = {
    "payload": None,
    "cached_at": None,
    "cached_at_monotonic": 0.0,
    "compute_ms": None,
}
@app.middleware("http")
async def add_timing_headers(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        PERFORMANCE_LOGGER.exception(
            "request_timing_failed method=%s path=%s duration_ms=%.2f request_id=%s",
            request.method,
            request.url.path,
            duration_ms,
            request_id,
        )
        raise
    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-Ms"] = f"{duration_ms:.2f}"
    response.headers["Server-Timing"] = f"app;dur={duration_ms:.2f}"
    PERFORMANCE_LOGGER.info(
        "request_timing method=%s path=%s status=%s duration_ms=%.2f request_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        request_id,
    )
    return response


class AdlsSmokeUploadRequest(BaseModel):
    confirm: str = Field(default="")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_confirmation(x_confirm_generation: str | None) -> None:
    if not settings.require_confirmation:
        return
    if (x_confirm_generation or "").strip().lower() != "true":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Generation actions require header X-Confirm-Generation: true.",
        )


def _invalidate_dashboard_summary_cache() -> None:
    with _dashboard_summary_cache_lock:
        _dashboard_summary_cache.update(
            {
                "payload": None,
                "cached_at": None,
                "cached_at_monotonic": 0.0,
                "compute_ms": None,
            }
        )


def _as_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def _money(value: float) -> str:
    return f"{value:.2f}"


def _pct(numerator: float, denominator: float) -> str:
    if denominator == 0:
        return "0.0000"
    return f"{numerator / denominator:.4f}"


def _table(domain: str, table_name: str, limit: int, offset: int) -> dict[str, Any]:
    return storage.read_table(domain, table_name, limit=limit, offset=offset)


def _postgres_enabled() -> bool:
    return storage.backend == "postgresql"


def _sync_postgres_from_csv() -> None:
    if not _postgres_enabled():
        return
    from scripts.load_seed_data_to_postgresql import load_csv_root_to_postgresql

    load_csv_root_to_postgresql(
        database_url=settings.database_url,
        root=settings.data_root,
        replace=True,
        initialize=True,
    )


def _operation_context() -> OperationContext:
    return OperationContext(trigger="human_admin", source="fastapi")


def _workforce_service() -> WorkforceService:
    return WorkforceService(
        data_root=settings.data_root,
        export_root=settings.export_root,
        default_seed=settings.random_seed,
        storage_backend=storage.backend,
        database_url=settings.database_url,
        sync_after_write=_sync_postgres_from_csv,
        on_mutation_complete=_invalidate_dashboard_summary_cache,
    )


def _workforce_workflow_service() -> WorkforceWorkflowService:
    return WorkforceWorkflowService(WorkforceCsvRepository(settings.data_root))


def _benefits_workflow_service() -> BenefitsWorkflowService:
    return BenefitsWorkflowService(WorkforceCsvRepository(settings.data_root))


def _talent_workflow_service() -> TalentWorkflowService:
    return TalentWorkflowService(WorkforceCsvRepository(settings.data_root))


def _time_workflow_service() -> TimeWorkflowService:
    return TimeWorkflowService(WorkforceCsvRepository(settings.data_root))


def _schedule_builder_service() -> ScheduleBuilderService:
    return ScheduleBuilderService(
        WorkforceCsvRepository(settings.data_root),
        _control_plane_service(),
    )


def _payroll_workflow_service() -> PayrollWorkflowService:
    return PayrollWorkflowService(WorkforceCsvRepository(settings.data_root))


def _training_workflow_service() -> TrainingWorkflowService:
    return TrainingWorkflowService(WorkforceCsvRepository(settings.data_root))


def _planning_workflow_service() -> PlanningWorkflowService:
    return PlanningWorkflowService(WorkforceCsvRepository(settings.data_root))


def _control_plane_service() -> ControlPlaneService:
    return ControlPlaneService(ControlPlaneRepository(settings.data_root))


def _employee_workflow_service() -> EmployeeWorkflowService:
    control_plane = _control_plane_service()
    return EmployeeWorkflowService(
        WorkforceCsvRepository(settings.data_root),
        control_plane,
    )


def _control_plane_actor(required_permission: str, x_user_id: str | None, x_request_id: str | None = None):
    service = _control_plane_service()
    try:
        actor = service.require_permission(x_user_id, required_permission, request_id=x_request_id)
    except AuthenticationRequired as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": "unauthenticated",
                "message": str(exc),
                "required_permission": required_permission,
            },
        ) from exc
    except PermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "status": "forbidden",
                "message": str(exc),
                "required_permission": required_permission,
            },
        ) from exc
    return service, actor


def _raise_control_plane_http_error(exc: Exception) -> None:
    if isinstance(exc, ControlPlaneNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, ControlPlaneValidationError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, PermissionDenied):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    raise exc


def _position_staffing_preview_payload(preview: PositionStaffingPreview) -> dict[str, Any]:
    return {
        "operation_id": preview.operation_id,
        "operation_type": preview.metadata.get("operation_type", "position_staffing"),
        "status": preview.status,
        "can_commit": bool(preview.metadata.get("can_commit")),
        "blocking_errors": preview.metadata.get("blocking_errors", []),
        "warnings": list(preview.warnings),
        "affected_entities": [asdict(ref) for ref in preview.affected_entities],
        "before_refs": [asdict(ref) for ref in preview.before_refs],
        "after_refs": [asdict(ref) for ref in preview.after_refs],
        "proposed_worker": preview.metadata.get("proposed_worker"),
        "proposed_assignment": preview.metadata.get("proposed_assignment"),
        "position_context": preview.metadata.get("position_context"),
        "request": asdict(preview.request),
    }


def _position_staffing_result_payload(result: PositionStaffingResult) -> dict[str, Any]:
    return {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", "position_staffing"),
        "status": result.status,
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "worker_id": result.metadata.get("worker_id"),
        "assignment_id": result.metadata.get("assignment_id"),
        "position_id": result.metadata.get("position_id"),
        "created_worker": result.metadata.get("created_worker"),
        "created_assignment": result.metadata.get("created_assignment"),
        "audit_metadata_ref": asdict(result.audit_ref) if result.audit_ref else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }


def _workflow_preview_payload(
    preview: WorkerTransferPreview | WorkerTerminationPreview,
    *,
    default_operation_type: str,
) -> dict[str, Any]:
    payload = {
        "operation_id": preview.operation_id,
        "operation_type": preview.metadata.get("operation_type", default_operation_type),
        "status": preview.status,
        "can_commit": bool(preview.metadata.get("can_commit")),
        "blocking_errors": preview.metadata.get("blocking_errors", []),
        "warnings": list(preview.warnings),
        "affected_entities": [asdict(ref) for ref in preview.affected_entities],
        "before_refs": [asdict(ref) for ref in preview.before_refs],
        "after_refs": [asdict(ref) for ref in preview.after_refs],
        "request": asdict(preview.request),
    }
    for key, value in preview.metadata.items():
        if key not in payload:
            payload[key] = value
    return payload


def _workflow_result_payload(
    result: WorkerTransferResult | WorkerTerminationResult,
    *,
    default_operation_type: str,
) -> dict[str, Any]:
    payload = {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", default_operation_type),
        "status": result.status,
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "audit_metadata_ref": asdict(result.audit_ref) if result.audit_ref else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }
    for key, value in result.metadata.items():
        if key not in payload:
            payload[key] = value
    return payload


def _pto_absence_result_payload(result: PtoAbsenceResult) -> dict[str, Any]:
    payload = {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", "pto_absence"),
        "status": result.status,
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "audit_metadata_ref": asdict(result.audit_ref) if result.audit_ref else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }
    for key, value in result.metadata.items():
        if key not in payload:
            payload[key] = value
    return payload


def _benefit_plan_preview_payload(preview: BenefitPlanPreview) -> dict[str, Any]:
    return {
        "operation_id": preview.operation_id,
        "operation_type": preview.metadata.get("operation_type", "benefit_plan_created"),
        "status": preview.status,
        "can_commit": bool(preview.metadata.get("can_commit")),
        "blocking_errors": preview.metadata.get("blocking_errors", []),
        "warnings": list(preview.warnings),
        "affected_entities": [asdict(ref) for ref in preview.affected_entities],
        "before_refs": [asdict(ref) for ref in preview.before_refs],
        "after_refs": [asdict(ref) for ref in preview.after_refs],
        "plan_id": preview.metadata.get("plan_id"),
        "proposed_plan": preview.metadata.get("proposed_plan"),
        "validation_status": preview.metadata.get("validation_status", "not_run"),
        "request": asdict(preview.request),
    }


def _benefit_plan_result_payload(result: BenefitPlanResult) -> dict[str, Any]:
    return {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", "benefit_plan_created"),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "plan_id": result.metadata.get("plan_id"),
        "created_plan": result.metadata.get("created_plan"),
        "proposed_plan": result.metadata.get("proposed_plan"),
        "audit_metadata_ref": asdict(result.audit_ref) if result.audit_ref else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }


def _enrollment_period_preview_payload(preview: EnrollmentPeriodPreview) -> dict[str, Any]:
    return {
        "operation_id": preview.operation_id,
        "operation_type": preview.metadata.get("operation_type", "enrollment_period_created"),
        "status": preview.status,
        "can_commit": bool(preview.metadata.get("can_commit")),
        "blocking_errors": preview.metadata.get("blocking_errors", []),
        "warnings": list(preview.warnings),
        "affected_entities": [asdict(ref) for ref in preview.affected_entities],
        "before_refs": [asdict(ref) for ref in preview.before_refs],
        "after_refs": [asdict(ref) for ref in preview.after_refs],
        "enrollment_period_id": preview.metadata.get("enrollment_period_id"),
        "proposed_enrollment_period": preview.metadata.get("proposed_enrollment_period"),
        "eligible_plans": preview.metadata.get("eligible_plans", []),
        "validation_status": preview.metadata.get("validation_status", "not_run"),
        "request": asdict(preview.request),
    }


def _enrollment_period_result_payload(result: EnrollmentPeriodResult) -> dict[str, Any]:
    return {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", "enrollment_period_created"),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "enrollment_period_id": result.metadata.get("enrollment_period_id"),
        "created_enrollment_period": result.metadata.get("created_enrollment_period"),
        "proposed_enrollment_period": result.metadata.get("proposed_enrollment_period"),
        "eligible_plans": result.metadata.get("eligible_plans", []),
        "audit_metadata_ref": asdict(result.audit_ref) if result.audit_ref else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }


def _employee_enrollment_preview_payload(preview: EmployeeEnrollmentPreview) -> dict[str, Any]:
    return {
        "operation_id": preview.operation_id,
        "operation_type": preview.metadata.get("operation_type", "employee_enrollment_created"),
        "status": preview.status,
        "can_commit": bool(preview.metadata.get("can_commit")),
        "blocking_errors": preview.metadata.get("blocking_errors", []),
        "warnings": list(preview.warnings),
        "affected_entities": [asdict(ref) for ref in preview.affected_entities],
        "before_refs": [asdict(ref) for ref in preview.before_refs],
        "after_refs": [asdict(ref) for ref in preview.after_refs],
        "enrollment_id": preview.metadata.get("enrollment_id"),
        "proposed_enrollment": preview.metadata.get("proposed_enrollment"),
        "worker": preview.metadata.get("worker"),
        "enrollment_period": preview.metadata.get("enrollment_period"),
        "benefit_plan": preview.metadata.get("benefit_plan"),
        "validation_status": preview.metadata.get("validation_status", "not_run"),
        "request": asdict(preview.request),
    }


def _employee_enrollment_result_payload(result: EmployeeEnrollmentResult) -> dict[str, Any]:
    return {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", "employee_enrollment_created"),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "enrollment_id": result.metadata.get("enrollment_id"),
        "created_enrollment": result.metadata.get("created_enrollment"),
        "proposed_enrollment": result.metadata.get("proposed_enrollment"),
        "audit_metadata_ref": asdict(result.audit_ref) if result.audit_ref else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "audit_event_type": result.metadata.get("audit_event_type"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }


def _life_event_preview_payload(preview: BenefitLifeEventPreview) -> dict[str, Any]:
    return {
        "operation_id": preview.operation_id,
        "operation_type": preview.metadata.get("operation_type", "benefit_life_event_reported"),
        "status": preview.status,
        "can_commit": bool(preview.metadata.get("can_commit")),
        "blocking_errors": preview.metadata.get("blocking_errors", []),
        "warnings": list(preview.warnings),
        "affected_entities": [asdict(ref) for ref in preview.affected_entities],
        "before_refs": [asdict(ref) for ref in preview.before_refs],
        "after_refs": [asdict(ref) for ref in preview.after_refs],
        "event_id": preview.metadata.get("event_id"),
        "proposed_life_event": preview.metadata.get("proposed_life_event"),
        "worker": preview.metadata.get("worker"),
        "affected_plans": preview.metadata.get("affected_plans", []),
        "validation_status": preview.metadata.get("validation_status", "not_run"),
        "request": asdict(preview.request),
    }


def _life_event_result_payload(result: BenefitLifeEventResult) -> dict[str, Any]:
    return {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", "benefit_life_event"),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "event_id": result.metadata.get("event_id"),
        "created_life_event": result.metadata.get("created_life_event"),
        "updated_life_event": result.metadata.get("updated_life_event"),
        "proposed_life_event": result.metadata.get("proposed_life_event"),
        "audit_metadata_ref": asdict(result.audit_ref) if result.audit_ref else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "audit_event_type": result.metadata.get("audit_event_type"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }


def _talent_workflow_payload(
    result: (
        TalentRequisitionPreview
        | TalentRequisitionResult
        | TalentCandidatePreview
        | TalentCandidateResult
        | TalentCandidateStageResult
        | TalentCandidateRejectResult
        | TalentOfferPreview
        | TalentOfferResult
        | TalentOfferDecisionResult
        | OnboardingTaskResult
    ),
    *,
    default_operation_type: str,
) -> dict[str, Any]:
    payload = {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", default_operation_type),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "audit_metadata_ref": asdict(result.audit_ref) if getattr(result, "audit_ref", None) else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "audit_event_type": result.metadata.get("audit_event_type"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }
    request = getattr(result, "request", None)
    if request is not None:
        payload["request"] = asdict(request)
    for key, value in result.metadata.items():
        if key not in payload:
            payload[key] = value
    return payload


def _time_workflow_payload(
    result: (
        TimecardSubmitPreview
        | TimecardSubmitResult
        | TimecardDecisionResult
        | TimecardOverridePreview
        | TimecardOverrideResult
        | OvertimeRequestPreview
        | OvertimeRequestResult
        | OvertimeDecisionResult
        | WorkSchedulePreview
        | WorkScheduleResult
        | ScheduleAssignmentResult
    ),
    *,
    default_operation_type: str,
) -> dict[str, Any]:
    payload = {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", default_operation_type),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "audit_metadata_ref": asdict(result.audit_ref) if getattr(result, "audit_ref", None) else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "audit_event_type": result.metadata.get("audit_event_type"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }
    request = getattr(result, "request", None)
    if request is not None:
        payload["request"] = asdict(request)
    for key, value in result.metadata.items():
        if key not in payload:
            payload[key] = value
    return payload


def _payroll_workflow_payload(
    result: (
        PayrollRunPreview
        | PayrollRunResult
        | PayrollAdjustmentPreview
        | PayrollAdjustmentResult
    ),
    *,
    default_operation_type: str,
) -> dict[str, Any]:
    payload = {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", default_operation_type),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "audit_metadata_ref": asdict(result.audit_ref) if getattr(result, "audit_ref", None) else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "audit_event_type": result.metadata.get("audit_event_type"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }
    request = getattr(result, "request", None)
    if request is not None:
        payload["request"] = asdict(request)
    for key, value in result.metadata.items():
        if key not in payload:
            payload[key] = value
    return payload


def _training_workflow_payload(
    result: (
        TrainingCoursePreview
        | TrainingCourseResult
        | TrainingAssignmentPreview
        | TrainingAssignmentResult
        | TrainingCompletionResult
        | TrainingReminderResult
        | EmployeeCertificationPreview
        | EmployeeCertificationResult
        | CertificationRenewalResult
    ),
    *,
    default_operation_type: str,
) -> dict[str, Any]:
    payload = {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", default_operation_type),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "audit_metadata_ref": asdict(result.audit_ref) if getattr(result, "audit_ref", None) else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "audit_event_type": result.metadata.get("audit_event_type"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }
    request = getattr(result, "request", None)
    if request is not None:
        payload["request"] = asdict(request)
    for key, value in result.metadata.items():
        if key not in payload:
            payload[key] = value
    return payload


def _planning_workflow_payload(
    result: (
        HeadcountPlanPreview
        | HeadcountPlanResult
        | LaborBudgetPreview
        | LaborBudgetResult
        | ForecastScenarioPreview
        | ForecastScenarioResult
        | PlanVsActualReportResult
    ),
    *,
    default_operation_type: str,
) -> dict[str, Any]:
    payload = {
        "operation_id": result.operation_id,
        "operation_type": result.metadata.get("operation_type", default_operation_type),
        "status": result.status,
        "can_commit": bool(result.metadata.get("can_commit")),
        "blocking_errors": result.metadata.get("blocking_errors", []),
        "warnings": list(result.warnings),
        "affected_entities": [asdict(ref) for ref in result.affected_entities],
        "before_refs": [asdict(ref) for ref in result.before_refs],
        "after_refs": [asdict(ref) for ref in result.after_refs],
        "audit_metadata_ref": asdict(result.audit_ref) if getattr(result, "audit_ref", None) else None,
        "audit_metadata_path": result.metadata.get("audit_metadata_path"),
        "audit_event_type": result.metadata.get("audit_event_type"),
        "validation_status": result.metadata.get("validation_status", "not_run"),
    }
    request = getattr(result, "request", None)
    if request is not None:
        payload["request"] = asdict(request)
    for key, value in result.metadata.items():
        if key not in payload:
            payload[key] = value
    return payload


def _dashboard_metrics() -> dict[str, Any]:
    workers = storage.read_all("adp", "adp_workers")
    positions = storage.read_all("adp", "adp_positions")
    pay_statements = storage.read_all("adp", "adp_pay_statements")
    payroll_runs = storage.read_all("adp", "adp_payroll_runs")
    timecards = storage.read_all("adp", "adp_timecards")
    pto_balances = storage.read_all("adp", "adp_pto_balances")
    compensation = storage.read_all("adp", "adp_compensation")
    certifications = storage.read_all("adp", "adp_compliance_certifications")
    bridge = storage.read_all("workday_adaptive", "adaptive_plan_actual_bridge")
    validation = storage.read_metadata("validation_latest.json")
    accepted_output = load_accepted_output_state(settings.accepted_output_pointer_path)

    active_workers = [row for row in workers if row.get("current_status") == "active"]
    terminated_workers = [row for row in workers if row.get("current_status") == "terminated"]
    open_positions = [row for row in positions if row.get("position_status") == "open"]
    latest_period = max((row.get("period_end_date", "") for row in payroll_runs), default="")
    latest_run_ids = {row["payroll_run_id"] for row in payroll_runs if row.get("period_end_date") == latest_period}
    latest_pay = [row for row in pay_statements if row.get("payroll_run_id") in latest_run_ids]
    latest_timecards = [row for row in timecards if row.get("period_end_date") == latest_period]
    hourly_by_worker = {
        row["worker_id"]: _as_float(row.get("hourly_rate"))
        for row in compensation
        if row.get("is_current") == "true"
    }
    pto_liability = sum(_as_float(row.get("ending_balance_hours")) * hourly_by_worker.get(row["worker_id"], 0.0) for row in pto_balances)
    valid_certs = [row for row in certifications if row.get("certification_status") == "valid"]
    bridge_planned = sum(_as_float(row.get("planned_headcount")) for row in bridge)
    bridge_actual = sum(_as_float(row.get("actual_headcount")) for row in bridge)

    payload = {
        "status": "ok" if workers else "no_data",
        "active_workers": len(active_workers),
        "open_positions": len(open_positions),
        "headcount_plan_variance": _pct(bridge_actual - bridge_planned, bridge_planned),
        "payroll_cost": _money(sum(_as_float(row.get("gross_pay")) for row in latest_pay)),
        "overtime_hours": _money(sum(_as_float(row.get("overtime_hours")) for row in latest_timecards)),
        "turnover_rate": _pct(len(terminated_workers), len(workers)),
        "vacancy_rate": _pct(len(open_positions), len(positions)),
        "pto_liability": _money(pto_liability),
        "training_compliance_rate": _pct(len(valid_certs), len(certifications)),
        "latest_generation_run": storage.read_metadata("generation_status.json").get("generation_run_id"),
        "latest_validation_status": validation.get("validation_status", "not_run"),
        "validation_error_count": validation.get("error_count", 0),
        "source_freshness": _source_freshness_payload(),
    }
    payload.update(accepted_output.summary_fields())
    if accepted_output.enabled:
        payload["status"] = "ok" if accepted_output.status == "available" and workers else "accepted_output_unavailable"
    return payload


def _source_freshness_payload() -> dict[str, Any]:
    generation = storage.read_metadata("generation_status.json")
    freshness = storage.read_metadata("source_freshness.json")
    tables = generation.get("tables_written", freshness.get("tables_written", []))
    adp_rows = sum(row.get("row_count", 0) for row in tables if row.get("source_system") == "adp_like")
    adaptive_rows = sum(row.get("row_count", 0) for row in tables if row.get("source_system") == "workday_adaptive_like")
    validation = storage.read_metadata("validation_latest.json")
    export_manifest = storage.latest_export_manifest()
    return {
        "app_name": APP_NAME,
        "status": "ok" if tables else "no_data",
        "source_systems": generation.get("source_systems", freshness.get("source_systems", ["adp_like", "workday_adaptive_like"])),
        "latest_generated_at": generation.get("generated_at"),
        "latest_extraction_batch_id": export_manifest.get("extraction_batch_id"),
        "latest_validation_at": validation.get("validated_at"),
        "latest_export_at": export_manifest.get("generated_at"),
        "freshness_status": "ok" if tables else "no_data",
        "stale_threshold_minutes": STALE_THRESHOLD_MINUTES,
        "last_generated_at": generation.get("generated_at"),
        "generation_run_id": generation.get("generation_run_id"),
        "adp_like": {"row_count": adp_rows},
        "workday_adaptive_like": {"row_count": adaptive_rows},
        "table_count": len(tables),
        "tables": tables,
        "watermark_fields": ["created_at", "updated_at", "extracted_at"],
    }


def _monitoring_run_summary(run: dict[str, Any]) -> dict[str, Any]:
    return {
        "run_id": run.get("run_id") or run.get("generation_run_id") or run.get("extraction_batch_id"),
        "run_type": run.get("run_type"),
        "status": run.get("status"),
        "started_at": run.get("started_at") or run.get("generated_at"),
        "finished_at": run.get("finished_at") or run.get("generated_at"),
        "duration_seconds": run.get("duration_seconds"),
        "rows_affected": run.get("row_count", 0),
        "error_message": run.get("error_message", "") if run.get("status") in {"failed", "error"} else "",
    }


def _monitoring_run_history_payload() -> dict[str, Any]:
    runs = list(reversed(storage.read_run_history()))
    return {
        "app_name": APP_NAME,
        "recent_generation_runs": [_monitoring_run_summary(run) for run in runs if run.get("run_type") == "generation"][:25],
        "recent_validation_runs": [_monitoring_run_summary(run) for run in runs if run.get("run_type") == "validation"][:25],
        "recent_export_runs": [_monitoring_run_summary(run) for run in runs if run.get("run_type") == "export"][:25],
    }


def _safe_export_summary(manifest: dict[str, Any]) -> dict[str, Any]:
    files = manifest.get("files", [])
    return {
        "extraction_batch_id": manifest.get("extraction_batch_id"),
        "generated_at": manifest.get("generated_at"),
        "source_systems": manifest.get("source_systems", []),
        "file_count": manifest.get("file_count", len(files)),
        "row_count": manifest.get("row_count", 0),
        "files": [
            {
                "domain": row.get("domain"),
                "table_name": row.get("table_name"),
                "source_system": row.get("source_system"),
                "row_count": row.get("row_count", 0),
                "checksum_sha256": row.get("checksum_sha256"),
            }
            for row in files
        ],
    }


def _empty_security_events() -> dict[str, Any]:
    return {
        "app_name": APP_NAME,
        "events": [],
        "schema_fields": [
            "event_id",
            "timestamp_utc",
            "app_name",
            "event_type",
            "severity",
            "user_id",
            "role",
            "ip_address",
            "hashed_ip",
            "user_agent",
            "route",
            "status_code",
            "message",
        ],
    }


def _empty_user_access_events() -> dict[str, Any]:
    return {
        "app_name": APP_NAME,
        "events": [],
        "schema_fields": [
            "event_id",
            "timestamp_utc",
            "app_name",
            "auth_event_type",
            "user_id",
            "username",
            "role",
            "is_internal_user",
            "is_external_user",
            "partner_org_id",
            "ip_address",
            "hashed_ip",
            "browser",
            "device_type",
            "cloudflare_ray_id",
            "success",
            "failure_reason",
        ],
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    storage_health = storage.health().__dict__
    accepted_output = load_accepted_output_state(settings.accepted_output_pointer_path)
    health_status = "ok"
    if storage.backend == "postgresql" and storage_health.get("database_status") != "ok":
        health_status = "degraded"
    build = build_metadata()
    return {
        "status": health_status,
        "service": "hr-workforce-simulator",
        "version": build["app_version"],
        "build": build,
        "timestamp_utc": _now_iso(),
        "storage": storage_health,
        "active_storage_backend": storage.backend,
        "data_status": _source_freshness_payload()["status"],
        "accepted_output": {
            "enabled": accepted_output.enabled,
            "status": accepted_output.status,
            "data_source": accepted_output.data_source,
        },
    }


@app.get("/api/readiness")
def readiness() -> dict[str, Any]:
    return asdict(_workforce_service().get_readiness())


@app.get("/api/control-plane/permissions")
def control_plane_permissions(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("rbac.read", x_user_id, x_request_id)
    return service.permission_taxonomy()


@app.get("/api/control-plane/roles")
def control_plane_roles(
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("rbac.read", x_user_id, x_request_id)
    return service.list_roles(search=search, status=status_filter)


@app.get("/api/control-plane/roles/{role_id}")
def control_plane_role_detail(
    role_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("rbac.read", x_user_id, x_request_id)
    try:
        return service.role_detail(role_id)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/roles")
def control_plane_role_upsert(
    request: RoleUpsertRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("rbac.manage", x_user_id, x_request_id)
    try:
        return service.upsert_role(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.put("/api/control-plane/roles/{role_id}")
def control_plane_role_update(
    role_id: str,
    request: RoleUpsertRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("rbac.manage", x_user_id, x_request_id)
    try:
        payload = RoleUpsertRequest(
            role_id=role_id,
            role_name=request.role_name,
            description=request.description,
            status=request.status,
            metadata=request.metadata,
        )
        return service.upsert_role(payload, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/roles/{role_id}/permissions")
def control_plane_role_permission_add(
    role_id: str,
    request: RolePermissionRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("rbac.manage", x_user_id, x_request_id)
    try:
        return service.set_role_permission(role_id, request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.delete("/api/control-plane/roles/{role_id}/permissions/{permission}")
def control_plane_role_permission_remove(
    role_id: str,
    permission: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("rbac.manage", x_user_id, x_request_id)
    try:
        return service.remove_role_permission(role_id, permission, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/roles/{role_id}/deactivate")
def control_plane_role_deactivate(
    role_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("rbac.manage", x_user_id, x_request_id)
    try:
        return service.deactivate_role(role_id, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/users")
def control_plane_users(
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    role_id: str | None = Query(default=None),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("users.read", x_user_id, x_request_id)
    return service.list_users(search=search, status=status_filter, role_id=role_id)


@app.get("/api/control-plane/users/{user_id}")
def control_plane_user_detail(
    user_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("users.read", x_user_id, x_request_id)
    try:
        return service.user_detail(user_id)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/users")
def control_plane_user_upsert(
    request: UserUpsertRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("users.manage", x_user_id, x_request_id)
    try:
        return service.upsert_user(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/users/{user_id}/roles")
def control_plane_user_role_assign(
    user_id: str,
    request: UserRoleAssignmentRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("rbac.manage", x_user_id, x_request_id)
    try:
        return service.assign_user_role(user_id, request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.delete("/api/control-plane/users/{user_id}/roles/{role_id}")
def control_plane_user_role_remove(
    user_id: str,
    role_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("rbac.manage", x_user_id, x_request_id)
    try:
        return service.remove_user_role(user_id, role_id, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.put("/api/control-plane/users/{user_id}/status")
def control_plane_user_status_update(
    user_id: str,
    request: UserStatusRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("users.manage", x_user_id, x_request_id)
    try:
        return service.update_user_status(user_id, request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.put("/api/control-plane/users/{user_id}/employee-link")
def control_plane_user_employee_link(
    user_id: str,
    request: UserEmployeeLinkRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("users.manage", x_user_id, x_request_id)
    try:
        return service.link_user_employee(user_id, request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/audit-events")
def control_plane_audit_events(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    actor: str | None = Query(default=None),
    target_type: str | None = Query(default=None),
    target_id: str | None = Query(default=None),
    event_type: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    workflow_id: str | None = Query(default=None),
    correlation_id: str | None = Query(default=None),
    request_id: str | None = Query(default=None),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, control_actor = _control_plane_actor("audit.read", x_user_id, x_request_id)
    return service.list_audit_events(
        limit=limit,
        offset=offset,
        actor_user_id=actor,
        target_type=target_type,
        target_id=target_id,
        event_type=event_type,
        date_from=date_from,
        date_to=date_to,
        workflow_id=workflow_id,
        correlation_id=correlation_id,
        request_id=request_id,
        include_sensitive="compensation.read" in control_actor.permissions,
    )


@app.get("/api/control-plane/reports/catalog")
def control_plane_report_catalog(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.read", x_user_id, x_request_id)
    return service.report_catalog(actor)


@app.post("/api/control-plane/reports/query")
def control_plane_report_query(
    request: ReportQueryRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.read", x_user_id, x_request_id)
    try:
        return service.query_report(request, actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/reports/saved")
def control_plane_saved_reports(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.read", x_user_id, x_request_id)
    return service.list_saved_reports(actor)


@app.post("/api/control-plane/reports/saved")
def control_plane_saved_report_create(
    request: SavedReportRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.manage", x_user_id, x_request_id)
    try:
        return service.upsert_saved_report(request, actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/reports/saved/{report_id}")
def control_plane_saved_report_detail(
    report_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.read", x_user_id, x_request_id)
    try:
        return service.saved_report_detail(report_id, actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.put("/api/control-plane/reports/saved/{report_id}")
def control_plane_saved_report_update(
    report_id: str,
    request: SavedReportRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.manage", x_user_id, x_request_id)
    try:
        payload = SavedReportRequest(
            name=request.name,
            query=request.query,
            description=request.description,
            report_id=report_id,
            status=request.status,
            metadata=request.metadata,
        )
        return service.upsert_saved_report(payload, actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/reports/saved/{report_id}/run")
def control_plane_saved_report_run(
    report_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.read", x_user_id, x_request_id)
    try:
        return service.run_saved_report(report_id, actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/reports/saved/{report_id}/deactivate")
def control_plane_saved_report_deactivate(
    report_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.manage", x_user_id, x_request_id)
    try:
        return service.deactivate_saved_report(report_id, actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/reports/export")
def control_plane_report_export(
    request: ReportExportRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.export", x_user_id, x_request_id)
    try:
        return service.export_report(request, actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/reports/saved/{report_id}/export")
def control_plane_saved_report_export(
    report_id: str,
    max_rows: int = Query(1000, ge=1, le=1000),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("reports.export", x_user_id, x_request_id)
    try:
        return service.export_saved_report(report_id, actor, max_rows=max_rows)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/data-events")
def control_plane_data_events(
    event_type: str | None = Query(default=None),
    aggregate_type: str | None = Query(default=None),
    aggregate_id: str | None = Query(default=None),
    replay_status: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    cursor: str | None = Query(default=None),
    limit: int = Query(100, ge=1, le=1000),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.read", x_user_id, x_request_id)
    return service.list_data_events(
        actor=actor,
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        replay_status=replay_status,
        date_from=date_from,
        date_to=date_to,
        cursor=cursor,
        limit=limit,
    )


@app.post("/api/control-plane/data-events/{event_id}/mark-replayed")
def control_plane_data_event_mark_replayed(
    event_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.mark_data_event_replayed(event_id, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/data-events/replay")
def control_plane_data_events_replay(
    request: DataEventReplayRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.replay_data_events(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/approval-rules")
def control_plane_approval_rules(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("approvals.read", x_user_id, x_request_id)
    return service.list_approval_rules()


@app.get("/api/control-plane/approval-inbox")
def control_plane_approval_inbox(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("approvals.read", x_user_id, x_request_id)
    try:
        return service.approval_inbox_for_user(actor.user_id)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/approval-rules")
def control_plane_approval_rule_upsert(
    request: ApprovalRuleRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("approvals.manage", x_user_id, x_request_id)
    try:
        return service.upsert_approval_rule(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/approval-requests")
def control_plane_approval_request_create(
    request: ApprovalRequestCreate,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("approvals.create", x_user_id, x_request_id)
    try:
        return service.create_approval_request(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/approval-requests/{approval_request_id}")
def control_plane_approval_request_detail(
    approval_request_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("approvals.read", x_user_id, x_request_id)
    try:
        return service.approval_request_detail(approval_request_id)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/approval-requests/{approval_request_id}/submit")
def control_plane_approval_request_submit(
    approval_request_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("approvals.create", x_user_id, x_request_id)
    try:
        return service.submit_approval_request(approval_request_id, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/approval-requests/{approval_request_id}/approve")
def control_plane_approval_request_approve(
    approval_request_id: str,
    request: ApprovalDecisionRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("approvals.approve", x_user_id, x_request_id)
    try:
        detail = service.approval_request_detail(approval_request_id)
        if detail.get("workflow_type") in {"compensation_change", "rehire"} and "compensation.approve" not in actor.permissions:
            raise PermissionDenied("compensation.approve is required for compensation-bearing workflow approval.")
        result = service.approve_approval_request(
            approval_request_id,
            actor_user_id=actor.user_id,
            notes=request.notes,
            actor=actor,
        )
        completion = _employee_workflow_service().complete_approved_workflow(approval_request_id, actor=actor)
        if completion:
            result["employee_workflow"] = completion
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/approval-requests/{approval_request_id}/reject")
def control_plane_approval_request_reject(
    approval_request_id: str,
    request: ApprovalDecisionRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    if not request.notes.strip():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Rejection comments are required.")
    service, actor = _control_plane_actor("approvals.approve", x_user_id, x_request_id)
    try:
        result = service.reject_approval_request(
            approval_request_id,
            actor_user_id=actor.user_id,
            notes=request.notes,
            actor=actor,
        )
        rejected = _employee_workflow_service().mark_rejected_workflow(approval_request_id, actor=actor)
        if rejected:
            result["employee_workflow"] = rejected
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/approval-requests/{approval_request_id}/complete")
def control_plane_approval_request_complete(
    approval_request_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("approvals.manage", x_user_id, x_request_id)
    try:
        return service.complete_approval_request(approval_request_id, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/notifications/outbox")
def control_plane_notification_outbox(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("notifications.read", x_user_id, x_request_id)
    return service.list_notifications()


@app.get("/api/control-plane/notifications/templates")
def control_plane_notification_templates(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("notifications.read", x_user_id, x_request_id)
    return service.list_notification_templates()


@app.post("/api/control-plane/notifications/templates")
def control_plane_notification_template_upsert(
    request: NotificationTemplateRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("notifications.manage", x_user_id, x_request_id)
    try:
        return service.upsert_notification_template(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/notifications/outbox")
def control_plane_notification_enqueue(
    request: NotificationEnqueueRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("notifications.manage", x_user_id, x_request_id)
    try:
        return service.enqueue_notification(request)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/notifications/outbox/{notification_id}/delivery")
def control_plane_notification_delivery(
    notification_id: str,
    request: NotificationDeliveryRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("notifications.manage", x_user_id, x_request_id)
    try:
        return service.record_notification_delivery(notification_id, request)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/workflow-definitions")
def control_plane_workflow_definitions(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("workflow_config.read", x_user_id, x_request_id)
    return service.list_workflow_definitions()


@app.post("/api/control-plane/workflow-definitions")
def control_plane_workflow_definition_upsert(
    request: WorkflowDefinitionRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("workflow.admin", x_user_id, x_request_id)
    try:
        return service.upsert_workflow_definition(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/workflow-definitions/{definition_id}/versions")
def control_plane_workflow_version_upsert(
    definition_id: str,
    request: WorkflowVersionRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("workflow.admin", x_user_id, x_request_id)
    try:
        return service.upsert_workflow_version(definition_id, request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/workflow-versions/{version_id}/publish")
def control_plane_workflow_version_publish(
    version_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("workflow.admin", x_user_id, x_request_id)
    try:
        return service.publish_workflow_version(version_id, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/security-settings")
def control_plane_security_settings(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("security.read", x_user_id, x_request_id)
    return service.get_security_settings()


@app.put("/api/control-plane/security-settings")
def control_plane_security_settings_update(
    request: SecuritySettingsRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("security.manage", x_user_id, x_request_id)
    try:
        return service.update_security_settings(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/integrations")
def control_plane_integrations(
    integration_type: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("integrations.read", x_user_id, x_request_id)
    return service.list_integrations(
        integration_type=integration_type,
        status=status_filter,
        limit=limit,
        offset=offset,
    )


@app.get("/api/control-plane/integrations/sync-history")
def control_plane_integration_sync_history(
    connection_id: str | None = Query(default=None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("integrations.read", x_user_id, x_request_id)
    return service.integration_sync_history(connection_id=connection_id, limit=limit, offset=offset)


@app.get("/api/control-plane/integration-event-mappings")
def control_plane_integration_event_mappings(
    connection_id: str | None = Query(default=None),
    event_type: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("integrations.read", x_user_id, x_request_id)
    return service.list_integration_event_mappings(
        connection_id=connection_id,
        event_type=event_type,
        status=status_filter,
    )


@app.post("/api/control-plane/integration-event-mappings")
def control_plane_integration_event_mapping_upsert(
    request: IntegrationEventMappingRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.upsert_integration_event_mapping(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.put("/api/control-plane/integration-event-mappings/{mapping_id}")
def control_plane_integration_event_mapping_update(
    mapping_id: str,
    request: IntegrationEventMappingRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        payload = IntegrationEventMappingRequest(
            connection_id=request.connection_id,
            event_type=request.event_type,
            status=request.status,
            config_metadata=request.config_metadata,
            mapping_id=mapping_id,
        )
        return service.upsert_integration_event_mapping(payload, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/integration-event-mappings/{mapping_id}/status")
def control_plane_integration_event_mapping_status(
    mapping_id: str,
    request: IntegrationStatusRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.set_integration_event_mapping_status(mapping_id, request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/integrations/sync-jobs")
def control_plane_integration_sync_jobs(
    connection_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("integrations.read", x_user_id, x_request_id)
    return service.list_integration_sync_jobs(connection_id=connection_id, status=status_filter)


@app.post("/api/control-plane/integrations/sync-jobs")
def control_plane_integration_sync_job_upsert(
    request: IntegrationSyncJobRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.upsert_integration_sync_job(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/integrations/sync-jobs/{job_id}/runs")
def control_plane_integration_sync_job_runs(
    job_id: str,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("integrations.read", x_user_id, x_request_id)
    history = service.integration_sync_history(limit=limit, offset=offset)
    runs = [row for row in history.get("runs", []) if row.get("job_id") == job_id]
    return {"status": "ok", "job_id": job_id, "count": len(runs), "runs": runs}


@app.post("/api/control-plane/integrations/sync-jobs/{job_id}/runs")
def control_plane_integration_sync_run_start(
    job_id: str,
    request: IntegrationSyncRunRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.start_integration_sync_run(job_id, request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/integrations/sync-runs/{run_id}/cancel")
def control_plane_integration_sync_run_cancel(
    run_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.cancel_integration_sync_run(run_id, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/control-plane/integrations/{connection_id}")
def control_plane_integration_detail(
    connection_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, _actor = _control_plane_actor("integrations.read", x_user_id, x_request_id)
    try:
        return service.integration_detail(connection_id)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/integrations")
def control_plane_integration_upsert(
    request: IntegrationConnectionRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.upsert_integration_connection(request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.put("/api/control-plane/integrations/{connection_id}")
def control_plane_integration_update(
    connection_id: str,
    request: IntegrationConnectionRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        payload = IntegrationConnectionRequest(
            connection_id=connection_id,
            display_name=request.display_name,
            integration_type=request.integration_type,
            status=request.status,
            config_metadata=request.config_metadata,
            credential_reference=request.credential_reference,
            metadata=request.metadata,
        )
        return service.upsert_integration_connection(payload, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/control-plane/integrations/{connection_id}/status")
def control_plane_integration_status(
    connection_id: str,
    request: IntegrationStatusRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    service, actor = _control_plane_actor("integrations.manage", x_user_id, x_request_id)
    try:
        return service.set_integration_status(connection_id, request, actor=actor)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/workflows/employee-requests")
def employee_workflow_requests(
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, actor = _control_plane_actor("workforce.read", x_user_id, x_request_id)
    include_sensitive = "compensation.read" in actor.permissions
    return _employee_workflow_service().list_requests(include_sensitive=include_sensitive)


@app.get("/api/workflows/{workflow_id}/timeline")
def employee_workflow_timeline(
    workflow_id: str,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, actor = _control_plane_actor("workforce.read", x_user_id, x_request_id)
    include_sensitive = "compensation.read" in actor.permissions
    try:
        return _employee_workflow_service().workflow_timeline(workflow_id, include_sensitive=include_sensitive)
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/workflows/manager-change/submit")
def employee_manager_change_submit(
    request: ManagerChangeRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, actor = _control_plane_actor("workforce.manage", x_user_id, x_request_id)
    try:
        result = _employee_workflow_service().submit_manager_change(request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/workflows/promotion/submit")
def employee_promotion_submit(
    request: PromotionRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, actor = _control_plane_actor("workforce.manage", x_user_id, x_request_id)
    try:
        result = _employee_workflow_service().submit_promotion(request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/workflows/compensation-change/submit")
def employee_compensation_change_submit(
    request: CompensationChangeRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, actor = _control_plane_actor("compensation.manage", x_user_id, x_request_id)
    try:
        result = _employee_workflow_service().submit_compensation_change(request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/workflows/rehire/submit")
def employee_rehire_submit(
    request: RehireRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, actor = _control_plane_actor("workforce.manage", x_user_id, x_request_id)
    if "compensation.manage" not in actor.permissions:
        _raise_control_plane_http_error(PermissionDenied("compensation.manage is required for rehire compensation details."))
    try:
        result = _employee_workflow_service().submit_rehire(request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/workflows/leave-of-absence/submit")
def employee_leave_of_absence_submit(
    request: LeaveOfAbsenceRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, actor = _control_plane_actor("workforce.manage", x_user_id, x_request_id)
    try:
        result = _employee_workflow_service().submit_leave_of_absence(request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/workflows/leave-of-absence/return")
def employee_leave_return(
    request: LeaveReturnRequest,
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, actor = _control_plane_actor("workforce.manage", x_user_id, x_request_id)
    try:
        result = _employee_workflow_service().record_leave_return(request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/workforce/lookups")
def workforce_lookups() -> dict[str, Any]:
    return _workforce_workflow_service().get_lookups()


@app.get("/api/workforce/open-positions")
def workforce_open_positions(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _workforce_workflow_service().list_open_positions(limit=limit, offset=offset)


@app.get("/api/workforce/positions/{position_id}/context")
def workforce_position_context(position_id: str) -> dict[str, Any]:
    try:
        return _workforce_workflow_service().get_position_context(position_id)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.get("/api/workforce/workers/{worker_id}/assignment-context")
def workforce_worker_assignment_context(worker_id: str) -> dict[str, Any]:
    try:
        return _workforce_workflow_service().get_worker_assignment_context(worker_id)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/api/workforce/position-staffing/preview")
def workforce_position_staffing_preview(request: PositionStaffingRequest) -> dict[str, Any]:
    try:
        preview = _workforce_workflow_service().preview_position_staffing(request)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _position_staffing_preview_payload(preview)


@app.post("/api/workforce/worker-transfer/preview")
def workforce_worker_transfer_preview(request: WorkerTransferRequest) -> dict[str, Any]:
    try:
        preview = _workforce_workflow_service().preview_worker_transfer(request)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _workflow_preview_payload(preview, default_operation_type="worker_transfer")


@app.post("/api/workforce/worker-termination/preview")
def workforce_worker_termination_preview(request: WorkerTerminationRequest) -> dict[str, Any]:
    try:
        preview = _workforce_workflow_service().preview_worker_termination(request)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _workflow_preview_payload(preview, default_operation_type="worker_termination")


@app.post("/api/workforce/position-staffing/commit")
def workforce_position_staffing_commit(
    request: PositionStaffingRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    try:
        result = _workforce_workflow_service().commit_position_staffing(request)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    _invalidate_dashboard_summary_cache()
    return _position_staffing_result_payload(result)


@app.post("/api/workforce/worker-transfer/commit")
def workforce_worker_transfer_commit(
    request: WorkerTransferRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    try:
        result = _workforce_workflow_service().commit_worker_transfer(request)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    _invalidate_dashboard_summary_cache()
    return _workflow_result_payload(result, default_operation_type="worker_transfer")


@app.post("/api/workforce/worker-termination/commit")
def workforce_worker_termination_commit(
    request: WorkerTerminationRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    try:
        result = _workforce_workflow_service().commit_worker_termination(request)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    _invalidate_dashboard_summary_cache()
    return _workflow_result_payload(result, default_operation_type="worker_termination")


@app.post("/api/workforce/pto-absence/request")
def workforce_pto_absence_request(
    request: PtoAbsenceRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    try:
        result = _workforce_workflow_service().commit_pto_absence_request(request)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    _invalidate_dashboard_summary_cache()
    return _pto_absence_result_payload(result)


@app.post("/api/workforce/pto-absence/decision")
def workforce_pto_absence_decision(
    request: PtoAbsenceDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    try:
        result = _workforce_workflow_service().commit_pto_absence_decision(request)
    except WorkforceContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    _invalidate_dashboard_summary_cache()
    return _pto_absence_result_payload(result)


@app.get("/api/benefits/plans")
def benefits_plans(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _benefits_workflow_service().list_benefit_plans(limit=limit, offset=offset)


@app.post("/api/benefits/plans/preview")
def benefits_plan_preview(request: BenefitPlanRequest) -> dict[str, Any]:
    preview = _benefits_workflow_service().preview_benefit_plan(request)
    return _benefit_plan_preview_payload(preview)


@app.post("/api/benefits/plans/commit")
def benefits_plan_commit(
    request: BenefitPlanRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _benefits_workflow_service().commit_benefit_plan(request)
    _invalidate_dashboard_summary_cache()
    return _benefit_plan_result_payload(result)


@app.get("/api/benefits/enrollment-periods")
def benefits_enrollment_periods(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _benefits_workflow_service().list_enrollment_periods(limit=limit, offset=offset)


@app.post("/api/benefits/enrollment-periods/preview")
def benefits_enrollment_period_preview(request: EnrollmentPeriodRequest) -> dict[str, Any]:
    preview = _benefits_workflow_service().preview_enrollment_period(request)
    return _enrollment_period_preview_payload(preview)


@app.post("/api/benefits/enrollment-periods/commit")
def benefits_enrollment_period_commit(
    request: EnrollmentPeriodRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _benefits_workflow_service().commit_enrollment_period(request)
    _invalidate_dashboard_summary_cache()
    return _enrollment_period_result_payload(result)


@app.get("/api/benefits/employee-enrollments")
def benefits_employee_enrollments(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _benefits_workflow_service().list_employee_enrollments(limit=limit, offset=offset)


@app.post("/api/benefits/employee-enrollments/preview")
def benefits_employee_enrollment_preview(request: EmployeeEnrollmentRequest) -> dict[str, Any]:
    preview = _benefits_workflow_service().preview_employee_enrollment(request)
    return _employee_enrollment_preview_payload(preview)


@app.post("/api/benefits/employee-enrollments/commit")
def benefits_employee_enrollment_commit(
    request: EmployeeEnrollmentRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _benefits_workflow_service().commit_employee_enrollment(request)
    _invalidate_dashboard_summary_cache()
    return _employee_enrollment_result_payload(result)


@app.get("/api/benefits/life-events")
def benefits_life_events(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _benefits_workflow_service().list_life_events(limit=limit, offset=offset)


@app.post("/api/benefits/life-events/preview")
def benefits_life_event_preview(request: BenefitLifeEventRequest) -> dict[str, Any]:
    preview = _benefits_workflow_service().preview_life_event(request)
    return _life_event_preview_payload(preview)


@app.post("/api/benefits/life-events/commit")
def benefits_life_event_commit(
    request: BenefitLifeEventRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _benefits_workflow_service().commit_life_event(request)
    _invalidate_dashboard_summary_cache()
    return _life_event_result_payload(result)


@app.post("/api/benefits/life-events/{event_id}/approve")
def benefits_life_event_approve(
    event_id: str,
    request: BenefitLifeEventDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _benefits_workflow_service().approve_life_event(event_id, request)
    _invalidate_dashboard_summary_cache()
    return _life_event_result_payload(result)


@app.post("/api/benefits/life-events/{event_id}/deny")
def benefits_life_event_deny(
    event_id: str,
    request: BenefitLifeEventDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _benefits_workflow_service().deny_life_event(event_id, request)
    _invalidate_dashboard_summary_cache()
    return _life_event_result_payload(result)


@app.get("/api/talent/requisitions")
def talent_requisitions(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _talent_workflow_service().list_requisitions(limit=limit, offset=offset)


@app.post("/api/talent/requisitions/preview")
def talent_requisition_preview(request: TalentRequisitionRequest) -> dict[str, Any]:
    preview = _talent_workflow_service().preview_requisition(request)
    return _talent_workflow_payload(preview, default_operation_type="talent_requisition_created")


@app.post("/api/talent/requisitions/commit")
def talent_requisition_commit(
    request: TalentRequisitionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().commit_requisition(request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="talent_requisition_created")


@app.get("/api/talent/candidates")
def talent_candidates(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _talent_workflow_service().list_candidates(limit=limit, offset=offset)


@app.post("/api/talent/candidates/preview")
def talent_candidate_preview(request: TalentCandidateRequest) -> dict[str, Any]:
    preview = _talent_workflow_service().preview_candidate(request)
    return _talent_workflow_payload(preview, default_operation_type="talent_candidate_added")


@app.post("/api/talent/candidates/commit")
def talent_candidate_commit(
    request: TalentCandidateRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().commit_candidate(request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="talent_candidate_added")


@app.post("/api/talent/candidates/{candidate_id}/advance-stage")
def talent_candidate_advance_stage(
    candidate_id: str,
    request: TalentCandidateStageRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().advance_candidate_stage(candidate_id, request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="talent_candidate_stage_advanced")


@app.post("/api/talent/candidates/{candidate_id}/reject")
def talent_candidate_reject(
    candidate_id: str,
    request: TalentCandidateRejectRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().reject_candidate(candidate_id, request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="talent_candidate_rejected")


@app.get("/api/talent/offers")
def talent_offers(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _talent_workflow_service().list_offers(limit=limit, offset=offset)


@app.post("/api/talent/offers/preview")
def talent_offer_preview(request: TalentOfferRequest) -> dict[str, Any]:
    preview = _talent_workflow_service().preview_offer(request)
    return _talent_workflow_payload(preview, default_operation_type="talent_offer_extended")


@app.post("/api/talent/offers/commit")
def talent_offer_commit(
    request: TalentOfferRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().commit_offer(request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="talent_offer_extended")


@app.post("/api/talent/offers/{offer_id}/accept")
def talent_offer_accept(
    offer_id: str,
    request: TalentOfferDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().accept_offer(offer_id, request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="talent_offer_accepted")


@app.post("/api/talent/offers/{offer_id}/decline")
def talent_offer_decline(
    offer_id: str,
    request: TalentOfferDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().decline_offer(offer_id, request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="talent_offer_declined")


@app.get("/api/talent/onboarding-tasks")
def talent_onboarding_tasks(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _talent_workflow_service().list_onboarding_tasks(limit=limit, offset=offset)


@app.post("/api/talent/onboarding-tasks/preview")
def talent_onboarding_task_preview(request: OnboardingTaskRequest) -> dict[str, Any]:
    preview = _talent_workflow_service().preview_onboarding_task(request)
    return _talent_workflow_payload(preview, default_operation_type="onboarding_task_created")


@app.post("/api/talent/onboarding-tasks/commit")
def talent_onboarding_task_commit(
    request: OnboardingTaskRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().commit_onboarding_task(request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="onboarding_task_created")


@app.post("/api/talent/onboarding-tasks/{task_id}/complete")
def talent_onboarding_task_complete(
    task_id: str,
    request: OnboardingTaskCompleteRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().complete_onboarding_task(task_id, request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="onboarding_task_completed")


@app.post("/api/talent/onboarding-tasks/{task_id}/send-reminder")
def talent_onboarding_task_reminder(
    task_id: str,
    request: OnboardingTaskReminderRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _talent_workflow_service().send_onboarding_reminder(task_id, request)
    _invalidate_dashboard_summary_cache()
    return _talent_workflow_payload(result, default_operation_type="onboarding_reminder_sent")


@app.get("/api/payroll/runs")
def payroll_runs(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _payroll_workflow_service().list_payroll_runs(limit=limit, offset=offset)


@app.post("/api/payroll/runs/preview")
def payroll_run_preview(request: PayrollRunRequest) -> dict[str, Any]:
    preview = _payroll_workflow_service().preview_payroll_run(request)
    return _payroll_workflow_payload(preview, default_operation_type="payroll_run_created")


@app.post("/api/payroll/runs/commit")
def payroll_run_commit(
    request: PayrollRunRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _payroll_workflow_service().commit_payroll_run(request)
    _invalidate_dashboard_summary_cache()
    return _payroll_workflow_payload(result, default_operation_type="payroll_run_created")


@app.post("/api/payroll/runs/{payroll_run_id}/calculate")
def payroll_run_calculate(
    payroll_run_id: str,
    request: PayrollRunActionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _payroll_workflow_service().calculate_payroll_run(payroll_run_id, request)
    _invalidate_dashboard_summary_cache()
    return _payroll_workflow_payload(result, default_operation_type="payroll_run_calculated")


@app.post("/api/payroll/runs/{payroll_run_id}/submit")
def payroll_run_submit(
    payroll_run_id: str,
    request: PayrollRunActionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _payroll_workflow_service().submit_payroll_run(payroll_run_id, request)
    _invalidate_dashboard_summary_cache()
    return _payroll_workflow_payload(result, default_operation_type="payroll_submitted_for_approval")


@app.post("/api/payroll/runs/{payroll_run_id}/approve")
def payroll_run_approve(
    payroll_run_id: str,
    request: PayrollRunActionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _payroll_workflow_service().approve_payroll_run(payroll_run_id, request)
    _invalidate_dashboard_summary_cache()
    return _payroll_workflow_payload(result, default_operation_type="payroll_run_approved")


@app.post("/api/payroll/runs/{payroll_run_id}/reject")
def payroll_run_reject(
    payroll_run_id: str,
    request: PayrollRunActionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _payroll_workflow_service().reject_payroll_run(payroll_run_id, request)
    _invalidate_dashboard_summary_cache()
    return _payroll_workflow_payload(result, default_operation_type="payroll_run_rejected")


@app.post("/api/payroll/runs/{payroll_run_id}/process")
def payroll_run_process(
    payroll_run_id: str,
    request: PayrollRunActionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _payroll_workflow_service().process_payroll_run(payroll_run_id, request)
    _invalidate_dashboard_summary_cache()
    return _payroll_workflow_payload(result, default_operation_type="payroll_run_processed")


@app.get("/api/payroll/adjustments")
def payroll_adjustments(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _payroll_workflow_service().list_adjustments(limit=limit, offset=offset)


@app.post("/api/payroll/adjustments/preview")
def payroll_adjustment_preview(request: PayrollAdjustmentRequest) -> dict[str, Any]:
    preview = _payroll_workflow_service().preview_adjustment(request)
    return _payroll_workflow_payload(preview, default_operation_type="payroll_adjustment_created")


@app.post("/api/payroll/adjustments/commit")
def payroll_adjustment_commit(
    request: PayrollAdjustmentRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _payroll_workflow_service().commit_adjustment(request)
    _invalidate_dashboard_summary_cache()
    return _payroll_workflow_payload(result, default_operation_type="payroll_adjustment_created")


@app.get("/api/training/courses")
def training_courses(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _training_workflow_service().list_courses(limit=limit, offset=offset)


@app.post("/api/training/courses/preview")
def training_course_preview(request: TrainingCourseRequest) -> dict[str, Any]:
    preview = _training_workflow_service().preview_course(request)
    return _training_workflow_payload(preview, default_operation_type="training_course_created")


@app.post("/api/training/courses/commit")
def training_course_commit(
    request: TrainingCourseRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _training_workflow_service().commit_course(request)
    _invalidate_dashboard_summary_cache()
    return _training_workflow_payload(result, default_operation_type="training_course_created")


@app.get("/api/training/course-assignments")
def training_course_assignments(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _training_workflow_service().list_assignments(limit=limit, offset=offset)


@app.post("/api/training/course-assignments/preview")
def training_assignment_preview(request: TrainingAssignmentRequest) -> dict[str, Any]:
    preview = _training_workflow_service().preview_assignment(request)
    return _training_workflow_payload(preview, default_operation_type="training_course_assigned")


@app.post("/api/training/course-assignments/commit")
def training_assignment_commit(
    request: TrainingAssignmentRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _training_workflow_service().commit_assignment(request)
    _invalidate_dashboard_summary_cache()
    return _training_workflow_payload(result, default_operation_type="training_course_assigned")


@app.post("/api/training/course-assignments/{assignment_id}/complete")
def training_assignment_complete(
    assignment_id: str,
    request: TrainingCompletionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _training_workflow_service().complete_assignment(assignment_id, request)
    _invalidate_dashboard_summary_cache()
    return _training_workflow_payload(result, default_operation_type="training_course_completed")


@app.post("/api/training/course-assignments/{assignment_id}/send-reminder")
def training_assignment_reminder(
    assignment_id: str,
    request: TrainingReminderRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _training_workflow_service().send_reminder(assignment_id, request)
    _invalidate_dashboard_summary_cache()
    return _training_workflow_payload(result, default_operation_type="training_reminder_sent")


@app.get("/api/training/reminders")
def training_reminders(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _training_workflow_service().list_reminders(limit=limit, offset=offset)


@app.get("/api/training/certifications")
def training_certifications(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _training_workflow_service().list_certifications(limit=limit, offset=offset)


@app.post("/api/training/certifications/preview")
def training_certification_preview(request: EmployeeCertificationRequest) -> dict[str, Any]:
    preview = _training_workflow_service().preview_certification(request)
    return _training_workflow_payload(preview, default_operation_type="employee_certification_recorded")


@app.post("/api/training/certifications/commit")
def training_certification_commit(
    request: EmployeeCertificationRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _training_workflow_service().commit_certification(request)
    _invalidate_dashboard_summary_cache()
    return _training_workflow_payload(result, default_operation_type="employee_certification_recorded")


@app.post("/api/training/certifications/{certification_id}/renew")
def training_certification_renew(
    certification_id: str,
    request: CertificationRenewalRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _training_workflow_service().renew_certification(certification_id, request)
    _invalidate_dashboard_summary_cache()
    return _training_workflow_payload(result, default_operation_type="employee_certification_renewed")


@app.get("/api/planning/headcount-plans")
def planning_headcount_plans(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _planning_workflow_service().list_headcount_plans(limit=limit, offset=offset)


@app.get("/api/planning/headcount-plan-lines")
def planning_headcount_plan_lines(
    plan_id: str | None = Query(default=None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _planning_workflow_service().list_headcount_plan_lines(plan_id=plan_id, limit=limit, offset=offset)


@app.post("/api/planning/headcount-plans/preview")
def planning_headcount_plan_preview(request: HeadcountPlanRequest) -> dict[str, Any]:
    preview = _planning_workflow_service().preview_headcount_plan(request)
    return _planning_workflow_payload(preview, default_operation_type="headcount_plan_created")


@app.post("/api/planning/headcount-plans/commit")
def planning_headcount_plan_commit(
    request: HeadcountPlanRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().commit_headcount_plan(request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="headcount_plan_created")


@app.post("/api/planning/headcount-plans/{plan_id}/line-update")
def planning_headcount_plan_line_update(
    plan_id: str,
    request: HeadcountPlanLineUpdateRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().update_headcount_plan_line(plan_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="headcount_plan_line_updated")


@app.post("/api/planning/headcount-plans/{plan_id}/submit")
def planning_headcount_plan_submit(
    plan_id: str,
    request: HeadcountPlanSubmitRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().submit_headcount_plan(plan_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="headcount_plan_submitted")


@app.post("/api/planning/headcount-plans/{plan_id}/approve")
def planning_headcount_plan_approve(
    plan_id: str,
    request: HeadcountPlanApprovalRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().approve_headcount_plan(plan_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="headcount_plan_approved")


@app.post("/api/planning/headcount-plans/{plan_id}/reject")
def planning_headcount_plan_reject(
    plan_id: str,
    request: HeadcountPlanApprovalRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().reject_headcount_plan(plan_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="headcount_plan_rejected")


@app.get("/api/planning/labor-budgets")
def planning_labor_budgets(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _planning_workflow_service().list_labor_budgets(limit=limit, offset=offset)


@app.get("/api/planning/labor-budget-lines")
def planning_labor_budget_lines(
    budget_id: str | None = Query(default=None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _planning_workflow_service().list_labor_budget_lines(budget_id=budget_id, limit=limit, offset=offset)


@app.post("/api/planning/labor-budgets/preview")
def planning_labor_budget_preview(request: LaborBudgetRequest) -> dict[str, Any]:
    preview = _planning_workflow_service().preview_labor_budget(request)
    return _planning_workflow_payload(preview, default_operation_type="labor_budget_created")


@app.post("/api/planning/labor-budgets/commit")
def planning_labor_budget_commit(
    request: LaborBudgetRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().commit_labor_budget(request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="labor_budget_created")


@app.post("/api/planning/labor-budgets/{budget_id}/line-update")
def planning_labor_budget_line_update(
    budget_id: str,
    request: LaborBudgetLineUpdateRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().update_labor_budget_line(budget_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="labor_budget_line_updated")


@app.post("/api/planning/labor-budgets/{budget_id}/submit")
def planning_labor_budget_submit(
    budget_id: str,
    request: LaborBudgetSubmitRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().submit_labor_budget(budget_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="labor_budget_submitted")


@app.post("/api/planning/labor-budgets/{budget_id}/approve")
def planning_labor_budget_approve(
    budget_id: str,
    request: LaborBudgetApprovalRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().approve_labor_budget(budget_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="labor_budget_approved")


@app.post("/api/planning/labor-budgets/{budget_id}/reject")
def planning_labor_budget_reject(
    budget_id: str,
    request: LaborBudgetApprovalRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().reject_labor_budget(budget_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="labor_budget_rejected")


@app.get("/api/planning/forecast-scenarios")
def planning_forecast_scenarios(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _planning_workflow_service().list_forecast_scenarios(limit=limit, offset=offset)


@app.get("/api/planning/forecast-outputs")
def planning_forecast_outputs(
    scenario_id: str | None = Query(default=None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _planning_workflow_service().list_forecast_outputs(scenario_id=scenario_id, limit=limit, offset=offset)


@app.post("/api/planning/forecast-scenarios/preview")
def planning_forecast_scenario_preview(request: ForecastScenarioRequest) -> dict[str, Any]:
    preview = _planning_workflow_service().preview_forecast_scenario(request)
    return _planning_workflow_payload(preview, default_operation_type="forecast_scenario_created")


@app.post("/api/planning/forecast-scenarios/commit")
def planning_forecast_scenario_commit(
    request: ForecastScenarioRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().commit_forecast_scenario(request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="forecast_scenario_created")


@app.post("/api/planning/forecast-scenarios/compare")
def planning_forecast_scenario_compare(request: ForecastScenarioCompareRequest) -> dict[str, Any]:
    result = _planning_workflow_service().compare_forecast_scenarios(request)
    return _planning_workflow_payload(result, default_operation_type="forecast_scenarios_compared")


@app.post("/api/planning/forecast-scenarios/{scenario_id}/promote-to-budget")
def planning_forecast_scenario_promote(
    scenario_id: str,
    request: ForecastScenarioPromoteRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().promote_forecast_scenario(scenario_id, request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="forecast_scenario_promoted_to_budget")


@app.post("/api/planning/plan-vs-actual/report")
def planning_plan_vs_actual_report(request: PlanVsActualReportRequest) -> dict[str, Any]:
    result = _planning_workflow_service().run_plan_vs_actual_report(request)
    return _planning_workflow_payload(result, default_operation_type="plan_vs_actual_report_generated")


@app.post("/api/planning/plan-vs-actual/export")
def planning_plan_vs_actual_export(
    request: PlanVsActualExportRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _planning_workflow_service().export_plan_vs_actual_report(request)
    _invalidate_dashboard_summary_cache()
    return _planning_workflow_payload(result, default_operation_type="plan_vs_actual_exported")


@app.get("/api/planning/report-requests")
def planning_report_requests(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _planning_workflow_service().list_planning_report_requests(limit=limit, offset=offset)


@app.get("/api/time/timecards")
def time_timecards(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _time_workflow_service().list_timecards(limit=limit, offset=offset)


@app.get("/api/time/attendance-events")
def time_attendance_events(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _time_workflow_service().list_attendance_events(limit=limit, offset=offset)


@app.post("/api/time/timecards/{timecard_id}/submit")
def timecard_submit(
    timecard_id: str,
    request: TimecardSubmitRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().submit_timecard(timecard_id, request)
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="timecard_submitted")


@app.post("/api/time/timecards/{timecard_id}/approve")
def timecard_approve(
    timecard_id: str,
    request: TimecardDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().decide_timecard(timecard_id, request, decision="approve")
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="timecard_approved")


@app.post("/api/time/timecards/{timecard_id}/reject")
def timecard_reject(
    timecard_id: str,
    request: TimecardDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().decide_timecard(timecard_id, request, decision="reject")
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="timecard_rejected")


@app.post("/api/time/timecards/{timecard_id}/override")
def timecard_override(
    timecard_id: str,
    request: TimecardOverrideRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().override_timecard(timecard_id, request)
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="timecard_admin_override")


@app.get("/api/time/overtime-requests")
def time_overtime_requests(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _time_workflow_service().list_overtime_requests(limit=limit, offset=offset)


@app.post("/api/time/overtime-requests/preview")
def time_overtime_request_preview(request: OvertimeRequestRequest) -> dict[str, Any]:
    preview = _time_workflow_service().preview_overtime_request(request)
    return _time_workflow_payload(preview, default_operation_type="overtime_requested")


@app.post("/api/time/overtime-requests/commit")
def time_overtime_request_commit(
    request: OvertimeRequestRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().commit_overtime_request(request)
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="overtime_requested")


@app.post("/api/time/overtime-requests/{request_id}/approve")
def time_overtime_request_approve(
    request_id: str,
    request: OvertimeDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().decide_overtime_request(request_id, request, decision="approve")
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="overtime_approved")


@app.post("/api/time/overtime-requests/{request_id}/deny")
def time_overtime_request_deny(
    request_id: str,
    request: OvertimeDecisionRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().decide_overtime_request(request_id, request, decision="deny")
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="overtime_denied")


@app.get("/api/time/work-schedules")
def time_work_schedules(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _time_workflow_service().list_work_schedules(limit=limit, offset=offset)


@app.get("/api/time/schedule-assignments")
def time_schedule_assignments(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return _time_workflow_service().list_schedule_assignments(limit=limit, offset=offset)


@app.post("/api/time/work-schedules/preview")
def time_work_schedule_preview(request: WorkScheduleRequest) -> dict[str, Any]:
    preview = _time_workflow_service().preview_work_schedule(request)
    return _time_workflow_payload(preview, default_operation_type="schedule_created")


@app.post("/api/time/work-schedules/commit")
def time_work_schedule_commit(
    request: WorkScheduleRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().commit_work_schedule(request)
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="schedule_created")


@app.post("/api/time/schedule-assignments/commit")
def time_schedule_assignment_commit(
    request: ScheduleAssignmentRequest,
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _time_workflow_service().commit_schedule_assignment(request)
    _invalidate_dashboard_summary_cache()
    return _time_workflow_payload(result, default_operation_type="schedule_assigned")


@app.get("/api/schedules")
def schedule_builder_blocks(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    employee_id: str | None = Query(default=None),
    department: str | None = Query(default=None),
    location: str | None = Query(default=None),
    limit: int = Query(250, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _service, _actor = _control_plane_actor("time.read", x_user_id, x_request_id)
    return _schedule_builder_service().list_schedule_blocks(
        start_date=start_date,
        end_date=end_date,
        employee_id=employee_id,
        department=department,
        location=location,
        limit=limit,
        offset=offset,
    )


@app.post("/api/schedules")
def schedule_builder_create(
    request: ScheduleBlockRequest,
    x_confirm_generation: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    _service, actor = _control_plane_actor("time.manage", x_user_id, x_request_id)
    try:
        result = _schedule_builder_service().create_schedule_block(request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.put("/api/schedules/{schedule_id}")
def schedule_builder_update(
    schedule_id: str,
    request: ScheduleBlockRequest,
    x_confirm_generation: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    _service, actor = _control_plane_actor("time.manage", x_user_id, x_request_id)
    try:
        result = _schedule_builder_service().update_schedule_block(schedule_id, request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.post("/api/schedules/{schedule_id}/cancel")
def schedule_builder_cancel(
    schedule_id: str,
    request: ScheduleBlockCancelRequest,
    x_confirm_generation: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
    x_request_id: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    _service, actor = _control_plane_actor("time.manage", x_user_id, x_request_id)
    try:
        result = _schedule_builder_service().cancel_schedule_block(schedule_id, request, actor=actor)
        _invalidate_dashboard_summary_cache()
        return result
    except Exception as exc:
        _raise_control_plane_http_error(exc)
        raise


@app.get("/api/monitoring/health")
def monitoring_health() -> dict[str, Any]:
    storage_health = storage.health().__dict__
    database_status = storage_health.get("database_status") if storage.backend == "postgresql" else "not_applicable"
    build = build_metadata()
    status_value = "ok"
    if storage.backend == "postgresql" and database_status != "ok":
        status_value = "degraded"
    return {
        "app_name": APP_NAME,
        "environment": settings.simulator_env,
        "status": status_value,
        "version": build["app_version"],
        "build_sha": build["build_sha"],
        "timestamp_utc": _now_iso(),
        "storage_backend": storage.backend,
        "database_status": database_status,
        "uptime_seconds": round(time.monotonic() - APP_STARTED_MONOTONIC, 3),
    }


@app.get("/api/simulator/config")
def simulator_config() -> dict[str, Any]:
    return {
        "environment": settings.simulator_env,
        "version": build_metadata()["app_version"],
        "storage_backend": storage.backend,
        "data_root": str(settings.data_root),
        "export_root": str(settings.export_root),
        "accepted_output_pointer_configured": settings.accepted_output_pointer_path is not None,
        "database_url_configured": bool(settings.database_url),
        "serve_frontend": settings.serve_frontend,
        "frontend_dist": str(settings.frontend_dist),
        "cors_origins": list(settings.cors_origins),
        "default_company_code": settings.default_company_code,
        "fiscal_year_start_month": settings.fiscal_year_start_month,
        "require_confirmation": settings.require_confirmation,
        "allow_schema_drift": settings.allow_schema_drift,
        "allow_late_arriving_records": settings.allow_late_arriving_records,
        "allow_retro_payroll_adjustments": settings.allow_retro_payroll_adjustments,
    }


@app.get("/api/dashboard/summary")
def dashboard_summary() -> dict[str, Any]:
    cache_ttl = max(DASHBOARD_SUMMARY_CACHE_TTL_SECONDS, 0)
    now = time.monotonic()
    with _dashboard_summary_cache_lock:
        cached_payload = _dashboard_summary_cache["payload"]
        cached_at_monotonic = float(_dashboard_summary_cache["cached_at_monotonic"] or 0.0)
        if cached_payload is not None and cache_ttl > 0 and now - cached_at_monotonic <= cache_ttl:
            payload = copy.deepcopy(cached_payload)
            payload["performance"] = {
                "cache_status": "hit",
                "cache_ttl_seconds": cache_ttl,
                "cache_age_seconds": round(now - cached_at_monotonic, 3),
                "summary_compute_ms": _dashboard_summary_cache["compute_ms"],
            }
            return payload

    started = time.perf_counter()
    payload = _dashboard_metrics()
    compute_ms = round((time.perf_counter() - started) * 1000, 2)
    cached_at = _now_iso()
    with _dashboard_summary_cache_lock:
        _dashboard_summary_cache.update(
            {
                "payload": copy.deepcopy(payload),
                "cached_at": cached_at,
                "cached_at_monotonic": now,
                "compute_ms": compute_ms,
            }
        )
    payload["performance"] = {
        "cache_status": "miss",
        "cache_ttl_seconds": cache_ttl,
        "cache_age_seconds": 0,
        "summary_compute_ms": compute_ms,
    }
    PERFORMANCE_LOGGER.info("dashboard_summary_timing cache_status=miss duration_ms=%.2f", compute_ms)
    return payload


@app.get("/api/generation/status")
def generation_status() -> dict[str, Any]:
    status_payload = storage.read_metadata("generation_status.json")
    if status_payload:
        status_payload["continuous"] = storage.read_metadata("continuous_status.json") or {"status": "stopped"}
        return status_payload
    return {"status": "no_data", "last_run": None, "next_steps": ["Run scripts/generate_seed_data.py"]}


@app.get("/api/generation/runs")
def generation_runs() -> dict[str, Any]:
    runs = storage.read_run_history()
    return {"runs": list(reversed(runs)), "status": "ok" if runs else "no_data"}


@app.get("/api/runs")
def all_runs() -> dict[str, Any]:
    return generation_runs()


@app.post("/api/generation/seed")
def generation_seed(x_confirm_generation: str | None = Header(default=None)) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _workforce_service().generate_seed(_operation_context())
    return {
        "status": "completed",
        "action": "seed_generation",
        "storage_backend": storage.backend,
        "row_counts": result.payload["status"]["row_counts"],
    }


@app.post("/api/generation/incremental")
def generation_incremental(
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    result = _workforce_service().run_incremental(_operation_context(), scale=1)
    return {
        "status": "completed",
        "action": "incremental_generation",
        "storage_backend": storage.backend,
        "action_count": result.payload["action_count"],
        "actions": result.payload["actions"],
    }


@app.post("/api/generation/validate")
def generation_validate(x_confirm_generation: str | None = Header(default=None)) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    return _workforce_service().validate_current_data(_operation_context()).payload


@app.get("/api/validation/latest")
def validation_latest() -> dict[str, Any]:
    payload = storage.read_metadata("validation_latest.json")
    return payload or {"validation_status": "not_run", "issues": []}


@app.post("/api/generation/export")
def generation_export(
    batch_id: str | None = Query(default=None),
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    return _workforce_service().create_export_batch(_operation_context(), batch_id=batch_id).payload


@app.get("/api/exports/latest")
def exports_latest() -> dict[str, Any]:
    return storage.latest_export_manifest() or {"status": "no_data"}


@app.get("/api/continuous/status")
def continuous_status() -> dict[str, Any]:
    from scripts.run_continuous_generation import read_continuous_status

    return read_continuous_status(settings.data_root)


@app.get("/api/continuous/logs")
def continuous_logs(limit: int = Query(100, ge=1, le=500)) -> dict[str, Any]:
    path = Path("logs") / "continuous_generation.log"
    if not path.exists():
        return {"status": "no_data", "log_path": str(path), "lines": []}
    lines = path.read_text(encoding="utf-8").splitlines()
    return {"status": "ok", "log_path": str(path), "lines": lines[-limit:]}


@app.post("/api/continuous/start")
def continuous_start(
    interval_seconds: int = Query(5, ge=1),
    cycles: int = Query(1, ge=1, le=100),
    seed: int = Query(20260529),
    scale: int = Query(1, ge=1, le=1),
    infinite: bool = Query(False),
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    try:
        result = _workforce_service().start_continuous(
            _operation_context(),
            ContinuousOptions(
                interval_seconds=interval_seconds,
                cycles=cycles,
                seed=seed,
                scale=scale,
                infinite=infinite,
            ),
        )
    except ContinuousStartError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return result.payload


@app.post("/api/continuous/stop")
def continuous_stop(x_confirm_generation: str | None = Header(default=None)) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    return _workforce_service().stop_continuous(_operation_context()).payload


@app.get("/api/adp/workers")
def adp_workers(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_workers", limit, offset)


@app.get("/api/adp/payroll")
def adp_payroll(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    response = _table("adp", "adp_pay_statements", limit, offset)
    response["payroll_runs"] = storage.read_table("adp", "adp_payroll_runs", limit=50, offset=0)["rows"]
    return response


@app.get("/api/adp/timecards")
def adp_timecards(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_timecards", limit, offset)


@app.get("/api/adp/departments")
def adp_departments(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_departments", limit, offset)


@app.get("/api/adp/benefits")
def adp_benefits(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_benefit_enrollments", limit, offset)


@app.get("/api/adp/training")
def adp_training(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_training_records", limit, offset)


@app.get("/api/adp/positions")
def adp_positions(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_positions", limit, offset)


@app.get("/api/adp/pto")
def adp_pto(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_pto_balances", limit, offset)


@app.get("/api/adp/absence")
def adp_absence(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_absence_requests", limit, offset)


@app.get("/api/adp/lifecycle")
def adp_lifecycle(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return {
        "hiring_events": storage.read_table("adp", "adp_hiring_events", limit, offset),
        "termination_events": storage.read_table("adp", "adp_termination_events", limit, offset),
        "transfer_events": storage.read_table("adp", "adp_transfer_events", limit, offset),
        "promotion_events": storage.read_table("adp", "adp_promotion_events", limit, offset),
    }


@app.get("/api/adaptive/versions")
def adaptive_versions(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_versions", limit, offset)


@app.get("/api/adaptive/headcount")
def adaptive_headcount(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_headcount_plan", limit, offset)


@app.get("/api/adaptive/labor-budget")
def adaptive_labor_budget(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_labor_budget", limit, offset)


@app.get("/api/adaptive/scenarios")
def adaptive_scenarios(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_scenarios", limit, offset)


@app.get("/api/adaptive/plan-actual")
def adaptive_plan_actual(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_plan_actual_bridge", limit, offset)


@app.get("/api/exports")
def exports() -> dict[str, Any]:
    latest = storage.latest_export_manifest()
    return {
        "status": "ok" if latest else "no_data",
        "export_root": str(settings.export_root),
        "latest_manifest": latest,
        "batches": storage.list_export_batches(),
    }


@app.get("/api/monitoring/source-freshness")
def source_freshness() -> dict[str, Any]:
    return _source_freshness_payload()


@app.get("/api/monitoring/validation")
def monitoring_validation() -> dict[str, Any]:
    validation = storage.read_metadata("validation_latest.json")
    return {
        "app_name": APP_NAME,
        "latest_validation_status": validation.get("validation_status", "not_run"),
        "latest_validation_at": validation.get("validated_at"),
        "errors_count": validation.get("error_count", 0),
        "warnings_count": validation.get("warning_count", 0),
        "validation_summary": {
            "validation_run_id": validation.get("validation_run_id"),
            "issue_count": validation.get("issue_count", 0),
            "issues": validation.get("issues", [])[:25],
        },
        "validation_artifact_path": "",
    }


@app.get("/api/monitoring/export-manifest")
def monitoring_export_manifest() -> dict[str, Any]:
    manifest = storage.latest_export_manifest()
    summary = _safe_export_summary(manifest) if manifest else {}
    return {
        "app_name": APP_NAME,
        "latest_export_batch_id": summary.get("extraction_batch_id"),
        "latest_export_at": summary.get("generated_at"),
        "export_file_count": summary.get("file_count", 0),
        "export_row_count": summary.get("row_count", 0),
        "export_manifest_summary": summary,
        "export_status": "ok" if manifest else "no_data",
    }


@app.get("/api/monitoring/run-history")
def monitoring_run_history() -> dict[str, Any]:
    return _monitoring_run_history_payload()


@app.get("/api/monitoring/security-events")
def monitoring_security_events() -> dict[str, Any]:
    return _empty_security_events()


@app.get("/api/monitoring/user-access")
def monitoring_user_access() -> dict[str, Any]:
    return _empty_user_access_events()


@app.post("/api/operations/adls-smoke-upload", response_model=None)
def adls_smoke_upload(payload: AdlsSmokeUploadRequest) -> Any:
    if payload.confirm != CONFIRMATION_PHRASE:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "status": "confirmation_required",
                "message": f'Send {{"confirm":"{CONFIRMATION_PHRASE}"}} to upload the tiny ADLS smoke batch.',
            },
        )
    try:
        return run_adls_smoke_upload(source_system="hr")
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={
                "source_system": "hr",
                "status": "failed",
                "file_count": 0,
                "row_count": 0,
                "uploaded_paths": [],
                "batch_id": None,
                "auth_mode": os.getenv("DATA_LAKE_AUTH_MODE", "managed_identity"),
                "account_name": os.getenv("DATA_LAKE_ACCOUNT_NAME", ""),
                "container": os.getenv("DATA_LAKE_CONTAINER", "datalake"),
                "error": str(exc),
            },
        )


@app.get("/api/monitoring/schema-drift")
def schema_drift() -> dict[str, Any]:
    return {
        "status": "planned",
        "enabled": settings.allow_schema_drift,
        "planned_modes": ["nullable_column_addition", "enum_expansion", "late_field_population"],
    }


frontend_dist = settings.frontend_dist
if settings.serve_frontend and frontend_dist.exists():
    assets_path = frontend_dist / "assets"
    if assets_path.exists():
        app.mount("/assets", StaticFiles(directory=assets_path), name="frontend-assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root() -> FileResponse:
        index_path = frontend_dist / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Frontend build not found")
        return FileResponse(index_path)

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        requested_path = frontend_dist / full_path
        if requested_path.is_file():
            return FileResponse(requested_path)
        index_path = frontend_dist / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Frontend build not found")
        return FileResponse(index_path)
