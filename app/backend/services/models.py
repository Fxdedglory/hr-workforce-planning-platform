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
class BenefitPlanRequest:
    """Request to create a Benefit Plan Master row."""

    plan_name: str
    plan_type: str
    carrier_name: str
    plan_year_start: str
    plan_year_end: str
    enrollment_type: str
    employee_monthly_premium_employee_only: str
    employee_monthly_premium_family: str
    employer_monthly_contribution_employee_only: str
    employer_monthly_contribution_family: str
    deduction_frequency: str
    pre_tax_eligible: bool
    waiting_period: str
    eligibility_groups: str
    status: str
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
class BenefitPlanPreview:
    """Dry-run response for the Benefit Plan Master workflow."""

    operation_id: str
    status: str
    request: BenefitPlanRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BenefitPlanResult:
    """Result envelope for a committed Benefit Plan Master workflow."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EnrollmentPeriodRequest:
    """Request to create a Benefits Open Enrollment period."""

    enrollment_period_name: str
    plan_year: str
    enrollment_start_date: str
    enrollment_end_date: str
    coverage_effective_date: str
    eligible_plan_ids: tuple[str, ...]
    eligible_employee_scope: str
    allow_waiver: bool
    require_re_enrollment: bool
    communication_date: str
    status: str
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
class EnrollmentPeriodPreview:
    """Dry-run response for the Open Enrollment Period workflow."""

    operation_id: str
    status: str
    request: EnrollmentPeriodRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EnrollmentPeriodResult:
    """Result envelope for a committed Open Enrollment Period workflow."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EmployeeEnrollmentRequest:
    """Request to create an employee benefit election."""

    worker_id: str
    enrollment_period_id: str
    plan_id: str
    coverage_tier: str
    waiver_selected: bool
    dependent_count: str
    per_paycheck_cost: str
    effective_date: str
    election_status: str
    notes: str = ""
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
class EmployeeEnrollmentPreview:
    """Dry-run response for an employee benefit election."""

    operation_id: str
    status: str
    request: EmployeeEnrollmentRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EmployeeEnrollmentResult:
    """Result envelope for a committed employee benefit election."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BenefitLifeEventRequest:
    """Request to report a benefits qualifying life event."""

    worker_id: str
    life_event_type: str
    event_date: str
    affected_plan_ids: tuple[str, ...]
    supporting_document_ref: str
    notes: str
    verification_status: str
    special_enrollment_deadline: str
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
class BenefitLifeEventPreview:
    """Dry-run response for a benefits qualifying life event."""

    operation_id: str
    status: str
    request: BenefitLifeEventRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BenefitLifeEventResult:
    """Result envelope for a benefits life event mutation."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BenefitLifeEventDecisionRequest:
    """Request to approve or deny a benefits qualifying life event."""

    decision_notes: str = ""
    supporting_document_ref: str = ""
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
class TalentRequisitionRequest:
    """Request to create a Talent requisition."""

    job_title: str
    department_id: str
    hiring_manager_worker_id: str
    recruiter_name: str
    employment_type: str
    target_start_date: str
    number_of_openings: str
    salary_min: str
    salary_max: str
    work_arrangement: str
    site_id: str
    job_description: str
    required_qualifications: str
    preferred_qualifications: str = ""
    sourcing_channels: str = ""
    priority: str = "Medium"
    justification: str = ""
    status: str = "Draft"
    position_id: str | None = None
    headcount_plan_reference: str | None = None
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
class TalentRequisitionPreview:
    """Dry-run response for Talent requisition creation."""

    operation_id: str
    status: str
    request: TalentRequisitionRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TalentRequisitionResult:
    """Result envelope for a committed Talent requisition."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TalentCandidateRequest:
    """Request to add a candidate to a requisition pipeline."""

    requisition_id: str
    first_name: str
    last_name: str
    email: str
    phone: str
    source: str
    candidate_stage: str
    status: str
    resume_ref: str | None = None
    linkedin_url: str | None = None
    current_employer: str | None = None
    current_title: str | None = None
    expected_salary: str | None = None
    notes: str = ""
    trigger: OperationTrigger = "human_admin"
    source_system: str = "api"
    request_id: str | None = None
    actor_label: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def operation_source(self) -> str:
        return self.source_system

    def operation_context(self) -> OperationContext:
        return OperationContext(
            trigger=self.trigger,
            request_id=self.request_id,
            actor_label=self.actor_label,
            source=self.source_system,
            metadata=self.metadata,
        )


@dataclass(frozen=True)
class TalentCandidatePreview:
    """Dry-run response for candidate creation."""

    operation_id: str
    status: str
    request: TalentCandidateRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TalentCandidateResult:
    """Result envelope for committed candidate creation."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TalentCandidateStageRequest:
    """Request to advance a candidate to a new stage."""

    candidate_stage: str
    notes: str = ""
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
class TalentCandidateStageResult:
    """Result envelope for a candidate stage update."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TalentCandidateRejectRequest:
    """Request to reject a candidate."""

    rejection_reason: str
    notify_candidate: bool = False
    notes: str = ""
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
class TalentCandidateRejectResult:
    """Result envelope for candidate rejection."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TalentOfferRequest:
    """Request to extend an offer to a candidate."""

    candidate_id: str
    requisition_id: str
    offer_salary: str
    compensation_type: str
    signing_bonus: str
    start_date: str
    offer_expiration_date: str
    benefits_start_date: str
    offer_letter_template: str
    custom_offer_message: str = ""
    offer_status: str = "Extended"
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
class TalentOfferPreview:
    """Dry-run response for extending an offer."""

    operation_id: str
    status: str
    request: TalentOfferRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TalentOfferResult:
    """Result envelope for offer creation."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TalentOfferDecisionRequest:
    """Request to accept or decline an offer."""

    decision_notes: str = ""
    close_candidate: bool = False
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
class TalentOfferDecisionResult:
    """Result envelope for offer acceptance or decline."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OnboardingTaskRequest:
    """Request to create an onboarding task."""

    task_category: str
    task_name: str
    assignee_label: str
    due_date: str
    task_status: str
    worker_id: str | None = None
    candidate_id: str | None = None
    offer_id: str | None = None
    notes: str = ""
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
class OnboardingTaskResult:
    """Result envelope for onboarding task mutations."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OnboardingTaskCompleteRequest:
    """Request to complete an onboarding task."""

    completion_notes: str = ""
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
class OnboardingTaskReminderRequest:
    """Request to record an onboarding reminder."""

    reminder_notes: str = ""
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
class PayrollRunRequest:
    """Request to create a Meridian payroll run workflow record."""

    payroll_group: str
    pay_period_start: str
    pay_period_end: str
    pay_date: str
    include_salaried: bool
    include_hourly: bool
    off_cycle_run: bool = False
    notes: str = ""
    status: str = "Draft"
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
class PayrollRunPreview:
    """Dry-run response for creating a payroll run."""

    operation_id: str
    status: str
    request: PayrollRunRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PayrollRunResult:
    """Result envelope for payroll run lifecycle operations."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PayrollRunActionRequest:
    """Request body for payroll run lifecycle actions."""

    notes: str = ""
    rejection_reason: str = ""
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
class PayrollAdjustmentRequest:
    """Request to create a payroll adjustment workflow record."""

    worker_id: str
    adjustment_type: str
    amount: str
    tax_treatment: str
    apply_to_run_id: str = ""
    justification: str = ""
    status: str = "Draft"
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
class PayrollAdjustmentPreview:
    """Dry-run response for a payroll adjustment."""

    operation_id: str
    status: str
    request: PayrollAdjustmentRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PayrollAdjustmentResult:
    """Result envelope for committed payroll adjustments."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TrainingCourseRequest:
    """Request to create a Meridian training course catalog record."""

    course_title: str
    course_code: str
    course_type: str
    delivery_method: str
    provider: str = ""
    duration_minutes: str = ""
    passing_score: str = ""
    required: bool = False
    frequency: str = "Once"
    due_within_days: str = ""
    assign_to_scope: str = ""
    course_content_url: str = ""
    certificate_issued: bool = False
    certificate_validity_months: str = ""
    expiration_reminder_lead_days: str = "0"
    status: str = "Draft"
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
class TrainingCoursePreview:
    """Dry-run response for creating a training course."""

    operation_id: str
    status: str
    request: TrainingCourseRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TrainingCourseResult:
    """Result envelope for training course catalog mutations."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TrainingAssignmentRequest:
    """Request to assign a course to one or more workers."""

    course_id: str
    worker_ids: tuple[str, ...] | list[str]
    due_date: str
    assignment_notes: str = ""
    assignment_status: str = "Assigned"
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
class TrainingAssignmentPreview:
    """Dry-run response for course assignment generation."""

    operation_id: str
    status: str
    request: TrainingAssignmentRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TrainingAssignmentResult:
    """Result envelope for committed course assignments."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TrainingCompletionRequest:
    """Request to manually mark a training assignment complete."""

    completion_date: str
    score: str = ""
    certificate_ref: str = ""
    notes: str = ""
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
class TrainingCompletionResult:
    """Result envelope for manual training completion."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TrainingReminderRequest:
    """Request to record a training reminder event."""

    reminder_message: str = ""
    cc_manager: bool = False
    reminder_channel: str = "In-App"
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
class TrainingReminderResult:
    """Result envelope for recorded training reminders."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EmployeeCertificationRequest:
    """Request to record an employee certification."""

    worker_id: str
    certification_name: str
    issuing_body: str
    issue_date: str
    expiration_date: str
    certificate_number: str = ""
    document_ref: str = ""
    status: str = "Active"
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
class EmployeeCertificationPreview:
    """Dry-run response for employee certification creation."""

    operation_id: str
    status: str
    request: EmployeeCertificationRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EmployeeCertificationResult:
    """Result envelope for employee certification mutations."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CertificationRenewalRequest:
    """Request to renew an existing employee certification."""

    issue_date: str
    expiration_date: str
    certificate_number: str = ""
    document_ref: str = ""
    status: str = "Active"
    notes: str = ""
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
class CertificationRenewalResult:
    """Result envelope for employee certification renewals."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class HeadcountPlanRequest:
    """Request to create a Meridian headcount plan."""

    plan_name: str
    plan_period: str
    fiscal_year: str
    plan_start_date: str
    plan_end_date: str
    baseline_method: str
    notes: str = ""
    status: str = "Draft"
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
class HeadcountPlanPreview:
    """Dry-run response for creating a headcount plan."""

    operation_id: str
    status: str
    request: HeadcountPlanRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class HeadcountPlanResult:
    """Result envelope for headcount planning mutations."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class HeadcountPlanLineUpdateRequest:
    """Request to create or update a headcount plan line."""

    department_id: str
    q1_target: str
    q2_target: str
    q3_target: str
    q4_target: str
    justification: str = ""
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
class HeadcountPlanSubmitRequest:
    """Request to submit a headcount plan for approval."""

    submission_notes: str = ""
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
class HeadcountPlanApprovalRequest:
    """Request to approve or reject a headcount plan."""

    approver_role: str = ""
    approval_notes: str = ""
    rejection_reason: str = ""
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
class LaborBudgetRequest:
    """Request to create a Meridian labor budget."""

    budget_name: str
    fiscal_year: str
    budget_period: str
    import_from_headcount_plan: bool = False
    headcount_plan_id: str | None = None
    notes: str = ""
    status: str = "Draft"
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
class LaborBudgetPreview:
    """Dry-run response for creating a labor budget."""

    operation_id: str
    status: str
    request: LaborBudgetRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LaborBudgetResult:
    """Result envelope for labor budget mutations."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LaborBudgetLineUpdateRequest:
    """Request to create or update a labor budget line."""

    department_id: str
    salaries_budget: str
    benefits_budget: str
    overtime_budget: str
    contractor_budget: str
    total_budget: str
    revision_reason: str = ""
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
class LaborBudgetSubmitRequest:
    """Request to submit a labor budget for approval."""

    submission_notes: str = ""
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
class LaborBudgetApprovalRequest:
    """Request to approve or reject a labor budget."""

    approver_role: str = ""
    approval_notes: str = ""
    rejection_reason: str = ""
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
class ForecastScenarioRequest:
    """Request to create a Meridian forecast scenario."""

    scenario_name: str
    description: str
    base_period: str
    headcount_growth_assumption: str
    compensation_inflation_assumption: str
    benefits_cost_inflation_assumption: str
    attrition_rate_assumption: str
    new_hire_ramp_months: str
    status: str = "Draft"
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
class ForecastScenarioPreview:
    """Dry-run response for forecast scenario creation."""

    operation_id: str
    status: str
    request: ForecastScenarioRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ForecastScenarioResult:
    """Result envelope for forecast scenario mutations."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ForecastScenarioCompareRequest:
    """Request to compare forecast scenarios."""

    scenario_ids: tuple[str, ...] | list[str]
    base_scenario_id: str = ""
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
class ForecastScenarioPromoteRequest:
    """Request to promote a forecast scenario into a draft labor budget."""

    budget_name: str = ""
    fiscal_year: str = ""
    budget_period: str = "Annual"
    notes: str = ""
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
class PlanVsActualReportRequest:
    """Request to calculate a Plan vs Actual report."""

    report_period_start: str
    report_period_end: str
    departments: tuple[str, ...] | list[str] = ()
    group_by: str = "Department"
    include_headcount: bool = True
    include_compensation: bool = True
    include_benefits: bool = False
    include_overtime: bool = False
    format: str = "JSON"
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
class PlanVsActualReportResult:
    """Result envelope for a calculated Plan vs Actual report."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PlanVsActualExportRequest:
    """Request to record a Plan vs Actual export request."""

    report_period_start: str
    report_period_end: str
    departments: tuple[str, ...] | list[str] = ()
    group_by: str = "Department"
    include_headcount: bool = True
    include_compensation: bool = True
    include_benefits: bool = False
    include_overtime: bool = False
    format: str = "CSV"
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
class TimecardSubmitRequest:
    """Request to submit a timecard for approval."""

    submission_notes: str = ""
    submitted_date: str | None = None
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
class TimecardSubmitPreview:
    """Dry-run response for timecard submission."""

    operation_id: str
    status: str
    request: TimecardSubmitRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TimecardSubmitResult:
    """Result envelope for a timecard submission mutation."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TimecardDecisionRequest:
    """Request to approve or reject a submitted timecard."""

    decision_date: str
    approval_notes: str = ""
    rejection_reason: str = ""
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
class TimecardDecisionResult:
    """Result envelope for timecard approval or rejection."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TimecardOverrideRequest:
    """Request to record an administrative timecard override."""

    override_date: str
    override_hours: str
    override_reason: str
    cost_center: str = ""
    project_code: str = ""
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
class TimecardOverridePreview:
    """Dry-run response for a timecard override."""

    operation_id: str
    status: str
    request: TimecardOverrideRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TimecardOverrideResult:
    """Result envelope for a timecard override event."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OvertimeRequestRequest:
    """Request to create an overtime approval request."""

    worker_id: str
    request_date: str
    estimated_overtime_hours: str
    business_justification: str
    project_code: str = ""
    status: str = "Submitted"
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
class OvertimeRequestPreview:
    """Dry-run response for creating an overtime request."""

    operation_id: str
    status: str
    request: OvertimeRequestRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OvertimeRequestResult:
    """Result envelope for an overtime request mutation."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OvertimeDecisionRequest:
    """Request to approve or deny an overtime request."""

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
class OvertimeDecisionResult:
    """Result envelope for overtime approval or denial."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkScheduleRequest:
    """Request to create a reusable work schedule."""

    schedule_name: str
    schedule_type: str
    days_per_week: str
    hours_per_day: str
    break_rule: str
    eligibility_group: str
    status: str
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
class WorkSchedulePreview:
    """Dry-run response for creating a work schedule."""

    operation_id: str
    status: str
    request: WorkScheduleRequest
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkScheduleResult:
    """Result envelope for a work schedule mutation."""

    operation_id: str
    status: str
    warnings: tuple[str, ...] = ()
    affected_entities: tuple[AffectedEntityRef, ...] = ()
    before_refs: tuple[AffectedEntityRef, ...] = ()
    after_refs: tuple[AffectedEntityRef, ...] = ()
    audit_ref: AffectedEntityRef | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ScheduleAssignmentRequest:
    """Request to assign a reusable schedule to an active worker."""

    schedule_id: str
    worker_id: str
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
class ScheduleAssignmentResult:
    """Result envelope for a schedule assignment mutation."""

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
