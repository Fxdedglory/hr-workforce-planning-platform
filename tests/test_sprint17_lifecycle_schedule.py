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
    EmployeeWorkflowService,
    LeaveOfAbsenceRequest,
    RehireRequest,
    ScheduleBlockRequest,
    ScheduleBuilderService,
    WorkforceCsvRepository,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_sprint17_fixture(data_root: Path) -> None:
    _write_csv(
        data_root / "adp" / "adp_workers.csv",
        [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Employee One",
                "worker_type": "employee",
                "employee_type": "regular_full_time",
                "hire_date": "2024-01-01",
                "termination_date": "",
                "current_status": "active",
                "home_country": "United States",
            },
            {
                "worker_id": "WKR00002",
                "employee_number": "E100002",
                "worker_display_name": "Manager Two",
                "worker_type": "employee",
                "employee_type": "regular_full_time",
                "hire_date": "2022-01-01",
                "termination_date": "",
                "current_status": "active",
                "home_country": "United States",
            },
            {
                "worker_id": "WKR00003",
                "employee_number": "E100003",
                "worker_display_name": "Former Three",
                "worker_type": "employee",
                "employee_type": "regular_full_time",
                "hire_date": "2021-01-01",
                "termination_date": "2025-12-31",
                "current_status": "terminated",
                "home_country": "United States",
            },
        ],
        [
            "worker_id",
            "employee_number",
            "worker_display_name",
            "worker_type",
            "employee_type",
            "hire_date",
            "termination_date",
            "current_status",
            "home_country",
            "latest_rehire_date",
        ],
    )
    _write_csv(
        data_root / "adp" / "adp_departments.csv",
        [
            {"department_id": "DPT-1", "company_id": "CMP-US", "site_id": "SITE-1", "department_name": "Operations", "is_active": "true"},
            {"department_id": "DPT-2", "company_id": "CMP-US", "site_id": "SITE-1", "department_name": "Quality", "is_active": "true"},
        ],
        ["department_id", "company_id", "site_id", "department_name", "is_active"],
    )
    _write_csv(
        data_root / "adp" / "adp_sites.csv",
        [{"site_id": "SITE-1", "company_id": "CMP-US", "site_name": "Alachua", "country": "United States", "currency": "USD", "is_active": "true"}],
        ["site_id", "company_id", "site_name", "country", "currency", "is_active"],
    )
    _write_csv(
        data_root / "adp" / "adp_job_profiles.csv",
        [
            {"job_profile_id": "JP-OLD", "job_title": "Analyst I", "job_level": "L2", "pay_type": "salary"},
            {"job_profile_id": "JP-NEW", "job_title": "Analyst II", "job_level": "L3", "pay_type": "salary"},
        ],
        ["job_profile_id", "job_title", "job_level", "pay_type"],
    )
    _write_csv(
        data_root / "adp" / "adp_positions.csv",
        [
            {
                "position_id": "POS00001",
                "company_id": "CMP-US",
                "site_id": "SITE-1",
                "department_id": "DPT-1",
                "job_profile_id": "JP-OLD",
                "position_title": "Analyst I",
                "position_status": "filled",
                "planned_fte": "1.00",
                "standard_hours_per_week": "40.00",
                "opened_date": "2024-01-01",
                "closed_date": "",
                "worker_id": "WKR00001",
            },
            {
                "position_id": "POS00002",
                "company_id": "CMP-US",
                "site_id": "SITE-1",
                "department_id": "DPT-2",
                "job_profile_id": "JP-NEW",
                "position_title": "Analyst II",
                "position_status": "open",
                "planned_fte": "1.00",
                "standard_hours_per_week": "40.00",
                "opened_date": "2026-01-01",
                "closed_date": "",
                "worker_id": "",
            },
        ],
        [
            "position_id",
            "company_id",
            "site_id",
            "department_id",
            "job_profile_id",
            "position_title",
            "position_status",
            "planned_fte",
            "standard_hours_per_week",
            "opened_date",
            "closed_date",
            "worker_id",
        ],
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
                "effective_start_date": "2024-01-01",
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
                "effective_start_date": "2024-01-01",
                "effective_end_date": "",
                "is_current": "true",
            }
        ],
        ["manager_relationship_id", "worker_id", "manager_worker_id", "relationship_type", "effective_start_date", "effective_end_date", "is_current"],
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
                "hourly_rate": "40.00",
                "annual_salary": "83200.00",
                "pay_frequency": "biweekly",
                "effective_start_date": "2024-01-01",
                "effective_end_date": "",
                "is_current": "true",
            }
        ],
        ["compensation_id", "worker_id", "job_profile_id", "pay_type", "currency", "hourly_rate", "annual_salary", "pay_frequency", "effective_start_date", "effective_end_date", "is_current"],
    )
    _write_csv(
        data_root / "adp" / "adp_employment_status_history.csv",
        [
            {
                "employment_status_history_id": "ESH000001",
                "worker_id": "WKR00001",
                "employment_status": "active",
                "status_reason": "hire",
                "effective_start_date": "2024-01-01",
                "effective_end_date": "",
                "is_current": "true",
            },
            {
                "employment_status_history_id": "ESH000002",
                "worker_id": "WKR00003",
                "employment_status": "terminated",
                "status_reason": "voluntary",
                "effective_start_date": "2025-12-31",
                "effective_end_date": "",
                "is_current": "true",
            },
        ],
        ["employment_status_history_id", "worker_id", "employment_status", "status_reason", "effective_start_date", "effective_end_date", "is_current"],
    )


def _service(data_root: Path) -> EmployeeWorkflowService:
    return EmployeeWorkflowService(WorkforceCsvRepository(data_root), ControlPlaneService(ControlPlaneRepository(data_root)))


def _client(monkeypatch, data_root: Path) -> TestClient:
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    return TestClient(app)


def _approve(client: TestClient, approval_request_id: str, user_id: str = "USR_HR_ADMIN") -> dict:
    response = client.post(
        f"/api/control-plane/approval-requests/{approval_request_id}/approve",
        headers={"X-User-Id": user_id},
        json={"notes": "approved"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_rehire_submit_approve_preserves_history_masks_timeline(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_sprint17_fixture(data_root)
    client = _client(monkeypatch, data_root)

    submit = client.post(
        "/api/workflows/rehire/submit",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "former_employee_id": "WKR00003",
            "rehire_date": "2026-02-01",
            "new_position": "POS00002",
            "new_manager": "WKR00002",
            "new_department": "DPT-2",
            "new_location": "SITE-1",
            "employment_type": "regular_full_time",
            "compensation_details": {"annual_salary": "90000", "currency": "USD", "pay_frequency": "biweekly"},
            "reason": "Return critical skills",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    assert submit.status_code == 200, submit.text
    approved = _approve(client, submit.json()["approval_request_id"])
    workers = _read_csv(data_root / "adp" / "adp_workers.csv")
    assignments = _read_csv(data_root / "adp" / "adp_worker_assignments.csv")
    positions = _read_csv(data_root / "adp" / "adp_positions.csv")
    status_history = _read_csv(data_root / "adp" / "adp_employment_status_history.csv")
    manager_timeline = client.get(
        f"/api/workflows/{submit.json()['workflow_id']}/timeline",
        headers={"X-User-Id": "USR_MANAGER"},
    )

    rehired = next(row for row in workers if row["worker_id"] == "WKR00003")
    assert approved["employee_workflow"]["state"] == "completed"
    assert rehired["current_status"] == "active"
    assert rehired["latest_rehire_date"] == "2026-02-01"
    assert any(row["worker_id"] == "WKR00003" and row["is_current"] == "true" for row in assignments)
    assert next(row for row in positions if row["position_id"] == "POS00002")["position_status"] == "filled"
    assert any(row["worker_id"] == "WKR00003" and row["employment_status"] == "terminated" for row in status_history)
    assert any(row["worker_id"] == "WKR00003" and row["status_reason"] == "rehire" for row in status_history)
    assert manager_timeline.status_code == 200
    assert "90000" not in str(manager_timeline.json())
    assert manager_timeline.json()["event_count"] >= 4


def test_rehire_blocks_active_employee_and_invalid_date_without_mutation(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_sprint17_fixture(data_root)
    service = _service(data_root)

    active = service.submit_rehire(
        RehireRequest(
            former_employee_id="WKR00001",
            rehire_date="2026-02-01",
            new_position="POS00002",
            new_manager="WKR00002",
            new_department="DPT-2",
            new_location="SITE-1",
            employment_type="regular_full_time",
            compensation_details={"annual_salary": "90000"},
            reason="Invalid",
            submitted_by="USR_HR_ADMIN",
        )
    )
    invalid_date = service.submit_rehire(
        RehireRequest(
            former_employee_id="WKR00003",
            rehire_date="2025-12-01",
            new_position="POS00002",
            new_manager="WKR00002",
            new_department="DPT-2",
            new_location="SITE-1",
            employment_type="regular_full_time",
            compensation_details={"annual_salary": "90000"},
            reason="Invalid",
            submitted_by="USR_HR_ADMIN",
        )
    )

    assert active["status"] == "blocked"
    assert "active employees cannot be rehired." in active["blocking_errors"]
    assert invalid_date["status"] == "blocked"
    assert "rehire_date must be after the prior termination date." in invalid_date["blocking_errors"]
    assert len(_read_csv(data_root / "adp" / "adp_worker_assignments.csv")) == 1


def test_rejected_rehire_does_not_reactivate_worker(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_sprint17_fixture(data_root)
    client = _client(monkeypatch, data_root)
    submit = client.post(
        "/api/workflows/rehire/submit",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "former_employee_id": "WKR00003",
            "rehire_date": "2026-02-01",
            "new_position": "POS00002",
            "new_manager": "WKR00002",
            "new_department": "DPT-2",
            "new_location": "SITE-1",
            "employment_type": "regular_full_time",
            "compensation_details": {"annual_salary": "90000"},
            "reason": "Return critical skills",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    reject = client.post(
        f"/api/control-plane/approval-requests/{submit.json()['approval_request_id']}/reject",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "not approved"},
    )
    worker = next(row for row in _read_csv(data_root / "adp" / "adp_workers.csv") if row["worker_id"] == "WKR00003")

    assert reject.status_code == 200
    assert reject.json()["employee_workflow"]["state"] == "rejected"
    assert worker["current_status"] == "terminated"


def test_leave_submit_approve_overlap_return_and_reject(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_sprint17_fixture(data_root)
    client = _client(monkeypatch, data_root)

    submit = client.post(
        "/api/workflows/leave-of-absence/submit",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "employee_id": "WKR00001",
            "leave_type": "medical",
            "start_date": "2026-03-01",
            "expected_return_date": "2026-04-01",
            "actual_return_date": "",
            "paid_or_unpaid": "paid",
            "documentation_required": True,
            "business_reason": "Medical leave",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    assert submit.status_code == 200, submit.text
    approved = _approve(client, submit.json()["approval_request_id"])
    overlap = client.post(
        "/api/workflows/leave-of-absence/submit",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "employee_id": "WKR00001",
            "leave_type": "family",
            "start_date": "2026-03-15",
            "expected_return_date": "2026-04-15",
            "paid_or_unpaid": "unpaid",
            "business_reason": "Family leave",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    return_response = client.post(
        "/api/workflows/leave-of-absence/return",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "leave_id": approved["employee_workflow"]["completion_payload"]["created_leave"]["leave_id"],
            "actual_return_date": "2026-03-28",
            "business_reason": "Returned early",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    reject_submit = client.post(
        "/api/workflows/leave-of-absence/submit",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={
            "employee_id": "WKR00001",
            "leave_type": "personal",
            "start_date": "2026-05-01",
            "expected_return_date": "2026-05-10",
            "paid_or_unpaid": "unpaid",
            "business_reason": "Personal leave",
            "submitted_by": "USR_HR_ADMIN",
        },
    )
    reject = client.post(
        f"/api/control-plane/approval-requests/{reject_submit.json()['approval_request_id']}/reject",
        headers={"X-User-Id": "USR_HR_ADMIN"},
        json={"notes": "capacity conflict"},
    )

    worker = next(row for row in _read_csv(data_root / "adp" / "adp_workers.csv") if row["worker_id"] == "WKR00001")
    leaves = _read_csv(data_root / "adp" / "employee_leave_periods.csv")
    assert approved["employee_workflow"]["state"] == "completed"
    assert overlap.status_code == 200
    assert overlap.json()["status"] == "blocked"
    assert "overlapping leave period already exists for this employee." in overlap.json()["blocking_errors"]
    assert return_response.status_code == 200
    assert return_response.json()["status"] == "completed"
    assert worker["current_status"] == "active"
    assert leaves[0]["status"] == "returned"
    assert reject.status_code == 200
    assert len(leaves) == 1


def test_leave_validation_and_permission_enforcement(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_sprint17_fixture(data_root)
    service = _service(data_root)
    invalid = service.submit_leave_of_absence(
        LeaveOfAbsenceRequest(
            employee_id="WKR00001",
            leave_type="bad",
            start_date="2026-04-10",
            expected_return_date="2026-04-01",
            paid_or_unpaid="maybe",
            business_reason="",
            submitted_by="USR_HR_ADMIN",
        )
    )
    client = _client(monkeypatch, data_root)
    forbidden = client.post(
        "/api/workflows/leave-of-absence/submit",
        headers={"X-User-Id": "USR_MANAGER"},
        json={
            "employee_id": "WKR00001",
            "leave_type": "medical",
            "start_date": "2026-03-01",
            "expected_return_date": "2026-04-01",
            "paid_or_unpaid": "paid",
            "business_reason": "Medical leave",
            "submitted_by": "USR_HR_ADMIN",
        },
    )

    assert invalid["status"] == "blocked"
    assert "leave_type is not valid." in invalid["blocking_errors"]
    assert "start_date must be before expected_return_date." in invalid["blocking_errors"]
    assert forbidden.status_code == 403


def test_schedule_builder_create_update_cancel_overlap_filters_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_sprint17_fixture(data_root)
    client = _client(monkeypatch, data_root)
    headers = {"X-User-Id": "USR_HR_ADMIN", "X-Confirm-Generation": "true"}

    create = client.post(
        "/api/schedules",
        headers=headers,
        json={
            "employee_id": "WKR00001",
            "date": "2026-06-15",
            "start_time": "09:00",
            "end_time": "17:00",
            "location": "SITE-1",
            "department": "DPT-1",
            "role_or_job": "JP-OLD",
            "status": "scheduled",
            "created_by": "USR_HR_ADMIN",
            "updated_by": "USR_HR_ADMIN",
        },
    )
    assert create.status_code == 200, create.text
    schedule_id = create.json()["schedule_id"]
    overlap = client.post(
        "/api/schedules",
        headers=headers,
        json={
            "employee_id": "WKR00001",
            "date": "2026-06-15",
            "start_time": "16:00",
            "end_time": "18:00",
            "location": "SITE-1",
            "department": "DPT-1",
            "role_or_job": "JP-OLD",
            "status": "scheduled",
            "created_by": "USR_HR_ADMIN",
        },
    )
    update = client.put(
        f"/api/schedules/{schedule_id}",
        headers=headers,
        json={
            "employee_id": "WKR00001",
            "date": "2026-06-15",
            "start_time": "08:00",
            "end_time": "16:00",
            "location": "SITE-1",
            "department": "DPT-1",
            "role_or_job": "JP-OLD",
            "status": "confirmed",
            "created_by": "USR_HR_ADMIN",
            "updated_by": "USR_HR_ADMIN",
        },
    )
    listed = client.get(
        "/api/schedules?start_date=2026-06-15&end_date=2026-06-15&employee_id=WKR00001",
        headers={"X-User-Id": "USR_HR_ADMIN"},
    )
    cancelled = client.post(
        f"/api/schedules/{schedule_id}/cancel",
        headers=headers,
        json={"updated_by": "USR_HR_ADMIN", "cancel_reason": "coverage changed"},
    )
    audit_types = [
        row["event_type"]
        for row in ControlPlaneService(ControlPlaneRepository(data_root)).list_audit_events(limit=20)["rows"]
    ]

    assert overlap.status_code == 200
    assert overlap.json()["status"] == "blocked"
    assert "employee already has an overlapping schedule block." in overlap.json()["blocking_errors"]
    assert update.status_code == 200
    assert update.json()["updated_schedule"]["status"] == "confirmed"
    assert listed.status_code == 200
    assert listed.json()["count"] == 1
    assert cancelled.status_code == 200
    assert cancelled.json()["updated_schedule"]["status"] == "cancelled"
    assert "SCHEDULE_BLOCK_CREATED" in audit_types
    assert "SCHEDULE_BLOCK_UPDATED" in audit_types
    assert "SCHEDULE_BLOCK_CANCELLED" in audit_types


def test_schedule_builder_blocks_bad_inputs_and_missing_permissions(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_sprint17_fixture(data_root)
    service = ScheduleBuilderService(WorkforceCsvRepository(data_root), ControlPlaneService(ControlPlaneRepository(data_root)))
    blocked = service.create_schedule_block(
        ScheduleBlockRequest(
            employee_id="WKR00003",
            date="bad-date",
            start_time="17:00",
            end_time="09:00",
            location="SITE-MISSING",
            department="DPT-MISSING",
            role_or_job="",
            status="bad",
        )
    )

    assert blocked["status"] == "blocked"
    assert "employee must be active." in blocked["blocking_errors"]
    assert "date must be an ISO date." in blocked["blocking_errors"]
    assert "start_time must be before end_time." in blocked["blocking_errors"]
