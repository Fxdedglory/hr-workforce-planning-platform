"""Enterprise control-plane foundation for Meridian HRIS."""

from __future__ import annotations

import csv
import io
import json
import re
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Literal

from .permissions import ALL_PERMISSIONS, DEFAULT_ROLE_PERMISSIONS, DEFAULT_ROLES, PERMISSION_GROUPS

UserStatus = Literal["active", "inactive", "suspended"]
ApprovalState = Literal["draft", "submitted", "in_review", "approved", "rejected", "cancelled", "completed", "failed"]
ApprovalStepState = Literal["pending", "approved", "rejected", "skipped", "delegated", "expired"]
NotificationChannel = Literal["in_app", "email_stub"]
WorkflowVersionStatus = Literal["draft", "published"]

CONTROL_PLANE_SCHEMA_VERSION = "2026-06-12.sprint15"
DATA_EVENT_SCHEMA_VERSION = "2026-06-12.sprint19.v1"


REPORT_FIELD_DEFINITIONS: tuple[dict[str, Any], ...] = (
    # employees
    {"domain": "employees", "key": "worker_id", "label": "Worker ID", "source": "adp_workers.worker_id", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "employees", "key": "display_name", "label": "Display Name", "source": "adp_workers.display_name", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "employees", "key": "current_status", "label": "Status", "source": "adp_workers.current_status", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "employees", "key": "hire_date", "label": "Hire Date", "source": "adp_workers.hire_date", "type": "date", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "employees", "key": "home_country", "label": "Home Country", "source": "adp_workers.home_country", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    # employment
    {"domain": "employment", "key": "assignment_id", "label": "Assignment ID", "source": "adp_worker_assignments.assignment_id", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "employment", "key": "worker_id", "label": "Worker ID", "source": "adp_worker_assignments.worker_id", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "employment", "key": "position_id", "label": "Position ID", "source": "adp_worker_assignments.position_id", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "employment", "key": "is_current", "label": "Current", "source": "adp_worker_assignments.is_current", "type": "boolean", "permission": "workforce.read", "sensitivity": "public_internal"},
    # jobs
    {"domain": "jobs", "key": "position_id", "label": "Position ID", "source": "adp_positions.position_id", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "jobs", "key": "position_status", "label": "Position Status", "source": "adp_positions.position_status", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "jobs", "key": "job_profile_id", "label": "Job Profile", "source": "adp_positions.job_profile_id", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "jobs", "key": "department_id", "label": "Department", "source": "adp_positions.department_id", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    # departments
    {"domain": "departments", "key": "department_id", "label": "Department ID", "source": "adp_departments.department_id", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "departments", "key": "department_name", "label": "Department Name", "source": "adp_departments.department_name", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    # locations
    {"domain": "locations", "key": "site_id", "label": "Location ID", "source": "adp_sites.site_id", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "locations", "key": "site_name", "label": "Location Name", "source": "adp_sites.site_name", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    {"domain": "locations", "key": "country", "label": "Country", "source": "adp_sites.country", "type": "text", "permission": "workforce.read", "sensitivity": "public_internal"},
    # compensation
    {"domain": "compensation", "key": "compensation_id", "label": "Compensation ID", "source": "adp_compensation.compensation_id", "type": "text", "permission": "compensation.read", "sensitivity": "compensation_sensitive"},
    {"domain": "compensation", "key": "worker_id", "label": "Worker ID", "source": "adp_compensation.worker_id", "type": "text", "permission": "compensation.read", "sensitivity": "compensation_sensitive"},
    {"domain": "compensation", "key": "annual_salary", "label": "Annual Salary", "source": "adp_compensation.annual_salary", "type": "currency", "permission": "compensation.read", "sensitivity": "compensation_sensitive"},
    {"domain": "compensation", "key": "hourly_rate", "label": "Hourly Rate", "source": "adp_compensation.hourly_rate", "type": "currency", "permission": "compensation.read", "sensitivity": "compensation_sensitive"},
    {"domain": "compensation", "key": "currency", "label": "Currency", "source": "adp_compensation.currency", "type": "text", "permission": "compensation.read", "sensitivity": "compensation_sensitive"},
    # manager relationships
    {"domain": "manager_relationships", "key": "manager_relationship_id", "label": "Relationship ID", "source": "adp_managers.manager_relationship_id", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "manager_relationships", "key": "worker_id", "label": "Worker ID", "source": "adp_managers.worker_id", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "manager_relationships", "key": "manager_worker_id", "label": "Manager Worker ID", "source": "adp_managers.manager_worker_id", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    # workflows and approvals
    {"domain": "workflow_requests", "key": "workflow_id", "label": "Workflow ID", "source": "employee_workflow_requests.workflow_id", "type": "text", "permission": "workflow_config.read", "sensitivity": "audit_sensitive"},
    {"domain": "workflow_requests", "key": "workflow_type", "label": "Workflow Type", "source": "employee_workflow_requests.workflow_type", "type": "text", "permission": "workflow_config.read", "sensitivity": "audit_sensitive"},
    {"domain": "workflow_requests", "key": "state", "label": "State", "source": "employee_workflow_requests.state", "type": "text", "permission": "workflow_config.read", "sensitivity": "audit_sensitive"},
    {"domain": "workflow_requests", "key": "employee_id", "label": "Employee ID", "source": "employee_workflow_requests.employee_id", "type": "text", "permission": "workflow_config.read", "sensitivity": "employee_pii"},
    {"domain": "approvals", "key": "approval_request_id", "label": "Approval ID", "source": "approval_requests.approval_request_id", "type": "text", "permission": "approvals.read", "sensitivity": "audit_sensitive"},
    {"domain": "approvals", "key": "workflow_type", "label": "Workflow Type", "source": "approval_requests.workflow_type", "type": "text", "permission": "approvals.read", "sensitivity": "audit_sensitive"},
    {"domain": "approvals", "key": "state", "label": "State", "source": "approval_requests.state", "type": "text", "permission": "approvals.read", "sensitivity": "audit_sensitive"},
    # leave and schedules
    {"domain": "leave", "key": "leave_id", "label": "Leave ID", "source": "employee_leave_periods.leave_id", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "leave", "key": "worker_id", "label": "Worker ID", "source": "employee_leave_periods.worker_id", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "leave", "key": "leave_type", "label": "Leave Type", "source": "employee_leave_periods.leave_type", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "leave", "key": "status", "label": "Status", "source": "employee_leave_periods.status", "type": "text", "permission": "workforce.read", "sensitivity": "employee_pii"},
    {"domain": "schedules", "key": "schedule_id", "label": "Schedule ID", "source": "employee_schedule_blocks.schedule_id", "type": "text", "permission": "time.read", "sensitivity": "public_internal"},
    {"domain": "schedules", "key": "employee_id", "label": "Employee ID", "source": "employee_schedule_blocks.employee_id", "type": "text", "permission": "time.read", "sensitivity": "employee_pii"},
    {"domain": "schedules", "key": "date", "label": "Date", "source": "employee_schedule_blocks.date", "type": "date", "permission": "time.read", "sensitivity": "public_internal"},
    {"domain": "schedules", "key": "status", "label": "Status", "source": "employee_schedule_blocks.status", "type": "text", "permission": "time.read", "sensitivity": "public_internal"},
    # audit and integrations
    {"domain": "audit_events", "key": "event_id", "label": "Event ID", "source": "audit_events.event_id", "type": "text", "permission": "audit.read", "sensitivity": "audit_sensitive"},
    {"domain": "audit_events", "key": "event_type", "label": "Event Type", "source": "audit_events.event_type", "type": "text", "permission": "audit.read", "sensitivity": "audit_sensitive"},
    {"domain": "audit_events", "key": "actor_user_id", "label": "Actor", "source": "audit_events.actor_user_id", "type": "text", "permission": "audit.read", "sensitivity": "audit_sensitive"},
    {"domain": "audit_events", "key": "created_at", "label": "Created", "source": "audit_events.created_at", "type": "date", "permission": "audit.read", "sensitivity": "audit_sensitive"},
    {"domain": "integrations", "key": "connection_id", "label": "Connection ID", "source": "integration_connections.connection_id", "type": "text", "permission": "integrations.read", "sensitivity": "integration_sensitive"},
    {"domain": "integrations", "key": "display_name", "label": "Display Name", "source": "integration_connections.display_name", "type": "text", "permission": "integrations.read", "sensitivity": "integration_sensitive"},
    {"domain": "integrations", "key": "integration_type", "label": "Integration Type", "source": "integration_connections.integration_type", "type": "text", "permission": "integrations.read", "sensitivity": "integration_sensitive"},
    {"domain": "integrations", "key": "status", "label": "Status", "source": "integration_connections.status", "type": "text", "permission": "integrations.read", "sensitivity": "integration_sensitive"},
)


class ControlPlaneError(Exception):
    """Base exception for control-plane service errors."""


class AuthenticationRequired(ControlPlaneError):
    """Raised when a protected action has no actor context."""


class PermissionDenied(ControlPlaneError):
    """Raised when a user does not have a required permission."""


class ControlPlaneNotFoundError(ControlPlaneError):
    """Raised when a requested control-plane record is missing."""


class ControlPlaneValidationError(ControlPlaneError):
    """Raised when a request violates control-plane validation rules."""


@dataclass(frozen=True)
class ActorContext:
    user_id: str
    employee_id: str | None = None
    display_name: str | None = None
    permissions: tuple[str, ...] = ()


@dataclass(frozen=True)
class UserUpsertRequest:
    email: str
    display_name: str
    status: UserStatus = "active"
    employee_id: str | None = None
    user_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class UserRoleAssignmentRequest:
    role_id: str
    status: str = "active"
    effective_from: str | None = None
    effective_to: str | None = None


@dataclass(frozen=True)
class RoleUpsertRequest:
    role_name: str
    description: str = ""
    role_id: str | None = None
    status: str = "active"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RolePermissionRequest:
    permission: str
    status: str = "active"


@dataclass(frozen=True)
class UserStatusRequest:
    status: UserStatus


@dataclass(frozen=True)
class UserEmployeeLinkRequest:
    employee_id: str


@dataclass(frozen=True)
class ApprovalRuleRequest:
    workflow_type: str
    approver_type: Literal["role", "manager", "static_user"]
    step_name: str
    step_order: int = 1
    role_id: str | None = None
    approver_user_id: str | None = None
    status: str = "active"
    rule_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ApprovalRequestCreate:
    workflow_type: str
    target_type: str
    target_id: str
    requested_by_user_id: str
    title: str
    target_employee_id: str | None = None
    request_payload: dict[str, Any] = field(default_factory=dict)
    request_id: str | None = None
    correlation_id: str | None = None
    auto_submit: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ApprovalDecisionRequest:
    notes: str = ""


@dataclass(frozen=True)
class NotificationTemplateRequest:
    template_key: str
    channel: NotificationChannel
    subject_template: str
    body_template: str
    status: str = "active"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class NotificationEnqueueRequest:
    recipient_user_id: str
    channel: NotificationChannel
    subject: str
    body: str
    template_key: str | None = None
    idempotency_key: str | None = None
    workflow_id: str | None = None
    request_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class NotificationDeliveryRequest:
    delivery_status: Literal["queued", "sent", "failed"]
    provider_message_id: str = ""
    failure_reason: str = ""


@dataclass(frozen=True)
class WorkflowDefinitionRequest:
    workflow_type: str
    display_name: str
    description: str = ""
    definition_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkflowVersionRequest:
    form_schema: dict[str, Any]
    validation_rules: list[dict[str, Any]] = field(default_factory=list)
    version_label: str = "v1"
    version_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SecuritySettingsRequest:
    session_timeout_minutes: int = 30
    password_policy_enabled: bool = False
    mfa_required: bool = False
    allowed_email_domains: tuple[str, ...] | list[str] = ()
    approval_reauthentication_required: bool = False
    audit_retention_days: int = 365


@dataclass(frozen=True)
class IntegrationConnectionRequest:
    display_name: str
    integration_type: str
    status: str = "disabled"
    config_metadata: dict[str, Any] = field(default_factory=dict)
    credential_reference: dict[str, Any] = field(default_factory=dict)
    connection_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class IntegrationStatusRequest:
    status: str


@dataclass(frozen=True)
class ReportFilter:
    field: str
    op: str = "eq"
    value: Any = ""


@dataclass(frozen=True)
class ReportSort:
    field: str
    direction: Literal["asc", "desc"] = "asc"


@dataclass(frozen=True)
class ReportQueryRequest:
    domain: str
    fields: tuple[str, ...] | list[str]
    filters: tuple[ReportFilter | dict[str, Any], ...] | list[ReportFilter | dict[str, Any]] = ()
    sort: ReportSort | dict[str, Any] | None = None
    page: int = 1
    page_size: int = 50


@dataclass(frozen=True)
class SavedReportRequest:
    name: str
    description: str = ""
    query: ReportQueryRequest | dict[str, Any] = field(default_factory=dict)
    report_id: str | None = None
    status: str = "active"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ReportExportRequest:
    query: ReportQueryRequest | dict[str, Any]
    format: Literal["csv"] = "csv"
    max_rows: int = 1000


@dataclass(frozen=True)
class DataEventReplayRequest:
    event_ids: tuple[str, ...] | list[str] = ()
    event_type: str | None = None
    limit: int = 100


@dataclass(frozen=True)
class IntegrationEventMappingRequest:
    connection_id: str
    event_type: str
    status: str = "disabled"
    mapping_id: str | None = None
    config_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class IntegrationSyncJobRequest:
    connection_id: str
    job_name: str
    job_type: str = "manual"
    status: str = "active"
    schedule: str = ""
    config_metadata: dict[str, Any] = field(default_factory=dict)
    job_id: str | None = None


@dataclass(frozen=True)
class IntegrationSyncRunRequest:
    force_status: Literal["succeeded", "failed"] = "succeeded"
    requested_by: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class ControlPlaneRepository:
    """Small JSON-backed repository for enterprise control-plane metadata."""

    _locks_guard = threading.Lock()
    _collection_locks: dict[str, threading.RLock] = {}

    def __init__(self, data_root: Path | str = "data/synthetic") -> None:
        self.data_root = Path(data_root)
        self.root = self.data_root / "metadata" / "control_plane"

    def read_collection(self, name: str) -> list[dict[str, Any]]:
        with self._collection_lock(name):
            path = self._path(name)
            if not path.exists():
                return []
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, list):
                return [dict(row) for row in payload if isinstance(row, dict)]
            if isinstance(payload, dict) and isinstance(payload.get(name), list):
                return [dict(row) for row in payload[name] if isinstance(row, dict)]
            return []

    def write_collection(self, name: str, rows: list[dict[str, Any]]) -> Path:
        with self._collection_lock(name):
            self.root.mkdir(parents=True, exist_ok=True)
            path = self._path(name)
            payload = {
                "schema_version": CONTROL_PLANE_SCHEMA_VERSION,
                name: [dict(row) for row in rows],
            }
            temp_path = path.with_name(f".{path.name}.{threading.get_ident()}.tmp")
            temp_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            for attempt in range(5):
                try:
                    temp_path.replace(path)
                    break
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.05 * (attempt + 1))
            return path

    def append_row(self, name: str, row: dict[str, Any]) -> Path:
        with self._collection_lock(name):
            rows = self.read_collection(name)
            rows.append(dict(row))
            return self.write_collection(name, rows)

    def replace_row(self, name: str, id_field: str, id_value: str, row: dict[str, Any]) -> None:
        with self._collection_lock(name):
            rows = self.read_collection(name)
            replaced = False
            for index, existing in enumerate(rows):
                if existing.get(id_field) == id_value:
                    rows[index] = dict(row)
                    replaced = True
                    break
            if not replaced:
                rows.append(dict(row))
            self.write_collection(name, rows)

    def read_adp_rows(self, table_name: str) -> list[dict[str, str]]:
        return self.read_csv_rows(table_name)

    def read_csv_rows(self, table_name: str) -> list[dict[str, str]]:
        path = self.data_root / "adp" / f"{table_name}.csv"
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def _path(self, name: str) -> Path:
        safe_name = "".join(ch for ch in name if ch.isalnum() or ch in {"_", "-"})
        if not safe_name:
            raise ValueError("control-plane collection name is required")
        return self.root / f"{safe_name}.json"

    def _collection_lock(self, name: str) -> threading.RLock:
        key = str(self._path(name).resolve())
        with self._locks_guard:
            if key not in self._collection_locks:
                self._collection_locks[key] = threading.RLock()
            return self._collection_locks[key]


class ControlPlaneService:
    """RBAC, audit, approval, notification, workflow-config, user, and security foundations."""

    ALLOWED_USER_STATUSES = {"active", "inactive", "suspended"}
    ALLOWED_APPROVAL_STATES = {
        "draft",
        "submitted",
        "in_review",
        "approved",
        "rejected",
        "cancelled",
        "completed",
        "failed",
    }
    ALLOWED_STEP_STATES = {"pending", "approved", "rejected", "skipped", "delegated", "expired"}
    ALLOWED_CHANNELS = {"in_app", "email_stub"}
    ALLOWED_ROLE_STATUSES = {"active", "inactive"}
    PROTECTED_ROLE_IDS = {role["role_id"] for role in DEFAULT_ROLES}
    ADMIN_ROLE_IDS = {"ROLE_SYSTEM_ADMIN", "ROLE_HR_ADMIN"}
    ALLOWED_INTEGRATION_TYPES = {
        "adp",
        "workday_adaptive",
        "payroll",
        "benefits",
        "identity_provider",
        "data_warehouse",
        "webhook",
    }
    ALLOWED_INTEGRATION_STATUSES = {"disabled", "enabled", "error"}
    ALLOWED_MAPPING_STATUSES = {"enabled", "disabled"}
    ALLOWED_SYNC_JOB_STATUSES = {"active", "inactive"}
    ALLOWED_SYNC_RUN_STATUSES = {"queued", "running", "succeeded", "failed", "cancelled"}
    ALLOWED_SENSITIVITY_CLASSES = {
        "public_internal",
        "employee_pii",
        "compensation_sensitive",
        "security_sensitive",
        "audit_sensitive",
        "integration_sensitive",
    }
    REPORT_EXPORT_ROW_LIMIT = 1000
    MAX_NOTIFICATION_DELIVERY_ATTEMPTS = 3
    SENSITIVE_TEXT_MARKERS = (
        "salary",
        "compensation",
        "payroll",
        "premium",
        "bonus",
        "hourly",
        "rate",
        "amount",
    )
    ALLOWED_FIELD_TYPES = {
        "text",
        "number",
        "currency",
        "date",
        "select",
        "employee_reference",
        "department_reference",
        "location_reference",
        "boolean",
        "textarea",
    }
    SENSITIVE_KEYS = {
        "amount",
        "bank",
        "bonus",
        "compensation",
        "currency",
        "credential",
        "deduction",
        "password",
        "pay",
        "premium",
        "salary",
        "secret",
        "ssn",
        "tax",
        "token",
        "wage",
    }

    def __init__(self, repository: ControlPlaneRepository | None = None) -> None:
        self.repository = repository or ControlPlaneRepository()

    def ensure_seed_data(self) -> None:
        now = self._now_utc_iso()
        if not self.repository.read_collection("roles"):
            roles = [
                {
                    **role,
                    "status": "active",
                    "created_at": now,
                    "updated_at": now,
                }
                for role in DEFAULT_ROLES
            ]
            self.repository.write_collection("roles", roles)
        with self.repository._collection_lock("role_permissions"):
            role_permissions = self.repository.read_collection("role_permissions")
            existing_role_permission_ids = {row.get("role_permission_id") for row in role_permissions}
            for role_id, permissions in DEFAULT_ROLE_PERMISSIONS.items():
                for permission in permissions:
                    role_permission_id = f"RP_{role_id}_{permission}".replace(".", "_")
                    if role_permission_id in existing_role_permission_ids:
                        continue
                    role_permissions.append(
                        {
                            "role_permission_id": role_permission_id,
                            "role_id": role_id,
                            "permission": permission,
                            "status": "active",
                            "created_at": now,
                        }
                    )
                    existing_role_permission_ids.add(role_permission_id)
            if role_permissions:
                self.repository.write_collection("role_permissions", role_permissions)
        if not self.repository.read_collection("users"):
            users = [
                {
                    "user_id": "USR_SYSTEM_ADMIN",
                    "email": "system.admin@example.invalid",
                    "display_name": "System Admin",
                    "employee_id": "",
                    "status": "active",
                    "created_at": now,
                    "updated_at": now,
                    "metadata": {"seed_user": True},
                },
                {
                    "user_id": "USR_HR_ADMIN",
                    "email": "hr.admin@example.invalid",
                    "display_name": "HR Admin",
                    "employee_id": "",
                    "status": "active",
                    "created_at": now,
                    "updated_at": now,
                    "metadata": {"seed_user": True},
                },
                {
                    "user_id": "USR_MANAGER",
                    "email": "manager@example.invalid",
                    "display_name": "Manager",
                    "employee_id": "",
                    "status": "active",
                    "created_at": now,
                    "updated_at": now,
                    "metadata": {"seed_user": True},
                },
                {
                    "user_id": "USR_AUDITOR",
                    "email": "auditor@example.invalid",
                    "display_name": "Auditor",
                    "employee_id": "",
                    "status": "active",
                    "created_at": now,
                    "updated_at": now,
                    "metadata": {"seed_user": True},
                },
            ]
            self.repository.write_collection("users", users)
        if not self.repository.read_collection("user_role_assignments"):
            assignments = [
                self._role_assignment_row("USR_SYSTEM_ADMIN", "ROLE_SYSTEM_ADMIN", now),
                self._role_assignment_row("USR_HR_ADMIN", "ROLE_HR_ADMIN", now),
                self._role_assignment_row("USR_MANAGER", "ROLE_MANAGER", now),
                self._role_assignment_row("USR_AUDITOR", "ROLE_AUDITOR", now),
            ]
            self.repository.write_collection("user_role_assignments", assignments)
        if not self.repository.read_collection("security_settings"):
            self.repository.write_collection(
                "security_settings",
                [
                    {
                        "settings_id": "SECURITY_DEFAULT",
                        **asdict(SecuritySettingsRequest()),
                        "allowed_email_domains": [],
                        "created_at": now,
                        "updated_at": now,
                    }
                ],
            )
        if not self.repository.read_collection("notification_templates"):
            self.repository.write_collection(
                "notification_templates",
                [
                    self._notification_template_row(
                        "workflow_submitted",
                        "in_app",
                        "Workflow submitted: {workflow_type}",
                        "{title} was submitted and is awaiting approval.",
                        now,
                    ),
                    self._notification_template_row(
                        "approval_required",
                        "in_app",
                        "Approval required: {workflow_type}",
                        "{title} requires your review.",
                        now,
                    ),
                    self._notification_template_row(
                        "workflow_approved",
                        "in_app",
                        "Workflow approved: {workflow_type}",
                        "{title} was approved.",
                        now,
                    ),
                    self._notification_template_row(
                        "workflow_rejected",
                        "in_app",
                        "Workflow rejected: {workflow_type}",
                        "{title} was rejected.",
                        now,
                    ),
                    self._notification_template_row(
                        "workflow_completed",
                        "in_app",
                        "Workflow completed: {workflow_type}",
                        "{title} completed successfully.",
                        now,
                    ),
                    self._notification_template_row(
                        "workflow_failed",
                        "in_app",
                        "Workflow failed: {workflow_type}",
                        "{title} could not be completed.",
                        now,
                    ),
                    self._notification_template_row(
                        "approval_required_email",
                        "email_stub",
                        "Approval required: {workflow_type}",
                        "{title} requires your review in Evergen HRIS.",
                        now,
                    ),
                ],
            )

    def permission_taxonomy(self) -> dict[str, Any]:
        return {
            "schema_version": CONTROL_PLANE_SCHEMA_VERSION,
            "permission_groups": {key: list(value) for key, value in PERMISSION_GROUPS.items()},
            "all_permissions": list(ALL_PERMISSIONS),
            "default_roles": self.list_roles()["roles"],
        }

    def list_roles(
        self,
        *,
        search: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        roles = self.repository.read_collection("roles")
        permissions_by_role: dict[str, list[str]] = {}
        for row in self.repository.read_collection("role_permissions"):
            if row.get("status", "active") == "active":
                permissions_by_role.setdefault(row.get("role_id", ""), []).append(row.get("permission", ""))
        enriched = []
        search_text = (search or "").strip().lower()
        for role in roles:
            if status and role.get("status", "active") != status:
                continue
            haystack = " ".join(
                str(role.get(key, ""))
                for key in ("role_id", "role_name", "description")
            ).lower()
            if search_text and search_text not in haystack:
                continue
            enriched.append(self._role_detail_payload(role, permissions_by_role))
        return {"status": "ok", "roles": enriched, "count": len(enriched)}

    def role_detail(self, role_id: str) -> dict[str, Any]:
        self.ensure_seed_data()
        role = self._find_role(role_id)
        if role is None:
            raise ControlPlaneNotFoundError(f"role_id {role_id} was not found.")
        permissions_by_role: dict[str, list[str]] = {}
        for row in self.repository.read_collection("role_permissions"):
            if row.get("status", "active") == "active":
                permissions_by_role.setdefault(row.get("role_id", ""), []).append(row.get("permission", ""))
        return self._role_detail_payload(role, permissions_by_role)

    def upsert_role(self, request: RoleUpsertRequest, actor: ActorContext | None = None) -> dict[str, Any]:
        self.ensure_seed_data()
        if request.status not in self.ALLOWED_ROLE_STATUSES:
            raise ControlPlaneValidationError("role status must be active or inactive.")
        if not request.role_name.strip():
            raise ControlPlaneValidationError("role_name is required.")
        now = self._now_utc_iso()
        role_id = (request.role_id or self._next_id("roles", "role_id", "ROLE_CUSTOM_", 4)).strip()
        before = self._find_role(role_id)
        if before and role_id in self.PROTECTED_ROLE_IDS and request.role_id and request.role_id != before.get("role_id"):
            raise ControlPlaneValidationError("Protected system role keys cannot be changed.")
        if before and before.get("role_id") in self.PROTECTED_ROLE_IDS and request.status != "active":
            raise ControlPlaneValidationError("Protected system roles cannot be deactivated.")
        if not before and role_id in self.PROTECTED_ROLE_IDS:
            raise ControlPlaneValidationError("Protected system role keys are reserved.")
        row = {
            "role_id": role_id,
            "role_name": request.role_name.strip(),
            "description": request.description.strip(),
            "status": request.status,
            "metadata": dict(request.metadata),
            "protected": role_id in self.PROTECTED_ROLE_IDS,
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("roles", "role_id", role_id, row)
        self.append_audit_event(
            event_type="ROLE_CHANGED",
            actor=actor,
            target_type="role",
            target_id=role_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"change_type": "upsert"},
        )
        self.emit_data_event(
            event_type="role.changed",
            aggregate_type="role",
            aggregate_id=role_id,
            actor=actor,
            payload={"role_id": role_id, "status": row["status"], "change_type": "upsert"},
            sensitivity_classification="security_sensitive",
        )
        return self.role_detail(role_id)

    def set_role_permission(
        self,
        role_id: str,
        request: RolePermissionRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        if self._find_role(role_id) is None:
            raise ControlPlaneNotFoundError(f"role_id {role_id} was not found.")
        if request.permission not in ALL_PERMISSIONS:
            raise ControlPlaneValidationError(f"permission {request.permission} is not defined.")
        if request.status not in self.ALLOWED_ROLE_STATUSES:
            raise ControlPlaneValidationError("permission status must be active or inactive.")
        now = self._now_utc_iso()
        permission_id = f"RP_{role_id}_{request.permission}".replace(".", "_")
        before = self._find_by_id("role_permissions", "role_permission_id", permission_id)
        row = {
            "role_permission_id": permission_id,
            "role_id": role_id,
            "permission": request.permission,
            "status": request.status,
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("role_permissions", "role_permission_id", permission_id, row)
        self.append_audit_event(
            event_type="ROLE_PERMISSION_CHANGED",
            actor=actor,
            target_type="role",
            target_id=role_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"permission": request.permission, "status": request.status},
        )
        self.emit_data_event(
            event_type="role.changed",
            aggregate_type="role",
            aggregate_id=role_id,
            actor=actor,
            payload={"role_id": role_id, "permission": request.permission, "status": request.status},
            sensitivity_classification="security_sensitive",
        )
        return self.role_detail(role_id)

    def remove_role_permission(self, role_id: str, permission: str, actor: ActorContext | None = None) -> dict[str, Any]:
        return self.set_role_permission(
            role_id,
            RolePermissionRequest(permission=permission, status="inactive"),
            actor=actor,
        )

    def deactivate_role(self, role_id: str, actor: ActorContext | None = None) -> dict[str, Any]:
        self.ensure_seed_data()
        role = self._find_role(role_id)
        if role is None:
            raise ControlPlaneNotFoundError(f"role_id {role_id} was not found.")
        if role_id in self.PROTECTED_ROLE_IDS:
            raise ControlPlaneValidationError("Protected system roles cannot be deactivated.")
        before = dict(role)
        updated = {**role, "status": "inactive", "updated_at": self._now_utc_iso()}
        self.repository.replace_row("roles", "role_id", role_id, updated)
        self.append_audit_event(
            event_type="ROLE_CHANGED",
            actor=actor,
            target_type="role",
            target_id=role_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"change_type": "deactivate"},
        )
        self.emit_data_event(
            event_type="role.changed",
            aggregate_type="role",
            aggregate_id=role_id,
            actor=actor,
            payload={"role_id": role_id, "status": "inactive", "change_type": "deactivate"},
            sensitivity_classification="security_sensitive",
        )
        return self.role_detail(role_id)

    def list_users(
        self,
        *,
        search: str | None = None,
        status: str | None = None,
        role_id: str | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        search_text = (search or "").strip().lower()
        users = []
        for row in self.repository.read_collection("users"):
            detail = self.user_detail(row["user_id"])
            if status and detail.get("status") != status:
                continue
            if role_id and role_id not in {role.get("role_id") for role in detail.get("roles", [])}:
                continue
            haystack = " ".join(
                str(detail.get(key, ""))
                for key in ("user_id", "email", "display_name", "employee_id")
            ).lower()
            if search_text and search_text not in haystack:
                continue
            users.append(detail)
        return {"status": "ok", "users": users, "count": len(users)}

    def user_detail(self, user_id: str) -> dict[str, Any]:
        self.ensure_seed_data()
        user = self._find_user(user_id)
        if user is None:
            raise ControlPlaneNotFoundError(f"user_id {user_id} was not found.")
        roles = self._active_roles_for_user(user_id)
        effective_permissions = self.effective_permissions(user_id)
        return {
            **user,
            "roles": roles,
            "effective_permissions": list(effective_permissions),
        }

    def upsert_user(self, request: UserUpsertRequest, actor: ActorContext | None = None) -> dict[str, Any]:
        self.ensure_seed_data()
        if request.status not in self.ALLOWED_USER_STATUSES:
            raise ControlPlaneValidationError("status must be active, inactive, or suspended.")
        if not request.email.strip():
            raise ControlPlaneValidationError("email is required.")
        if not request.display_name.strip():
            raise ControlPlaneValidationError("display_name is required.")
        now = self._now_utc_iso()
        user_id = request.user_id or self._next_id("users", "user_id", "USR", 6)
        before = self._find_user(user_id)
        if before and before.get("status") == "active" and request.status != "active":
            self._assert_last_admin_not_removed(user_id=user_id)
        row = {
            "user_id": user_id,
            "email": request.email.strip(),
            "display_name": request.display_name.strip(),
            "employee_id": (request.employee_id or "").strip(),
            "status": request.status,
            "metadata": dict(request.metadata),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("users", "user_id", user_id, row)
        self.append_audit_event(
            event_type="USER_CHANGED",
            actor=actor,
            target_type="user",
            target_id=user_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"change_type": "upsert"},
        )
        self.emit_data_event(
            event_type="user.updated" if before else "user.created",
            aggregate_type="user",
            aggregate_id=user_id,
            actor=actor,
            payload={"user_id": user_id, "employee_id": row["employee_id"], "status": row["status"]},
            sensitivity_classification="employee_pii",
        )
        return self.user_detail(user_id)

    def update_user_status(
        self,
        user_id: str,
        request: UserStatusRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        user = self._find_user(user_id)
        if user is None:
            raise ControlPlaneNotFoundError(f"user_id {user_id} was not found.")
        if request.status not in self.ALLOWED_USER_STATUSES:
            raise ControlPlaneValidationError("status must be active, inactive, or suspended.")
        if user.get("status") == "active" and request.status != "active":
            self._assert_last_admin_not_removed(user_id=user_id)
        before = dict(user)
        updated = {**user, "status": request.status, "updated_at": self._now_utc_iso()}
        self.repository.replace_row("users", "user_id", user_id, updated)
        self.append_audit_event(
            event_type="USER_CHANGED",
            actor=actor,
            target_type="user",
            target_id=user_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"change_type": "status_change"},
        )
        self.emit_data_event(
            event_type="user.updated",
            aggregate_type="user",
            aggregate_id=user_id,
            actor=actor,
            payload={"user_id": user_id, "status": request.status, "change_type": "status_change"},
            sensitivity_classification="employee_pii",
        )
        return self.user_detail(user_id)

    def link_user_employee(
        self,
        user_id: str,
        request: UserEmployeeLinkRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        user = self._find_user(user_id)
        if user is None:
            raise ControlPlaneNotFoundError(f"user_id {user_id} was not found.")
        employee_id = request.employee_id.strip()
        if employee_id:
            workers = self.repository.read_adp_rows("adp_workers")
            if workers and not any(row.get("worker_id") == employee_id for row in workers):
                raise ControlPlaneNotFoundError(f"employee_id {employee_id} was not found.")
        before = dict(user)
        updated = {**user, "employee_id": employee_id, "updated_at": self._now_utc_iso()}
        self.repository.replace_row("users", "user_id", user_id, updated)
        self.append_audit_event(
            event_type="USER_CHANGED",
            actor=actor,
            target_type="user",
            target_id=user_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"change_type": "employee_link"},
        )
        self.emit_data_event(
            event_type="user.updated",
            aggregate_type="user",
            aggregate_id=user_id,
            actor=actor,
            payload={"user_id": user_id, "employee_id": employee_id, "change_type": "employee_link"},
            sensitivity_classification="employee_pii",
        )
        return self.user_detail(user_id)

    def assign_user_role(
        self,
        user_id: str,
        request: UserRoleAssignmentRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        if self._find_user(user_id) is None:
            raise ControlPlaneNotFoundError(f"user_id {user_id} was not found.")
        if self._find_role(request.role_id) is None:
            raise ControlPlaneNotFoundError(f"role_id {request.role_id} was not found.")
        if request.status not in {"active", "inactive"}:
            raise ControlPlaneValidationError("role assignment status must be active or inactive.")
        if request.role_id in self.ADMIN_ROLE_IDS and request.status != "active":
            self._assert_last_admin_not_removed(user_id=user_id, role_id=request.role_id)
        now = self._now_utc_iso()
        assignments = self.repository.read_collection("user_role_assignments")
        before = next(
            (
                row
                for row in assignments
                if row.get("user_id") == user_id and row.get("role_id") == request.role_id
            ),
            None,
        )
        row = {
            "assignment_id": (before or {}).get(
                "assignment_id",
                self._next_id("user_role_assignments", "assignment_id", "URA", 6),
            ),
            "user_id": user_id,
            "role_id": request.role_id,
            "status": request.status,
            "effective_from": request.effective_from or date.today().isoformat(),
            "effective_to": request.effective_to or "",
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("user_role_assignments", "assignment_id", row["assignment_id"], row)
        self.append_audit_event(
            event_type="USER_ROLE_CHANGED",
            actor=actor,
            target_type="user",
            target_id=user_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"role_id": request.role_id},
        )
        self.emit_data_event(
            event_type="user.updated",
            aggregate_type="user",
            aggregate_id=user_id,
            actor=actor,
            payload={"user_id": user_id, "role_id": request.role_id, "status": request.status, "change_type": "role_assignment"},
            sensitivity_classification="security_sensitive",
        )
        return self.user_detail(user_id)

    def remove_user_role(self, user_id: str, role_id: str, actor: ActorContext | None = None) -> dict[str, Any]:
        return self.assign_user_role(
            user_id,
            UserRoleAssignmentRequest(role_id=role_id, status="inactive"),
            actor=actor,
        )

    def effective_permissions(self, user_id: str) -> tuple[str, ...]:
        self.ensure_seed_data()
        user = self._find_user(user_id)
        if user is None or user.get("status") != "active":
            return ()
        active_role_ids = {role["role_id"] for role in self._active_roles_for_user(user_id)}
        permissions = {
            row.get("permission", "")
            for row in self.repository.read_collection("role_permissions")
            if row.get("role_id") in active_role_ids and row.get("status", "active") == "active"
        }
        return tuple(sorted(permission for permission in permissions if permission in ALL_PERMISSIONS))

    def require_permission(self, user_id: str | None, permission: str, *, request_id: str | None = None) -> ActorContext:
        self.ensure_seed_data()
        if not user_id:
            self.append_audit_event(
                event_type="PERMISSION_DENIED",
                actor=None,
                target_type="permission",
                target_id=permission,
                request_id=request_id,
                metadata={"reason": "missing_user", "required_permission": permission},
            )
            raise AuthenticationRequired("Missing X-User-Id header.")
        user = self._find_user(user_id)
        permissions = self.effective_permissions(user_id)
        if user is None:
            self.append_audit_event(
                event_type="PERMISSION_DENIED",
                actor=ActorContext(user_id=user_id),
                target_type="permission",
                target_id=permission,
                request_id=request_id,
                metadata={"reason": "unknown_user", "required_permission": permission},
            )
            raise PermissionDenied(f"user_id {user_id} was not found.")
        if user.get("status") != "active":
            self.append_audit_event(
                event_type="PERMISSION_DENIED",
                actor=ActorContext(user_id=user_id, employee_id=user.get("employee_id"), display_name=user.get("display_name")),
                target_type="permission",
                target_id=permission,
                request_id=request_id,
                metadata={"reason": "inactive_user", "required_permission": permission},
            )
            raise PermissionDenied(f"user_id {user_id} is not active.")
        if permission not in permissions:
            self.append_audit_event(
                event_type="PERMISSION_DENIED",
                actor=ActorContext(user_id=user_id, employee_id=user.get("employee_id"), display_name=user.get("display_name")),
                target_type="permission",
                target_id=permission,
                request_id=request_id,
                metadata={"reason": "missing_permission", "required_permission": permission},
            )
            raise PermissionDenied(f"Missing required permission: {permission}.")
        return ActorContext(
            user_id=user_id,
            employee_id=user.get("employee_id") or None,
            display_name=user.get("display_name") or None,
            permissions=permissions,
        )

    def list_audit_events(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        actor_user_id: str | None = None,
        target_type: str | None = None,
        target_id: str | None = None,
        event_type: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        workflow_id: str | None = None,
        correlation_id: str | None = None,
        request_id: str | None = None,
        include_sensitive: bool = False,
    ) -> dict[str, Any]:
        rows = list(reversed(self.repository.read_collection("audit_events")))
        filters = {
            "actor_user_id": actor_user_id,
            "target_type": target_type,
            "target_id": target_id,
            "event_type": event_type,
            "workflow_id": workflow_id,
            "correlation_id": correlation_id,
            "request_id": request_id,
        }
        filtered = []
        for row in rows:
            if any(value and str(row.get(key, "")) != str(value) for key, value in filters.items()):
                continue
            created_at = str(row.get("created_at", ""))
            if date_from and created_at[:10] < date_from:
                continue
            if date_to and created_at[:10] > date_to:
                continue
            filtered.append(dict(row) if include_sensitive else self._redacted(row))
        return {"status": "ok", "count": len(filtered), "rows": filtered[offset : offset + limit]}

    def append_audit_event(
        self,
        *,
        event_type: str,
        actor: ActorContext | None,
        target_type: str,
        target_id: str,
        workflow_id: str | None = None,
        request_id: str | None = None,
        correlation_id: str | None = None,
        before_snapshot: Any = None,
        after_snapshot: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        event_id = self._next_id("audit_events", "event_id", "AUD", 8)
        row = {
            "event_id": event_id,
            "event_type": event_type,
            "actor_user_id": actor.user_id if actor else "",
            "actor_employee_id": actor.employee_id if actor else "",
            "target_type": target_type,
            "target_id": target_id,
            "workflow_id": workflow_id or "",
            "request_id": request_id or "",
            "correlation_id": correlation_id or request_id or "",
            "before_snapshot": self._redacted(before_snapshot),
            "after_snapshot": self._redacted(after_snapshot),
            "metadata": self._redacted(metadata or {}),
            "created_at": self._now_utc_iso(),
        }
        self.repository.append_row("audit_events", row)
        return row

    def list_approval_rules(self) -> dict[str, Any]:
        self.ensure_seed_data()
        rows = self.repository.read_collection("approval_rules")
        return {"status": "ok", "count": len(rows), "rows": rows}

    def upsert_approval_rule(self, request: ApprovalRuleRequest, actor: ActorContext | None = None) -> dict[str, Any]:
        self.ensure_seed_data()
        if request.approver_type not in {"role", "manager", "static_user"}:
            raise ControlPlaneValidationError("approver_type must be role, manager, or static_user.")
        if not request.workflow_type.strip():
            raise ControlPlaneValidationError("workflow_type is required.")
        if request.step_order < 1:
            raise ControlPlaneValidationError("step_order must be greater than 0.")
        if request.approver_type == "role" and not request.role_id:
            raise ControlPlaneValidationError("role_id is required for role approver rules.")
        if request.approver_type == "static_user" and not request.approver_user_id:
            raise ControlPlaneValidationError("approver_user_id is required for static user approver rules.")
        if request.approver_type == "role" and self._find_role(request.role_id or "") is None:
            raise ControlPlaneNotFoundError(f"role_id {request.role_id} was not found.")
        if request.approver_type == "static_user" and self._find_user(request.approver_user_id or "") is None:
            raise ControlPlaneNotFoundError(f"approver_user_id {request.approver_user_id} was not found.")
        now = self._now_utc_iso()
        rule_id = request.rule_id or self._next_id("approval_rules", "rule_id", "ARL", 6)
        before = self._find_by_id("approval_rules", "rule_id", rule_id)
        row = {
            "rule_id": rule_id,
            "workflow_type": request.workflow_type.strip(),
            "step_order": request.step_order,
            "step_name": request.step_name.strip() or f"Step {request.step_order}",
            "approver_type": request.approver_type,
            "role_id": request.role_id or "",
            "approver_user_id": request.approver_user_id or "",
            "status": request.status,
            "metadata": dict(request.metadata),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("approval_rules", "rule_id", rule_id, row)
        self.append_audit_event(
            event_type="APPROVAL_RULE_CHANGED",
            actor=actor,
            target_type="approval_rule",
            target_id=rule_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"workflow_type": request.workflow_type},
        )
        return row

    def create_approval_request(self, request: ApprovalRequestCreate, actor: ActorContext | None = None) -> dict[str, Any]:
        self.ensure_seed_data()
        if not request.workflow_type.strip():
            raise ControlPlaneValidationError("workflow_type is required.")
        if self._find_user(request.requested_by_user_id) is None:
            raise ControlPlaneNotFoundError(f"requested_by_user_id {request.requested_by_user_id} was not found.")
        rules = [
            row
            for row in self.repository.read_collection("approval_rules")
            if row.get("workflow_type") == request.workflow_type and row.get("status", "active") == "active"
        ]
        if not rules:
            raise ControlPlaneValidationError(f"No active approval rules found for workflow_type {request.workflow_type}.")
        request_id = request.request_id or self._next_id("approval_requests", "approval_request_id", "APR", 6)
        now = self._now_utc_iso()
        approval_row = {
            "approval_request_id": request_id,
            "workflow_type": request.workflow_type.strip(),
            "target_type": request.target_type.strip(),
            "target_id": request.target_id.strip(),
            "target_employee_id": request.target_employee_id or "",
            "requested_by_user_id": request.requested_by_user_id,
            "title": request.title.strip(),
            "state": "draft",
            "request_payload": self._redacted(request.request_payload),
            "metadata": self._redacted(request.metadata),
            "correlation_id": request.correlation_id or request_id,
            "created_at": now,
            "updated_at": now,
        }
        step_rows = []
        for rule in sorted(rules, key=lambda row: int(row.get("step_order", 1))):
            approver_ids = self.resolve_rule_approvers(rule, request)
            if not approver_ids:
                raise ControlPlaneValidationError(f"Approval rule {rule.get('rule_id')} resolved no active approvers.")
            step_rows.append(
                {
                    "approval_step_id": self._next_id("approval_steps", "approval_step_id", "APS", 6, existing=step_rows),
                    "approval_request_id": request_id,
                    "rule_id": rule.get("rule_id", ""),
                    "step_order": int(rule.get("step_order", 1)),
                    "step_name": rule.get("step_name", ""),
                    "approver_user_ids": approver_ids,
                    "state": "pending",
                    "decision_user_id": "",
                    "decision_notes": "",
                    "decided_at": "",
                    "created_at": now,
                    "updated_at": now,
                }
            )
        self.repository.append_row("approval_requests", approval_row)
        for step in step_rows:
            self.repository.append_row("approval_steps", step)
        self.append_audit_event(
            event_type="APPROVAL_REQUEST_CREATED",
            actor=actor,
            target_type="approval_request",
            target_id=request_id,
            workflow_id=request_id,
            request_id=request_id,
            correlation_id=approval_row["correlation_id"],
            after_snapshot={"approval_request": approval_row, "steps": step_rows},
            metadata={"workflow_type": request.workflow_type},
        )
        if request.auto_submit:
            return self.submit_approval_request(request_id, actor=actor)
        return self.approval_request_detail(request_id)

    def resolve_rule_approvers(self, rule: dict[str, Any], request: ApprovalRequestCreate) -> list[str]:
        approver_type = rule.get("approver_type")
        if approver_type == "static_user":
            user = self._find_user(rule.get("approver_user_id", ""))
            return [user["user_id"]] if user and user.get("status") == "active" else []
        if approver_type == "role":
            role_id = rule.get("role_id", "")
            return [row["user_id"] for row in self._active_users_for_role(role_id)]
        if approver_type == "manager":
            employee_id = request.target_employee_id or request.request_payload.get("worker_id") or request.request_payload.get("employee_id")
            manager_user = self._manager_user_for_employee(str(employee_id or ""))
            return [manager_user["user_id"]] if manager_user else []
        return []

    def approval_request_detail(self, approval_request_id: str) -> dict[str, Any]:
        row = self._find_by_id("approval_requests", "approval_request_id", approval_request_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"approval_request_id {approval_request_id} was not found.")
        steps = [
            step
            for step in self.repository.read_collection("approval_steps")
            if step.get("approval_request_id") == approval_request_id
        ]
        steps = sorted(steps, key=lambda step: int(step.get("step_order", 1)))
        return {
            **row,
            "steps": steps,
            "current_approver_user_ids": self.current_approver_user_ids(approval_request_id),
        }

    def approval_inbox_for_user(self, user_id: str) -> dict[str, Any]:
        self.ensure_seed_data()
        user = self._find_user(user_id)
        if user is None:
            raise ControlPlaneNotFoundError(f"user_id {user_id} was not found.")
        tasks: list[dict[str, Any]] = []
        for request_row in self.repository.read_collection("approval_requests"):
            if request_row.get("state") not in {"submitted", "in_review"}:
                continue
            step = self._current_step(request_row.get("approval_request_id", ""))
            if not step or user_id not in step.get("approver_user_ids", []):
                continue
            tasks.append(
                {
                    "approval_request": request_row,
                    "current_step": step,
                    "decision_history": [
                        history
                        for history in self._steps_for_request(request_row.get("approval_request_id", ""))
                        if history.get("state") != "pending"
                    ],
                }
            )
        return {"status": "ok", "user_id": user_id, "count": len(tasks), "tasks": tasks}

    def submit_approval_request(self, approval_request_id: str, actor: ActorContext | None = None) -> dict[str, Any]:
        row = self._require_approval_state(approval_request_id, {"draft"})
        before = dict(row)
        updated = {**row, "state": "in_review", "submitted_at": self._now_utc_iso(), "updated_at": self._now_utc_iso()}
        self.repository.replace_row("approval_requests", "approval_request_id", approval_request_id, updated)
        self.append_audit_event(
            event_type="APPROVAL_STATE_CHANGED",
            actor=actor,
            target_type="approval_request",
            target_id=approval_request_id,
            workflow_id=approval_request_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"from_state": before.get("state"), "to_state": "in_review"},
        )
        self.emit_data_event(
            event_type="workflow.submitted",
            aggregate_type="approval_request",
            aggregate_id=approval_request_id,
            actor=actor,
            request_id=approval_request_id,
            correlation_id=updated.get("correlation_id"),
            payload={
                "approval_request_id": approval_request_id,
                "workflow_type": updated.get("workflow_type", ""),
                "target_type": updated.get("target_type", ""),
                "target_id": updated.get("target_id", ""),
                "state": "in_review",
            },
            sensitivity_classification="audit_sensitive",
        )
        return self.approval_request_detail(approval_request_id)

    def approve_approval_request(
        self,
        approval_request_id: str,
        *,
        actor_user_id: str,
        notes: str = "",
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        request_row = self._require_approval_state(approval_request_id, {"submitted", "in_review"})
        step = self._current_step(approval_request_id)
        if step is None:
            raise ControlPlaneValidationError("No pending approval step exists.")
        if actor_user_id not in step.get("approver_user_ids", []) and "approvals.manage" not in (actor.permissions if actor else ()):
            raise PermissionDenied("Actor is not a current approver for this request.")
        now = self._now_utc_iso()
        before_step = dict(step)
        updated_step = {
            **step,
            "state": "approved",
            "decision_user_id": actor_user_id,
            "decision_notes": notes,
            "decided_at": now,
            "updated_at": now,
        }
        self.repository.replace_row("approval_steps", "approval_step_id", step["approval_step_id"], updated_step)
        remaining = [row for row in self._steps_for_request(approval_request_id) if row.get("approval_step_id") != step.get("approval_step_id")]
        next_state = "approved" if not any(row.get("state") == "pending" for row in remaining) else "in_review"
        before_request = dict(request_row)
        updated_request = {**request_row, "state": next_state, "updated_at": now}
        if next_state == "approved":
            updated_request["approved_at"] = now
        self.repository.replace_row("approval_requests", "approval_request_id", approval_request_id, updated_request)
        self.append_audit_event(
            event_type="APPROVAL_STATE_CHANGED",
            actor=actor,
            target_type="approval_request",
            target_id=approval_request_id,
            workflow_id=approval_request_id,
            before_snapshot={"approval_request": before_request, "step": before_step},
            after_snapshot={"approval_request": updated_request, "step": updated_step},
            metadata={"approval_step_id": step["approval_step_id"], "decision": "approved"},
        )
        if next_state == "approved":
            self.emit_data_event(
                event_type="workflow.approved",
                aggregate_type="approval_request",
                aggregate_id=approval_request_id,
                actor=actor,
                request_id=approval_request_id,
                correlation_id=updated_request.get("correlation_id"),
                payload={
                    "approval_request_id": approval_request_id,
                    "workflow_type": updated_request.get("workflow_type", ""),
                    "target_type": updated_request.get("target_type", ""),
                    "target_id": updated_request.get("target_id", ""),
                    "state": "approved",
                },
                sensitivity_classification="audit_sensitive",
            )
        return self.approval_request_detail(approval_request_id)

    def reject_approval_request(
        self,
        approval_request_id: str,
        *,
        actor_user_id: str,
        notes: str = "",
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        request_row = self._require_approval_state(approval_request_id, {"submitted", "in_review"})
        step = self._current_step(approval_request_id)
        if step is None:
            raise ControlPlaneValidationError("No pending approval step exists.")
        if actor_user_id not in step.get("approver_user_ids", []) and "approvals.manage" not in (actor.permissions if actor else ()):
            raise PermissionDenied("Actor is not a current approver for this request.")
        now = self._now_utc_iso()
        before_step = dict(step)
        updated_step = {
            **step,
            "state": "rejected",
            "decision_user_id": actor_user_id,
            "decision_notes": notes,
            "decided_at": now,
            "updated_at": now,
        }
        self.repository.replace_row("approval_steps", "approval_step_id", step["approval_step_id"], updated_step)
        before_request = dict(request_row)
        updated_request = {**request_row, "state": "rejected", "rejected_at": now, "updated_at": now}
        self.repository.replace_row("approval_requests", "approval_request_id", approval_request_id, updated_request)
        self.append_audit_event(
            event_type="APPROVAL_STATE_CHANGED",
            actor=actor,
            target_type="approval_request",
            target_id=approval_request_id,
            workflow_id=approval_request_id,
            before_snapshot={"approval_request": before_request, "step": before_step},
            after_snapshot={"approval_request": updated_request, "step": updated_step},
            metadata={"approval_step_id": step["approval_step_id"], "decision": "rejected"},
        )
        self.emit_data_event(
            event_type="workflow.rejected",
            aggregate_type="approval_request",
            aggregate_id=approval_request_id,
            actor=actor,
            request_id=approval_request_id,
            correlation_id=updated_request.get("correlation_id"),
            payload={
                "approval_request_id": approval_request_id,
                "workflow_type": updated_request.get("workflow_type", ""),
                "target_type": updated_request.get("target_type", ""),
                "target_id": updated_request.get("target_id", ""),
                "state": "rejected",
            },
            sensitivity_classification="audit_sensitive",
        )
        return self.approval_request_detail(approval_request_id)

    def complete_approval_request(self, approval_request_id: str, actor: ActorContext | None = None) -> dict[str, Any]:
        row = self._require_approval_state(approval_request_id, {"approved"})
        before = dict(row)
        updated = {**row, "state": "completed", "completed_at": self._now_utc_iso(), "updated_at": self._now_utc_iso()}
        self.repository.replace_row("approval_requests", "approval_request_id", approval_request_id, updated)
        self.append_audit_event(
            event_type="APPROVAL_STATE_CHANGED",
            actor=actor,
            target_type="approval_request",
            target_id=approval_request_id,
            workflow_id=approval_request_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"from_state": before.get("state"), "to_state": "completed"},
        )
        self.emit_data_event(
            event_type="workflow.completed",
            aggregate_type="approval_request",
            aggregate_id=approval_request_id,
            actor=actor,
            request_id=approval_request_id,
            correlation_id=updated.get("correlation_id"),
            payload={
                "approval_request_id": approval_request_id,
                "workflow_type": updated.get("workflow_type", ""),
                "target_type": updated.get("target_type", ""),
                "target_id": updated.get("target_id", ""),
                "state": "completed",
            },
            sensitivity_classification="audit_sensitive",
        )
        return self.approval_request_detail(approval_request_id)

    def current_approver_user_ids(self, approval_request_id: str) -> list[str]:
        step = self._current_step(approval_request_id)
        return list(step.get("approver_user_ids", [])) if step else []

    def list_notifications(self) -> dict[str, Any]:
        rows = list(reversed(self.repository.read_collection("notification_outbox")))
        return {"status": "ok", "count": len(rows), "rows": rows}

    def upsert_notification_template(
        self,
        request: NotificationTemplateRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        if request.channel not in self.ALLOWED_CHANNELS:
            raise ControlPlaneValidationError("channel must be in_app or email_stub.")
        if not request.template_key.strip():
            raise ControlPlaneValidationError("template_key is required.")
        now = self._now_utc_iso()
        before = self._find_by_id("notification_templates", "template_key", request.template_key)
        row = {
            "template_key": request.template_key.strip(),
            "channel": request.channel,
            "subject_template": request.subject_template,
            "body_template": request.body_template,
            "status": request.status,
            "metadata": dict(request.metadata),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("notification_templates", "template_key", row["template_key"], row)
        self.append_audit_event(
            event_type="NOTIFICATION_TEMPLATE_CHANGED",
            actor=actor,
            target_type="notification_template",
            target_id=row["template_key"],
            before_snapshot=before,
            after_snapshot=row,
        )
        return row

    def list_notification_templates(self) -> dict[str, Any]:
        self.ensure_seed_data()
        rows = self.repository.read_collection("notification_templates")
        return {"status": "ok", "count": len(rows), "rows": rows}

    def render_notification_template(self, template_key: str, values: dict[str, Any]) -> dict[str, str]:
        self.ensure_seed_data()
        template = self._find_by_id("notification_templates", "template_key", template_key)
        if template is None:
            raise ControlPlaneNotFoundError(f"template_key {template_key} was not found.")
        try:
            subject = str(template.get("subject_template", "")).format(**values)
            body = str(template.get("body_template", "")).format(**values)
        except KeyError as exc:
            raise ControlPlaneValidationError(f"Missing template value: {exc.args[0]}.") from exc
        return {
            "template_key": template_key,
            "channel": template.get("channel", "in_app"),
            "subject": subject,
            "body": body,
        }

    def enqueue_from_template(
        self,
        *,
        template_key: str,
        recipient_user_id: str,
        values: dict[str, Any],
        idempotency_key: str,
        workflow_id: str | None = None,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        rendered = self.render_notification_template(template_key, values)
        return self.enqueue_notification(
            NotificationEnqueueRequest(
                recipient_user_id=recipient_user_id,
                channel=rendered["channel"],  # type: ignore[arg-type]
                template_key=template_key,
                subject=rendered["subject"],
                body=rendered["body"],
                idempotency_key=idempotency_key,
                workflow_id=workflow_id,
                request_id=request_id,
                metadata={"template_values": self._redacted(values)},
            )
        )

    def enqueue_notification(self, request: NotificationEnqueueRequest) -> dict[str, Any]:
        if request.channel not in self.ALLOWED_CHANNELS:
            raise ControlPlaneValidationError("channel must be in_app or email_stub.")
        if self._find_user(request.recipient_user_id) is None:
            raise ControlPlaneNotFoundError(f"recipient_user_id {request.recipient_user_id} was not found.")
        if request.idempotency_key:
            for row in self.repository.read_collection("notification_outbox"):
                if row.get("idempotency_key") == request.idempotency_key:
                    replay = dict(row)
                    replay["idempotent_replay"] = True
                    return replay
        now = self._now_utc_iso()
        notification_id = self._next_id("notification_outbox", "notification_id", "NOT", 8)
        row = {
            "notification_id": notification_id,
            "recipient_user_id": request.recipient_user_id,
            "channel": request.channel,
            "template_key": request.template_key or "",
            "subject": self._safe_notification_text(request.subject),
            "body": self._safe_notification_text(request.body),
            "workflow_id": request.workflow_id or "",
            "request_id": request.request_id or "",
            "idempotency_key": request.idempotency_key or "",
            "metadata": self._redacted(request.metadata),
            "delivery_status": "queued",
            "delivery_attempts": 0,
            "max_delivery_attempts": self.MAX_NOTIFICATION_DELIVERY_ATTEMPTS,
            "retryable": True,
            "last_attempt_at": "",
            "provider_message_id": "",
            "failure_reason": "",
            "created_at": now,
            "updated_at": now,
        }
        self.repository.append_row("notification_outbox", row)
        return row

    def record_notification_delivery(self, notification_id: str, request: NotificationDeliveryRequest) -> dict[str, Any]:
        row = self._find_by_id("notification_outbox", "notification_id", notification_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"notification_id {notification_id} was not found.")
        if request.delivery_status not in {"queued", "sent", "failed"}:
            raise ControlPlaneValidationError("delivery_status must be queued, sent, or failed.")
        current_attempts = int(row.get("delivery_attempts", 0))
        current_retryable = bool(row.get("retryable", True))
        if request.delivery_status != "queued" and not current_retryable:
            return {**row, "max_attempts_exceeded": True}
        now = self._now_utc_iso()
        next_attempts = current_attempts + (0 if request.delivery_status == "queued" else 1)
        retryable = request.delivery_status != "sent" and next_attempts < self.MAX_NOTIFICATION_DELIVERY_ATTEMPTS
        updated = {
            **row,
            "delivery_status": request.delivery_status,
            "delivery_attempts": next_attempts,
            "max_delivery_attempts": self.MAX_NOTIFICATION_DELIVERY_ATTEMPTS,
            "retryable": retryable,
            "last_attempt_at": now if request.delivery_status != "queued" else row.get("last_attempt_at", ""),
            "provider_message_id": request.provider_message_id,
            "failure_reason": self._safe_error_text(request.failure_reason),
            "updated_at": now,
        }
        self.repository.replace_row("notification_outbox", "notification_id", notification_id, updated)
        return updated

    def list_workflow_definitions(self) -> dict[str, Any]:
        definitions = self.repository.read_collection("workflow_definitions")
        versions = self.repository.read_collection("workflow_versions")
        return {
            "status": "ok",
            "count": len(definitions),
            "rows": [
                {
                    **definition,
                    "versions": [
                        row for row in versions if row.get("definition_id") == definition.get("definition_id")
                    ],
                }
                for definition in definitions
            ],
        }

    def upsert_workflow_definition(
        self,
        request: WorkflowDefinitionRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        if not request.workflow_type.strip():
            raise ControlPlaneValidationError("workflow_type is required.")
        if not request.display_name.strip():
            raise ControlPlaneValidationError("display_name is required.")
        now = self._now_utc_iso()
        definition_id = request.definition_id or self._next_id("workflow_definitions", "definition_id", "WFD", 6)
        before = self._find_by_id("workflow_definitions", "definition_id", definition_id)
        row = {
            "definition_id": definition_id,
            "workflow_type": request.workflow_type.strip(),
            "display_name": request.display_name.strip(),
            "description": request.description.strip(),
            "metadata": dict(request.metadata),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("workflow_definitions", "definition_id", definition_id, row)
        self.append_audit_event(
            event_type="WORKFLOW_CONFIG_CHANGED",
            actor=actor,
            target_type="workflow_definition",
            target_id=definition_id,
            before_snapshot=before,
            after_snapshot=row,
        )
        return row

    def upsert_workflow_version(
        self,
        definition_id: str,
        request: WorkflowVersionRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        if self._find_by_id("workflow_definitions", "definition_id", definition_id) is None:
            raise ControlPlaneNotFoundError(f"definition_id {definition_id} was not found.")
        now = self._now_utc_iso()
        version_id = request.version_id or self._next_id("workflow_versions", "version_id", "WFV", 6)
        before = self._find_by_id("workflow_versions", "version_id", version_id)
        if before and before.get("status") == "published":
            raise ControlPlaneValidationError("Published workflow versions are immutable.")
        self._validate_form_schema(request.form_schema, request.validation_rules)
        row = {
            "version_id": version_id,
            "definition_id": definition_id,
            "version_label": request.version_label.strip() or "v1",
            "status": "draft",
            "form_schema": request.form_schema,
            "validation_rules": list(request.validation_rules),
            "metadata": dict(request.metadata),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
            "published_at": (before or {}).get("published_at", ""),
        }
        self.repository.replace_row("workflow_versions", "version_id", version_id, row)
        self.append_audit_event(
            event_type="WORKFLOW_CONFIG_CHANGED",
            actor=actor,
            target_type="workflow_version",
            target_id=version_id,
            before_snapshot=before,
            after_snapshot=row,
        )
        return row

    def publish_workflow_version(self, version_id: str, actor: ActorContext | None = None) -> dict[str, Any]:
        row = self._find_by_id("workflow_versions", "version_id", version_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"version_id {version_id} was not found.")
        if row.get("status") == "published":
            return row
        before = dict(row)
        updated = {**row, "status": "published", "published_at": self._now_utc_iso(), "updated_at": self._now_utc_iso()}
        self.repository.replace_row("workflow_versions", "version_id", version_id, updated)
        self.append_audit_event(
            event_type="WORKFLOW_CONFIG_CHANGED",
            actor=actor,
            target_type="workflow_version",
            target_id=version_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"published": True},
        )
        return updated

    def get_security_settings(self) -> dict[str, Any]:
        self.ensure_seed_data()
        rows = self.repository.read_collection("security_settings")
        return rows[0] if rows else {**asdict(SecuritySettingsRequest()), "settings_id": "SECURITY_DEFAULT"}

    def update_security_settings(
        self,
        request: SecuritySettingsRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        if request.session_timeout_minutes < 5:
            raise ControlPlaneValidationError("session_timeout_minutes must be at least 5.")
        if request.audit_retention_days < 30:
            raise ControlPlaneValidationError("audit_retention_days must be at least 30.")
        domains = [str(domain or "").strip().lower() for domain in request.allowed_email_domains if str(domain or "").strip()]
        for domain in domains:
            if "." not in domain or "@" in domain:
                raise ControlPlaneValidationError("allowed_email_domains must contain domain names such as example.com.")
        before = self.get_security_settings()
        updated = {
            "settings_id": "SECURITY_DEFAULT",
            "session_timeout_minutes": request.session_timeout_minutes,
            "password_policy_enabled": request.password_policy_enabled,
            "mfa_required": request.mfa_required,
            "allowed_email_domains": domains,
            "approval_reauthentication_required": request.approval_reauthentication_required,
            "audit_retention_days": request.audit_retention_days,
            "created_at": before.get("created_at", self._now_utc_iso()),
            "updated_at": self._now_utc_iso(),
        }
        self.repository.write_collection("security_settings", [updated])
        self.append_audit_event(
            event_type="SECURITY_SETTINGS_CHANGED",
            actor=actor,
            target_type="security_settings",
            target_id="SECURITY_DEFAULT",
            before_snapshot=before,
            after_snapshot=updated,
        )
        self.emit_data_event(
            event_type="security_setting.changed",
            aggregate_type="security_settings",
            aggregate_id="SECURITY_DEFAULT",
            actor=actor,
            payload={
                "settings_id": "SECURITY_DEFAULT",
                "mfa_required": updated["mfa_required"],
                "password_policy_enabled": updated["password_policy_enabled"],
                "approval_reauthentication_required": updated["approval_reauthentication_required"],
                "audit_retention_days": updated["audit_retention_days"],
            },
            sensitivity_classification="security_sensitive",
        )
        return updated

    def report_catalog(self, actor: ActorContext) -> dict[str, Any]:
        self.ensure_seed_data()
        self._validate_report_field_registry()
        fields = [self._catalog_field_payload(field) for field in REPORT_FIELD_DEFINITIONS if self._field_visible(field, actor)]
        domains: dict[str, list[dict[str, Any]]] = {}
        for field in fields:
            domains.setdefault(field["domain"], []).append(field)
        return {
            "status": "ok",
            "domains": [
                {"domain": domain, "fields": sorted(domain_fields, key=lambda row: row["key"])}
                for domain, domain_fields in sorted(domains.items())
            ],
            "fields": fields,
            "count": len(fields),
        }

    def query_report(self, request: ReportQueryRequest | dict[str, Any], actor: ActorContext) -> dict[str, Any]:
        self.ensure_seed_data()
        self._validate_report_field_registry()
        query = self._normalize_report_query(request)
        fields = self._authorized_report_fields(query["domain"], query["fields"], actor, export=False)
        rows = self._report_domain_rows(query["domain"], actor)
        rows = self._apply_report_filters(rows, fields, query["filters"])
        rows = self._apply_report_sort(rows, fields, query["sort"])
        total = len(rows)
        page = max(1, int(query["page"]))
        page_size = max(1, min(500, int(query["page_size"])))
        start = (page - 1) * page_size
        selected = rows[start : start + page_size]
        result_rows = [
            {field["key"]: self._safe_report_value(row.get(field["key"], ""), field, actor) for field in fields}
            for row in selected
        ]
        return {
            "status": "ok",
            "domain": query["domain"],
            "fields": [self._catalog_field_payload(field) for field in fields],
            "rows": result_rows,
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    def list_saved_reports(self, actor: ActorContext) -> dict[str, Any]:
        self.ensure_seed_data()
        rows = [self._safe_saved_report(row, actor) for row in self.repository.read_collection("saved_reports")]
        return {"status": "ok", "count": len(rows), "reports": rows}

    def saved_report_detail(self, report_id: str, actor: ActorContext) -> dict[str, Any]:
        self.ensure_seed_data()
        row = self._find_by_id("saved_reports", "report_id", report_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"report_id {report_id} was not found.")
        return self._safe_saved_report(row, actor)

    def upsert_saved_report(self, request: SavedReportRequest, actor: ActorContext) -> dict[str, Any]:
        self.ensure_seed_data()
        if not request.name.strip():
            raise ControlPlaneValidationError("saved report name is required.")
        query = self._normalize_report_query(request.query)
        self._authorized_report_fields(query["domain"], query["fields"], actor, export=False)
        if request.status not in {"active", "inactive"}:
            raise ControlPlaneValidationError("saved report status must be active or inactive.")
        now = self._now_utc_iso()
        report_id = request.report_id or self._next_id("saved_reports", "report_id", "RPT", 6)
        before = self._find_by_id("saved_reports", "report_id", report_id)
        row = {
            "report_id": report_id,
            "name": request.name.strip(),
            "description": request.description.strip(),
            "query": query,
            "status": request.status,
            "metadata": self._redacted(dict(request.metadata)),
            "created_by_user_id": (before or {}).get("created_by_user_id", actor.user_id),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("saved_reports", "report_id", report_id, row)
        self.append_audit_event(
            event_type="REPORT_CHANGED",
            actor=actor,
            target_type="saved_report",
            target_id=report_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"change_type": "upsert"},
        )
        self.emit_data_event(
            event_type="report.created",
            aggregate_type="saved_report",
            aggregate_id=report_id,
            actor=actor,
            payload={"report_id": report_id, "name": row["name"], "domain": query["domain"]},
            sensitivity_classification="audit_sensitive",
        )
        return self.saved_report_detail(report_id, actor)

    def deactivate_saved_report(self, report_id: str, actor: ActorContext) -> dict[str, Any]:
        row = self._find_by_id("saved_reports", "report_id", report_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"report_id {report_id} was not found.")
        before = dict(row)
        updated = {**row, "status": "inactive", "updated_at": self._now_utc_iso()}
        self.repository.replace_row("saved_reports", "report_id", report_id, updated)
        self.append_audit_event(
            event_type="REPORT_CHANGED",
            actor=actor,
            target_type="saved_report",
            target_id=report_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"change_type": "deactivate"},
        )
        return self.saved_report_detail(report_id, actor)

    def run_saved_report(self, report_id: str, actor: ActorContext) -> dict[str, Any]:
        report = self.saved_report_detail(report_id, actor)
        if report.get("status") != "active":
            raise ControlPlaneValidationError("saved report is not active.")
        result = self.query_report(report["query"], actor)
        run = {
            "run_id": self._next_id("saved_report_runs", "run_id", "RPR", 6),
            "report_id": report_id,
            "status": "succeeded",
            "row_count": result["total"],
            "created_by_user_id": actor.user_id,
            "created_at": self._now_utc_iso(),
        }
        self.repository.append_row("saved_report_runs", run)
        self.append_audit_event(
            event_type="REPORT_RUN",
            actor=actor,
            target_type="saved_report",
            target_id=report_id,
            metadata={"run_id": run["run_id"], "row_count": run["row_count"]},
        )
        self.emit_data_event(
            event_type="report.run",
            aggregate_type="saved_report",
            aggregate_id=report_id,
            actor=actor,
            payload={"run_id": run["run_id"], "row_count": run["row_count"]},
            sensitivity_classification="audit_sensitive",
        )
        return {**result, "run": run}

    def export_report(self, request: ReportExportRequest | dict[str, Any], actor: ActorContext) -> dict[str, Any]:
        export_request = self._normalize_report_export_request(request)
        query = self._normalize_report_query(export_request["query"])
        if export_request["format"] != "csv":
            raise ControlPlaneValidationError("Only csv report export is supported.")
        page_size = min(self.REPORT_EXPORT_ROW_LIMIT, max(1, int(export_request["max_rows"])))
        query = {**query, "page": 1, "page_size": page_size}
        fields = self._authorized_report_fields(query["domain"], query["fields"], actor, export=True)
        result = self.query_report(query, actor)
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[field["key"] for field in fields], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])
        export_id = self._next_id("report_exports", "export_id", "RPE", 6)
        export_row = {
            "export_id": export_id,
            "domain": query["domain"],
            "format": "csv",
            "row_count": len(result["rows"]),
            "created_by_user_id": actor.user_id,
            "created_at": self._now_utc_iso(),
        }
        self.repository.append_row("report_exports", export_row)
        self.append_audit_event(
            event_type="REPORT_EXPORTED",
            actor=actor,
            target_type="report_export",
            target_id=export_id,
            metadata={"domain": query["domain"], "row_count": export_row["row_count"]},
        )
        self.emit_data_event(
            event_type="report.exported",
            aggregate_type="report_export",
            aggregate_id=export_id,
            actor=actor,
            payload={"domain": query["domain"], "row_count": export_row["row_count"]},
            sensitivity_classification="audit_sensitive",
        )
        return {
            "status": "ok",
            "export_id": export_id,
            "format": "csv",
            "filename": f"{export_id}_{query['domain']}.csv",
            "content": output.getvalue(),
            "row_count": export_row["row_count"],
            "fields": [field["key"] for field in fields],
        }

    def export_saved_report(self, report_id: str, actor: ActorContext, max_rows: int = 1000) -> dict[str, Any]:
        report = self.saved_report_detail(report_id, actor)
        if report.get("status") != "active":
            raise ControlPlaneValidationError("saved report is not active.")
        return self.export_report(ReportExportRequest(query=report["query"], max_rows=max_rows), actor)

    def emit_data_event(
        self,
        *,
        event_type: str,
        aggregate_type: str,
        aggregate_id: str,
        actor: ActorContext | None = None,
        request_id: str | None = None,
        correlation_id: str | None = None,
        payload: dict[str, Any] | None = None,
        sensitivity_classification: str = "public_internal",
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        if sensitivity_classification not in self.ALLOWED_SENSITIVITY_CLASSES:
            raise ControlPlaneValidationError("sensitivity_classification is not supported.")
        now = self._now_utc_iso()
        key = idempotency_key or f"{event_type}:{aggregate_type}:{aggregate_id}:{request_id or correlation_id or now}"
        if idempotency_key:
            for existing in self.repository.read_collection("data_event_outbox"):
                if existing.get("idempotency_key") == key:
                    return existing
        event_id = self._next_id("data_event_outbox", "event_id", "DEV", 8)
        row = {
            "event_id": event_id,
            "event_type": event_type,
            "aggregate_type": aggregate_type,
            "aggregate_id": aggregate_id,
            "occurred_at": now,
            "actor_user_id": actor.user_id if actor else "",
            "correlation_id": correlation_id or request_id or event_id,
            "request_id": request_id or "",
            "payload_version": DATA_EVENT_SCHEMA_VERSION,
            "payload": self._redacted(payload or {}),
            "sensitivity_classification": sensitivity_classification,
            "replay_status": "pending",
            "idempotency_key": key,
            "created_at": now,
        }
        self.repository.append_row("data_event_outbox", row)
        return row

    def list_data_events(
        self,
        *,
        actor: ActorContext,
        event_type: str | None = None,
        aggregate_type: str | None = None,
        aggregate_id: str | None = None,
        replay_status: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        cursor: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        rows = sorted(self.repository.read_collection("data_event_outbox"), key=lambda row: row.get("created_at", ""))
        filtered = []
        for row in rows:
            if event_type and row.get("event_type") != event_type:
                continue
            if aggregate_type and row.get("aggregate_type") != aggregate_type:
                continue
            if aggregate_id and row.get("aggregate_id") != aggregate_id:
                continue
            if replay_status and row.get("replay_status") != replay_status:
                continue
            if date_from and str(row.get("occurred_at", ""))[:10] < date_from:
                continue
            if date_to and str(row.get("occurred_at", ""))[:10] > date_to:
                continue
            if cursor and str(row.get("event_id", "")) <= cursor:
                continue
            filtered.append(self._safe_data_event(row, actor))
        page = filtered[: max(1, min(1000, limit))]
        return {
            "status": "ok",
            "schema_version": DATA_EVENT_SCHEMA_VERSION,
            "count": len(filtered),
            "events": page,
            "next_cursor": page[-1]["event_id"] if page else "",
        }

    def mark_data_event_replayed(self, event_id: str, actor: ActorContext | None = None) -> dict[str, Any]:
        row = self._find_by_id("data_event_outbox", "event_id", event_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"event_id {event_id} was not found.")
        if row.get("replay_status") == "replayed":
            return {**row, "idempotent_replay": True}
        before = dict(row)
        updated = {**row, "replay_status": "replayed", "replayed_at": self._now_utc_iso()}
        self.repository.replace_row("data_event_outbox", "event_id", event_id, updated)
        self.append_audit_event(
            event_type="DATA_EVENT_REPLAYED",
            actor=actor,
            target_type="data_event",
            target_id=event_id,
            before_snapshot=before,
            after_snapshot=updated,
        )
        return updated

    def replay_data_events(self, request: DataEventReplayRequest, actor: ActorContext | None = None) -> dict[str, Any]:
        ids = set(request.event_ids or [])
        candidates = self.repository.read_collection("data_event_outbox")
        replayed = []
        for row in candidates:
            if ids and row.get("event_id") not in ids:
                continue
            if request.event_type and row.get("event_type") != request.event_type:
                continue
            if row.get("replay_status") == "replayed":
                continue
            replayed.append(self.mark_data_event_replayed(row["event_id"], actor=actor))
            if len(replayed) >= max(1, min(1000, request.limit)):
                break
        return {"status": "ok", "count": len(replayed), "events": replayed}

    def list_integrations(
        self,
        *,
        integration_type: str | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        rows = []
        for row in self.repository.read_collection("integration_connections"):
            if integration_type and row.get("integration_type") != integration_type:
                continue
            if status and row.get("status") != status:
                continue
            rows.append(self._safe_integration_connection(row))
        jobs = [self._safe_integration_job(row) for row in self.repository.read_collection("integration_sync_jobs")]
        runs = [self._safe_integration_run(row) for row in self.repository.read_collection("integration_sync_runs")]
        mappings = [dict(row) for row in self.repository.read_collection("integration_event_mappings")]
        return {
            "status": "ok",
            "count": len(rows),
            "connections": rows[offset : offset + limit],
            "sync_jobs": jobs,
            "sync_runs": runs,
            "event_mappings": [self._safe_integration_mapping(mapping) for mapping in mappings],
            "allowed_types": sorted(self.ALLOWED_INTEGRATION_TYPES),
        }

    def integration_detail(self, connection_id: str) -> dict[str, Any]:
        self.ensure_seed_data()
        row = self._find_by_id("integration_connections", "connection_id", connection_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"connection_id {connection_id} was not found.")
        return {
            **self._safe_integration_connection(row),
            "sync_jobs": [
                self._safe_integration_job(job)
                for job in self.repository.read_collection("integration_sync_jobs")
                if job.get("connection_id") == connection_id
            ],
            "sync_runs": [
                self._safe_integration_run(run)
                for run in self.repository.read_collection("integration_sync_runs")
                if run.get("connection_id") == connection_id
            ],
            "event_mappings": [
                self._safe_integration_mapping(mapping)
                for mapping in self.repository.read_collection("integration_event_mappings")
                if mapping.get("connection_id") == connection_id
            ],
        }

    def upsert_integration_connection(
        self,
        request: IntegrationConnectionRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        integration_type = request.integration_type.strip()
        if integration_type not in self.ALLOWED_INTEGRATION_TYPES:
            raise ControlPlaneValidationError("integration_type is not supported.")
        if request.status not in self.ALLOWED_INTEGRATION_STATUSES:
            raise ControlPlaneValidationError("integration status must be disabled, enabled, or error.")
        if not request.display_name.strip():
            raise ControlPlaneValidationError("display_name is required.")
        now = self._now_utc_iso()
        connection_id = request.connection_id or self._next_id("integration_connections", "connection_id", "INT", 6)
        before = self._find_by_id("integration_connections", "connection_id", connection_id)
        if before is None and request.status != "disabled":
            raise ControlPlaneValidationError("New integration records must be created disabled.")
        safe_credential_reference = self._validate_credential_reference(request.credential_reference)
        row = {
            "connection_id": connection_id,
            "display_name": request.display_name.strip(),
            "integration_type": integration_type,
            "status": request.status,
            "config_metadata": self._redacted(dict(request.config_metadata)),
            "credential_reference": safe_credential_reference,
            "metadata": self._redacted(dict(request.metadata)),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("integration_connections", "connection_id", connection_id, row)
        self.append_audit_event(
            event_type="INTEGRATION_CHANGED",
            actor=actor,
            target_type="integration_connection",
            target_id=connection_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"change_type": "upsert", "integration_type": integration_type},
        )
        self.emit_data_event(
            event_type="integration.changed",
            aggregate_type="integration_connection",
            aggregate_id=connection_id,
            actor=actor,
            payload={"connection_id": connection_id, "integration_type": integration_type, "status": row["status"], "change_type": "upsert"},
            sensitivity_classification="integration_sensitive",
        )
        return self.integration_detail(connection_id)

    def set_integration_status(
        self,
        connection_id: str,
        request: IntegrationStatusRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        if request.status not in {"enabled", "disabled"}:
            raise ControlPlaneValidationError("integration status action must be enabled or disabled.")
        row = self._find_by_id("integration_connections", "connection_id", connection_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"connection_id {connection_id} was not found.")
        before = dict(row)
        updated = {**row, "status": request.status, "updated_at": self._now_utc_iso()}
        self.repository.replace_row("integration_connections", "connection_id", connection_id, updated)
        self.append_audit_event(
            event_type="INTEGRATION_CHANGED",
            actor=actor,
            target_type="integration_connection",
            target_id=connection_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"change_type": "status_change", "status": request.status},
        )
        self.emit_data_event(
            event_type="integration.changed",
            aggregate_type="integration_connection",
            aggregate_id=connection_id,
            actor=actor,
            payload={"connection_id": connection_id, "status": request.status, "change_type": "status_change"},
            sensitivity_classification="integration_sensitive",
        )
        return self.integration_detail(connection_id)

    def integration_sync_history(
        self,
        *,
        connection_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        jobs = []
        for row in self.repository.read_collection("integration_sync_jobs"):
            if connection_id and row.get("connection_id") != connection_id:
                continue
            jobs.append(self._safe_integration_job(row))
        runs = []
        for row in reversed(self.repository.read_collection("integration_sync_runs")):
            if connection_id and row.get("connection_id") != connection_id:
                continue
            runs.append(self._safe_integration_run(row))
        return {
            "status": "ok",
            "jobs": jobs,
            "runs": runs[offset : offset + limit],
            "count": len(runs),
        }

    def list_integration_event_mappings(
        self,
        *,
        connection_id: str | None = None,
        event_type: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        rows = []
        for row in self.repository.read_collection("integration_event_mappings"):
            if connection_id and row.get("connection_id") != connection_id:
                continue
            if event_type and row.get("event_type") != event_type:
                continue
            if status and row.get("status") != status:
                continue
            rows.append(self._safe_integration_mapping(row))
        return {"status": "ok", "count": len(rows), "mappings": rows}

    def upsert_integration_event_mapping(
        self,
        request: IntegrationEventMappingRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        connection = self._find_by_id("integration_connections", "connection_id", request.connection_id)
        if connection is None:
            raise ControlPlaneNotFoundError(f"connection_id {request.connection_id} was not found.")
        if request.status not in self.ALLOWED_MAPPING_STATUSES:
            raise ControlPlaneValidationError("mapping status must be enabled or disabled.")
        if not request.event_type.strip():
            raise ControlPlaneValidationError("event_type is required.")
        now = self._now_utc_iso()
        mapping_id = request.mapping_id or self._next_id("integration_event_mappings", "mapping_id", "IEM", 6)
        before = self._find_by_id("integration_event_mappings", "mapping_id", mapping_id)
        row = {
            "mapping_id": mapping_id,
            "connection_id": request.connection_id,
            "event_type": request.event_type.strip(),
            "status": request.status,
            "config_metadata": self._redacted(dict(request.config_metadata)),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("integration_event_mappings", "mapping_id", mapping_id, row)
        self.append_audit_event(
            event_type="INTEGRATION_EVENT_MAPPING_CHANGED",
            actor=actor,
            target_type="integration_event_mapping",
            target_id=mapping_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"event_type": row["event_type"], "connection_id": row["connection_id"]},
        )
        self.emit_data_event(
            event_type="integration.changed",
            aggregate_type="integration_event_mapping",
            aggregate_id=mapping_id,
            actor=actor,
            payload={"mapping_id": mapping_id, "connection_id": row["connection_id"], "event_type": row["event_type"], "status": row["status"]},
            sensitivity_classification="integration_sensitive",
        )
        return self._safe_integration_mapping(row)

    def set_integration_event_mapping_status(
        self,
        mapping_id: str,
        request: IntegrationStatusRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        if request.status not in self.ALLOWED_MAPPING_STATUSES:
            raise ControlPlaneValidationError("mapping status must be enabled or disabled.")
        row = self._find_by_id("integration_event_mappings", "mapping_id", mapping_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"mapping_id {mapping_id} was not found.")
        before = dict(row)
        updated = {**row, "status": request.status, "updated_at": self._now_utc_iso()}
        self.repository.replace_row("integration_event_mappings", "mapping_id", mapping_id, updated)
        self.append_audit_event(
            event_type="INTEGRATION_EVENT_MAPPING_CHANGED",
            actor=actor,
            target_type="integration_event_mapping",
            target_id=mapping_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"change_type": "status_change"},
        )
        self.emit_data_event(
            event_type="integration.changed",
            aggregate_type="integration_event_mapping",
            aggregate_id=mapping_id,
            actor=actor,
            payload={"mapping_id": mapping_id, "connection_id": updated.get("connection_id", ""), "event_type": updated.get("event_type", ""), "status": request.status},
            sensitivity_classification="integration_sensitive",
        )
        return self._safe_integration_mapping(updated)

    def list_integration_sync_jobs(
        self,
        *,
        connection_id: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        rows = []
        for row in self.repository.read_collection("integration_sync_jobs"):
            if connection_id and row.get("connection_id") != connection_id:
                continue
            if status and row.get("status") != status:
                continue
            rows.append(self._safe_integration_job(row))
        return {"status": "ok", "count": len(rows), "jobs": rows}

    def upsert_integration_sync_job(
        self,
        request: IntegrationSyncJobRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        connection = self._find_by_id("integration_connections", "connection_id", request.connection_id)
        if connection is None:
            raise ControlPlaneNotFoundError(f"connection_id {request.connection_id} was not found.")
        if request.status not in self.ALLOWED_SYNC_JOB_STATUSES:
            raise ControlPlaneValidationError("sync job status must be active or inactive.")
        if not request.job_name.strip():
            raise ControlPlaneValidationError("job_name is required.")
        now = self._now_utc_iso()
        job_id = request.job_id or self._next_id("integration_sync_jobs", "job_id", "ISJ", 6)
        before = self._find_by_id("integration_sync_jobs", "job_id", job_id)
        row = {
            "job_id": job_id,
            "connection_id": request.connection_id,
            "job_name": request.job_name.strip(),
            "job_type": request.job_type.strip() or "manual",
            "status": request.status,
            "schedule": request.schedule.strip(),
            "config_metadata": self._redacted(dict(request.config_metadata)),
            "created_at": (before or {}).get("created_at", now),
            "updated_at": now,
        }
        self.repository.replace_row("integration_sync_jobs", "job_id", job_id, row)
        self.append_audit_event(
            event_type="INTEGRATION_SYNC_JOB_CHANGED",
            actor=actor,
            target_type="integration_sync_job",
            target_id=job_id,
            before_snapshot=before,
            after_snapshot=row,
            metadata={"connection_id": request.connection_id},
        )
        return self._safe_integration_job(row)

    def start_integration_sync_run(
        self,
        job_id: str,
        request: IntegrationSyncRunRequest,
        actor: ActorContext | None = None,
    ) -> dict[str, Any]:
        self.ensure_seed_data()
        job = self._find_by_id("integration_sync_jobs", "job_id", job_id)
        if job is None:
            raise ControlPlaneNotFoundError(f"job_id {job_id} was not found.")
        if job.get("status") != "active":
            raise ControlPlaneValidationError("sync job is not active.")
        connection = self._find_by_id("integration_connections", "connection_id", job.get("connection_id", ""))
        if connection is None:
            raise ControlPlaneNotFoundError(f"connection_id {job.get('connection_id')} was not found.")
        if connection.get("status") != "enabled":
            raise ControlPlaneValidationError("disabled integrations cannot receive sync runs.")
        if request.force_status not in {"succeeded", "failed"}:
            raise ControlPlaneValidationError("force_status must be succeeded or failed.")
        now = self._now_utc_iso()
        run_id = self._next_id("integration_sync_runs", "sync_run_id", "ISR", 6)
        summary = "Deterministic stub sync completed." if request.force_status == "succeeded" else "Deterministic stub sync failed safely."
        row = {
            "sync_run_id": run_id,
            "job_id": job_id,
            "connection_id": connection["connection_id"],
            "status": request.force_status,
            "started_at": now,
            "finished_at": now,
            "requested_by_user_id": request.requested_by or (actor.user_id if actor else ""),
            "records_processed": 0,
            "error_summary": "" if request.force_status == "succeeded" else summary,
            "metadata": self._redacted(dict(request.metadata)),
            "created_at": now,
            "updated_at": now,
        }
        self.repository.append_row("integration_sync_runs", row)
        self.append_audit_event(
            event_type="INTEGRATION_SYNC_RUN_CHANGED",
            actor=actor,
            target_type="integration_sync_run",
            target_id=run_id,
            after_snapshot=row,
            metadata={"job_id": job_id, "status": row["status"]},
        )
        self._delivery_attempts_for_sync_run(row, actor)
        return self._safe_integration_run(row)

    def cancel_integration_sync_run(self, run_id: str, actor: ActorContext | None = None) -> dict[str, Any]:
        row = self._find_by_id("integration_sync_runs", "sync_run_id", run_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"sync_run_id {run_id} was not found.")
        before = dict(row)
        updated = {**row, "status": "cancelled", "finished_at": self._now_utc_iso(), "updated_at": self._now_utc_iso()}
        self.repository.replace_row("integration_sync_runs", "sync_run_id", run_id, updated)
        self.append_audit_event(
            event_type="INTEGRATION_SYNC_RUN_CHANGED",
            actor=actor,
            target_type="integration_sync_run",
            target_id=run_id,
            before_snapshot=before,
            after_snapshot=updated,
            metadata={"status": "cancelled"},
        )
        return self._safe_integration_run(updated)

    def _catalog_field_payload(self, field: dict[str, Any]) -> dict[str, Any]:
        return {
            "key": field["key"],
            "label": field["label"],
            "domain": field["domain"],
            "source": field["source"],
            "data_type": field["type"],
            "permission": field["permission"],
            "filter": True,
            "sort": True,
            "export": True,
            "sensitivity": field["sensitivity"],
        }

    def _validate_report_field_registry(self) -> None:
        seen: set[tuple[str, str]] = set()
        for field in REPORT_FIELD_DEFINITIONS:
            domain = str(field.get("domain") or "").strip()
            key = str(field.get("key") or "").strip()
            source = str(field.get("source") or "").strip()
            if not domain or not key or not source:
                raise ControlPlaneValidationError("report field definitions require domain, key, and source.")
            if "." not in source:
                raise ControlPlaneValidationError(f"report field {domain}.{key} has an invalid source.")
            if field.get("permission") not in ALL_PERMISSIONS:
                raise ControlPlaneValidationError(f"report field {domain}.{key} references an unknown permission.")
            if field.get("sensitivity") not in self.ALLOWED_SENSITIVITY_CLASSES:
                raise ControlPlaneValidationError(f"report field {domain}.{key} references an unknown sensitivity.")
            marker = (domain, key)
            if marker in seen:
                raise ControlPlaneValidationError(f"duplicate report field definition: {domain}.{key}.")
            seen.add(marker)

    def _field_visible(self, field: dict[str, Any], actor: ActorContext) -> bool:
        return field["permission"] in actor.permissions

    def _normalize_report_query(self, request: ReportQueryRequest | dict[str, Any]) -> dict[str, Any]:
        raw = asdict(request) if hasattr(request, "__dataclass_fields__") else dict(request or {})
        if not raw.get("domain"):
            raise ControlPlaneValidationError("report domain is required.")
        fields = list(raw.get("fields") or [])
        if not fields:
            raise ControlPlaneValidationError("at least one report field is required.")
        selected_fields = [str(field).strip() for field in fields if str(field).strip()]
        if not selected_fields:
            raise ControlPlaneValidationError("at least one report field is required.")
        return {
            "domain": str(raw["domain"]).strip(),
            "fields": selected_fields,
            "filters": list(raw.get("filters") or []),
            "sort": raw.get("sort"),
            "page": int(raw.get("page") or 1),
            "page_size": int(raw.get("page_size") or 50),
        }

    def _normalize_report_export_request(self, request: ReportExportRequest | dict[str, Any]) -> dict[str, Any]:
        raw = asdict(request) if hasattr(request, "__dataclass_fields__") else dict(request or {})
        return {
            "query": raw.get("query") or {},
            "format": raw.get("format") or "csv",
            "max_rows": int(raw.get("max_rows") or self.REPORT_EXPORT_ROW_LIMIT),
        }

    def _authorized_report_fields(
        self,
        domain: str,
        requested_fields: list[str],
        actor: ActorContext,
        *,
        export: bool,
    ) -> list[dict[str, Any]]:
        definitions = [field for field in REPORT_FIELD_DEFINITIONS if field["domain"] == domain]
        if not definitions:
            raise ControlPlaneValidationError(f"report domain {domain} is not supported.")
        by_key = {field["key"]: field for field in definitions}
        authorized = []
        for field_key in requested_fields:
            field = by_key.get(field_key)
            if field is None:
                raise ControlPlaneValidationError(f"report field {field_key} is not defined for domain {domain}.")
            if field["permission"] not in actor.permissions:
                raise PermissionDenied(f"Missing required permission for report field {domain}.{field_key}: {field['permission']}.")
            if export and field["sensitivity"] == "compensation_sensitive" and "compensation.export" not in actor.permissions:
                raise PermissionDenied(f"compensation.export is required to export report field {domain}.{field_key}.")
            if export and field["sensitivity"] == "audit_sensitive" and "audit.read" not in actor.permissions:
                raise PermissionDenied(f"audit.read is required to export report field {domain}.{field_key}.")
            if export and field["sensitivity"] == "integration_sensitive" and "integrations.read" not in actor.permissions:
                raise PermissionDenied(f"integrations.read is required to export report field {domain}.{field_key}.")
            authorized.append(field)
        return authorized

    def _report_domain_rows(self, domain: str, actor: ActorContext) -> list[dict[str, Any]]:
        fields = [field for field in REPORT_FIELD_DEFINITIONS if field["domain"] == domain]
        source_tables = {field["source"].split(".", 1)[0] for field in fields}
        if len(source_tables) != 1:
            raise ControlPlaneValidationError(f"report domain {domain} is not configured correctly.")
        source = next(iter(source_tables))
        if source in {
            "employee_workflow_requests",
            "approval_requests",
            "audit_events",
            "integration_connections",
        }:
            source_rows = self.repository.read_collection(source)
            if source == "audit_events":
                source_rows = [self._redacted(row) for row in source_rows]
            if source == "integration_connections":
                source_rows = [self._safe_integration_connection(row) for row in source_rows]
        else:
            source_rows = self.repository.read_csv_rows(source)
        rows = []
        for row in source_rows:
            projected: dict[str, Any] = {}
            for field in fields:
                _table, source_key = field["source"].split(".", 1)
                projected[field["key"]] = self._safe_report_value(row.get(source_key, ""), field, actor)
            rows.append(projected)
        return rows

    def _safe_report_value(self, value: Any, field: dict[str, Any], actor: ActorContext) -> Any:
        if field["sensitivity"] == "compensation_sensitive" and field["permission"] not in actor.permissions:
            return "[redacted]"
        if field["sensitivity"] in {"security_sensitive", "integration_sensitive"} and field["permission"] not in actor.permissions:
            return "[redacted]"
        if isinstance(value, (dict, list, tuple)):
            return self._redacted(value)
        return value

    def _apply_report_filters(
        self,
        rows: list[dict[str, Any]],
        fields: list[dict[str, Any]],
        filters: list[Any],
    ) -> list[dict[str, Any]]:
        if not filters:
            return rows
        allowed = {field["key"] for field in fields}
        normalized = []
        for item in filters:
            raw = asdict(item) if hasattr(item, "__dataclass_fields__") else dict(item or {})
            field = str(raw.get("field") or "").strip()
            if field not in allowed:
                raise ControlPlaneValidationError(f"filter field {field} must be selected and authorized.")
            normalized.append({"field": field, "op": str(raw.get("op") or "eq"), "value": raw.get("value")})
        def matches(row: dict[str, Any]) -> bool:
            for filter_row in normalized:
                actual = str(row.get(filter_row["field"], ""))
                expected = str(filter_row.get("value", ""))
                op = filter_row["op"]
                if op == "eq" and actual != expected:
                    return False
                if op == "contains" and expected.lower() not in actual.lower():
                    return False
                if op == "gte" and actual < expected:
                    return False
                if op == "lte" and actual > expected:
                    return False
            return True
        return [row for row in rows if matches(row)]

    def _apply_report_sort(
        self,
        rows: list[dict[str, Any]],
        fields: list[dict[str, Any]],
        sort: Any,
    ) -> list[dict[str, Any]]:
        if not sort:
            return rows
        raw = asdict(sort) if hasattr(sort, "__dataclass_fields__") else dict(sort or {})
        field = str(raw.get("field") or "").strip()
        if field not in {item["key"] for item in fields}:
            raise ControlPlaneValidationError(f"sort field {field} must be selected and authorized.")
        reverse = str(raw.get("direction") or "asc").lower() == "desc"
        return sorted(rows, key=lambda row: str(row.get(field, "")), reverse=reverse)

    def _safe_saved_report(self, row: dict[str, Any], actor: ActorContext) -> dict[str, Any]:
        query = self._normalize_report_query(row.get("query") or {})
        visible_fields = []
        for field_key in query["fields"]:
            try:
                visible_fields.extend(self._authorized_report_fields(query["domain"], [field_key], actor, export=False))
            except PermissionDenied:
                continue
        return {**row, "query": {**query, "fields": [field["key"] for field in visible_fields]}}

    def _safe_data_event(self, row: dict[str, Any], actor: ActorContext) -> dict[str, Any]:
        sensitivity = row.get("sensitivity_classification", "public_internal")
        if sensitivity == "compensation_sensitive" and "compensation.read" not in actor.permissions:
            return {**row, "payload": "[redacted]"}
        if sensitivity == "audit_sensitive" and "audit.read" not in actor.permissions:
            return {**row, "payload": "[redacted]"}
        if sensitivity == "security_sensitive" and "security.read" not in actor.permissions:
            return {**row, "payload": "[redacted]"}
        if sensitivity == "integration_sensitive" and "integrations.read" not in actor.permissions:
            return {**row, "payload": "[redacted]"}
        return {**row, "payload": self._redacted(row.get("payload", {}))}

    def _safe_integration_mapping(self, row: dict[str, Any]) -> dict[str, Any]:
        return {**row, "config_metadata": self._redacted(row.get("config_metadata", {}))}

    def _safe_notification_text(self, value: str) -> str:
        text = str(value or "").strip()
        if not any(marker in text.lower() for marker in self.SENSITIVE_TEXT_MARKERS):
            return text
        text = re.sub(r"(?i)([$€£]?\s*)\d{2,3}(?:,\d{3})+(?:\.\d+)?", r"\1[redacted]", text)
        text = re.sub(r"(?i)([$€£]\s*)\d+(?:\.\d+)?", r"\1[redacted]", text)
        text = re.sub(r"(?i)\b\d{4,}(?:\.\d+)?\b", "[redacted]", text)
        return text

    def _delivery_attempts_for_sync_run(self, run: dict[str, Any], actor: ActorContext | None) -> None:
        connection = self._find_by_id("integration_connections", "connection_id", run.get("connection_id", ""))
        if not connection or connection.get("status") != "enabled":
            return
        mappings = [
            mapping
            for mapping in self.repository.read_collection("integration_event_mappings")
            if mapping.get("connection_id") == run.get("connection_id") and mapping.get("status") == "enabled"
        ]
        if not mappings:
            return
        pending_events = [
            event
            for event in self.repository.read_collection("data_event_outbox")
            if event.get("replay_status") != "replayed"
        ]
        attempts = self.repository.read_collection("integration_delivery_attempts")
        now = self._now_utc_iso()
        for mapping in mappings:
            for event in pending_events:
                if event.get("event_type") != mapping.get("event_type"):
                    continue
                attempt = {
                    "delivery_attempt_id": self._next_id(
                        "integration_delivery_attempts",
                        "delivery_attempt_id",
                        "IDA",
                        6,
                        existing=attempts,
                    ),
                    "mapping_id": mapping.get("mapping_id", ""),
                    "connection_id": run.get("connection_id", ""),
                    "sync_run_id": run.get("sync_run_id", ""),
                    "event_id": event.get("event_id", ""),
                    "status": "succeeded" if run.get("status") == "succeeded" else "failed",
                    "retry_count": 0,
                    "error_summary": "" if run.get("status") == "succeeded" else "Deterministic stub delivery failed safely.",
                    "created_at": now,
                }
                attempts.append(attempt)
                self.append_audit_event(
                    event_type="INTEGRATION_EVENT_DELIVERY_ATTEMPTED",
                    actor=actor,
                    target_type="integration_delivery_attempt",
                    target_id=attempt["delivery_attempt_id"],
                    after_snapshot=attempt,
                    metadata={"event_id": event.get("event_id"), "mapping_id": mapping.get("mapping_id")},
                )
        self.repository.write_collection("integration_delivery_attempts", attempts)

    def _role_detail_payload(
        self,
        role: dict[str, Any],
        permissions_by_role: dict[str, list[str]],
    ) -> dict[str, Any]:
        role_id = role.get("role_id", "")
        active_user_count = len(self._active_users_for_role(role_id))
        return {
            **role,
            "protected": bool(role.get("protected")) or role_id in self.PROTECTED_ROLE_IDS,
            "permissions": sorted(permission for permission in permissions_by_role.get(role_id, []) if permission),
            "active_user_count": active_user_count,
        }

    def _assert_last_admin_not_removed(self, *, user_id: str, role_id: str | None = None) -> None:
        if role_id and role_id not in self.ADMIN_ROLE_IDS:
            return
        admin_user_ids = set()
        today = date.today().isoformat()
        active_users = {
            user.get("user_id")
            for user in self.repository.read_collection("users")
            if user.get("status") == "active"
        }
        active_roles = {
            role.get("role_id")
            for role in self.repository.read_collection("roles")
            if role.get("status", "active") == "active" and role.get("role_id") in self.ADMIN_ROLE_IDS
        }
        for assignment in self.repository.read_collection("user_role_assignments"):
            if assignment.get("status", "active") != "active":
                continue
            if assignment.get("role_id") not in active_roles:
                continue
            if assignment.get("effective_from") and assignment["effective_from"] > today:
                continue
            if assignment.get("effective_to") and assignment["effective_to"] < today:
                continue
            assigned_user_id = assignment.get("user_id")
            if assigned_user_id in active_users:
                admin_user_ids.add(assigned_user_id)
        if role_id:
            user_keeps_other_admin_role = any(
                assignment.get("user_id") == user_id
                and assignment.get("role_id") in self.ADMIN_ROLE_IDS
                and assignment.get("role_id") != role_id
                and assignment.get("status", "active") == "active"
                and (not assignment.get("effective_from") or assignment["effective_from"] <= today)
                and (not assignment.get("effective_to") or assignment["effective_to"] >= today)
                for assignment in self.repository.read_collection("user_role_assignments")
            )
            remaining = admin_user_ids if user_keeps_other_admin_role else admin_user_ids - {user_id}
        else:
            remaining = admin_user_ids - {user_id}
        if not remaining and user_id in admin_user_ids:
            raise ControlPlaneValidationError("At least one active System Admin or HR Admin must remain.")

    def _validate_credential_reference(self, credential_reference: dict[str, Any]) -> dict[str, Any]:
        if not credential_reference:
            return {}
        if not isinstance(credential_reference, dict):
            raise ControlPlaneValidationError("credential_reference must be an object.")
        safe: dict[str, Any] = {}
        for key, value in credential_reference.items():
            key_text = str(key or "").strip()
            lower_key = key_text.lower()
            if not key_text:
                raise ControlPlaneValidationError("credential_reference keys cannot be blank.")
            if any(secret_key in lower_key for secret_key in ("password", "token", "secret_value", "client_secret", "private_key")):
                raise ControlPlaneValidationError("credential_reference must store references only, not plaintext secrets.")
            if isinstance(value, (dict, list)):
                raise ControlPlaneValidationError("credential_reference values must be scalar references.")
            text_value = str(value or "").strip()
            if not text_value:
                raise ControlPlaneValidationError("credential_reference values cannot be blank.")
            safe[key_text] = text_value
        if not any("ref" in key.lower() or "id" in key.lower() or "name" in key.lower() or "path" in key.lower() for key in safe):
            raise ControlPlaneValidationError("credential_reference must include a reference id, name, or path.")
        return safe

    def _safe_integration_connection(self, row: dict[str, Any]) -> dict[str, Any]:
        return {
            **row,
            "credential_reference": dict(row.get("credential_reference", {})),
        }

    def _safe_integration_job(self, row: dict[str, Any]) -> dict[str, Any]:
        return self._redacted(dict(row))

    def _safe_integration_run(self, row: dict[str, Any]) -> dict[str, Any]:
        safe = self._redacted(dict(row))
        if "error_detail" in safe:
            safe.pop("error_detail", None)
        if "failure_reason" in safe:
            safe["failure_reason"] = self._safe_error_text(safe.get("failure_reason"))
        if "error_summary" in safe:
            safe["error_summary"] = self._safe_error_text(safe.get("error_summary"))
        return safe

    @staticmethod
    def _safe_error_text(value: Any) -> str:
        text = str(value or "")[:240]
        for marker in ("password", "secret", "token", "api_key", "client_secret"):
            lower = text.lower()
            if marker in lower:
                start = lower.find(marker)
                end = text.find(" ", start)
                if end == -1:
                    end = len(text)
                text = f"{text[:start]}{marker}=[redacted]{text[end:]}"
        return text

    def _role_assignment_row(self, user_id: str, role_id: str, now: str) -> dict[str, Any]:
        return {
            "assignment_id": f"URA_{user_id}_{role_id}",
            "user_id": user_id,
            "role_id": role_id,
            "status": "active",
            "effective_from": date.today().isoformat(),
            "effective_to": "",
            "created_at": now,
            "updated_at": now,
        }

    @staticmethod
    def _notification_template_row(
        template_key: str,
        channel: str,
        subject_template: str,
        body_template: str,
        now: str,
    ) -> dict[str, Any]:
        return {
            "template_key": template_key,
            "channel": channel,
            "subject_template": subject_template,
            "body_template": body_template,
            "status": "active",
            "metadata": {"seed_template": True},
            "created_at": now,
            "updated_at": now,
        }

    def _find_user(self, user_id: str) -> dict[str, Any] | None:
        return self._find_by_id("users", "user_id", user_id)

    def _find_role(self, role_id: str) -> dict[str, Any] | None:
        return self._find_by_id("roles", "role_id", role_id)

    def _find_by_id(self, collection: str, field_name: str, value: str) -> dict[str, Any] | None:
        for row in self.repository.read_collection(collection):
            if row.get(field_name) == value:
                return row
        return None

    def _active_roles_for_user(self, user_id: str) -> list[dict[str, Any]]:
        active_roles_by_id = {
            role.get("role_id"): role
            for role in self.repository.read_collection("roles")
            if role.get("status", "active") == "active"
        }
        roles: list[dict[str, Any]] = []
        today = date.today().isoformat()
        for assignment in self.repository.read_collection("user_role_assignments"):
            if assignment.get("user_id") != user_id or assignment.get("status", "active") != "active":
                continue
            if assignment.get("effective_from") and assignment["effective_from"] > today:
                continue
            if assignment.get("effective_to") and assignment["effective_to"] < today:
                continue
            role = active_roles_by_id.get(assignment.get("role_id"))
            if role:
                roles.append(role)
        return roles

    def _active_users_for_role(self, role_id: str) -> list[dict[str, Any]]:
        user_ids = {
            assignment.get("user_id")
            for assignment in self.repository.read_collection("user_role_assignments")
            if assignment.get("role_id") == role_id and assignment.get("status", "active") == "active"
        }
        return [
            user
            for user in self.repository.read_collection("users")
            if user.get("user_id") in user_ids and user.get("status") == "active"
        ]

    def _manager_user_for_employee(self, employee_id: str) -> dict[str, Any] | None:
        if not employee_id:
            return None
        manager_worker_id = ""
        for row in self.repository.read_adp_rows("adp_managers"):
            if (
                row.get("worker_id") == employee_id
                and row.get("is_current", "true") == "true"
                and row.get("relationship_status", "active") == "active"
            ):
                manager_worker_id = row.get("manager_worker_id", "")
                break
        if not manager_worker_id:
            return None
        for user in self.repository.read_collection("users"):
            if user.get("employee_id") == manager_worker_id and user.get("status") == "active":
                return user
        return None

    def _steps_for_request(self, approval_request_id: str) -> list[dict[str, Any]]:
        return sorted(
            [
                row
                for row in self.repository.read_collection("approval_steps")
                if row.get("approval_request_id") == approval_request_id
            ],
            key=lambda row: int(row.get("step_order", 1)),
        )

    def _current_step(self, approval_request_id: str) -> dict[str, Any] | None:
        for step in self._steps_for_request(approval_request_id):
            if step.get("state") == "pending":
                return step
        return None

    def _require_approval_state(self, approval_request_id: str, allowed_states: set[str]) -> dict[str, Any]:
        row = self._find_by_id("approval_requests", "approval_request_id", approval_request_id)
        if row is None:
            raise ControlPlaneNotFoundError(f"approval_request_id {approval_request_id} was not found.")
        if row.get("state") not in allowed_states:
            allowed = ", ".join(sorted(allowed_states))
            raise ControlPlaneValidationError(f"Approval request state {row.get('state')} cannot transition here; expected {allowed}.")
        return row

    def _validate_form_schema(self, form_schema: dict[str, Any], validation_rules: list[dict[str, Any]]) -> None:
        fields = form_schema.get("fields")
        if not isinstance(fields, list):
            raise ControlPlaneValidationError("form_schema.fields must be a list.")
        seen: set[str] = set()
        for field_def in fields:
            if not isinstance(field_def, dict):
                raise ControlPlaneValidationError("form_schema.fields entries must be objects.")
            field_name = str(field_def.get("name") or "").strip()
            field_type = str(field_def.get("type") or "").strip()
            if not field_name:
                raise ControlPlaneValidationError("form field name is required.")
            if field_name in seen:
                raise ControlPlaneValidationError(f"duplicate form field name {field_name}.")
            seen.add(field_name)
            if field_type not in self.ALLOWED_FIELD_TYPES:
                raise ControlPlaneValidationError(f"field type {field_type} is not supported.")
            if field_type == "select" and not field_def.get("options"):
                raise ControlPlaneValidationError(f"select field {field_name} requires options.")
        for rule in validation_rules:
            if not isinstance(rule, dict) or not rule.get("field") or not rule.get("rule"):
                raise ControlPlaneValidationError("validation rules require field and rule.")

    def _next_id(
        self,
        collection: str,
        id_field: str,
        prefix: str,
        width: int,
        *,
        existing: list[dict[str, Any]] | None = None,
    ) -> str:
        max_number = 0
        rows = [*self.repository.read_collection(collection), *(existing or [])]
        for row in rows:
            value = str(row.get(id_field, ""))
            if value.startswith(prefix):
                suffix = value[len(prefix) :]
                if suffix.isdigit():
                    max_number = max(max_number, int(suffix))
        return f"{prefix}{max_number + 1:0{width}d}"

    def _redacted(self, value: Any) -> Any:
        if isinstance(value, dict):
            redacted: dict[str, Any] = {}
            for key, item in value.items():
                key_text = str(key).lower()
                if any(sensitive in key_text for sensitive in self.SENSITIVE_KEYS):
                    redacted[key] = "[redacted]"
                else:
                    redacted[key] = self._redacted(item)
            return redacted
        if isinstance(value, list):
            return [self._redacted(item) for item in value]
        if isinstance(value, tuple):
            return [self._redacted(item) for item in value]
        return value

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
