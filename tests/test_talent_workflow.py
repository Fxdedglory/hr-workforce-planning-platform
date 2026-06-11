from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    OnboardingTaskRequest,
    TalentCandidateRequest,
    TalentOfferRequest,
    TalentRequisitionRequest,
    TalentWorkflowService,
    WorkforceCsvRepository,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_talent_fixture(data_root: Path) -> None:
    adp_root = data_root / "adp"
    _write_csv(
        adp_root / "adp_workers.csv",
        [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Riley Nguyen",
                "current_status": "active",
                "hire_date": "2024-01-15",
            }
        ],
        ["worker_id", "employee_number", "worker_display_name", "current_status", "hire_date"],
    )
    _write_csv(
        adp_root / "adp_departments.csv",
        [
            {
                "department_id": "DPT0001",
                "department_name": "Manufacturing Operations",
                "site_id": "SITE-ALACHUA",
                "is_active": "true",
            }
        ],
        ["department_id", "department_name", "site_id", "is_active"],
    )
    _write_csv(
        adp_root / "adp_sites.csv",
        [
            {
                "site_id": "SITE-ALACHUA",
                "site_name": "Alachua",
                "country": "United States",
                "is_active": "true",
            }
        ],
        ["site_id", "site_name", "country", "is_active"],
    )
    _write_csv(
        adp_root / "adp_positions.csv",
        [
            {
                "position_id": "POS00001",
                "position_title": "Manufacturing Lead",
                "department_id": "DPT0001",
                "site_id": "SITE-ALACHUA",
                "position_status": "open",
            }
        ],
        ["position_id", "position_title", "department_id", "site_id", "position_status"],
    )


def _requisition_payload(**overrides) -> dict:
    payload = {
        "job_title": "Manufacturing Supervisor",
        "position_id": "POS00001",
        "department_id": "DPT0001",
        "hiring_manager_worker_id": "WKR00001",
        "recruiter_name": "Jordan Ellis",
        "employment_type": "Full-Time",
        "target_start_date": "2026-09-01",
        "number_of_openings": "1",
        "salary_min": "70000",
        "salary_max": "90000",
        "work_arrangement": "Hybrid",
        "site_id": "SITE-ALACHUA",
        "job_description": "Lead manufacturing operations.",
        "required_qualifications": "Five years of operations leadership.",
        "preferred_qualifications": "Lean certification.",
        "sourcing_channels": "LinkedIn|Internal",
        "priority": "High",
        "headcount_plan_reference": "",
        "justification": "Backfill approved headcount.",
        "status": "Open",
    }
    payload.update(overrides)
    return payload


def _candidate_payload(**overrides) -> dict:
    payload = {
        "requisition_id": "REQ000001",
        "first_name": "Avery",
        "last_name": "Cole",
        "email": "avery.cole@example.com",
        "phone": "555-0101",
        "source": "LinkedIn",
        "resume_ref": "resume-avery-cole.pdf",
        "linkedin_url": "https://linkedin.example/avery",
        "current_employer": "Northwind",
        "current_title": "Production Lead",
        "expected_salary": "82000",
        "candidate_stage": "Applied",
        "status": "Active",
        "notes": "Strong manufacturing background.",
    }
    payload.update(overrides)
    return payload


def _offer_payload(**overrides) -> dict:
    payload = {
        "candidate_id": "CAN000001",
        "requisition_id": "REQ000001",
        "offer_salary": "85000",
        "compensation_type": "Salary",
        "signing_bonus": "1000",
        "start_date": "2026-09-15",
        "offer_expiration_date": "2026-09-10",
        "benefits_start_date": "2026-10-01",
        "offer_letter_template": "standard-exempt",
        "custom_offer_message": "Welcome to Evergen.",
        "offer_status": "Extended",
    }
    payload.update(overrides)
    return payload


def _onboarding_payload(**overrides) -> dict:
    payload = {
        "candidate_id": "CAN000001",
        "offer_id": "OFF000001",
        "task_category": "IT Setup",
        "task_name": "Prepare laptop",
        "assignee_label": "IT Service Desk",
        "due_date": "2026-09-12",
        "task_status": "Open",
        "notes": "Standard hardware bundle.",
    }
    payload.update(overrides)
    return payload


def _seed_requisition(repository: WorkforceCsvRepository) -> None:
    service = TalentWorkflowService(repository)
    result = service.commit_requisition(TalentRequisitionRequest(**_requisition_payload()))
    assert result.status == "completed"


def _seed_candidate(
    repository: WorkforceCsvRepository,
    *,
    stage: str = "Interviewing",
    email: str = "avery.cole@example.com",
) -> None:
    _seed_requisition(repository)
    service = TalentWorkflowService(repository)
    result = service.commit_candidate(TalentCandidateRequest(**_candidate_payload(candidate_stage=stage, email=email)))
    assert result.status == "completed"
    if stage != "Interviewing":
        return
    rows = repository.read_rows("talent_candidates")
    rows[0]["candidate_stage"] = "Interviewing"
    repository.write_rows("talent_candidates", rows)


def _seed_offer(repository: WorkforceCsvRepository) -> None:
    _seed_candidate(repository, stage="Interviewing")
    service = TalentWorkflowService(repository)
    result = service.commit_offer(TalentOfferRequest(**_offer_payload()))
    assert result.status == "completed"


def test_requisition_preview_commit_and_audit(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_talent_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = TalentWorkflowService(repository)

    preview = service.preview_requisition(TalentRequisitionRequest(**_requisition_payload()))
    result = service.commit_requisition(TalentRequisitionRequest(**_requisition_payload()))

    assert preview.status == "ok"
    assert preview.metadata["requisition_id"] == "REQ000001"
    assert result.status == "completed"
    assert repository.read_rows("talent_requisitions")[0]["requisition_id"] == "REQ000001"
    audits = repository.read_workforce_operation_audits()
    assert audits[0]["metadata"]["audit_event_type"] == "REQUISITION_CREATED"


def test_requisition_preview_blocks_invalid_request(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_talent_fixture(data_root)
    service = TalentWorkflowService(WorkforceCsvRepository(data_root))

    preview = service.preview_requisition(
        TalentRequisitionRequest(
            **_requisition_payload(
                job_title="",
                department_id="DPT-MISSING",
                number_of_openings="0",
                salary_min="90000",
                salary_max="70000",
                justification="",
            )
        )
    )

    assert preview.status == "blocked"
    assert "job_title is required." in preview.metadata["blocking_errors"]
    assert "department_id DPT-MISSING was not found." in preview.metadata["blocking_errors"]
    assert "number_of_openings must be an integer greater than 0." in preview.metadata["blocking_errors"]
    assert "salary_min must be less than or equal to salary_max." in preview.metadata["blocking_errors"]


def test_requisition_routes_get_preview_commit_confirmation(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_talent_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    assert client.get("/api/talent/requisitions").json()["status"] == "missing"
    preview = client.post("/api/talent/requisitions/preview", json=_requisition_payload())
    missing_confirmation = client.post("/api/talent/requisitions/commit", json=_requisition_payload())
    commit = client.post(
        "/api/talent/requisitions/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_requisition_payload(),
    )

    assert preview.status_code == 200
    assert preview.json()["status"] == "ok"
    assert missing_confirmation.status_code == 409
    assert commit.status_code == 200
    assert commit.json()["status"] == "completed"
    assert commit.json()["created_requisition"]["requisition_id"] == "REQ000001"


def test_candidate_commit_advance_reject_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_talent_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    _seed_requisition(repository)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    preview = client.post("/api/talent/candidates/preview", json=_candidate_payload())
    commit = client.post(
        "/api/talent/candidates/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_candidate_payload(),
    )
    advance = client.post(
        "/api/talent/candidates/CAN000001/advance-stage",
        headers={"X-Confirm-Generation": "true"},
        json={"candidate_stage": "Screening", "notes": "Passed recruiter screen."},
    )
    reject = client.post(
        "/api/talent/candidates/CAN000001/reject",
        headers={"X-Confirm-Generation": "true"},
        json={"rejection_reason": "Role fit", "notify_candidate": True, "notes": "Reviewed by hiring team."},
    )

    assert preview.json()["status"] == "ok"
    assert commit.json()["created_candidate"]["candidate_id"] == "CAN000001"
    assert advance.json()["updated_candidate"]["candidate_stage"] == "Screening"
    assert reject.json()["updated_candidate"]["status"] == "Rejected"
    audit_types = [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()]
    assert "CANDIDATE_ADDED" in audit_types
    assert "CANDIDATE_STAGE_ADVANCED" in audit_types
    assert "CANDIDATE_REJECTED" in audit_types


def test_candidate_blocks_missing_requisition_and_duplicate_email(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_talent_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    _seed_requisition(repository)
    service = TalentWorkflowService(repository)

    missing = service.preview_candidate(TalentCandidateRequest(**_candidate_payload(requisition_id="REQ999999")))
    first = service.commit_candidate(TalentCandidateRequest(**_candidate_payload()))
    duplicate = service.preview_candidate(TalentCandidateRequest(**_candidate_payload()))

    assert missing.status == "blocked"
    assert "requisition_id REQ999999 was not found." in missing.metadata["blocking_errors"]
    assert first.status == "completed"
    assert duplicate.status == "blocked"
    assert "email must be unique per requisition among non-rejected candidates." in duplicate.metadata["blocking_errors"]


def test_offer_preview_commit_accept_decline_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_talent_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    _seed_candidate(repository, stage="Interviewing")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    preview = client.post("/api/talent/offers/preview", json=_offer_payload())
    commit = client.post(
        "/api/talent/offers/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_offer_payload(),
    )
    accept = client.post(
        "/api/talent/offers/OFF000001/accept",
        headers={"X-Confirm-Generation": "true"},
        json={"decision_notes": "Candidate accepted."},
    )

    service = TalentWorkflowService(repository)
    result = service.commit_candidate(
        TalentCandidateRequest(
            **_candidate_payload(
                email="morgan.lee@example.com",
                candidate_stage="Interviewing",
            )
        )
    )
    assert result.status == "completed"
    second_offer = client.post(
        "/api/talent/offers/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_offer_payload(candidate_id="CAN000002"),
    )
    decline = client.post(
        "/api/talent/offers/OFF000002/decline",
        headers={"X-Confirm-Generation": "true"},
        json={"decision_notes": "Candidate declined.", "close_candidate": False},
    )

    assert preview.json()["status"] == "ok"
    assert commit.json()["created_offer"]["offer_id"] == "OFF000001"
    assert accept.json()["updated_offer"]["offer_status"] == "Accepted"
    assert accept.json()["updated_candidate"]["status"] == "Hired"
    assert accept.json()["next_action"] == "start_staffing_workflow"
    assert second_offer.json()["created_offer"]["offer_id"] == "OFF000002"
    assert decline.json()["updated_offer"]["offer_status"] == "Declined"
    assert decline.json()["updated_candidate"]["candidate_stage"] == "Interviewing"
    audit_types = [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()]
    assert "OFFER_EXTENDED" in audit_types
    assert "OFFER_ACCEPTED" in audit_types
    assert "OFFER_DECLINED" in audit_types


def test_offer_blocks_invalid_candidate_stage_and_salary_warns(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_talent_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    _seed_candidate(repository, stage="Applied")
    service = TalentWorkflowService(repository)

    blocked = service.preview_offer(TalentOfferRequest(**_offer_payload()))
    rows = repository.read_rows("talent_candidates")
    rows[0]["candidate_stage"] = "Interviewing"
    repository.write_rows("talent_candidates", rows)
    warned = service.preview_offer(TalentOfferRequest(**_offer_payload(offer_salary="95000")))

    assert blocked.status == "blocked"
    assert "candidate stage should be Interviewing or Offer before extending an offer." in blocked.metadata["blocking_errors"]
    assert warned.status == "ok"
    assert "offer_salary is outside the requisition salary range." in warned.warnings


def test_onboarding_create_complete_reminder_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_talent_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    _seed_offer(repository)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    assert client.get("/api/talent/onboarding-tasks").json()["status"] == "missing"
    preview = client.post("/api/talent/onboarding-tasks/preview", json=_onboarding_payload())
    missing_confirmation = client.post("/api/talent/onboarding-tasks/commit", json=_onboarding_payload())
    commit = client.post(
        "/api/talent/onboarding-tasks/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_onboarding_payload(),
    )
    complete = client.post(
        "/api/talent/onboarding-tasks/OBT000001/complete",
        headers={"X-Confirm-Generation": "true"},
        json={"completion_notes": "Laptop issued."},
    )
    reminder = client.post(
        "/api/talent/onboarding-tasks/OBT000001/send-reminder",
        headers={"X-Confirm-Generation": "true"},
        json={"reminder_notes": "Reminder recorded for manager."},
    )

    assert preview.json()["status"] == "ok"
    assert missing_confirmation.status_code == 409
    assert commit.json()["created_onboarding_task"]["task_id"] == "OBT000001"
    assert complete.json()["updated_onboarding_task"]["task_status"] == "Completed"
    assert reminder.json()["status"] == "reminder_recorded"
    assert "not implemented yet" in reminder.json()["notification_note"]
    audit_types = [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()]
    assert "ONBOARDING_TASK_CREATED" in audit_types
    assert "ONBOARDING_TASK_COMPLETED" in audit_types
    assert "ONBOARDING_REMINDER_SENT" in audit_types


def test_onboarding_blocks_missing_reference(tmp_path: Path) -> None:
    service = TalentWorkflowService(WorkforceCsvRepository(tmp_path / "synthetic"))

    preview = service.preview_onboarding_task(
        OnboardingTaskRequest(**_onboarding_payload(candidate_id="", offer_id=""))
    )

    assert preview.status == "blocked"
    assert "one of worker_id, candidate_id, or offer_id is required." in preview.metadata["blocking_errors"]
