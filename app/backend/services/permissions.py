"""Centralized Meridian HRIS permission taxonomy."""

from __future__ import annotations

from types import MappingProxyType

PERMISSION_GROUPS: dict[str, tuple[str, ...]] = {
    "administration": (
        "administration.read",
        "administration.manage",
    ),
    "audit": (
        "audit.read",
        "audit.manage",
    ),
    "approvals": (
        "approvals.read",
        "approvals.create",
        "approvals.approve",
        "approvals.manage",
    ),
    "benefits": (
        "benefits.read",
        "benefits.manage",
    ),
    "compensation": (
        "compensation.read",
        "compensation.manage",
        "compensation.approve",
        "compensation.export",
    ),
    "exports": (
        "exports.read",
        "exports.manage",
    ),
    "generation": (
        "generation.read",
        "generation.manage",
    ),
    "integrations": (
        "integrations.read",
        "integrations.manage",
    ),
    "notifications": (
        "notifications.read",
        "notifications.manage",
    ),
    "payroll": (
        "payroll.read",
        "payroll.manage",
        "payroll.approve",
    ),
    "planning": (
        "planning.read",
        "planning.manage",
        "planning.approve",
    ),
    "rbac": (
        "rbac.read",
        "rbac.manage",
    ),
    "reports": (
        "reports.read",
        "reports.manage",
        "reports.export",
    ),
    "security": (
        "security.read",
        "security.manage",
    ),
    "self_service": (
        "self_service.read",
        "self_service.manage",
    ),
    "talent": (
        "talent.read",
        "talent.manage",
    ),
    "time": (
        "time.read",
        "time.manage",
        "time.approve",
    ),
    "training": (
        "training.read",
        "training.manage",
    ),
    "users": (
        "users.read",
        "users.manage",
    ),
    "workflow_config": (
        "workflow_config.read",
        "workflow_config.manage",
        "workflow.admin",
    ),
    "workforce": (
        "workforce.read",
        "workforce.manage",
        "workforce.approve",
    ),
}

ALL_PERMISSIONS: tuple[str, ...] = tuple(
    permission for group in PERMISSION_GROUPS.values() for permission in group
)

READ_ONLY_PERMISSIONS: tuple[str, ...] = tuple(
    permission for permission in ALL_PERMISSIONS if permission.endswith(".read")
)

DEFAULT_ROLES: tuple[dict[str, str], ...] = (
    {
        "role_id": "ROLE_HR_ADMIN",
        "role_name": "HR Admin",
        "description": "Full HR operations administrator for Meridian HRIS workflows.",
    },
    {
        "role_id": "ROLE_HR_PARTNER",
        "role_name": "HR Partner",
        "description": "HR business partner for workforce, benefits, talent, PTO, and training workflows.",
    },
    {
        "role_id": "ROLE_MANAGER",
        "role_name": "Manager",
        "description": "People manager with team visibility and approval responsibilities.",
    },
    {
        "role_id": "ROLE_EMPLOYEE",
        "role_name": "Employee",
        "description": "Employee self-service access.",
    },
    {
        "role_id": "ROLE_PAYROLL_ADMIN",
        "role_name": "Payroll Admin",
        "description": "Payroll and time operations administrator.",
    },
    {
        "role_id": "ROLE_AUDITOR",
        "role_name": "Auditor",
        "description": "Read-only audit and compliance reviewer.",
    },
    {
        "role_id": "ROLE_INTEGRATION_ADMIN",
        "role_name": "Integration Admin",
        "description": "Integration, export, and generation operations administrator.",
    },
    {
        "role_id": "ROLE_SYSTEM_ADMIN",
        "role_name": "System Admin",
        "description": "Full platform administrator for control-plane configuration.",
    },
)

DEFAULT_ROLE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "ROLE_HR_ADMIN": (
        "administration.read",
        "approvals.read",
        "approvals.create",
        "approvals.approve",
        "approvals.manage",
        "audit.read",
        "benefits.read",
        "benefits.manage",
        "compensation.read",
        "compensation.manage",
        "compensation.approve",
        "compensation.export",
        "notifications.read",
        "notifications.manage",
        "planning.read",
        "rbac.read",
        "reports.read",
        "reports.manage",
        "reports.export",
        "security.read",
        "self_service.read",
        "talent.read",
        "talent.manage",
        "time.read",
        "time.manage",
        "training.read",
        "training.manage",
        "users.read",
        "workflow_config.read",
        "workforce.read",
        "workforce.manage",
        "workforce.approve",
    ),
    "ROLE_HR_PARTNER": (
        "approvals.read",
        "approvals.create",
        "approvals.approve",
        "benefits.read",
        "benefits.manage",
        "compensation.read",
        "self_service.read",
        "talent.read",
        "talent.manage",
        "time.read",
        "training.read",
        "training.manage",
        "users.read",
        "workforce.read",
        "workforce.manage",
    ),
    "ROLE_MANAGER": (
        "approvals.read",
        "approvals.approve",
        "benefits.read",
        "self_service.read",
        "talent.read",
        "time.read",
        "time.approve",
        "training.read",
        "workforce.read",
        "workforce.approve",
    ),
    "ROLE_EMPLOYEE": (
        "self_service.read",
        "self_service.manage",
    ),
    "ROLE_PAYROLL_ADMIN": (
        "approvals.read",
        "approvals.approve",
        "audit.read",
        "compensation.read",
        "compensation.manage",
        "compensation.approve",
        "compensation.export",
        "payroll.read",
        "payroll.manage",
        "payroll.approve",
        "reports.read",
        "reports.export",
        "time.read",
        "time.manage",
        "time.approve",
    ),
    "ROLE_AUDITOR": (
        *READ_ONLY_PERMISSIONS,
    ),
    "ROLE_INTEGRATION_ADMIN": (
        "administration.read",
        "audit.read",
        "exports.read",
        "exports.manage",
        "generation.read",
        "generation.manage",
        "integrations.read",
        "integrations.manage",
        "notifications.read",
        "reports.read",
        "reports.manage",
        "reports.export",
    ),
    "ROLE_SYSTEM_ADMIN": ALL_PERMISSIONS,
}

DEFAULT_ROLE_PERMISSIONS_VIEW = MappingProxyType(DEFAULT_ROLE_PERMISSIONS)
