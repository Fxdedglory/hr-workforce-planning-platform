from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    ControlPlaneRepository,
    ControlPlaneService,
    RolePermissionRequest,
    RoleUpsertRequest,
    UserRoleAssignmentRequest,
    UserUpsertRequest,
)


def _client(monkeypatch, data_root: Path) -> TestClient:
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    return TestClient(app)


def _service(data_root: Path) -> ControlPlaneService:
    return ControlPlaneService(ControlPlaneRepository(data_root))


def _write_workers(data_root: Path) -> None:
    path = data_root / "adp" / "adp_workers.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["worker_id", "display_name", "current_status"])
        writer.writeheader()
        writer.writerow({"worker_id": "WKR10001", "display_name": "Linked Worker", "current_status": "active"})


def test_role_management_crud_permissions_protection_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = _service(data_root)
    service.ensure_seed_data()
    client = _client(monkeypatch, data_root)

    created = client.post(
        "/api/control-plane/roles",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "role_name": "Leave Coordinator",
            "description": "Coordinates leave workflows.",
            "status": "active",
        },
    )
    role_id = created.json()["role_id"]
    permission_added = client.post(
        f"/api/control-plane/roles/{role_id}/permissions",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"permission": "workforce.read"},
    )
    permission_removed = client.delete(
        f"/api/control-plane/roles/{role_id}/permissions/workforce.read",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    deactivated = client.post(
        f"/api/control-plane/roles/{role_id}/deactivate",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    protected = client.post(
        "/api/control-plane/roles/ROLE_SYSTEM_ADMIN/deactivate",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    forbidden = client.post(
        "/api/control-plane/roles",
        headers={"X-User-Id": "USR_MANAGER"},
        json={"role_name": "Nope", "description": "", "status": "active"},
    )
    audit_types = [row["event_type"] for row in service.list_audit_events(limit=50)["rows"]]

    assert created.status_code == 200, created.text
    assert role_id.startswith("ROLE_CUSTOM_")
    assert permission_added.status_code == 200, permission_added.text
    assert "workforce.read" in permission_added.json()["permissions"]
    assert permission_removed.status_code == 200, permission_removed.text
    assert "workforce.read" not in permission_removed.json()["permissions"]
    assert deactivated.status_code == 200, deactivated.text
    assert deactivated.json()["status"] == "inactive"
    assert protected.status_code == 409
    assert forbidden.status_code == 403
    assert "ROLE_CHANGED" in audit_types
    assert "ROLE_PERMISSION_CHANGED" in audit_types


def test_user_management_filters_status_role_employee_link_and_last_admin(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workers(data_root)
    service = _service(data_root)
    service.ensure_seed_data()
    client = _client(monkeypatch, data_root)

    created = client.post(
        "/api/control-plane/users",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "user_id": "USR_ADMIN_OPS",
            "email": "admin.ops@example.invalid",
            "display_name": "Admin Ops",
            "status": "active",
        },
    )
    linked = client.put(
        "/api/control-plane/users/USR_ADMIN_OPS/employee-link",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"employee_id": "WKR10001"},
    )
    assigned = client.post(
        "/api/control-plane/users/USR_ADMIN_OPS/roles",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"role_id": "ROLE_HR_PARTNER"},
    )
    filtered = client.get(
        "/api/control-plane/users?search=admin.ops&role_id=ROLE_HR_PARTNER&status=active",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    suspended = client.put(
        "/api/control-plane/users/USR_ADMIN_OPS/status",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"status": "suspended"},
    )
    removed_role = client.delete(
        "/api/control-plane/users/USR_ADMIN_OPS/roles/ROLE_HR_PARTNER",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    client.put(
        "/api/control-plane/users/USR_HR_ADMIN/status",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"status": "inactive"},
    )
    last_admin = client.put(
        "/api/control-plane/users/USR_SYSTEM_ADMIN/status",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"status": "inactive"},
    )
    audit_types = [row["event_type"] for row in service.list_audit_events(limit=80)["rows"]]

    assert created.status_code == 200, created.text
    assert linked.status_code == 200, linked.text
    assert linked.json()["employee_id"] == "WKR10001"
    assert assigned.status_code == 200, assigned.text
    assert "workforce.manage" in assigned.json()["effective_permissions"]
    assert filtered.status_code == 200, filtered.text
    assert filtered.json()["count"] == 1
    assert suspended.status_code == 200, suspended.text
    assert suspended.json()["status"] == "suspended"
    assert removed_role.status_code == 200, removed_role.text
    assert last_admin.status_code == 409
    assert "At least one active System Admin or HR Admin must remain" in last_admin.text
    assert "USER_CHANGED" in audit_types
    assert "USER_ROLE_CHANGED" in audit_types


def test_security_settings_validation_permission_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = _service(data_root)
    service.ensure_seed_data()
    client = _client(monkeypatch, data_root)

    invalid = client.put(
        "/api/control-plane/security-settings",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "session_timeout_minutes": 3,
            "password_policy_enabled": True,
            "mfa_required": True,
            "allowed_email_domains": ["bad@example.invalid"],
            "approval_reauthentication_required": True,
            "audit_retention_days": 10,
        },
    )
    forbidden = client.put(
        "/api/control-plane/security-settings",
        headers={"X-User-Id": "USR_MANAGER"},
        json={
            "session_timeout_minutes": 30,
            "password_policy_enabled": True,
            "mfa_required": True,
            "allowed_email_domains": ["example.invalid"],
            "approval_reauthentication_required": True,
            "audit_retention_days": 365,
        },
    )
    allowed = client.put(
        "/api/control-plane/security-settings",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "session_timeout_minutes": 60,
            "password_policy_enabled": True,
            "mfa_required": True,
            "allowed_email_domains": ["example.invalid"],
            "approval_reauthentication_required": True,
            "audit_retention_days": 730,
        },
    )

    assert invalid.status_code == 409
    assert forbidden.status_code == 403
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["session_timeout_minutes"] == 60
    assert allowed.json()["allowed_email_domains"] == ["example.invalid"]
    assert "SECURITY_SETTINGS_CHANGED" in [row["event_type"] for row in service.list_audit_events()["rows"]]


def test_integration_management_safety_status_history_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = _service(data_root)
    service.ensure_seed_data()
    client = _client(monkeypatch, data_root)

    created = client.post(
        "/api/control-plane/integrations",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "display_name": "ADP Demo",
            "integration_type": "adp",
            "status": "disabled",
            "config_metadata": {"environment": "demo"},
            "credential_reference": {"reference_id": "vault/adp/demo"},
        },
    )
    connection_id = created.json()["connection_id"]
    blocked_enabled_create = client.post(
        "/api/control-plane/integrations",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "display_name": "Webhook Enabled",
            "integration_type": "webhook",
            "status": "enabled",
            "credential_reference": {"reference_id": "vault/webhook/demo"},
        },
    )
    blocked_plaintext = client.post(
        "/api/control-plane/integrations",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "display_name": "Unsafe",
            "integration_type": "adp",
            "status": "disabled",
            "credential_reference": {"password": "super-secret"},
        },
    )
    enabled = client.post(
        f"/api/control-plane/integrations/{connection_id}/status",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"status": "enabled"},
    )
    service.repository.write_collection(
        "integration_sync_runs",
        [
            {
                "sync_run_id": "ISR000001",
                "connection_id": connection_id,
                "status": "failed",
                "error_summary": "password=hunter2 failed upstream",
                "error_detail": "stack trace with secret token abc123",
                "created_at": "2026-06-12T00:00:00Z",
            }
        ],
    )
    history = client.get(
        f"/api/control-plane/integrations/sync-history?connection_id={connection_id}",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    forbidden = client.get("/api/control-plane/integrations", headers={"X-User-Id": "USR_MANAGER"})

    assert created.status_code == 200, created.text
    assert created.json()["status"] == "disabled"
    assert created.json()["credential_reference"] == {"reference_id": "vault/adp/demo"}
    assert blocked_enabled_create.status_code == 409
    assert blocked_plaintext.status_code == 409
    assert enabled.status_code == 200, enabled.text
    assert enabled.json()["status"] == "enabled"
    assert history.status_code == 200, history.text
    assert "error_detail" not in history.json()["runs"][0]
    assert "hunter2" not in history.json()["runs"][0]["error_summary"]
    assert forbidden.status_code == 403
    assert "INTEGRATION_CHANGED" in [row["event_type"] for row in service.list_audit_events(limit=50)["rows"]]


def test_audit_event_filters_masking_and_read_only_permission(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = _service(data_root)
    service.ensure_seed_data()
    actor = service.require_permission("USR_SYSTEM_ADMIN", "administration.manage")
    audit_role = service.upsert_role(RoleUpsertRequest(role_name="Audit Only", description="Audit read only"), actor=actor)
    service.set_role_permission(audit_role["role_id"], RolePermissionRequest(permission="audit.read"), actor=actor)
    service.upsert_user(
        UserUpsertRequest(
            user_id="USR_AUDIT_ONLY",
            email="audit.only@example.invalid",
            display_name="Audit Only",
            status="active",
        ),
        actor=actor,
    )
    service.assign_user_role("USR_AUDIT_ONLY", UserRoleAssignmentRequest(role_id=audit_role["role_id"]), actor=actor)
    service.repository.append_row(
        "audit_events",
        {
            "event_id": "AUD99999999",
            "event_type": "COMPENSATION_TEST",
            "actor_user_id": "USR_SYSTEM_ADMIN",
            "actor_employee_id": "",
            "target_type": "worker",
            "target_id": "WKR10001",
            "workflow_id": "EWF000001",
            "request_id": "REQ-1",
            "correlation_id": "CORR-1",
            "before_snapshot": {"annual_salary": "100000"},
            "after_snapshot": {"annual_salary": "110000"},
            "metadata": {"bonus_amount": "5000"},
            "created_at": "2026-06-12T00:00:00Z",
        },
    )
    client = _client(monkeypatch, data_root)

    filtered = client.get(
        "/api/control-plane/audit-events?event_type=COMPENSATION_TEST&target_type=worker&target_id=WKR10001&workflow_id=EWF000001&actor=USR_SYSTEM_ADMIN&correlation_id=CORR-1&request_id=REQ-1&date_from=2026-06-12&date_to=2026-06-12",
        headers={"X-User-Id": "USR_AUDIT_ONLY"},
    )
    forbidden = client.get("/api/control-plane/audit-events", headers={"X-User-Id": "USR_MANAGER"})
    read_only_write = client.post(
        "/api/control-plane/roles",
        headers={"X-User-Id": "USR_AUDIT_ONLY"},
        json={"role_name": "Should Fail"},
    )

    assert filtered.status_code == 200, filtered.text
    assert filtered.json()["count"] == 1
    row = filtered.json()["rows"][0]
    assert row["before_snapshot"]["annual_salary"] == "[redacted]"
    assert row["after_snapshot"]["annual_salary"] == "[redacted]"
    assert row["metadata"]["bonus_amount"] == "[redacted]"
    assert forbidden.status_code == 403
    assert read_only_write.status_code == 403
