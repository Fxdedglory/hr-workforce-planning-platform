from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    BenefitPlanRequest,
    BenefitsWorkflowService,
    EnrollmentPeriodRequest,
    WorkforceCsvRepository,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _benefit_plan_payload(**overrides: str | bool) -> dict[str, str | bool]:
    payload: dict[str, str | bool] = {
        "plan_name": "Evergreen Medical PPO",
        "plan_type": "Medical",
        "carrier_name": "Evergreen Health",
        "plan_year_start": "2026-01-01",
        "plan_year_end": "2026-12-31",
        "enrollment_type": "open_enrollment",
        "employee_monthly_premium_employee_only": "125.50",
        "employee_monthly_premium_family": "425.00",
        "employer_monthly_contribution_employee_only": "450.00",
        "employer_monthly_contribution_family": "980.00",
        "deduction_frequency": "biweekly",
        "pre_tax_eligible": True,
        "waiting_period": "30 days",
        "eligibility_groups": "All active employees",
        "status": "Active",
    }
    payload.update(overrides)
    return payload


def _request(**overrides: str | bool) -> BenefitPlanRequest:
    return BenefitPlanRequest(**_benefit_plan_payload(**overrides))


def _enrollment_period_payload(**overrides) -> dict:
    payload = {
        "enrollment_period_name": "2026 Open Enrollment",
        "plan_year": "2026",
        "enrollment_start_date": "2025-11-01",
        "enrollment_end_date": "2025-11-15",
        "coverage_effective_date": "2026-01-01",
        "eligible_plan_ids": ["BPL000001"],
        "eligible_employee_scope": "All active employees",
        "allow_waiver": True,
        "require_re_enrollment": True,
        "communication_date": "2025-10-01",
        "status": "Draft",
    }
    payload.update(overrides)
    return payload


def _enrollment_request(**overrides) -> EnrollmentPeriodRequest:
    return EnrollmentPeriodRequest(**_enrollment_period_payload(**overrides))


def _employee_enrollment_payload(**overrides) -> dict:
    payload = {
        "worker_id": "WKR00001",
        "enrollment_period_id": "ENR000001",
        "plan_id": "BPL000001",
        "coverage_tier": "Employee Only",
        "waiver_selected": False,
        "dependent_count": "0",
        "per_paycheck_cost": "62.75",
        "effective_date": "2026-01-01",
        "election_status": "Submitted",
        "notes": "employee elected medical coverage",
    }
    payload.update(overrides)
    return payload


def _life_event_payload(**overrides) -> dict:
    payload = {
        "worker_id": "WKR00001",
        "life_event_type": "Marriage",
        "event_date": "2026-01-15",
        "affected_plan_ids": ["BPL000001"],
        "supporting_document_ref": "",
        "notes": "reported marriage qualifying event",
        "verification_status": "Submitted",
        "special_enrollment_deadline": "2026-02-14",
    }
    payload.update(overrides)
    return payload


def _write_worker_fixture(data_root: Path, *, status: str = "active") -> None:
    _write_csv(
        data_root / "adp" / "adp_workers.csv",
        [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Riley Nguyen",
                "worker_type": "employee",
                "employee_type": "regular_full_time",
                "hire_date": "2024-10-31",
                "current_status": status,
                "home_country": "United States",
            }
        ],
        [
            "worker_id",
            "employee_number",
            "worker_display_name",
            "worker_type",
            "employee_type",
            "hire_date",
            "current_status",
            "home_country",
        ],
    )


def _write_benefit_plan_fixture(data_root: Path, *, plan_id: str = "BPL000001", status: str = "Active") -> None:
    _write_csv(
        data_root / "adp" / "benefit_plans.csv",
        [
            {
                "plan_id": plan_id,
                "plan_name": "Evergreen Medical PPO",
                "plan_type": "Medical",
                "carrier_name": "Evergreen Health",
                "plan_year_start": "2026-01-01",
                "plan_year_end": "2026-12-31",
                "enrollment_type": "open_enrollment",
                "employee_monthly_premium_employee_only": "125.50",
                "employee_monthly_premium_family": "425.00",
                "employer_monthly_contribution_employee_only": "450.00",
                "employer_monthly_contribution_family": "980.00",
                "deduction_frequency": "biweekly",
                "pre_tax_eligible": "true",
                "waiting_period": "30 days",
                "eligibility_groups": "All active employees",
                "status": status,
                "record_status": "active",
            }
        ],
        [
            "plan_id",
            "plan_name",
            "plan_type",
            "carrier_name",
            "plan_year_start",
            "plan_year_end",
            "enrollment_type",
            "employee_monthly_premium_employee_only",
            "employee_monthly_premium_family",
            "employer_monthly_contribution_employee_only",
            "employer_monthly_contribution_family",
            "deduction_frequency",
            "pre_tax_eligible",
            "waiting_period",
            "eligibility_groups",
            "status",
            "record_status",
        ],
    )


def _write_enrollment_period_fixture(
    data_root: Path,
    *,
    enrollment_period_id: str = "ENR000001",
    status: str = "Open",
    eligible_plan_ids: str = "BPL000001",
) -> None:
    _write_csv(
        data_root / "adp" / "enrollment_periods.csv",
        [
            {
                "enrollment_period_id": enrollment_period_id,
                "enrollment_period_name": "2026 Open Enrollment",
                "plan_year": "2026",
                "enrollment_start_date": "2025-11-01",
                "enrollment_end_date": "2025-11-15",
                "coverage_effective_date": "2026-01-01",
                "eligible_plan_ids": eligible_plan_ids,
                "eligible_employee_scope": "All active employees",
                "allow_waiver": "true",
                "require_re_enrollment": "true",
                "communication_date": "2025-10-01",
                "status": status,
                "record_status": "active",
            }
        ],
        [
            "enrollment_period_id",
            "enrollment_period_name",
            "plan_year",
            "enrollment_start_date",
            "enrollment_end_date",
            "coverage_effective_date",
            "eligible_plan_ids",
            "eligible_employee_scope",
            "allow_waiver",
            "require_re_enrollment",
            "communication_date",
            "status",
            "record_status",
        ],
    )


def _write_life_event_fixture(
    data_root: Path,
    *,
    event_id: str = "LFE000001",
    status: str = "Submitted",
    supporting_document_ref: str = "doc-123",
) -> None:
    _write_csv(
        data_root / "adp" / "benefit_life_events.csv",
        [
            {
                "event_id": event_id,
                "worker_id": "WKR00001",
                "life_event_type": "Marriage",
                "event_date": "2026-01-15",
                "affected_plan_ids": "BPL000001",
                "supporting_document_ref": supporting_document_ref,
                "notes": "reported marriage qualifying event",
                "verification_status": status,
                "special_enrollment_deadline": "2026-02-14",
                "decision_notes": "",
                "decision_date": "",
                "record_status": "active",
            }
        ],
        [
            "event_id",
            "worker_id",
            "life_event_type",
            "event_date",
            "affected_plan_ids",
            "supporting_document_ref",
            "notes",
            "verification_status",
            "special_enrollment_deadline",
            "decision_notes",
            "decision_date",
            "record_status",
        ],
    )


def test_benefit_plan_models_and_preview_instantiate(tmp_path: Path) -> None:
    service = BenefitsWorkflowService(WorkforceCsvRepository(tmp_path / "synthetic"))

    preview = service.preview_benefit_plan(_request())

    assert preview.status == "ok"
    assert preview.metadata["can_commit"] is True
    assert preview.metadata["plan_id"] == "BPL000001"
    assert preview.metadata["proposed_plan"]["plan_name"] == "Evergreen Medical PPO"
    assert preview.metadata["proposed_plan"]["status"] == "Active"


def test_benefit_plan_preview_blocks_invalid_request(tmp_path: Path) -> None:
    service = BenefitsWorkflowService(WorkforceCsvRepository(tmp_path / "synthetic"))

    preview = service.preview_benefit_plan(
        _request(
            plan_name="",
            plan_year_end="2025-12-31",
            employee_monthly_premium_employee_only="-1",
            status="Draft",
        )
    )

    assert preview.status == "blocked"
    assert "plan_name is required." in preview.metadata["blocking_errors"]
    assert "plan_year_end must be after plan_year_start." in preview.metadata["blocking_errors"]
    assert (
        "employee_monthly_premium_employee_only must be numeric and greater than or equal to 0."
        in preview.metadata["blocking_errors"]
    )
    assert "status must be Active, Inactive, or Pending." in preview.metadata["blocking_errors"]
    assert not service.repository.table_path("benefit_plans").exists()
    assert not service.repository.audit_path.exists()


def test_benefit_plan_commit_writes_plan_and_audit(tmp_path: Path) -> None:
    repository = WorkforceCsvRepository(tmp_path / "synthetic")
    service = BenefitsWorkflowService(repository)

    result = service.commit_benefit_plan(_request())

    rows = repository.read_rows("benefit_plans")
    audits = repository.read_workforce_operation_audits()
    assert result.status == "completed"
    assert result.metadata["plan_id"] == "BPL000001"
    assert rows[0]["plan_id"] == "BPL000001"
    assert rows[0]["plan_name"] == "Evergreen Medical PPO"
    assert rows[0]["pre_tax_eligible"] == "true"
    assert audits[0]["operation_type"] == "benefit_plan_created"
    assert audits[0]["metadata"]["audit_event_type"] == "BENEFIT_PLAN_CREATED"
    assert audits[0]["metadata"]["plan_id"] == "BPL000001"


def test_benefit_plan_duplicate_active_plan_is_blocked(tmp_path: Path) -> None:
    repository = WorkforceCsvRepository(tmp_path / "synthetic")
    service = BenefitsWorkflowService(repository)
    first = service.commit_benefit_plan(_request())
    plan_rows_after_first = repository.read_rows("benefit_plans")
    audits_after_first = repository.read_workforce_operation_audits()

    second = service.commit_benefit_plan(_request())

    assert first.status == "completed"
    assert second.status == "blocked"
    assert "Duplicate active benefit plan exists for plan_name, plan_type, and plan year." in second.metadata["blocking_errors"]
    assert repository.read_rows("benefit_plans") == plan_rows_after_first
    assert repository.read_workforce_operation_audits() == audits_after_first


def test_benefit_plans_route_lists_missing_table(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).get("/api/benefits/plans")

    assert response.status_code == 200
    assert response.json()["status"] == "missing"
    assert response.json()["rows"] == []


def test_benefit_plans_route_preview_success_and_blocked(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    success = client.post("/api/benefits/plans/preview", json=_benefit_plan_payload())
    blocked = client.post(
        "/api/benefits/plans/preview",
        json=_benefit_plan_payload(plan_year_end="2025-12-31"),
    )

    assert success.status_code == 200
    assert success.json()["status"] == "ok"
    assert success.json()["can_commit"] is True
    assert success.json()["plan_id"] == "BPL000001"
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "blocked"
    assert "plan_year_end must be after plan_year_start." in blocked.json()["blocking_errors"]
    assert not (data_root / "adp" / "benefit_plans.csv").exists()
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_benefit_plan_commit_route_requires_confirmation_and_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post("/api/benefits/plans/commit", json=_benefit_plan_payload())

    assert response.status_code == 409
    assert response.json()["detail"] == "Generation actions require header X-Confirm-Generation: true."
    assert not (data_root / "adp" / "benefit_plans.csv").exists()
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_benefit_plan_commit_route_writes_plan_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/plans/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_benefit_plan_payload(),
    )

    assert response.status_code == 200
    payload = response.json()
    plan_rows = list(csv.DictReader((data_root / "adp" / "benefit_plans.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert payload["status"] == "completed"
    assert payload["operation_type"] == "benefit_plan_created"
    assert payload["plan_id"] == "BPL000001"
    assert payload["audit_metadata_ref"]["entity_id"] == payload["operation_id"]
    assert plan_rows[0]["plan_id"] == "BPL000001"
    assert audit_payload["operations"][0]["operation_type"] == "benefit_plan_created"
    assert audit_payload["operations"][0]["metadata"]["audit_event_type"] == "BENEFIT_PLAN_CREATED"


def test_benefit_plan_commit_route_blocks_duplicate_active_plan(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    first = client.post(
        "/api/benefits/plans/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_benefit_plan_payload(),
    )
    plan_rows_after_first = (data_root / "adp" / "benefit_plans.csv").read_text(encoding="utf-8")
    audit_after_first = (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8")

    second = client.post(
        "/api/benefits/plans/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_benefit_plan_payload(),
    )

    assert first.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.status_code == 200
    assert second.json()["status"] == "blocked"
    assert "Duplicate active benefit plan exists for plan_name, plan_type, and plan year." in second.json()["blocking_errors"]
    assert (data_root / "adp" / "benefit_plans.csv").read_text(encoding="utf-8") == plan_rows_after_first
    assert (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8") == audit_after_first


def test_benefit_plans_route_reads_existing_rows(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_csv(
        data_root / "adp" / "benefit_plans.csv",
        [
            {
                "plan_id": "BPL000010",
                "plan_name": "Evergreen Dental",
                "plan_type": "Dental",
                "carrier_name": "Evergreen Health",
                "plan_year_start": "2026-01-01",
                "plan_year_end": "2026-12-31",
                "status": "Active",
            }
        ],
        ["plan_id", "plan_name", "plan_type", "carrier_name", "plan_year_start", "plan_year_end", "status"],
    )
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).get("/api/benefits/plans")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["count"] == 1
    assert response.json()["rows"][0]["plan_id"] == "BPL000010"


def test_enrollment_period_models_and_preview_instantiate(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root)
    service = BenefitsWorkflowService(WorkforceCsvRepository(data_root))

    preview = service.preview_enrollment_period(_enrollment_request())

    assert preview.status == "ok"
    assert preview.metadata["can_commit"] is True
    assert preview.metadata["enrollment_period_id"] == "ENR000001"
    assert preview.metadata["proposed_enrollment_period"]["eligible_plan_ids"] == "BPL000001"
    assert preview.metadata["eligible_plans"][0]["plan_id"] == "BPL000001"


def test_enrollment_period_preview_blocks_invalid_request(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root)
    service = BenefitsWorkflowService(WorkforceCsvRepository(data_root))

    preview = service.preview_enrollment_period(
        _enrollment_request(
            enrollment_period_name="",
            enrollment_end_date="2025-10-31",
            coverage_effective_date="2025-10-30",
            eligible_plan_ids=[],
            status="Pending",
        )
    )

    assert preview.status == "blocked"
    assert "enrollment_period_name is required." in preview.metadata["blocking_errors"]
    assert "enrollment_end_date must be after enrollment_start_date." in preview.metadata["blocking_errors"]
    assert "coverage_effective_date must be on or after enrollment_end_date." in preview.metadata["blocking_errors"]
    assert "at least one eligible plan is required." in preview.metadata["blocking_errors"]
    assert "status must be Draft, Open, Closed, or Finalized." in preview.metadata["blocking_errors"]
    assert not service.repository.table_path("enrollment_periods").exists()
    assert not service.repository.audit_path.exists()


def test_enrollment_period_preview_blocks_unknown_and_inactive_plans(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root, status="Inactive")
    service = BenefitsWorkflowService(WorkforceCsvRepository(data_root))

    preview = service.preview_enrollment_period(
        _enrollment_request(eligible_plan_ids=["BPL000001", "BPL999999"])
    )

    assert preview.status == "blocked"
    assert "eligible_plan_id BPL000001 is Inactive and cannot be used." in preview.metadata["blocking_errors"]
    assert "eligible_plan_id BPL999999 was not found." in preview.metadata["blocking_errors"]


def test_enrollment_period_commit_writes_row_and_audit(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = BenefitsWorkflowService(repository)

    result = service.commit_enrollment_period(_enrollment_request())

    rows = repository.read_rows("enrollment_periods")
    audits = repository.read_workforce_operation_audits()
    assert result.status == "completed"
    assert result.metadata["enrollment_period_id"] == "ENR000001"
    assert rows[0]["enrollment_period_id"] == "ENR000001"
    assert rows[0]["eligible_plan_ids"] == "BPL000001"
    assert rows[0]["allow_waiver"] == "true"
    assert audits[0]["operation_type"] == "enrollment_period_created"
    assert audits[0]["metadata"]["audit_event_type"] == "ENROLLMENT_PERIOD_CREATED"
    assert audits[0]["metadata"]["eligible_plan_ids"] == ["BPL000001"]


def test_enrollment_period_duplicate_name_year_is_blocked(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root)
    repository = WorkforceCsvRepository(data_root)
    service = BenefitsWorkflowService(repository)
    first = service.commit_enrollment_period(_enrollment_request())
    periods_after_first = repository.read_rows("enrollment_periods")
    audits_after_first = repository.read_workforce_operation_audits()

    second = service.commit_enrollment_period(_enrollment_request())

    assert first.status == "completed"
    assert second.status == "blocked"
    assert "Duplicate enrollment period exists for enrollment_period_name and plan_year." in second.metadata["blocking_errors"]
    assert repository.read_rows("enrollment_periods") == periods_after_first
    assert repository.read_workforce_operation_audits() == audits_after_first


def test_enrollment_periods_route_lists_missing_table(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).get("/api/benefits/enrollment-periods")

    assert response.status_code == 200
    assert response.json()["status"] == "missing"
    assert response.json()["rows"] == []


def test_enrollment_periods_route_preview_success_and_blocked(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    success = client.post("/api/benefits/enrollment-periods/preview", json=_enrollment_period_payload())
    blocked = client.post(
        "/api/benefits/enrollment-periods/preview",
        json=_enrollment_period_payload(eligible_plan_ids=["BPL999999"]),
    )

    assert success.status_code == 200
    assert success.json()["status"] == "ok"
    assert success.json()["can_commit"] is True
    assert success.json()["enrollment_period_id"] == "ENR000001"
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "blocked"
    assert "eligible_plan_id BPL999999 was not found." in blocked.json()["blocking_errors"]
    assert not (data_root / "adp" / "enrollment_periods.csv").exists()
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_enrollment_period_commit_route_requires_confirmation_and_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post("/api/benefits/enrollment-periods/commit", json=_enrollment_period_payload())

    assert response.status_code == 409
    assert response.json()["detail"] == "Generation actions require header X-Confirm-Generation: true."
    assert not (data_root / "adp" / "enrollment_periods.csv").exists()
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_enrollment_period_commit_route_writes_row_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/enrollment-periods/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_enrollment_period_payload(),
    )

    assert response.status_code == 200
    payload = response.json()
    period_rows = list(csv.DictReader((data_root / "adp" / "enrollment_periods.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert payload["status"] == "completed"
    assert payload["operation_type"] == "enrollment_period_created"
    assert payload["enrollment_period_id"] == "ENR000001"
    assert payload["audit_metadata_ref"]["entity_id"] == payload["operation_id"]
    assert period_rows[0]["enrollment_period_id"] == "ENR000001"
    assert audit_payload["operations"][0]["operation_type"] == "enrollment_period_created"
    assert audit_payload["operations"][0]["metadata"]["audit_event_type"] == "ENROLLMENT_PERIOD_CREATED"


def test_enrollment_period_commit_route_blocks_duplicate_name_year(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_benefit_plan_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    first = client.post(
        "/api/benefits/enrollment-periods/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_enrollment_period_payload(),
    )
    periods_after_first = (data_root / "adp" / "enrollment_periods.csv").read_text(encoding="utf-8")
    audit_after_first = (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8")

    second = client.post(
        "/api/benefits/enrollment-periods/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_enrollment_period_payload(),
    )

    assert first.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.status_code == 200
    assert second.json()["status"] == "blocked"
    assert "Duplicate enrollment period exists for enrollment_period_name and plan_year." in second.json()["blocking_errors"]
    assert (data_root / "adp" / "enrollment_periods.csv").read_text(encoding="utf-8") == periods_after_first
    assert (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8") == audit_after_first


def test_employee_enrollments_route_lists_missing_table(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).get("/api/benefits/employee-enrollments")

    assert response.status_code == 200
    assert response.json()["status"] == "missing"
    assert response.json()["rows"] == []


def test_employee_enrollment_route_preview_success_and_blocked(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    _write_enrollment_period_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    success = client.post("/api/benefits/employee-enrollments/preview", json=_employee_enrollment_payload())
    blocked = client.post(
        "/api/benefits/employee-enrollments/preview",
        json=_employee_enrollment_payload(
            plan_id="BPL999999",
            waiver_selected=True,
            coverage_tier="Family",
            dependent_count="-1",
        ),
    )

    assert success.status_code == 200
    assert success.json()["status"] == "ok"
    assert success.json()["can_commit"] is True
    assert success.json()["enrollment_id"] == "ELE000001"
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "blocked"
    assert "plan_id BPL999999 was not found." in blocked.json()["blocking_errors"]
    assert "coverage_tier must be Waived when waiver_selected is true." in blocked.json()["blocking_errors"]
    assert "dependent_count must be greater than or equal to 0." in blocked.json()["blocking_errors"]
    assert not (data_root / "adp" / "employee_enrollments.csv").exists()


def test_employee_enrollment_route_blocks_submitted_when_period_is_draft(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    _write_enrollment_period_fixture(data_root, status="Draft")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/employee-enrollments/preview",
        json=_employee_enrollment_payload(),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "blocked"
    assert "Submitted election requires Open enrollment period." in response.json()["blocking_errors"]


def test_employee_enrollment_commit_route_requires_confirmation_and_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    _write_enrollment_period_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/employee-enrollments/commit",
        json=_employee_enrollment_payload(),
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Generation actions require header X-Confirm-Generation: true."
    assert not (data_root / "adp" / "employee_enrollments.csv").exists()
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_employee_enrollment_commit_route_writes_row_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    _write_enrollment_period_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/employee-enrollments/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_employee_enrollment_payload(),
    )

    assert response.status_code == 200
    payload = response.json()
    rows = list(csv.DictReader((data_root / "adp" / "employee_enrollments.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert payload["status"] == "completed"
    assert payload["enrollment_id"] == "ELE000001"
    assert rows[0]["enrollment_id"] == "ELE000001"
    assert rows[0]["election_status"] == "Submitted"
    assert audit_payload["operations"][0]["metadata"]["audit_event_type"] == "ENROLLMENT_SUBMITTED"


def test_employee_enrollment_commit_route_blocks_duplicate(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    _write_enrollment_period_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    first = client.post(
        "/api/benefits/employee-enrollments/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_employee_enrollment_payload(),
    )
    rows_after_first = (data_root / "adp" / "employee_enrollments.csv").read_text(encoding="utf-8")
    audit_after_first = (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8")

    second = client.post(
        "/api/benefits/employee-enrollments/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_employee_enrollment_payload(),
    )

    assert first.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.status_code == 200
    assert second.json()["status"] == "blocked"
    assert "Duplicate active/submitted election exists for worker, enrollment period, and plan." in second.json()["blocking_errors"]
    assert (data_root / "adp" / "employee_enrollments.csv").read_text(encoding="utf-8") == rows_after_first
    assert (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8") == audit_after_first


def test_life_events_route_lists_missing_table(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).get("/api/benefits/life-events")

    assert response.status_code == 200
    assert response.json()["status"] == "missing"
    assert response.json()["rows"] == []


def test_life_event_route_preview_success_and_blocked(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    success = client.post("/api/benefits/life-events/preview", json=_life_event_payload())
    blocked = client.post(
        "/api/benefits/life-events/preview",
        json=_life_event_payload(
            life_event_type="Relocation",
            event_date="2999-01-01",
            affected_plan_ids=["BPL999999"],
            special_enrollment_deadline="2999-01-15",
        ),
    )

    assert success.status_code == 200
    assert success.json()["status"] == "ok"
    assert success.json()["can_commit"] is True
    assert success.json()["event_id"] == "LFE000001"
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "blocked"
    assert "life_event_type must be an allowed life event type." in blocked.json()["blocking_errors"]
    assert "event_date cannot be in the future." in blocked.json()["blocking_errors"]
    assert "affected_plan_id BPL999999 was not found." in blocked.json()["blocking_errors"]
    assert "special_enrollment_deadline should be event_date + 30 days." in blocked.json()["blocking_errors"]
    assert not (data_root / "adp" / "benefit_life_events.csv").exists()


def test_life_event_commit_route_requires_confirmation_and_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post("/api/benefits/life-events/commit", json=_life_event_payload())

    assert response.status_code == 409
    assert response.json()["detail"] == "Generation actions require header X-Confirm-Generation: true."
    assert not (data_root / "adp" / "benefit_life_events.csv").exists()
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_life_event_commit_route_writes_row_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/life-events/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_life_event_payload(),
    )

    assert response.status_code == 200
    payload = response.json()
    rows = list(csv.DictReader((data_root / "adp" / "benefit_life_events.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert payload["status"] == "completed"
    assert payload["event_id"] == "LFE000001"
    assert rows[0]["event_id"] == "LFE000001"
    assert rows[0]["verification_status"] == "Submitted"
    assert audit_payload["operations"][0]["metadata"]["audit_event_type"] == "LIFE_EVENT_REPORTED"


def test_life_event_commit_route_blocks_duplicate(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    first = client.post(
        "/api/benefits/life-events/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_life_event_payload(),
    )
    rows_after_first = (data_root / "adp" / "benefit_life_events.csv").read_text(encoding="utf-8")
    audit_after_first = (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8")

    second = client.post(
        "/api/benefits/life-events/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_life_event_payload(),
    )

    assert first.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.status_code == 200
    assert second.json()["status"] == "blocked"
    assert "Duplicate submitted life event exists for worker, type, and event_date." in second.json()["blocking_errors"]
    assert (data_root / "adp" / "benefit_life_events.csv").read_text(encoding="utf-8") == rows_after_first
    assert (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8") == audit_after_first


def test_life_event_approve_route_updates_status_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    _write_life_event_fixture(data_root, supporting_document_ref="doc-123")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/life-events/LFE000001/approve",
        headers={"X-Confirm-Generation": "true"},
        json={"decision_notes": "verified", "supporting_document_ref": ""},
    )

    assert response.status_code == 200
    payload = response.json()
    rows = list(csv.DictReader((data_root / "adp" / "benefit_life_events.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert payload["status"] == "completed"
    assert payload["audit_event_type"] == "LIFE_EVENT_APPROVED"
    assert rows[0]["verification_status"] == "Approved"
    assert rows[0]["decision_notes"] == "verified"
    assert audit_payload["operations"][0]["metadata"]["audit_event_type"] == "LIFE_EVENT_APPROVED"


def test_life_event_deny_route_updates_status_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    _write_life_event_fixture(data_root, supporting_document_ref="")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/life-events/LFE000001/deny",
        headers={"X-Confirm-Generation": "true"},
        json={"decision_notes": "missing documentation", "supporting_document_ref": ""},
    )

    assert response.status_code == 200
    payload = response.json()
    rows = list(csv.DictReader((data_root / "adp" / "benefit_life_events.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert payload["status"] == "completed"
    assert payload["audit_event_type"] == "LIFE_EVENT_DENIED"
    assert rows[0]["verification_status"] == "Denied"
    assert rows[0]["decision_notes"] == "missing documentation"
    assert audit_payload["operations"][0]["metadata"]["audit_event_type"] == "LIFE_EVENT_DENIED"


def test_life_event_approve_blocks_without_supporting_document(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_worker_fixture(data_root)
    _write_benefit_plan_fixture(data_root)
    _write_life_event_fixture(data_root, supporting_document_ref="")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/benefits/life-events/LFE000001/approve",
        headers={"X-Confirm-Generation": "true"},
        json={"decision_notes": "verified", "supporting_document_ref": ""},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "blocked"
    assert "approval requires supporting_document_ref." in response.json()["blocking_errors"]
    assert not (data_root / "metadata" / "workforce_operations.json").exists()
