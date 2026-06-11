from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    CertificationRenewalRequest,
    EmployeeCertificationRequest,
    TrainingAssignmentRequest,
    TrainingCompletionRequest,
    TrainingCourseRequest,
    TrainingReminderRequest,
    TrainingWorkflowService,
    WorkforceCsvRepository,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_training_fixture(data_root: Path) -> None:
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
        adp_root / "adp_training_records.csv",
        [
            {
                "training_record_id": "TRNREC0000001",
                "worker_id": "WKR00001",
                "course_code": "TR-GMP",
                "course_name": "GMP Basics",
                "completion_date": "2026-01-01",
                "expiration_date": "2027-01-01",
                "training_status": "complete",
                "required_for_controlled_role": "true",
                "record_status": "active",
            }
        ],
        [
            "training_record_id",
            "worker_id",
            "course_code",
            "course_name",
            "completion_date",
            "expiration_date",
            "training_status",
            "required_for_controlled_role",
            "record_status",
        ],
    )
    _write_csv(
        adp_root / "adp_compliance_certifications.csv",
        [
            {
                "compliance_certification_id": "CRT0000001",
                "worker_id": "WKR00001",
                "certification_code": "GMP",
                "certification_name": "Controlled Manufacturing Certification",
                "issued_date": "2026-01-01",
                "expiration_date": "2027-01-01",
                "certification_status": "valid",
                "site_id": "SITE-001",
                "record_status": "active",
            }
        ],
        [
            "compliance_certification_id",
            "worker_id",
            "certification_code",
            "certification_name",
            "issued_date",
            "expiration_date",
            "certification_status",
            "site_id",
            "record_status",
        ],
    )


def _course_payload(**overrides) -> dict:
    payload = {
        "course_title": "Safety Orientation",
        "course_code": "SAFE-101",
        "course_type": "Safety",
        "delivery_method": "Online Self-Paced",
        "provider": "Evergen Learning",
        "duration_minutes": "60",
        "passing_score": "80",
        "required": True,
        "frequency": "Annual",
        "due_within_days": "30",
        "assign_to_scope": "",
        "course_content_url": "https://example.local/safety",
        "certificate_issued": True,
        "certificate_validity_months": "12",
        "expiration_reminder_lead_days": "30",
        "status": "Active",
    }
    payload.update(overrides)
    return payload


def _assignment_payload(**overrides) -> dict:
    payload = {
        "course_id": "TRC000001",
        "worker_ids": ["WKR00001"],
        "due_date": "2026-07-01",
        "assignment_notes": "Required for controlled role.",
        "assignment_status": "Assigned",
    }
    payload.update(overrides)
    return payload


def _certification_payload(**overrides) -> dict:
    payload = {
        "worker_id": "WKR00001",
        "certification_name": "Aseptic Manufacturing",
        "issuing_body": "Evergen Quality",
        "issue_date": "2026-06-01",
        "expiration_date": "2027-06-01",
        "certificate_number": "ASEP-001",
        "document_ref": "doc://asep-001",
        "status": "Active",
    }
    payload.update(overrides)
    return payload


def test_training_course_preview_commit_duplicate_assignment_generation_and_audit(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_training_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = TrainingWorkflowService(repository)

    preview = service.preview_course(TrainingCourseRequest(**_course_payload(assign_to_scope="All Active Workers")))
    committed = service.commit_course(TrainingCourseRequest(**_course_payload(assign_to_scope="All Active Workers")))
    duplicate = service.preview_course(TrainingCourseRequest(**_course_payload(assign_to_scope="")))

    assert preview.status == "ok"
    assert preview.metadata["assignment_count"] == 1
    assert committed.status == "completed"
    assert committed.metadata["course_id"] == "TRC000001"
    assert committed.metadata["assignment_count"] == 1
    assert repository.read_rows("training_courses")[0]["course_code"] == "SAFE-101"
    assert repository.read_rows("training_course_assignments")[0]["assignment_id"] == "TCA000001"
    assert duplicate.status == "blocked"
    assert "course_code must be unique among active or draft courses." in duplicate.metadata["blocking_errors"]
    audit_types = [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()]
    assert audit_types == ["COURSE_CREATED", "COURSE_ASSIGNMENTS_GENERATED"]


def test_training_course_validation_blocks_bad_request(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_training_fixture(data_root)
    service = TrainingWorkflowService(WorkforceCsvRepository(data_root))

    blocked = service.preview_course(
        TrainingCourseRequest(
            **_course_payload(
                course_title="",
                course_code="",
                course_type="Bad",
                delivery_method="Bad",
                duration_minutes="0",
                passing_score="150",
                required=True,
                due_within_days="",
                certificate_issued=True,
                certificate_validity_months="",
                expiration_reminder_lead_days="-1",
                status="Bad",
            )
        )
    )

    assert blocked.status == "blocked"
    assert "course_title is required." in blocked.metadata["blocking_errors"]
    assert "course_code is required." in blocked.metadata["blocking_errors"]
    assert "duration_minutes must be greater than 0." in blocked.metadata["blocking_errors"]
    assert not service.repository.table_path("training_courses").exists()


def test_training_assignment_preview_commit_and_duplicate_block(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_training_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = TrainingWorkflowService(repository)
    service.commit_course(TrainingCourseRequest(**_course_payload()))

    preview = service.preview_assignment(TrainingAssignmentRequest(**_assignment_payload()))
    committed = service.commit_assignment(TrainingAssignmentRequest(**_assignment_payload()))
    duplicate = service.preview_assignment(TrainingAssignmentRequest(**_assignment_payload()))
    invalid = service.preview_assignment(TrainingAssignmentRequest(**_assignment_payload(worker_ids=["WKR00002"], due_date="bad")))

    assert preview.status == "ok"
    assert preview.metadata["assignment_count"] == 1
    assert committed.status == "completed"
    assert committed.metadata["created_assignments"][0]["worker_id"] == "WKR00001"
    assert duplicate.status == "blocked"
    assert "duplicate active assignment exists for worker_id WKR00001, course_id, and due_date." in duplicate.metadata["blocking_errors"]
    assert invalid.status == "blocked"
    assert "worker_id WKR00002 must be active." in invalid.metadata["blocking_errors"]
    assert "due_date is required and must be an ISO date." in invalid.metadata["blocking_errors"]


def test_training_completion_and_reminder_events(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_training_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = TrainingWorkflowService(repository)
    service.commit_course(TrainingCourseRequest(**_course_payload()))
    service.commit_assignment(TrainingAssignmentRequest(**_assignment_payload()))

    invalid = service.complete_assignment("TCA000001", TrainingCompletionRequest(completion_date="", score="105"))
    completed = service.complete_assignment("TCA000001", TrainingCompletionRequest(completion_date="2026-06-15", score="92", certificate_ref="cert://1"))
    repeated = service.complete_assignment("TCA000001", TrainingCompletionRequest(completion_date="2026-06-16"))
    reminder = service.send_reminder("TCA000001", TrainingReminderRequest(reminder_message="Please complete training.", cc_manager=True, reminder_channel="Email"))

    assert invalid.status == "blocked"
    assert "completion_date is required and must be an ISO date." in invalid.metadata["blocking_errors"]
    assert "score must be 0-100 if provided." in invalid.metadata["blocking_errors"]
    assert completed.status == "completed"
    assert completed.metadata["updated_assignment"]["assignment_status"] == "Completed"
    assert repository.read_rows("adp_training_records")[-1]["training_record_id"] == "TRNREC0000002"
    assert repeated.status == "blocked"
    assert "assignment is already completed." in repeated.metadata["blocking_errors"]
    assert reminder.status == "reminder_recorded"
    assert reminder.metadata["created_reminder"]["delivery_status"] == "recorded_not_sent"
    audit_types = [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()]
    assert "COURSE_COMPLETED_MANUAL" in audit_types
    assert "COMPLIANCE_REMINDER_SENT" in audit_types


def test_training_certification_create_renew_and_validation(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_training_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = TrainingWorkflowService(repository)

    preview = service.preview_certification(EmployeeCertificationRequest(**_certification_payload()))
    committed = service.commit_certification(EmployeeCertificationRequest(**_certification_payload()))
    duplicate = service.preview_certification(EmployeeCertificationRequest(**_certification_payload()))
    invalid = service.preview_certification(EmployeeCertificationRequest(**_certification_payload(worker_id="WKR00002", expiration_date="2026-01-01", status="Bad")))
    renewed = service.renew_certification(
        "ECERT000001",
        CertificationRenewalRequest(issue_date="2027-05-01", expiration_date="2028-05-01", certificate_number="ASEP-002", document_ref="doc://asep-002"),
    )
    generated_renewal = service.renew_certification(
        "CRT0000001",
        CertificationRenewalRequest(issue_date="2027-01-02", expiration_date="2028-01-02", certificate_number="GMP-002"),
    )

    assert preview.status == "ok"
    assert committed.status == "completed"
    assert committed.metadata["certification_id"] == "ECERT000001"
    assert duplicate.status == "blocked"
    assert "duplicate active certification exists for worker/name/number." in duplicate.metadata["blocking_errors"]
    assert invalid.status == "blocked"
    assert "worker must be active." in invalid.metadata["blocking_errors"]
    assert "expiration_date must be after issue_date." in invalid.metadata["blocking_errors"]
    assert "status must be Active, Expiring, Expired, Renewed, or Revoked." in invalid.metadata["blocking_errors"]
    assert renewed.status == "completed"
    assert renewed.metadata["updated_certification"]["status"] == "Renewed"
    assert renewed.metadata["created_certification"]["linked_previous_certification_id"] == "ECERT000001"
    assert generated_renewal.status == "completed"
    assert "Generated source certification is read-only" in generated_renewal.warnings[0]
    audit_types = [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()]
    assert "CERTIFICATION_RECORDED" in audit_types
    assert audit_types.count("CERTIFICATION_RENEWED") == 2


def test_training_routes_and_missing_confirmation(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_training_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    assert client.get("/api/training/courses").status_code == 200
    assert client.get("/api/training/courses").json()["count"] == 1
    preview = client.post("/api/training/courses/preview", json=_course_payload(course_code="SAFE-201"))
    missing_confirmation = client.post("/api/training/courses/commit", json=_course_payload(course_code="SAFE-201"))
    committed = client.post("/api/training/courses/commit", headers={"X-Confirm-Generation": "true"}, json=_course_payload(course_code="SAFE-201"))
    assignment = client.post("/api/training/course-assignments/commit", headers={"X-Confirm-Generation": "true"}, json=_assignment_payload(course_id="TRC000001"))
    completion = client.post(
        "/api/training/course-assignments/TCA000001/complete",
        headers={"X-Confirm-Generation": "true"},
        json={"completion_date": "2026-06-15", "score": "90"},
    )
    reminder = client.post(
        "/api/training/course-assignments/TCA000001/send-reminder",
        headers={"X-Confirm-Generation": "true"},
        json={"reminder_message": "Reminder", "reminder_channel": "In-App"},
    )
    certification = client.post(
        "/api/training/certifications/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_certification_payload(),
    )
    renewal = client.post(
        "/api/training/certifications/ECERT000001/renew",
        headers={"X-Confirm-Generation": "true"},
        json={"issue_date": "2027-06-02", "expiration_date": "2028-06-02", "certificate_number": "ASEP-002"},
    )

    assert preview.status_code == 200
    assert preview.json()["status"] == "ok"
    assert missing_confirmation.status_code == 409
    assert committed.status_code == 200
    assert committed.json()["created_course"]["course_id"] == "TRC000001"
    assert assignment.status_code == 200
    assert assignment.json()["created_assignments"][0]["assignment_id"] == "TCA000001"
    assert completion.status_code == 200
    assert completion.json()["created_training_record"]["training_record_id"] == "TRNREC0000002"
    assert reminder.status_code == 200
    assert reminder.json()["status"] == "reminder_recorded"
    assert certification.status_code == 200
    assert renewal.status_code == 200
    assert client.get("/api/training/course-assignments").json()["count"] == 1
    assert client.get("/api/training/reminders").json()["count"] == 1
    assert client.get("/api/training/certifications").json()["count"] >= 2
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    audit_types = [row["metadata"]["audit_event_type"] for row in audit_payload["operations"]]
    assert "COURSE_CREATED" in audit_types
    assert "COURSE_ASSIGNED" in audit_types
    assert "COURSE_COMPLETED_MANUAL" in audit_types
    assert "COMPLIANCE_REMINDER_SENT" in audit_types
    assert "CERTIFICATION_RECORDED" in audit_types
    assert "CERTIFICATION_RENEWED" in audit_types
