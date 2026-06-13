from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    ControlPlaneRepository,
    ControlPlaneService,
    ControlPlaneValidationError,
    IntegrationConnectionRequest,
    IntegrationEventMappingRequest,
    IntegrationStatusRequest,
    IntegrationSyncJobRequest,
    IntegrationSyncRunRequest,
    ManagerChangeRequest,
    NotificationDeliveryRequest,
    NotificationEnqueueRequest,
    ReportExportRequest,
    RolePermissionRequest,
    RoleUpsertRequest,
    ScheduleBlockCancelRequest,
    ScheduleBlockRequest,
    ScheduleBuilderService,
    UserRoleAssignmentRequest,
    UserUpsertRequest,
    WorkforceCsvRepository,
)
from app.backend.services.employee_workflow_service import EmployeeWorkflowService
from app.backend.services.permissions import ALL_PERMISSIONS
from tests.test_employee_workflow_foundation import _read_csv as _read_workflow_csv
from tests.test_employee_workflow_foundation import _write_employee_workflow_fixture
from tests.test_sprint17_lifecycle_schedule import _write_sprint17_fixture
from tests.test_sprint19_reporting_data_hooks import _write_report_fixture


def _client(monkeypatch, data_root: Path) -> TestClient:
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    return TestClient(app)


def _service(data_root: Path) -> ControlPlaneService:
    service = ControlPlaneService(ControlPlaneRepository(data_root))
    service.ensure_seed_data()
    return service


def _system_actor(service: ControlPlaneService):
    return service.require_permission("USR_SYSTEM_ADMIN", "administration.manage")


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _create_limited_user(service: ControlPlaneService, user_id: str, permissions: list[str]) -> None:
    actor = _system_actor(service)
    role = service.upsert_role(
        request=RoleUpsertRequest(
            role_name=f"{user_id} Role",
            description="Sprint 20 limited role",
        ),
        actor=actor,
    )
    for permission in permissions:
        service.set_role_permission(role["role_id"], RolePermissionRequest(permission=permission), actor=actor)
    service.upsert_user(
        UserUpsertRequest(
            user_id=user_id,
            email=f"{user_id.lower()}@example.invalid",
            display_name=user_id,
        ),
        actor=actor,
    )
    service.assign_user_role(user_id, UserRoleAssignmentRequest(role_id=role["role_id"]), actor=actor)


def test_permission_regression_matrix_for_admin_workflow_reporting_and_integration_routes(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_report_fixture(data_root)
    service = _service(data_root)
    client = _client(monkeypatch, data_root)

    missing = client.get("/api/control-plane/roles")
    assert missing.status_code == 401

    checks = [
        ("GET", "/api/control-plane/roles", None, "USR_HR_ADMIN", "USR_EMPLOYEE"),
        ("POST", "/api/control-plane/roles", {"role_name": "Matrix Role"}, "USR_SYSTEM_ADMIN", "USR_HR_ADMIN"),
        ("GET", "/api/control-plane/users", None, "USR_HR_ADMIN", "USR_MANAGER"),
        ("POST", "/api/control-plane/users", {"user_id": "USR_MATRIX", "email": "matrix@example.invalid", "display_name": "Matrix"}, "USR_SYSTEM_ADMIN", "USR_HR_ADMIN"),
        ("GET", "/api/control-plane/audit-events", None, "USR_AUDITOR", "USR_MANAGER"),
        ("GET", "/api/control-plane/notifications/outbox", None, "USR_HR_ADMIN", "USR_MANAGER"),
        ("GET", "/api/control-plane/workflow-definitions", None, "USR_HR_ADMIN", "USR_EMPLOYEE"),
        ("GET", "/api/control-plane/security-settings", None, "USR_HR_ADMIN", "USR_MANAGER"),
        ("GET", "/api/control-plane/integrations", None, "USR_AUDITOR", "USR_HR_ADMIN"),
        ("GET", "/api/control-plane/data-events", None, "USR_AUDITOR", "USR_HR_ADMIN"),
        ("GET", "/api/control-plane/reports/catalog", None, "USR_HR_ADMIN", "USR_EMPLOYEE"),
        ("POST", "/api/control-plane/reports/query", {"domain": "employees", "fields": ["worker_id"]}, "USR_HR_ADMIN", "USR_EMPLOYEE"),
        ("POST", "/api/control-plane/reports/export", {"query": {"domain": "employees", "fields": ["worker_id"]}}, "USR_HR_ADMIN", "USR_MANAGER"),
        ("GET", "/api/control-plane/approval-inbox", None, "USR_HR_ADMIN", "USR_EMPLOYEE"),
    ]

    for method, path, body, allowed_user, denied_user in checks:
        allowed = client.request(method, path, headers={"X-User-Id": allowed_user}, json=body)
        denied = client.request(method, path, headers={"X-User-Id": denied_user}, json=body)
        assert allowed.status_code < 400, f"{method} {path} allowed failed: {allowed.status_code} {allowed.text}"
        assert denied.status_code == 403, f"{method} {path} denied failed: {denied.status_code} {denied.text}"

    denied_events = [row for row in service.list_audit_events(limit=100)["rows"] if row["event_type"] == "PERMISSION_DENIED"]
    assert len(denied_events) >= len(checks)
    assert all("required_permission" in row["metadata"] for row in denied_events)


def test_employee_workflow_idempotency_rejected_paths_and_failed_completion_recovery(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    client = _client(monkeypatch, data_root)

    submit = client.post(
        "/api/workflows/manager-change/submit",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "employee_id": "WKR00001",
            "current_manager_id": "WKR00002",
            "proposed_manager_id": "WKR00003",
            "effective_date": "2026-07-01",
            "business_reason": "Team realignment",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    approval_id = submit.json()["approval_request_id"]
    first_approve = client.post(
        f"/api/control-plane/approval-requests/{approval_id}/approve",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "approved"},
    )
    duplicate_approve = client.post(
        f"/api/control-plane/approval-requests/{approval_id}/approve",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "approved again"},
    )
    reject_after_complete = client.post(
        f"/api/control-plane/approval-requests/{approval_id}/reject",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "too late"},
    )
    manager_rows = _read_workflow_csv(data_root / "adp" / "adp_managers.csv")

    assert first_approve.status_code == 200, first_approve.text
    assert duplicate_approve.status_code == 409
    assert reject_after_complete.status_code == 409
    assert len([row for row in manager_rows if row["worker_id"] == "WKR00001" and row["is_current"] == "true"]) == 1
    assert len(manager_rows) == 2

    rejected_submit = client.post(
        "/api/workflows/promotion/submit",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "employee_id": "WKR00001",
            "current_job_id": "JP-OLD",
            "proposed_job_id": "JP-NEW",
            "current_title": "Analyst I",
            "proposed_title": "Analyst II",
            "current_level": "L2",
            "proposed_level": "L3",
            "effective_date": "2026-08-01",
            "business_reason": "Rejected path",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    rejected_id = rejected_submit.json()["approval_request_id"]
    reject = client.post(
        f"/api/control-plane/approval-requests/{rejected_id}/reject",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "not now"},
    )
    approve_after_reject = client.post(
        f"/api/control-plane/approval-requests/{rejected_id}/approve",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "changed mind"},
    )
    assert reject.status_code == 200
    assert approve_after_reject.status_code == 409
    assert not (data_root / "adp" / "adp_promotion_events.csv").exists()

    recovery_root = tmp_path / "recovery" / "synthetic"
    _write_employee_workflow_fixture(recovery_root)
    workflow_service = EmployeeWorkflowService(WorkforceCsvRepository(recovery_root), ControlPlaneService(ControlPlaneRepository(recovery_root)))
    actor = workflow_service.control_plane.require_permission("USR_HR_ADMIN", "workforce.manage")
    recovery_submit = workflow_service.submit_manager_change(
        ManagerChangeRequest(
            employee_id="WKR00001",
            current_manager_id="WKR00002",
            proposed_manager_id="WKR00003",
            effective_date="2026-07-01",
            business_reason="Recovery",
            submitted_by="USR_HR_ADMIN",
        ),
        actor=actor,
    )
    approval_actor = workflow_service.control_plane.require_permission("USR_HR_ADMIN", "approvals.approve")
    workflow_service.control_plane.approve_approval_request(
        recovery_submit["approval_request_id"],
        actor_user_id="USR_HR_ADMIN",
        notes="approved",
        actor=approval_actor,
    )

    def broken_completion(_row, _request_payload):
        raise ControlPlaneValidationError("simulated completion failure")

    monkeypatch.setattr(workflow_service, "_complete_manager_change", broken_completion)
    with pytest.raises(ControlPlaneValidationError):
        workflow_service.complete_approved_workflow(recovery_submit["approval_request_id"], actor=approval_actor)
    stored = workflow_service.control_plane.repository.read_collection("employee_workflow_requests")[0]
    approval = workflow_service.control_plane.approval_request_detail(recovery_submit["approval_request_id"])
    assert stored["state"] == "in_review"
    assert approval["state"] == "approved"


def test_schedule_builder_idempotency_cancelled_edit_block_overlap_and_events(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_sprint17_fixture(data_root)
    service = ScheduleBuilderService(WorkforceCsvRepository(data_root), ControlPlaneService(ControlPlaneRepository(data_root)))
    actor = service.control_plane.require_permission("USR_HR_ADMIN", "time.manage")
    request = ScheduleBlockRequest(
        schedule_id="SCH000001",
        employee_id="WKR00001",
        date="2026-06-15",
        start_time="09:00",
        end_time="17:00",
        location="SITE-1",
        department="DPT-1",
        role_or_job="JP-OLD",
        status="scheduled",
        created_by="USR_HR_ADMIN",
    )

    created = service.create_schedule_block(request, actor=actor)
    duplicate = service.create_schedule_block(request, actor=actor)
    conflicting = service.create_schedule_block(replace(request, start_time="10:00"), actor=actor)
    cancelled = service.cancel_schedule_block(
        "SCH000001",
        ScheduleBlockCancelRequest(
            updated_by="USR_HR_ADMIN",
            cancel_reason="coverage changed",
        ),
        actor=actor,
    )
    update_cancelled = service.update_schedule_block("SCH000001", replace(request, start_time="08:00"), actor=actor)
    after_cancel_create = service.create_schedule_block(replace(request, schedule_id="SCH000002"), actor=actor)
    listed = service.list_schedule_blocks(start_date="2026-06-15", end_date="2026-06-15", employee_id="WKR00001")
    events = service.control_plane.list_data_events(
        actor=service.control_plane.require_permission("USR_AUDITOR", "integrations.read"),
        event_type="schedule.changed",
    )

    assert created["status"] == "completed"
    assert duplicate["idempotent_replay"] is True
    assert conflicting["status"] == "blocked"
    assert cancelled["updated_schedule"]["status"] == "cancelled"
    assert update_cancelled["status"] == "blocked"
    assert "cancelled schedule blocks cannot be edited." in update_cancelled["blocking_errors"]
    assert after_cancel_create["status"] == "completed"
    assert listed["count"] == 2
    assert len(_read_workflow_csv(data_root / "adp" / "employee_schedule_blocks.csv")) == 2
    assert {event["payload"]["change_type"] for event in events["events"]} >= {"created", "cancelled"}


def test_notification_reliability_caps_retries_and_masks_sensitive_text(tmp_path: Path) -> None:
    service = _service(tmp_path / "synthetic")
    notification = service.enqueue_notification(
        NotificationEnqueueRequest(
            recipient_user_id="USR_HR_ADMIN",
            channel="in_app",
            subject="Salary adjustment 100000",
            body="Compensation amount 120,000.00 requires review",
            idempotency_key="comp-change-1",
            metadata={"salary_amount": "120000", "safe": "ok"},
        )
    )
    duplicate = service.enqueue_notification(
        NotificationEnqueueRequest(
            recipient_user_id="USR_HR_ADMIN",
            channel="in_app",
            subject="Salary adjustment 100000",
            body="Compensation amount 120,000.00 requires review",
            idempotency_key="comp-change-1",
        )
    )
    first_failure = service.record_notification_delivery(
        notification["notification_id"],
        NotificationDeliveryRequest(delivery_status="failed", failure_reason="smtp token secret 12345"),
    )
    second_failure = service.record_notification_delivery(
        notification["notification_id"],
        NotificationDeliveryRequest(delivery_status="failed", failure_reason="still failed"),
    )
    third_failure = service.record_notification_delivery(
        notification["notification_id"],
        NotificationDeliveryRequest(delivery_status="failed", failure_reason="still failed"),
    )
    capped = service.record_notification_delivery(
        notification["notification_id"],
        NotificationDeliveryRequest(delivery_status="failed", failure_reason="still failed"),
    )

    assert duplicate["notification_id"] == notification["notification_id"]
    assert duplicate["idempotent_replay"] is True
    assert "100000" not in notification["subject"]
    assert "120,000" not in notification["body"]
    assert notification["metadata"]["salary_amount"] == "[redacted]"
    assert first_failure["delivery_attempts"] == 1
    assert second_failure["retryable"] is True
    assert third_failure["delivery_attempts"] == service.MAX_NOTIFICATION_DELIVERY_ATTEMPTS
    assert third_failure["retryable"] is False
    assert capped["max_attempts_exceeded"] is True
    assert capped["delivery_attempts"] == service.MAX_NOTIFICATION_DELIVERY_ATTEMPTS
    assert "secret" not in third_failure["failure_reason"].lower()


def test_data_event_outbox_schema_idempotent_replay_cursor_and_sensitive_serialization(tmp_path: Path) -> None:
    service = _service(tmp_path / "synthetic")
    actor = service.require_permission("USR_SYSTEM_ADMIN", "integrations.manage")
    auditor = service.require_permission("USR_AUDITOR", "integrations.read")
    limited_user = "USR_EVENT_LIMITED"
    _create_limited_user(service, limited_user, ["integrations.read"])
    limited_actor = service.require_permission(limited_user, "integrations.read")

    first = service.emit_data_event(
        event_type="compensation.changed",
        aggregate_type="employee",
        aggregate_id="WKR00001",
        actor=actor,
        payload={"annual_salary": "999999", "value_redacted": True},
        sensitivity_classification="compensation_sensitive",
        idempotency_key="comp-event-1",
    )
    replayed_first = service.emit_data_event(
        event_type="compensation.changed",
        aggregate_type="employee",
        aggregate_id="WKR00001",
        actor=actor,
        payload={"annual_salary": "999999", "value_redacted": True},
        sensitivity_classification="compensation_sensitive",
        idempotency_key="comp-event-1",
    )
    public = service.emit_data_event(
        event_type="employee.updated",
        aggregate_type="employee",
        aggregate_id="WKR00002",
        actor=actor,
        payload={"worker_id": "WKR00002"},
        sensitivity_classification="employee_pii",
    )
    listed = service.list_data_events(actor=auditor, limit=1)
    after_cursor = service.list_data_events(actor=auditor, cursor=listed["next_cursor"], limit=10)
    masked = service.list_data_events(actor=limited_actor, event_type="compensation.changed")
    mark_once = service.mark_data_event_replayed(first["event_id"], actor=actor)
    mark_twice = service.mark_data_event_replayed(first["event_id"], actor=actor)

    assert first["event_id"] == replayed_first["event_id"]
    assert first["payload_version"] == service.list_data_events(actor=auditor)["schema_version"]
    assert public["event_id"] != first["event_id"]
    assert listed["count"] >= 2
    assert after_cursor["events"][0]["event_id"] != listed["events"][0]["event_id"]
    assert masked["events"][0]["payload"] == "[redacted]"
    assert mark_once["replay_status"] == "replayed"
    assert mark_twice["idempotent_replay"] is True
    assert [row["event_type"] for row in service.list_audit_events(limit=50)["rows"]].count("DATA_EVENT_REPLAYED") == 1
    with pytest.raises(ControlPlaneValidationError):
        service.emit_data_event(
            event_type="bad.sensitivity",
            aggregate_type="bad",
            aggregate_id="bad",
            actor=actor,
            sensitivity_classification="unknown",
        )


def test_reporting_runtime_permissions_export_injection_and_sensitive_surfaces(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_report_fixture(data_root)
    _write_employee_workflow_fixture(data_root)
    service = _service(data_root)
    _create_limited_user(service, "USR_REPORT_WORKFORCE_ONLY", ["reports.read", "workforce.read"])
    _create_limited_user(service, "USR_REPORT_EXPORT_ONLY", ["reports.read", "reports.export", "workforce.read"])
    client = _client(monkeypatch, data_root)

    saved = client.post(
        "/api/control-plane/reports/saved",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "name": "Admin Compensation",
            "query": {"domain": "compensation", "fields": ["worker_id", "annual_salary"]},
        },
    )
    report_id = saved.json()["report_id"]
    downgraded_detail = client.get(
        f"/api/control-plane/reports/saved/{report_id}",
        headers={"X-User-Id": "USR_REPORT_WORKFORCE_ONLY"},
    )
    downgraded_run = client.post(
        f"/api/control-plane/reports/saved/{report_id}/run",
        headers={"X-User-Id": "USR_REPORT_WORKFORCE_ONLY"},
    )
    invalid_filter = client.post(
        "/api/control-plane/reports/query",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "domain": "employees",
            "fields": ["worker_id"],
            "filters": [{"field": "annual_salary", "op": "eq", "value": "999999"}],
        },
    )
    audit_export_denied = client.post(
        "/api/control-plane/reports/export",
        headers={"X-User-Id": "USR_REPORT_EXPORT_ONLY"},
        json={"query": {"domain": "audit_events", "fields": ["event_id", "event_type"]}},
    )
    comp_export_denied = client.post(
        "/api/control-plane/reports/export",
        headers={"X-User-Id": "USR_REPORT_WORKFORCE_ONLY"},
        json={"query": {"domain": "compensation", "fields": ["worker_id", "annual_salary"]}},
    )
    comp_export_allowed = service.export_report(
        ReportExportRequest(query={"domain": "compensation", "fields": ["worker_id", "annual_salary"]}),
        service.require_permission("USR_SYSTEM_ADMIN", "reports.export"),
    )

    assert downgraded_detail.status_code == 200
    assert downgraded_detail.json()["query"]["fields"] == []
    assert downgraded_run.status_code == 409
    assert invalid_filter.status_code == 409
    assert audit_export_denied.status_code == 403
    assert comp_export_denied.status_code == 403
    assert "annual_salary" in comp_export_allowed["content"]
    assert "80000.00" in comp_export_allowed["content"]


def test_integration_mapping_sync_hardening_safe_summaries_and_audit_events(tmp_path: Path) -> None:
    service = _service(tmp_path / "synthetic")
    actor = service.require_permission("USR_SYSTEM_ADMIN", "integrations.manage")
    event = service.emit_data_event(
        event_type="employee.updated",
        aggregate_type="employee",
        aggregate_id="WKR00001",
        actor=actor,
        payload={"worker_id": "WKR00001"},
        sensitivity_classification="employee_pii",
    )
    connection = service.upsert_integration_connection(
        IntegrationConnectionRequest(
            display_name="Warehouse",
            integration_type="data_warehouse",
            status="disabled",
            config_metadata={"token_hint": "secret value"},
            credential_reference={"reference_id": "vault/warehouse/demo"},
        ),
        actor=actor,
    )
    mapping = service.upsert_integration_event_mapping(
        IntegrationEventMappingRequest(connection_id=connection["connection_id"], event_type="employee.updated", status="enabled"),
        actor=actor,
    )
    job = service.upsert_integration_sync_job(
        IntegrationSyncJobRequest(connection_id=connection["connection_id"], job_name="Warehouse sync"),
        actor=actor,
    )
    with pytest.raises(ControlPlaneValidationError):
        service.start_integration_sync_run(job["job_id"], IntegrationSyncRunRequest(force_status="succeeded"), actor=actor)
    service.set_integration_status(connection["connection_id"], IntegrationStatusRequest(status="enabled"), actor=actor)
    disabled_mapping = service.set_integration_event_mapping_status(mapping["mapping_id"], IntegrationStatusRequest(status="disabled"), actor=actor)
    run_without_mapping = service.start_integration_sync_run(job["job_id"], IntegrationSyncRunRequest(force_status="succeeded"), actor=actor)
    attempts_after_disabled_mapping = service.repository.read_collection("integration_delivery_attempts")
    service.set_integration_event_mapping_status(mapping["mapping_id"], IntegrationStatusRequest(status="enabled"), actor=actor)
    failed_run = service.start_integration_sync_run(
        job["job_id"],
        IntegrationSyncRunRequest(force_status="failed", metadata={"secret": "plaintext", "token": "abc"}),
        actor=actor,
    )
    cancelled = service.cancel_integration_sync_run(failed_run["sync_run_id"], actor=actor)
    repeated_cancel = service.cancel_integration_sync_run(failed_run["sync_run_id"], actor=actor)
    audit_types = [row["event_type"] for row in service.list_audit_events(limit=100)["rows"]]

    assert event["event_id"]
    assert "secret value" not in str(connection)
    assert disabled_mapping["status"] == "disabled"
    assert run_without_mapping["status"] == "succeeded"
    assert attempts_after_disabled_mapping == []
    assert failed_run["status"] == "failed"
    assert "plaintext" not in str(failed_run)
    assert "abc" not in str(failed_run)
    assert cancelled["status"] == "cancelled"
    assert repeated_cancel["status"] == "cancelled"
    assert "INTEGRATION_CHANGED" in audit_types
    assert "INTEGRATION_EVENT_MAPPING_CHANGED" in audit_types
    assert "INTEGRATION_SYNC_JOB_CHANGED" in audit_types
    assert audit_types.count("INTEGRATION_SYNC_RUN_CHANGED") >= 3
    assert "INTEGRATION_EVENT_DELIVERY_ATTEMPTED" in audit_types


def test_permission_taxonomy_includes_known_permissions_and_role_defaults(tmp_path: Path) -> None:
    service = _service(tmp_path / "synthetic")
    taxonomy = service.permission_taxonomy()
    role_permissions = service.repository.read_collection("role_permissions")

    assert set(ALL_PERMISSIONS) == set(taxonomy["all_permissions"])
    assert "reports.export" in service.user_detail("USR_SYSTEM_ADMIN")["effective_permissions"]
    assert "compensation.export" in service.user_detail("USR_HR_ADMIN")["effective_permissions"]
    assert "integrations.manage" not in service.user_detail("USR_HR_ADMIN")["effective_permissions"]
    assert any(row["role_id"] == "ROLE_AUDITOR" and row["permission"] == "audit.read" for row in role_permissions)
