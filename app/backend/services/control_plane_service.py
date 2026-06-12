"""Enterprise control-plane foundation for Meridian HRIS."""

from __future__ import annotations

import json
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
        import csv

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
        "deduction",
        "pay",
        "premium",
        "salary",
        "ssn",
        "tax",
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

    def list_roles(self) -> dict[str, Any]:
        self.ensure_seed_data()
        roles = self.repository.read_collection("roles")
        permissions_by_role: dict[str, list[str]] = {}
        for row in self.repository.read_collection("role_permissions"):
            if row.get("status", "active") == "active":
                permissions_by_role.setdefault(row.get("role_id", ""), []).append(row.get("permission", ""))
        enriched = []
        for role in roles:
            enriched.append(
                {
                    **role,
                    "permissions": sorted(permission for permission in permissions_by_role.get(role.get("role_id", ""), []) if permission),
                }
            )
        return {"status": "ok", "roles": enriched, "count": len(enriched)}

    def list_users(self) -> dict[str, Any]:
        self.ensure_seed_data()
        users = [self.user_detail(row["user_id"]) for row in self.repository.read_collection("users")]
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
        return self.user_detail(user_id)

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

    def list_audit_events(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = list(reversed(self.repository.read_collection("audit_events")))
        return {"status": "ok", "count": len(rows), "rows": rows[offset : offset + limit]}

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
            "subject": request.subject.strip(),
            "body": request.body.strip(),
            "workflow_id": request.workflow_id or "",
            "request_id": request.request_id or "",
            "idempotency_key": request.idempotency_key or "",
            "metadata": self._redacted(request.metadata),
            "delivery_status": "queued",
            "delivery_attempts": 0,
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
        now = self._now_utc_iso()
        updated = {
            **row,
            "delivery_status": request.delivery_status,
            "delivery_attempts": int(row.get("delivery_attempts", 0)) + (0 if request.delivery_status == "queued" else 1),
            "last_attempt_at": now if request.delivery_status != "queued" else row.get("last_attempt_at", ""),
            "provider_message_id": request.provider_message_id,
            "failure_reason": request.failure_reason,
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
        return updated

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
