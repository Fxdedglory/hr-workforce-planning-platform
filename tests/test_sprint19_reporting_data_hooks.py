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
from app.backend.services.control_plane_service import REPORT_FIELD_DEFINITIONS
from tests.test_employee_workflow_foundation import _approve, _write_employee_workflow_fixture


def _client(monkeypatch, data_root: Path) -> TestClient:
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    return TestClient(app)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_report_fixture(data_root: Path) -> None:
    _write_csv(
        data_root / "adp" / "adp_workers.csv",
        [
            {
                "worker_id": "WKR00001",
                "display_name": "Avery Worker",
                "current_status": "active",
                "hire_date": "2025-01-01",
                "home_country": "US",
            },
            {
                "worker_id": "WKR00002",
                "display_name": "Blake Worker",
                "current_status": "terminated",
                "hire_date": "2024-01-01",
                "home_country": "US",
            },
        ],
        ["worker_id", "display_name", "current_status", "hire_date", "home_country"],
    )
    _write_csv(
        data_root / "adp" / "adp_compensation.csv",
        [
            {
                "compensation_id": "CMPN000001",
                "worker_id": "WKR00001",
                "annual_salary": "90000.00",
                "hourly_rate": "43.27",
                "currency": "USD",
            }
        ],
        ["compensation_id", "worker_id", "annual_salary", "hourly_rate", "currency"],
    )


def _service(data_root: Path) -> ControlPlaneService:
    service = ControlPlaneService(ControlPlaneRepository(data_root))
    service.ensure_seed_data()
    return service


def _create_user_with_permissions(
    service: ControlPlaneService,
    *,
    user_id: str,
    permissions: list[str],
) -> None:
    actor = service.require_permission("USR_SYSTEM_ADMIN", "administration.manage")
    role = service.upsert_role(
        RoleUpsertRequest(role_name=f"{user_id} Role", description="Sprint 19 test role"),
        actor=actor,
    )
    for permission in permissions:
        service.set_role_permission(role["role_id"], RolePermissionRequest(permission=permission), actor=actor)
    service.upsert_user(
        UserUpsertRequest(
            user_id=user_id,
            email=f"{user_id.lower()}@example.invalid",
            display_name=user_id,
            status="active",
        ),
        actor=actor,
    )
    service.assign_user_role(user_id, UserRoleAssignmentRequest(role_id=role["role_id"]), actor=actor)


def test_report_field_registry_integrity_and_permission_filtered_catalog(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_report_fixture(data_root)
    service = _service(data_root)
    _create_user_with_permissions(service, user_id="USR_REPORT_WORKFORCE", permissions=["reports.read", "workforce.read"])
    client = _client(monkeypatch, data_root)

    seen = set()
    for field in REPORT_FIELD_DEFINITIONS:
        marker = (field["domain"], field["key"])
        assert marker not in seen
        seen.add(marker)
        assert "." in field["source"]
        assert field["permission"]
        assert field["sensitivity"] in ControlPlaneService.ALLOWED_SENSITIVITY_CLASSES

    catalog = client.get("/api/control-plane/reports/catalog", headers={"X-User-Id": "USR_REPORT_WORKFORCE"})
    manual_compensation = client.post(
        "/api/control-plane/reports/query",
        headers={"X-User-Id": "USR_REPORT_WORKFORCE"},
        json={"domain": "compensation", "fields": ["worker_id", "annual_salary"]},
    )

    assert catalog.status_code == 200, catalog.text
    catalog_text = str(catalog.json())
    assert "employees" in catalog_text
    assert "annual_salary" not in catalog_text
    assert manual_compensation.status_code == 403


def test_report_query_filters_sort_pagination_unknown_field_and_export_permissions(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_report_fixture(data_root)
    service = _service(data_root)
    _create_user_with_permissions(
        service,
        user_id="USR_REPORT_COMP_READ",
        permissions=["reports.read", "reports.export", "compensation.read"],
    )
    client = _client(monkeypatch, data_root)

    query = client.post(
        "/api/control-plane/reports/query",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "domain": "employees",
            "fields": ["worker_id", "display_name", "current_status"],
            "filters": [{"field": "current_status", "op": "eq", "value": "active"}],
            "sort": {"field": "display_name", "direction": "desc"},
            "page": 1,
            "page_size": 1,
        },
    )
    unknown_field = client.post(
        "/api/control-plane/reports/query",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"domain": "employees", "fields": ["worker_id", "does_not_exist"]},
    )
    export_csv = client.post(
        "/api/control-plane/reports/export",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "query": {"domain": "employees", "fields": ["worker_id", "display_name"], "page_size": 100},
            "format": "csv",
            "max_rows": 100,
        },
    )
    comp_export_denied = client.post(
        "/api/control-plane/reports/export",
        headers={"X-User-Id": "USR_REPORT_COMP_READ"},
        json={
            "query": {"domain": "compensation", "fields": ["worker_id", "annual_salary"]},
            "format": "csv",
            "max_rows": 100,
        },
    )

    assert query.status_code == 200, query.text
    assert query.json()["total"] == 1
    assert query.json()["rows"][0]["worker_id"] == "WKR00001"
    assert unknown_field.status_code == 409
    assert export_csv.status_code == 200, export_csv.text
    assert "worker_id,display_name" in export_csv.json()["content"]
    assert comp_export_denied.status_code == 403
    audit_types = [row["event_type"] for row in service.list_audit_events(limit=100)["rows"]]
    assert "REPORT_EXPORTED" in audit_types


def test_saved_report_runtime_permission_and_report_events(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_report_fixture(data_root)
    service = _service(data_root)
    _create_user_with_permissions(service, user_id="USR_REPORT_WORKFORCE", permissions=["reports.read", "workforce.read"])
    client = _client(monkeypatch, data_root)

    saved = client.post(
        "/api/control-plane/reports/saved",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "name": "Compensation Snapshot",
            "description": "Sensitive admin report",
            "query": {"domain": "compensation", "fields": ["worker_id", "annual_salary"]},
        },
    )
    report_id = saved.json()["report_id"]
    hidden_detail = client.get(
        f"/api/control-plane/reports/saved/{report_id}",
        headers={"X-User-Id": "USR_REPORT_WORKFORCE"},
    )
    blocked_run = client.post(
        f"/api/control-plane/reports/saved/{report_id}/run",
        headers={"X-User-Id": "USR_REPORT_WORKFORCE"},
    )
    admin_run = client.post(
        f"/api/control-plane/reports/saved/{report_id}/run",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    deactivated = client.post(
        f"/api/control-plane/reports/saved/{report_id}/deactivate",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )

    assert saved.status_code == 200, saved.text
    assert hidden_detail.status_code == 200, hidden_detail.text
    assert hidden_detail.json()["query"]["fields"] == []
    assert blocked_run.status_code == 409
    assert admin_run.status_code == 200, admin_run.text
    assert admin_run.json()["run"]["status"] == "succeeded"
    assert deactivated.status_code == 200, deactivated.text
    events = service.list_data_events(actor=service.require_permission("USR_SYSTEM_ADMIN", "integrations.read"))
    event_types = [row["event_type"] for row in events["events"]]
    assert "report.created" in event_types
    assert "report.run" in event_types


def test_domain_events_for_approved_employee_workflow_and_no_employee_event_for_rejection(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    client = _client(monkeypatch, data_root)
    service = _service(data_root)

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
    _approve(client, submit.json()["approval_request_id"])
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
            "business_reason": "Rejected test",
            "compensation_change_included": False,
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    rejected = client.post(
        f"/api/control-plane/approval-requests/{rejected_submit.json()['approval_request_id']}/reject",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "not now"},
    )
    actor = service.require_permission("USR_SYSTEM_ADMIN", "integrations.read")
    events = service.list_data_events(actor=actor, limit=100)
    event_types = [row["event_type"] for row in events["events"]]

    assert submit.status_code == 200, submit.text
    assert rejected.status_code == 200, rejected.text
    assert "workflow.submitted" in event_types
    assert "workflow.approved" in event_types
    assert "workflow.completed" in event_types
    assert "manager.changed" in event_types
    assert "workflow.rejected" in event_types
    assert "promotion.completed" not in event_types


def test_data_event_cursor_replay_filters_and_sensitive_payload_masking(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = _service(data_root)
    _create_user_with_permissions(service, user_id="USR_EVENT_READER", permissions=["integrations.read"])
    system_actor = service.require_permission("USR_SYSTEM_ADMIN", "integrations.manage")
    service.emit_data_event(
        event_type="employee.updated",
        aggregate_type="employee",
        aggregate_id="WKR00001",
        actor=system_actor,
        payload={"worker_id": "WKR00001"},
        sensitivity_classification="employee_pii",
    )
    service.emit_data_event(
        event_type="compensation.changed",
        aggregate_type="employee",
        aggregate_id="WKR00001",
        actor=system_actor,
        payload={"annual_salary": "999999", "value_redacted": True},
        sensitivity_classification="compensation_sensitive",
    )
    integration_actor = service.require_permission("USR_SYSTEM_ADMIN", "integrations.read")
    masked_actor = service.require_permission("USR_EVENT_READER", "integrations.read")
    listed = service.list_data_events(actor=integration_actor, event_type="employee.updated", limit=10)
    cursor = listed["next_cursor"]
    after_cursor = service.list_data_events(actor=integration_actor, cursor=cursor, limit=10)
    replayed = service.replay_data_events(service_replay_request(event_type="employee.updated"), actor=system_actor)
    masked = service.list_data_events(actor=masked_actor, event_type="compensation.changed", limit=10)

    assert listed["count"] == 1
    assert after_cursor["count"] >= 1
    assert replayed["count"] == 1
    assert replayed["events"][0]["replay_status"] == "replayed"
    assert masked["events"][0]["payload"] != {"annual_salary": "999999", "value_redacted": True}


def service_replay_request(event_type: str):
    from app.backend.services import DataEventReplayRequest

    return DataEventReplayRequest(event_type=event_type, limit=10)


def test_integration_mapping_sync_run_delivery_and_secret_safety(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = _service(data_root)
    actor = service.require_permission("USR_SYSTEM_ADMIN", "integrations.manage")
    service.emit_data_event(
        event_type="employee.updated",
        aggregate_type="employee",
        aggregate_id="WKR00001",
        actor=actor,
        payload={"worker_id": "WKR00001"},
        sensitivity_classification="employee_pii",
    )
    client = _client(monkeypatch, data_root)

    connection = client.post(
        "/api/control-plane/integrations",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={
            "display_name": "Warehouse Stub",
            "integration_type": "data_warehouse",
            "status": "disabled",
            "config_metadata": {"target": "warehouse"},
            "credential_reference": {"reference_id": "vault/warehouse/demo"},
        },
    )
    connection_id = connection.json()["connection_id"]
    mapping = client.post(
        "/api/control-plane/integration-event-mappings",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"connection_id": connection_id, "event_type": "employee.updated", "status": "enabled"},
    )
    job = client.post(
        "/api/control-plane/integrations/sync-jobs",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"connection_id": connection_id, "job_name": "Manual Event Replay", "job_type": "manual", "status": "active"},
    )
    blocked_run = client.post(
        f"/api/control-plane/integrations/sync-jobs/{job.json()['job_id']}/runs",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"force_status": "succeeded"},
    )
    client.post(
        f"/api/control-plane/integrations/{connection_id}/status",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"status": "enabled"},
    )
    succeeded_run = client.post(
        f"/api/control-plane/integrations/sync-jobs/{job.json()['job_id']}/runs",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"force_status": "succeeded", "metadata": {"token_hint": "should redact"}},
    )
    failed_run = client.post(
        f"/api/control-plane/integrations/sync-jobs/{job.json()['job_id']}/runs",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"force_status": "failed"},
    )
    cancelled = client.post(
        f"/api/control-plane/integrations/sync-runs/{failed_run.json()['sync_run_id']}/cancel",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    mapping_disabled = client.post(
        f"/api/control-plane/integration-event-mappings/{mapping.json()['mapping_id']}/status",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
        json={"status": "disabled"},
    )
    history = client.get(
        f"/api/control-plane/integrations/sync-history?connection_id={connection_id}",
        headers={"X-User-Id": "USR_SYSTEM_ADMIN"},
    )
    forbidden = client.post(
        "/api/control-plane/integration-event-mappings",
        headers={"X-User-Id": "USR_MANAGER"},
        json={"connection_id": connection_id, "event_type": "employee.updated", "status": "enabled"},
    )

    assert connection.status_code == 200, connection.text
    assert mapping.status_code == 200, mapping.text
    assert job.status_code == 200, job.text
    assert blocked_run.status_code == 409
    assert succeeded_run.status_code == 200, succeeded_run.text
    assert succeeded_run.json()["status"] == "succeeded"
    assert "should redact" not in str(succeeded_run.json())
    assert failed_run.status_code == 200, failed_run.text
    assert "secret" not in failed_run.json().get("error_summary", "").lower()
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert mapping_disabled.status_code == 200, mapping_disabled.text
    assert forbidden.status_code == 403
    assert history.status_code == 200, history.text
    assert any(run["sync_run_id"] == succeeded_run.json()["sync_run_id"] for run in history.json()["runs"])
    attempts = service.repository.read_collection("integration_delivery_attempts")
    assert attempts
    assert "INTEGRATION_EVENT_DELIVERY_ATTEMPTED" in [row["event_type"] for row in service.list_audit_events(limit=200)["rows"]]
