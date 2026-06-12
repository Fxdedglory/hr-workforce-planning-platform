from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    CompensationChangeRequest,
    ControlPlaneRepository,
    ControlPlaneService,
    EmployeeWorkflowService,
    ManagerChangeRequest,
    PromotionRequest,
    WorkforceCsvRepository,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_employee_workflow_fixture(data_root: Path) -> None:
    _write_csv(
        data_root / "adp" / "adp_workers.csv",
        [
            {"worker_id": "WKR00001", "worker_display_name": "Employee One", "current_status": "active"},
            {"worker_id": "WKR00002", "worker_display_name": "Manager Two", "current_status": "active"},
            {"worker_id": "WKR00003", "worker_display_name": "Manager Three", "current_status": "active"},
            {"worker_id": "WKR00004", "worker_display_name": "Inactive Manager", "current_status": "terminated"},
        ],
        ["worker_id", "worker_display_name", "current_status"],
    )
    _write_csv(
        data_root / "adp" / "adp_job_profiles.csv",
        [
            {
                "job_profile_id": "JP-OLD",
                "job_title": "Analyst I",
                "job_family_id": "JF-OPS",
                "job_level": "L2",
                "pay_type": "salary",
                "rate_min": "60000",
                "rate_max": "80000",
            },
            {
                "job_profile_id": "JP-NEW",
                "job_title": "Analyst II",
                "job_family_id": "JF-OPS",
                "job_level": "L3",
                "pay_type": "salary",
                "rate_min": "80000",
                "rate_max": "100000",
            },
        ],
        ["job_profile_id", "job_title", "job_family_id", "job_level", "pay_type", "rate_min", "rate_max"],
    )
    _write_csv(
        data_root / "adp" / "adp_worker_assignments.csv",
        [
            {
                "assignment_id": "ASN000001",
                "worker_id": "WKR00001",
                "company_id": "CMP-US",
                "site_id": "SITE-1",
                "department_id": "DPT-1",
                "position_id": "POS00001",
                "job_profile_id": "JP-OLD",
                "assignment_status": "active",
                "effective_start_date": "2025-01-01",
                "effective_end_date": "",
                "is_current": "true",
                "fte": "1.00",
            }
        ],
        [
            "assignment_id",
            "worker_id",
            "company_id",
            "site_id",
            "department_id",
            "position_id",
            "job_profile_id",
            "assignment_status",
            "effective_start_date",
            "effective_end_date",
            "is_current",
            "fte",
        ],
    )
    _write_csv(
        data_root / "adp" / "adp_managers.csv",
        [
            {
                "manager_relationship_id": "MGR000001",
                "worker_id": "WKR00001",
                "manager_worker_id": "WKR00002",
                "relationship_type": "primary",
                "effective_start_date": "2025-01-01",
                "effective_end_date": "",
                "is_current": "true",
            }
        ],
        [
            "manager_relationship_id",
            "worker_id",
            "manager_worker_id",
            "relationship_type",
            "effective_start_date",
            "effective_end_date",
            "is_current",
        ],
    )
    _write_csv(
        data_root / "adp" / "adp_compensation.csv",
        [
            {
                "compensation_id": "CMPN000001",
                "worker_id": "WKR00001",
                "job_profile_id": "JP-OLD",
                "pay_type": "salary",
                "currency": "USD",
                "hourly_rate": "38.46",
                "annual_salary": "80000.00",
                "pay_frequency": "biweekly",
                "effective_start_date": "2025-01-01",
                "effective_end_date": "",
                "is_current": "true",
            }
        ],
        [
            "compensation_id",
            "worker_id",
            "job_profile_id",
            "pay_type",
            "currency",
            "hourly_rate",
            "annual_salary",
            "pay_frequency",
            "effective_start_date",
            "effective_end_date",
            "is_current",
        ],
    )


def _service(data_root: Path) -> EmployeeWorkflowService:
    return EmployeeWorkflowService(
        WorkforceCsvRepository(data_root),
        ControlPlaneService(ControlPlaneRepository(data_root)),
    )


def _approve(client: TestClient, approval_request_id: str, user_id: str = "USR_HR_ADMIN") -> dict:
    response = client.post(
        f"/api/control-plane/approval-requests/{approval_request_id}/approve",
        headers={"X-User-Id": user_id},
        json={"notes": "approved"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_notification_templates_render_and_enqueue_retry_safe(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    service = ControlPlaneService(ControlPlaneRepository(data_root))
    service.ensure_seed_data()

    rendered = service.render_notification_template(
        "approval_required",
        {"workflow_type": "manager_change", "title": "Manager change for WKR00001"},
    )
    first = service.enqueue_from_template(
        template_key="approval_required",
        recipient_user_id="USR_HR_ADMIN",
        values={"workflow_type": "manager_change", "title": "Manager change for WKR00001"},
        idempotency_key="template-test-1",
    )
    replay = service.enqueue_from_template(
        template_key="approval_required",
        recipient_user_id="USR_HR_ADMIN",
        values={"workflow_type": "manager_change", "title": "Manager change for WKR00001"},
        idempotency_key="template-test-1",
    )

    assert rendered["subject"] == "Approval required: manager_change"
    assert rendered["channel"] == "in_app"
    assert first["notification_id"] == replay["notification_id"]
    assert replay["idempotent_replay"] is True


def test_manager_change_submit_and_approval_updates_effective_dated_manager(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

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
    assert submit.status_code == 200, submit.text
    submitted = submit.json()
    inbox = client.get("/api/control-plane/approval-inbox", headers={"X-User-Id": "USR_HR_ADMIN"})
    approved = _approve(client, submitted["approval_request_id"])
    manager_rows = _read_csv(data_root / "adp" / "adp_managers.csv")

    assert submitted["state"] == "in_review"
    assert inbox.status_code == 200
    assert inbox.json()["count"] == 1
    assert approved["employee_workflow"]["state"] == "completed"
    assert [row for row in manager_rows if row["is_current"] == "true"][0]["manager_worker_id"] == "WKR00003"
    assert [row for row in manager_rows if row["manager_relationship_id"] == "MGR000001"][0]["effective_end_date"] == "2026-06-30"


def test_manager_change_blocks_circular_relationship(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    _write_csv(
        data_root / "adp" / "adp_managers.csv",
        [
            {
                "manager_relationship_id": "MGR000001",
                "worker_id": "WKR00001",
                "manager_worker_id": "WKR00002",
                "relationship_type": "primary",
                "effective_start_date": "2025-01-01",
                "effective_end_date": "",
                "is_current": "true",
            },
            {
                "manager_relationship_id": "MGR000002",
                "worker_id": "WKR00002",
                "manager_worker_id": "WKR00001",
                "relationship_type": "primary",
                "effective_start_date": "2025-01-01",
                "effective_end_date": "",
                "is_current": "true",
            },
        ],
        [
            "manager_relationship_id",
            "worker_id",
            "manager_worker_id",
            "relationship_type",
            "effective_start_date",
            "effective_end_date",
            "is_current",
        ],
    )
    result = _service(data_root).submit_manager_change(
        ManagerChangeRequest(
            employee_id="WKR00001",
            current_manager_id="WKR00002",
            proposed_manager_id="WKR00002",
            effective_date="2026-07-01",
            business_reason="bad cycle",
            submitted_by="USR_HR_ADMIN",
        )
    )

    assert result["status"] == "blocked"
    assert "circular manager relationship is not allowed." in result["blocking_errors"]


def test_promotion_approval_writes_assignment_and_promotion_event(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    submit = client.post(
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
            "business_reason": "Expanded responsibilities",
            "compensation_change_included": False,
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    approved = _approve(client, submit.json()["approval_request_id"])
    assignments = _read_csv(data_root / "adp" / "adp_worker_assignments.csv")
    promotions = _read_csv(data_root / "adp" / "adp_promotion_events.csv")

    assert submit.status_code == 200
    assert approved["employee_workflow"]["state"] == "completed"
    assert [row for row in assignments if row["is_current"] == "true"][0]["job_profile_id"] == "JP-NEW"
    assert promotions[0]["from_job_profile_id"] == "JP-OLD"
    assert promotions[0]["to_job_profile_id"] == "JP-NEW"


def test_promotion_blocks_invalid_job_and_effective_date(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)

    result = _service(data_root).submit_promotion(
        PromotionRequest(
            employee_id="WKR00001",
            current_job_id="JP-OLD",
            proposed_job_id="JP-MISSING",
            current_title="Analyst I",
            proposed_title="Missing",
            current_level="L2",
            proposed_level="L3",
            effective_date="not-a-date",
            business_reason="Invalid",
            submitted_by="USR_HR_ADMIN",
        )
    )

    assert result["status"] == "blocked"
    assert "proposed_job_id was not found." in result["blocking_errors"]
    assert "effective_date must be an ISO date." in result["blocking_errors"]


def test_rejected_promotion_does_not_update_employee_record(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    submit = client.post(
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
            "business_reason": "Expanded responsibilities",
            "compensation_change_included": False,
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    reject = client.post(
        f"/api/control-plane/approval-requests/{submit.json()['approval_request_id']}/reject",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "not funded"},
    )
    assignments = _read_csv(data_root / "adp" / "adp_worker_assignments.csv")

    assert reject.status_code == 200
    assert reject.json()["employee_workflow"]["state"] == "rejected"
    assert [row for row in assignments if row["is_current"] == "true"][0]["job_profile_id"] == "JP-OLD"
    assert not (data_root / "adp" / "adp_promotion_events.csv").exists()


def test_rejection_requires_comments(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)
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

    reject = client.post(
        f"/api/control-plane/approval-requests/{submit.json()['approval_request_id']}/reject",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": ""},
    )

    assert reject.status_code == 409
    assert reject.json()["detail"] == "Rejection comments are required."


def test_compensation_change_is_permission_gated_masked_and_approval_writes_effective_row(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    denied = client.post(
        "/api/workflows/compensation-change/submit",
        headers={"X-User-Id": "USR_MANAGER"},
        json={
            "employee_id": "WKR00001",
            "current_compensation": "80000.00",
            "proposed_compensation": "90000.00",
            "currency": "USD",
            "pay_frequency": "biweekly",
            "effective_date": "2026-09-01",
            "reason_code": "market_adjustment",
            "business_justification": "Retention adjustment",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    submit = client.post(
        "/api/workflows/compensation-change/submit",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "employee_id": "WKR00001",
            "current_compensation": "80000.00",
            "proposed_compensation": "90000.00",
            "currency": "USD",
            "pay_frequency": "biweekly",
            "effective_date": "2026-09-01",
            "reason_code": "market_adjustment",
            "business_justification": "Retention adjustment",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    masked_list = client.get("/api/workflows/employee-requests", headers={"X-User-Id": "USR_MANAGER"})
    approved = _approve(client, submit.json()["approval_request_id"])
    comp_rows = _read_csv(data_root / "adp" / "adp_compensation.csv")

    assert denied.status_code == 403
    assert submit.status_code == 200
    assert submit.json()["request_payload"]["proposed_compensation"] == "[redacted]"
    assert masked_list.status_code == 200
    assert masked_list.json()["rows"][0]["request_payload"]["proposed_compensation"] == "[redacted]"
    assert approved["employee_workflow"]["state"] == "completed"
    current_rows = [row for row in comp_rows if row["is_current"] == "true"]
    assert current_rows[0]["annual_salary"] == "90000.00"
    assert [row for row in comp_rows if row["compensation_id"] == "CMPN000001"][0]["is_current"] == "false"


def test_compensation_blocks_invalid_values(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_employee_workflow_fixture(data_root)
    result = _service(data_root).submit_compensation_change(
        CompensationChangeRequest(
            employee_id="WKR00001",
            current_compensation="80000.00",
            proposed_compensation="-1",
            currency="",
            pay_frequency="",
            effective_date="bad-date",
            reason_code="",
            business_justification="",
            submitted_by="USR_HR_ADMIN",
        )
    )

    assert result["status"] == "blocked"
    assert "proposed_compensation must be numeric and greater than 0." in result["blocking_errors"]
    assert "currency is required." in result["blocking_errors"]
    assert "effective_date must be an ISO date." in result["blocking_errors"]

