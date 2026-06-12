from __future__ import annotations

import csv
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    ApprovalRequestCreate,
    ApprovalRuleRequest,
    ControlPlaneRepository,
    ControlPlaneService,
    ControlPlaneValidationError,
    NotificationDeliveryRequest,
    NotificationEnqueueRequest,
    SecuritySettingsRequest,
    UserRoleAssignmentRequest,
    UserUpsertRequest,
    WorkflowDefinitionRequest,
    WorkflowVersionRequest,
)


def _service(tmp_path: Path) -> ControlPlaneService:
    return ControlPlaneService(ControlPlaneRepository(tmp_path / "synthetic"))


def _system_actor(service: ControlPlaneService):
    return service.require_permission("USR_SYSTEM_ADMIN", "administration.manage")


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_permission_taxonomy_seeds_default_roles_and_users(tmp_path: Path) -> None:
    service = _service(tmp_path)

    taxonomy = service.permission_taxonomy()
    users = service.list_users()

    assert "workforce.manage" in taxonomy["all_permissions"]
    assert "security.manage" in taxonomy["all_permissions"]
    assert {role["role_name"] for role in taxonomy["default_roles"]} >= {
        "HR Admin",
        "HR Partner",
        "Manager",
        "Employee",
        "Payroll Admin",
        "Auditor",
        "Integration Admin",
        "System Admin",
    }
    assert users["count"] >= 4
    assert "security.manage" in service.user_detail("USR_SYSTEM_ADMIN")["effective_permissions"]
    hr_admin_permissions = service.user_detail("USR_HR_ADMIN")["effective_permissions"]
    assert "rbac.read" in hr_admin_permissions
    assert "security.read" in hr_admin_permissions
    assert "workflow_config.read" in hr_admin_permissions


def test_permission_route_returns_401_403_and_authorized_access(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = ControlPlaneService(ControlPlaneRepository(data_root))
    actor = _system_actor(service)
    employee = service.upsert_user(
        UserUpsertRequest(
            user_id="USR_EMPLOYEE_TEST",
            email="employee@example.invalid",
            display_name="Employee Test",
            status="active",
        ),
        actor=actor,
    )
    service.assign_user_role(
        employee["user_id"],
        UserRoleAssignmentRequest(role_id="ROLE_EMPLOYEE"),
        actor=actor,
    )
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    missing = client.get("/api/control-plane/roles")
    forbidden = client.get("/api/control-plane/roles", headers={"X-User-Id": "USR_EMPLOYEE_TEST"})
    allowed = client.get("/api/control-plane/roles", headers={"X-User-Id": "USR_SYSTEM_ADMIN"})
    audit_events = service.list_audit_events()["rows"]

    assert missing.status_code == 401
    assert missing.json()["detail"]["status"] == "unauthenticated"
    assert forbidden.status_code == 403
    assert forbidden.json()["detail"]["required_permission"] == "rbac.read"
    assert allowed.status_code == 200
    assert allowed.json()["count"] >= 8
    assert [event["event_type"] for event in audit_events].count("PERMISSION_DENIED") >= 2


def test_inactive_role_removes_effective_permissions_and_blocks_access(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = ControlPlaneService(ControlPlaneRepository(data_root))
    service.ensure_seed_data()
    roles = service.repository.read_collection("roles")
    for role in roles:
        if role["role_id"] == "ROLE_AUDITOR":
            role["status"] = "inactive"
    service.repository.write_collection("roles", roles)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).get("/api/control-plane/audit-events", headers={"X-User-Id": "USR_AUDITOR"})

    assert service.effective_permissions("USR_AUDITOR") == ()
    assert response.status_code == 403
    assert response.json()["detail"]["required_permission"] == "audit.read"


def test_user_management_links_employee_and_emits_role_change_audit(tmp_path: Path) -> None:
    service = _service(tmp_path)
    actor = _system_actor(service)

    user = service.upsert_user(
        UserUpsertRequest(
            user_id="USR_LINKED",
            email="linked@example.invalid",
            display_name="Linked Worker",
            employee_id="WKR00001",
            status="active",
        ),
        actor=actor,
    )
    detail = service.assign_user_role(
        "USR_LINKED",
        UserRoleAssignmentRequest(role_id="ROLE_HR_PARTNER"),
        actor=actor,
    )
    audit_types = [row["event_type"] for row in service.list_audit_events()["rows"]]

    assert user["employee_id"] == "WKR00001"
    assert "workforce.manage" in detail["effective_permissions"]
    assert "USER_CHANGED" in audit_types
    assert "USER_ROLE_CHANGED" in audit_types


def test_audit_events_are_immutable_and_redact_compensation_sensitive_snapshots(tmp_path: Path) -> None:
    service = _service(tmp_path)
    actor = _system_actor(service)

    event = service.append_audit_event(
        event_type="WORKFLOW_CONFIG_CHANGED",
        actor=actor,
        target_type="workflow",
        target_id="WF",
        before_snapshot={"salary_amount": "100000", "name": "Visible"},
        after_snapshot={"payroll_note": "sensitive", "name": "Still visible"},
        metadata={"premium_total": "500", "safe": "ok"},
    )
    event["metadata"]["safe"] = "mutated outside repository"
    stored = service.list_audit_events()["rows"][0]

    assert stored["before_snapshot"]["salary_amount"] == "[redacted]"
    assert stored["after_snapshot"]["payroll_note"] == "[redacted]"
    assert stored["metadata"]["premium_total"] == "[redacted]"
    assert stored["metadata"]["safe"] == "ok"


def test_control_plane_collection_appends_are_serialized_across_repository_instances(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = ControlPlaneService(ControlPlaneRepository(data_root))
    actor = _system_actor(service)

    def append_event(index: int) -> None:
        local_service = ControlPlaneService(ControlPlaneRepository(data_root))
        local_service.append_audit_event(
            event_type="CONCURRENT_AUDIT",
            actor=actor,
            target_type="smoke",
            target_id=f"target-{index}",
            metadata={"index": index},
        )

    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(append_event, range(24)))

    events = ControlPlaneService(ControlPlaneRepository(data_root)).list_audit_events(limit=50)["rows"]

    assert sum(1 for row in events if row["event_type"] == "CONCURRENT_AUDIT") == 24


def test_approval_lifecycle_transitions_and_invalid_transition_blocks(tmp_path: Path) -> None:
    service = _service(tmp_path)
    actor = _system_actor(service)
    service.upsert_approval_rule(
        ApprovalRuleRequest(
            workflow_type="headcount_plan",
            approver_type="static_user",
            approver_user_id="USR_HR_ADMIN",
            step_name="HR review",
        ),
        actor=actor,
    )

    request = service.create_approval_request(
        ApprovalRequestCreate(
            workflow_type="headcount_plan",
            target_type="headcount_plan",
            target_id="HPLAN000001",
            requested_by_user_id="USR_MANAGER",
            title="Q3 headcount plan",
        ),
        actor=actor,
    )
    submitted = service.submit_approval_request(request["approval_request_id"], actor=actor)
    hr_actor = service.require_permission("USR_HR_ADMIN", "approvals.approve")
    approved = service.approve_approval_request(
        request["approval_request_id"],
        actor_user_id="USR_HR_ADMIN",
        notes="approved",
        actor=hr_actor,
    )
    completed = service.complete_approval_request(request["approval_request_id"], actor=actor)

    assert request["state"] == "draft"
    assert submitted["state"] == "in_review"
    assert submitted["current_approver_user_ids"] == ["USR_HR_ADMIN"]
    assert approved["state"] == "approved"
    assert completed["state"] == "completed"
    with pytest.raises(ControlPlaneValidationError):
        service.approve_approval_request(
            request["approval_request_id"],
            actor_user_id="USR_HR_ADMIN",
            actor=hr_actor,
        )


def test_approval_rules_support_role_manager_and_missing_approver_failures(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = ControlPlaneService(ControlPlaneRepository(data_root))
    actor = _system_actor(service)
    service.upsert_user(
        UserUpsertRequest(
            user_id="USR_WORKER_MANAGER",
            email="worker.manager@example.invalid",
            display_name="Worker Manager",
            employee_id="WKR00002",
        ),
        actor=actor,
    )
    service.assign_user_role("USR_WORKER_MANAGER", UserRoleAssignmentRequest(role_id="ROLE_MANAGER"), actor=actor)
    service.upsert_user(
        UserUpsertRequest(
            user_id="USR_PAYROLL_APPROVER",
            email="payroll.approver@example.invalid",
            display_name="Payroll Approver",
        ),
        actor=actor,
    )
    service.assign_user_role("USR_PAYROLL_APPROVER", UserRoleAssignmentRequest(role_id="ROLE_PAYROLL_ADMIN"), actor=actor)
    _write_csv(
        data_root / "adp" / "adp_managers.csv",
        [
            {
                "manager_relationship_id": "MGR001",
                "worker_id": "WKR00001",
                "manager_worker_id": "WKR00002",
                "is_current": "true",
                "relationship_status": "active",
            }
        ],
        ["manager_relationship_id", "worker_id", "manager_worker_id", "is_current", "relationship_status"],
    )
    role_rule = service.upsert_approval_rule(
        ApprovalRuleRequest(
            workflow_type="payroll_run",
            approver_type="role",
            role_id="ROLE_PAYROLL_ADMIN",
            step_name="Payroll review",
        ),
        actor=actor,
    )
    manager_rule = service.upsert_approval_rule(
        ApprovalRuleRequest(
            workflow_type="pto_absence",
            approver_type="manager",
            step_name="Manager review",
        ),
        actor=actor,
    )
    missing_rule = service.upsert_approval_rule(
        ApprovalRuleRequest(
            workflow_type="employee_self_service",
            approver_type="role",
            role_id="ROLE_EMPLOYEE",
            step_name="Employee role with no approvers",
        ),
        actor=actor,
    )

    role_approvers = service.resolve_rule_approvers(
        role_rule,
        ApprovalRequestCreate(
            workflow_type="payroll_run",
            target_type="payroll_run",
            target_id="PAYRUN00001",
            requested_by_user_id="USR_HR_ADMIN",
            title="Payroll run",
        ),
    )
    manager_approvers = service.resolve_rule_approvers(
        manager_rule,
        ApprovalRequestCreate(
            workflow_type="pto_absence",
            target_type="absence_request",
            target_id="ABS000001",
            target_employee_id="WKR00001",
            requested_by_user_id="USR_HR_ADMIN",
            title="PTO request",
        ),
    )

    assert "USR_WORKER_MANAGER" in manager_approvers
    assert "USR_PAYROLL_APPROVER" in role_approvers
    assert missing_rule["rule_id"]
    with pytest.raises(ControlPlaneValidationError):
        service.create_approval_request(
            ApprovalRequestCreate(
                workflow_type="employee_self_service",
                target_type="self_service",
                target_id="REQ1",
                requested_by_user_id="USR_HR_ADMIN",
                title="Missing approver",
            ),
            actor=actor,
        )


def test_notification_outbox_is_retry_safe_and_tracks_delivery(tmp_path: Path) -> None:
    service = _service(tmp_path)
    service.ensure_seed_data()
    first = service.enqueue_notification(
        NotificationEnqueueRequest(
            recipient_user_id="USR_HR_ADMIN",
            channel="in_app",
            subject="Approval needed",
            body="Please review.",
            idempotency_key="approval-APR000001-step1",
        )
    )
    replay = service.enqueue_notification(
        NotificationEnqueueRequest(
            recipient_user_id="USR_HR_ADMIN",
            channel="in_app",
            subject="Approval needed",
            body="Please review.",
            idempotency_key="approval-APR000001-step1",
        )
    )
    failed = service.record_notification_delivery(
        first["notification_id"],
        NotificationDeliveryRequest(delivery_status="failed", failure_reason="email disabled"),
    )
    sent = service.record_notification_delivery(
        first["notification_id"],
        NotificationDeliveryRequest(delivery_status="sent", provider_message_id="stub-1"),
    )

    assert first["notification_id"] == replay["notification_id"]
    assert replay["idempotent_replay"] is True
    assert failed["delivery_status"] == "failed"
    assert failed["delivery_attempts"] == 1
    assert sent["delivery_status"] == "sent"
    assert sent["delivery_attempts"] == 2


def test_workflow_definition_draft_publish_and_immutability(tmp_path: Path) -> None:
    service = _service(tmp_path)
    actor = _system_actor(service)
    definition = service.upsert_workflow_definition(
        WorkflowDefinitionRequest(
            workflow_type="worker_transfer",
            display_name="Worker Transfer",
        ),
        actor=actor,
    )
    version = service.upsert_workflow_version(
        definition["definition_id"],
        WorkflowVersionRequest(
            form_schema={
                "fields": [
                    {"name": "worker_id", "type": "employee_reference", "required": True},
                    {"name": "effective_date", "type": "date", "required": True},
                    {"name": "reason", "type": "textarea"},
                    {"name": "urgent", "type": "boolean"},
                ]
            },
            validation_rules=[{"field": "effective_date", "rule": "required"}],
        ),
        actor=actor,
    )
    updated = service.upsert_workflow_version(
        definition["definition_id"],
        WorkflowVersionRequest(
            version_id=version["version_id"],
            form_schema={
                "fields": [
                    {"name": "worker_id", "type": "employee_reference", "required": True},
                    {"name": "target_department_id", "type": "department_reference"},
                    {"name": "estimated_cost", "type": "currency"},
                    {"name": "priority", "type": "select", "options": ["Low", "High"]},
                ]
            },
        ),
        actor=actor,
    )
    published = service.publish_workflow_version(version["version_id"], actor=actor)

    assert updated["status"] == "draft"
    assert published["status"] == "published"
    with pytest.raises(ControlPlaneValidationError):
        service.upsert_workflow_version(
            definition["definition_id"],
            WorkflowVersionRequest(
                version_id=version["version_id"],
                form_schema={"fields": [{"name": "bad", "type": "unsupported"}]},
            ),
            actor=actor,
        )


def test_security_settings_route_is_permission_gated_and_audited(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = ControlPlaneService(ControlPlaneRepository(data_root))
    _system_actor(service)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    forbidden = client.put(
        "/api/control-plane/security-settings",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "session_timeout_minutes": 45,
            "password_policy_enabled": True,
            "mfa_required": True,
            "allowed_email_domains": ["example.invalid"],
            "approval_reauthentication_required": True,
            "audit_retention_days": 730,
        },
    )
    allowed = client.put(
        "/api/control-plane/security-settings",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "session_timeout_minutes": 45,
            "password_policy_enabled": True,
            "mfa_required": True,
            "allowed_email_domains": ["example.invalid"],
            "approval_reauthentication_required": True,
            "audit_retention_days": 730,
        },
    )
    read_back = client.get("/api/control-plane/security-settings", headers={"X-User-Id": "USR_SYSTEM_ADMIN"})
    audit_types = [row["event_type"] for row in service.list_audit_events()["rows"]]

    assert forbidden.status_code == 403
    assert allowed.status_code == 200
    assert allowed.json()["mfa_required"] is True
    assert read_back.status_code == 200
    assert read_back.json()["session_timeout_minutes"] == 45
    assert "SECURITY_SETTINGS_CHANGED" in audit_types
