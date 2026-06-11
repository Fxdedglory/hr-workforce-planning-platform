from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    OvertimeDecisionRequest,
    OvertimeRequestRequest,
    ScheduleAssignmentRequest,
    TimeWorkflowService,
    TimecardDecisionRequest,
    TimecardOverrideRequest,
    TimecardSubmitRequest,
    WorkforceCsvRepository,
    WorkScheduleRequest,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_time_fixture(data_root: Path, *, timecard_status: str = "open") -> None:
    adp_root = data_root / "adp"
    _write_csv(
        adp_root / "adp_workers.csv",
        [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Riley Nguyen",
                "current_status": "active",
            },
            {
                "worker_id": "WKR00002",
                "employee_number": "E100002",
                "worker_display_name": "Inactive Worker",
                "current_status": "terminated",
            },
        ],
        ["worker_id", "employee_number", "worker_display_name", "current_status"],
    )
    _write_csv(
        adp_root / "adp_timecards.csv",
        [
            {
                "timecard_id": "TCD00000001",
                "worker_id": "WKR00001",
                "payroll_run_id": "PAYRUN00001",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "period_start_date": "2026-05-10",
                "period_end_date": "2026-05-23",
                "total_hours": "80.00",
                "regular_hours": "80.00",
                "overtime_hours": "0.00",
                "approval_status": timecard_status,
                "correction_flag": "false",
                "record_status": "active",
            }
        ],
        [
            "timecard_id",
            "worker_id",
            "payroll_run_id",
            "site_id",
            "department_id",
            "period_start_date",
            "period_end_date",
            "total_hours",
            "regular_hours",
            "overtime_hours",
            "approval_status",
            "correction_flag",
            "record_status",
        ],
    )
    _write_csv(
        adp_root / "adp_timecard_lines.csv",
        [
            {
                "timecard_line_id": "TCL000000001",
                "timecard_id": "TCD00000001",
                "worker_id": "WKR00001",
                "work_date": "2026-05-11",
                "pay_code": "REG",
                "hours": "8.00",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
            }
        ],
        ["timecard_line_id", "timecard_id", "worker_id", "work_date", "pay_code", "hours", "site_id", "department_id"],
    )


def _overtime_payload(**overrides) -> dict:
    payload = {
        "worker_id": "WKR00001",
        "request_date": "2026-05-24",
        "estimated_overtime_hours": "6",
        "business_justification": "Validated manufacturing coverage need.",
        "project_code": "MFG-QA",
        "status": "Submitted",
    }
    payload.update(overrides)
    return payload


def _schedule_payload(**overrides) -> dict:
    payload = {
        "schedule_name": "QA Day Shift",
        "schedule_type": "Fixed",
        "days_per_week": "5",
        "hours_per_day": "8",
        "break_rule": "30 minute meal break",
        "eligibility_group": "Manufacturing",
        "status": "Active",
    }
    payload.update(overrides)
    return payload


def test_timecard_submit_approve_reject_and_audit(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_time_fixture(data_root, timecard_status="open")
    repository = WorkforceCsvRepository(data_root)
    service = TimeWorkflowService(repository)

    submit = service.submit_timecard("TCD00000001", TimecardSubmitRequest(submission_notes="Ready for review."))
    approve = service.decide_timecard(
        "TCD00000001",
        TimecardDecisionRequest(decision_date="2026-05-24", approval_notes="Looks clean."),
        decision="approve",
    )
    rejected_again = service.decide_timecard(
        "TCD00000001",
        TimecardDecisionRequest(decision_date="2026-05-24", rejection_reason="Too late."),
        decision="reject",
    )

    assert submit.status == "completed"
    assert approve.status == "completed"
    assert rejected_again.status == "blocked"
    assert repository.read_rows("adp_timecards")[0]["approval_status"] == "approved"
    events = repository.read_rows("timecard_approval_events")
    assert [row["event_type"] for row in events] == ["submit", "approve"]
    audits = repository.read_workforce_operation_audits()
    assert [row["metadata"]["audit_event_type"] for row in audits] == ["TIMECARD_SUBMITTED", "TIMECARD_APPROVED"]


def test_timecard_route_missing_confirmation_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_time_fixture(data_root, timecard_status="open")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    assert client.get("/api/time/timecards").json()["count"] == 1
    response = client.post("/api/time/timecards/TCD00000001/submit", json={"submission_notes": "ready"})

    assert response.status_code == 409
    assert WorkforceCsvRepository(data_root).read_rows("timecard_approval_events") == []
    assert WorkforceCsvRepository(data_root).read_rows("adp_timecards")[0]["approval_status"] == "open"


def test_reject_requires_reason_and_override_records_event_only(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_time_fixture(data_root, timecard_status="submitted")
    repository = WorkforceCsvRepository(data_root)
    service = TimeWorkflowService(repository)

    blocked = service.decide_timecard(
        "TCD00000001",
        TimecardDecisionRequest(decision_date="2026-05-24", rejection_reason=""),
        decision="reject",
    )
    override = service.override_timecard(
        "TCD00000001",
        TimecardOverrideRequest(
            override_date="2026-05-11",
            override_hours="7.5",
            override_reason="Badge reader correction.",
            cost_center="MFG",
            project_code="QA",
        ),
    )

    assert blocked.status == "blocked"
    assert override.status == "completed"
    assert override.metadata["timecard_update_status"] == "event_only"
    assert repository.read_rows("timecard_approval_events")[0]["event_type"] == "admin_override"
    assert repository.read_rows("adp_timecards")[0]["total_hours"] == "80.00"
    assert repository.read_workforce_operation_audits()[0]["metadata"]["audit_event_type"] == "TIMECARD_ADMIN_OVERRIDE"


def test_overtime_create_approve_deny_duplicate_and_routes(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_time_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = TimeWorkflowService(repository)

    preview = service.preview_overtime_request(OvertimeRequestRequest(**_overtime_payload()))
    created = service.commit_overtime_request(OvertimeRequestRequest(**_overtime_payload()))
    duplicate = service.preview_overtime_request(OvertimeRequestRequest(**_overtime_payload()))
    approved = service.decide_overtime_request(
        "OTR000001",
        OvertimeDecisionRequest(decision_date="2026-05-25", decision_notes="Approved for coverage."),
        decision="approve",
    )
    denied_after_approve = service.decide_overtime_request(
        "OTR000001",
        OvertimeDecisionRequest(decision_date="2026-05-26", decision_notes="Denied."),
        decision="deny",
    )

    assert preview.status == "ok"
    assert created.status == "completed"
    assert duplicate.status == "blocked"
    assert approved.status == "completed"
    assert denied_after_approve.status == "blocked"
    assert repository.read_rows("overtime_requests")[0]["status"] == "Approved"
    assert [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()] == [
        "OVERTIME_REQUESTED",
        "OVERTIME_APPROVED",
    ]

    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)
    assert client.get("/api/time/overtime-requests").json()["count"] == 1
    route_preview = client.post("/api/time/overtime-requests/preview", json=_overtime_payload(request_date="2026-05-27"))
    assert route_preview.status_code == 200
    assert route_preview.json()["status"] == "ok"


def test_schedule_create_assign_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_time_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = TimeWorkflowService(repository)

    preview = service.preview_work_schedule(WorkScheduleRequest(**_schedule_payload()))
    created = service.commit_work_schedule(WorkScheduleRequest(**_schedule_payload()))
    assigned = service.commit_schedule_assignment(
        ScheduleAssignmentRequest(schedule_id="WSC000001", worker_id="WKR00001", effective_date="2026-05-26")
    )
    duplicate = service.commit_schedule_assignment(
        ScheduleAssignmentRequest(schedule_id="WSC000001", worker_id="WKR00001", effective_date="2026-05-27")
    )

    assert preview.status == "ok"
    assert created.status == "completed"
    assert assigned.status == "completed"
    assert duplicate.status == "blocked"
    assert repository.read_rows("work_schedules")[0]["schedule_id"] == "WSC000001"
    assert repository.read_rows("schedule_assignments")[0]["schedule_assignment_id"] == "SCA000001"
    assert [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()] == [
        "SCHEDULE_CREATED",
        "SCHEDULE_ASSIGNED",
    ]

    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)
    assert client.get("/api/time/work-schedules").json()["count"] == 1
    assert client.get("/api/time/schedule-assignments").json()["count"] == 1


def test_time_validation_blocks_bad_inputs(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_time_fixture(data_root)
    service = TimeWorkflowService(WorkforceCsvRepository(data_root))

    overtime = service.preview_overtime_request(
        OvertimeRequestRequest(**_overtime_payload(worker_id="WKR00002", estimated_overtime_hours="18", business_justification=""))
    )
    schedule = service.preview_work_schedule(
        WorkScheduleRequest(**_schedule_payload(schedule_name="", days_per_week="9", hours_per_day="25", schedule_type="unknown"))
    )
    assignment = service.commit_schedule_assignment(
        ScheduleAssignmentRequest(schedule_id="WSC-MISSING", worker_id="WKR-MISSING", effective_date="bad-date")
    )

    assert overtime.status == "blocked"
    assert "worker must be active." in overtime.metadata["blocking_errors"]
    assert "estimated_overtime_hours must be > 0 and <= 16." in overtime.metadata["blocking_errors"]
    assert schedule.status == "blocked"
    assert "schedule_name is required." in schedule.metadata["blocking_errors"]
    assert assignment.status == "blocked"
    assert "effective_date must be an ISO date." in assignment.metadata["blocking_errors"]
