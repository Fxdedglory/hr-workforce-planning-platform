from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_workforce_fixture(data_root: Path, *, missing_related: bool = False) -> None:
    adp_root = data_root / "adp"
    _write_csv(
        adp_root / "adp_workers.csv",
        [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Riley Nguyen",
                "worker_type": "employee",
                "employee_type": "regular_full_time",
                "hire_date": "2024-10-31",
                "current_status": "active",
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
    _write_csv(
        adp_root / "adp_positions.csv",
        [
            {
                "position_id": "POS00001",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "job_profile_id": "JP-MFG-OP1",
                "position_code": "P-00001",
                "position_title": "Manufacturing Operator I",
                "position_status": "filled",
                "planned_fte": "1.00",
                "standard_hours_per_week": "40.00",
                "opened_date": "",
            },
            {
                "position_id": "POS00002",
                "company_id": "CMP-US",
                "site_id": "SITE-MISSING" if missing_related else "SITE-ALACHUA",
                "department_id": "DPT-MISSING" if missing_related else "DPT0001",
                "job_profile_id": "JP-MISSING" if missing_related else "JP-MFG-OP1",
                "position_code": "P-00002",
                "position_title": "Manufacturing Operator I",
                "position_status": "open",
                "planned_fte": "1.00",
                "standard_hours_per_week": "40.00",
                "opened_date": "2026-06-01",
            },
        ],
        [
            "position_id",
            "company_id",
            "site_id",
            "department_id",
            "job_profile_id",
            "position_code",
            "position_title",
            "position_status",
            "planned_fte",
            "standard_hours_per_week",
            "opened_date",
        ],
    )
    _write_csv(
        adp_root / "adp_worker_assignments.csv",
        [
            {
                "assignment_id": "ASN000001",
                "worker_id": "WKR00001",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "position_id": "POS00001",
                "job_profile_id": "JP-MFG-OP1",
                "assignment_status": "active",
                "effective_start_date": "2024-10-31",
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
        adp_root / "adp_departments.csv",
        [
            {
                "department_id": "DPT0001",
                "department_code": "ALACHUA-MFG",
                "department_name": "Manufacturing Operations",
                "site_id": "SITE-ALACHUA",
                "primary_job_family_id": "JF-MFG",
                "cost_center": "CC-0001",
                "is_active": "true",
            },
            {
                "department_id": "DPT0002",
                "department_code": "ALACHUA-QUALITY",
                "department_name": "Quality",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "primary_job_family_id": "JF-MFG",
                "cost_center": "CC-0002",
                "is_active": "true",
            }
        ],
        [
            "department_id",
            "department_code",
            "department_name",
            "company_id",
            "site_id",
            "primary_job_family_id",
            "cost_center",
            "is_active",
        ],
    )
    _write_csv(
        adp_root / "adp_job_profiles.csv",
        [
            {
                "job_profile_id": "JP-MFG-OP1",
                "job_title": "Manufacturing Operator I",
                "job_family_id": "JF-MFG",
                "job_level": "L1",
                "pay_type": "hourly",
                "controlled_role_flag": "true",
            }
        ],
        ["job_profile_id", "job_title", "job_family_id", "job_level", "pay_type", "controlled_role_flag"],
    )
    _write_csv(
        adp_root / "adp_sites.csv",
        [
            {
                "site_id": "SITE-ALACHUA",
                "site_name": "Alachua",
                "city": "Alachua",
                "region": "Florida",
                "country": "United States",
                "timezone": "America/New_York",
                "currency": "USD",
                "site_type": "manufacturing",
                "is_active": "true",
            }
        ],
        ["site_id", "site_name", "city", "region", "country", "timezone", "currency", "site_type", "is_active"],
    )
    _write_csv(
        adp_root / "adp_managers.csv",
        [
            {
                "manager_relationship_id": "MGR000001",
                "worker_id": "WKR00001",
                "manager_worker_id": "WKR00001",
                "relationship_type": "primary",
                "effective_start_date": "2024-10-31",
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
        adp_root / "adp_transfer_events.csv",
        [],
        ["transfer_event_id", "worker_id", "event_date", "from_department_id", "to_department_id", "reason"],
    )
    _write_csv(
        adp_root / "adp_termination_events.csv",
        [],
        [
            "termination_event_id",
            "worker_id",
            "event_date",
            "last_day_worked",
            "termination_type",
            "termination_reason",
            "eligible_for_rehire",
        ],
    )
    _write_csv(
        adp_root / "adp_employment_status_history.csv",
        [],
        [
            "employment_status_history_id",
            "worker_id",
            "employment_status",
            "status_reason",
            "effective_start_date",
            "effective_end_date",
            "is_current",
        ],
    )
    _write_csv(
        adp_root / "adp_absence_requests.csv",
        [
            {
                "absence_request_id": "ABS000009",
                "worker_id": "WKR00001",
                "absence_type": "pto",
                "request_date": "2026-06-01",
                "absence_start_date": "2026-06-15",
                "absence_end_date": "2026-06-15",
                "hours_requested": "8.00",
                "approval_status": "pending",
                "source_system": "adp_like",
                "source_record_id": "ABS000009",
                "created_at": "2026-06-01T12:00:00Z",
                "updated_at": "2026-06-01T12:00:00Z",
                "source_created_at": "2026-06-01T12:00:00Z",
                "source_updated_at": "2026-06-01T12:00:00Z",
                "extracted_at": "2026-06-01T12:00:00Z",
                "ingestion_batch_id": "fixture",
                "extraction_batch_id": "fixture",
                "generated_at": "2026-06-01T12:00:00Z",
                "record_status": "active",
            }
        ],
        [
            "absence_request_id",
            "worker_id",
            "absence_type",
            "request_date",
            "absence_start_date",
            "absence_end_date",
            "hours_requested",
            "approval_status",
            "source_system",
            "source_record_id",
            "created_at",
            "updated_at",
            "source_created_at",
            "source_updated_at",
            "extracted_at",
            "ingestion_batch_id",
            "extraction_batch_id",
            "generated_at",
            "record_status",
        ],
    )
    _write_csv(
        adp_root / "adp_pto_balances.csv",
        [
            {
                "pto_balance_id": "PTO000009",
                "worker_id": "WKR00001",
                "balance_as_of_date": "2026-06-01",
                "pto_plan": "standard_pto",
                "hours_accrued_ytd": "80.00",
                "hours_used_ytd": "16.00",
                "hours_adjusted_ytd": "0.00",
                "ending_balance_hours": "64.00",
                "allow_negative_flag": "false",
                "source_system": "adp_like",
                "source_record_id": "PTO000009",
                "created_at": "2026-06-01T12:00:00Z",
                "updated_at": "2026-06-01T12:00:00Z",
                "source_created_at": "2026-06-01T12:00:00Z",
                "source_updated_at": "2026-06-01T12:00:00Z",
                "extracted_at": "2026-06-01T12:00:00Z",
                "ingestion_batch_id": "fixture",
                "extraction_batch_id": "fixture",
                "generated_at": "2026-06-01T12:00:00Z",
                "record_status": "active",
            }
        ],
        [
            "pto_balance_id",
            "worker_id",
            "balance_as_of_date",
            "pto_plan",
            "hours_accrued_ytd",
            "hours_used_ytd",
            "hours_adjusted_ytd",
            "ending_balance_hours",
            "allow_negative_flag",
            "source_system",
            "source_record_id",
            "created_at",
            "updated_at",
            "source_created_at",
            "source_updated_at",
            "extracted_at",
            "ingestion_batch_id",
            "extraction_batch_id",
            "generated_at",
            "record_status",
        ],
    )


def test_workforce_context_routes_return_read_only_payloads(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    workers_before = (data_root / "adp" / "adp_workers.csv").read_text(encoding="utf-8")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    lookups = client.get("/api/workforce/lookups")
    open_positions = client.get("/api/workforce/open-positions?limit=1")
    position_context = client.get("/api/workforce/positions/POS00002/context")
    worker_context = client.get("/api/workforce/workers/WKR00001/assignment-context")

    assert lookups.status_code == 200
    assert lookups.json()["counts"]["open_positions"] == 1
    assert open_positions.status_code == 200
    assert open_positions.json()["rows"][0]["position"]["position_id"] == "POS00002"
    assert open_positions.json()["rows"][0]["staffing_eligible"] is True
    assert position_context.status_code == 200
    assert position_context.json()["position"]["position_id"] == "POS00002"
    assert position_context.json()["staffing_eligible"] is True
    assert position_context.json()["warnings"] == []
    assert worker_context.status_code == 200
    assert worker_context.json()["worker"]["worker_id"] == "WKR00001"
    assert worker_context.json()["current_assignment"]["position_id"] == "POS00001"
    assert worker_context.json()["job_profile"]["job_profile_id"] == "JP-MFG-OP1"
    assert (data_root / "adp" / "adp_workers.csv").read_text(encoding="utf-8") == workers_before
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_workforce_context_routes_return_404_for_unknown_roots(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    missing_position = client.get("/api/workforce/positions/POS99999/context")
    missing_worker = client.get("/api/workforce/workers/WKR99999/assignment-context")

    assert missing_position.status_code == 404
    assert missing_position.json()["detail"] == "Position not found: POS99999"
    assert missing_worker.status_code == 404
    assert missing_worker.json()["detail"] == "Worker not found: WKR99999"


def test_workforce_context_routes_warn_on_missing_related_rows(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root, missing_related=True)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).get("/api/workforce/positions/POS00002/context")

    assert response.status_code == 200
    payload = response.json()
    assert payload["department"] is None
    assert payload["site"] is None
    assert payload["job_profile"] is None
    assert payload["staffing_eligible"] is True
    assert payload["warnings"] == [
        "Position references missing department.",
        "Position references missing site.",
        "Position references missing job profile.",
    ]


def test_position_staffing_preview_route_returns_successful_dry_run(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    adp_root = data_root / "adp"
    files_before = {
        path.name: path.read_text(encoding="utf-8")
        for path in [
            adp_root / "adp_workers.csv",
            adp_root / "adp_positions.csv",
            adp_root / "adp_worker_assignments.csv",
        ]
    }
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/position-staffing/preview",
        json={
            "position_id": "POS00002",
            "worker_display_name": "Avery Taylor",
            "employee_type": "regular_full_time",
            "worker_type": "employee",
            "home_country": "United States",
            "effective_date": "2026-06-15",
            "trigger": "human_admin",
            "source": "api",
            "request_id": "req-preview-1",
            "actor_label": "local reviewer",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["operation_type"] == "position_staffing"
    assert payload["can_commit"] is True
    assert payload["blocking_errors"] == []
    assert payload["proposed_worker"]["worker_id"] == "WKR00002"
    assert payload["proposed_worker"]["employee_number"] == "E100002"
    assert payload["proposed_assignment"]["assignment_id"] == "ASN000002"
    assert payload["proposed_assignment"]["position_id"] == "POS00002"
    assert payload["position_context"]["staffing_eligible"] is True
    assert [row["entity_id"] for row in payload["affected_entities"]] == ["POS00002", "WKR00002", "ASN000002"]
    assert payload["warnings"] == ["Controlled-role job profile may require training and compliance follow-up."]
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_position_staffing_preview_route_returns_blocked_payload(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/position-staffing/preview",
        json={
            "position_id": "POS00001",
            "worker_display_name": "",
            "employee_type": "regular_full_time",
            "worker_type": "",
            "home_country": "",
            "effective_date": "06/15/2026",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "blocked"
    assert payload["can_commit"] is False
    assert "Position status must be open; found filled." in payload["blocking_errors"]
    assert "Position already has a current assignment." in payload["blocking_errors"]
    assert "worker_display_name is required." in payload["blocking_errors"]
    assert "worker_type is required." in payload["blocking_errors"]
    assert "home_country is required." in payload["blocking_errors"]
    assert "effective_date must be an ISO date in YYYY-MM-DD format." in payload["blocking_errors"]


def test_position_staffing_preview_route_returns_404_for_unknown_position(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/position-staffing/preview",
        json={
            "position_id": "POS99999",
            "worker_display_name": "Avery Taylor",
            "employee_type": "regular_full_time",
            "worker_type": "employee",
            "home_country": "United States",
            "effective_date": "2026-06-15",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Position not found: POS99999"


def test_worker_transfer_preview_route_returns_successful_dry_run(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    adp_root = data_root / "adp"
    files_before = {path.name: path.read_text(encoding="utf-8") for path in adp_root.glob("*.csv")}
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/worker-transfer/preview",
        json={
            "worker_id": "WKR00001",
            "target_department_id": "DPT0002",
            "effective_date": "2026-07-01",
            "transfer_reason": "site staffing balance",
            "create_position": True,
            "trigger": "human_admin",
            "source": "api",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["operation_type"] == "worker_transfer"
    assert payload["can_commit"] is True
    assert payload["blocking_errors"] == []
    assert payload["proposed_current_assignment"]["effective_end_date"] == "2026-06-30"
    assert payload["proposed_current_position"]["position_status"] == "open"
    assert payload["proposed_position"]["position_id"] == "POS00003"
    assert payload["proposed_assignment"]["assignment_id"] == "ASN000002"
    assert payload["proposed_transfer_event"]["transfer_event_id"] == "TRN00001"
    assert [row["entity_id"] for row in payload["before_refs"]] == ["WKR00001", "ASN000001", "POS00001"]
    assert "TRN00001" in [row["entity_id"] for row in payload["after_refs"]]
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_worker_transfer_preview_route_returns_blocked_payload(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/worker-transfer/preview",
        json={
            "worker_id": "WKR00001",
            "target_department_id": "DPT0001",
            "effective_date": "07/01/2026",
            "transfer_reason": "",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "blocked"
    assert payload["can_commit"] is False
    assert "Target department must differ from current department." in payload["blocking_errors"]
    assert "transfer_reason is required." in payload["blocking_errors"]
    assert "effective_date must be an ISO date in YYYY-MM-DD format." in payload["blocking_errors"]
    assert "target_position_id is required unless create_position is true." in payload["blocking_errors"]


def test_worker_termination_preview_route_returns_successful_dry_run(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    adp_root = data_root / "adp"
    files_before = {path.name: path.read_text(encoding="utf-8") for path in adp_root.glob("*.csv")}
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/worker-termination/preview",
        json={
            "worker_id": "WKR00001",
            "effective_date": "2026-08-01",
            "last_day_worked": "2026-08-01",
            "termination_type": "voluntary",
            "termination_reason": "career_growth",
            "eligible_for_rehire": True,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["operation_type"] == "worker_termination"
    assert payload["can_commit"] is True
    assert payload["blocking_errors"] == []
    assert payload["warnings"] == ["Current manager relationship will be closed on commit."]
    assert payload["proposed_worker"]["current_status"] == "terminated"
    assert payload["proposed_assignment"]["assignment_status"] == "closed"
    assert payload["proposed_position"]["position_status"] == "open"
    assert payload["proposed_employment_status_history"]["employment_status_history_id"] == "ESH000001"
    assert payload["proposed_termination_event"]["termination_event_id"] == "TER00001"
    assert payload["proposed_manager_relationships"][0]["is_current"] == "false"
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_worker_termination_preview_route_returns_blocked_payload(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/worker-termination/preview",
        json={
            "worker_id": "WKR00001",
            "effective_date": "2024-01-01",
            "last_day_worked": "not-a-date",
            "termination_type": "",
            "termination_reason": "",
            "eligible_for_rehire": False,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "blocked"
    assert payload["can_commit"] is False
    assert "last_day_worked must be an ISO date in YYYY-MM-DD format." in payload["blocking_errors"]
    assert "termination_type is required." in payload["blocking_errors"]
    assert "termination_reason is required." in payload["blocking_errors"]
    assert "effective_date cannot be before worker hire_date." in payload["blocking_errors"]


def test_worker_lifecycle_preview_routes_return_404_for_unknown_worker(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    transfer = client.post(
        "/api/workforce/worker-transfer/preview",
        json={
            "worker_id": "WKR99999",
            "target_department_id": "DPT0002",
            "effective_date": "2026-07-01",
            "transfer_reason": "site staffing balance",
            "create_position": True,
        },
    )
    termination = client.post(
        "/api/workforce/worker-termination/preview",
        json={
            "worker_id": "WKR99999",
            "effective_date": "2026-08-01",
            "last_day_worked": "2026-08-01",
            "termination_type": "voluntary",
            "termination_reason": "career_growth",
            "eligible_for_rehire": True,
        },
    )

    assert transfer.status_code == 404
    assert transfer.json()["detail"] == "Worker not found: WKR99999"
    assert termination.status_code == 404
    assert termination.json()["detail"] == "Worker not found: WKR99999"
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_worker_lifecycle_commit_routes_require_confirmation_and_write_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    adp_root = data_root / "adp"
    files_before = {path.name: path.read_text(encoding="utf-8") for path in adp_root.glob("*.csv")}
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    transfer = client.post(
        "/api/workforce/worker-transfer/commit",
        json={
            "worker_id": "WKR00001",
            "target_department_id": "DPT0002",
            "effective_date": "2026-07-01",
            "transfer_reason": "site staffing balance",
            "create_position": True,
        },
    )
    termination = client.post(
        "/api/workforce/worker-termination/commit",
        json={
            "worker_id": "WKR00001",
            "effective_date": "2026-08-01",
            "last_day_worked": "2026-08-01",
            "termination_type": "voluntary",
            "termination_reason": "career_growth",
            "eligible_for_rehire": True,
        },
    )

    assert transfer.status_code == 409
    assert transfer.json()["detail"] == "Generation actions require header X-Confirm-Generation: true."
    assert termination.status_code == 409
    assert termination.json()["detail"] == "Generation actions require header X-Confirm-Generation: true."
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_worker_transfer_commit_route_writes_rows_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/worker-transfer/commit",
        headers={"X-Confirm-Generation": "true"},
        json={
            "worker_id": "WKR00001",
            "target_department_id": "DPT0002",
            "effective_date": "2026-07-01",
            "transfer_reason": "site staffing balance",
            "create_position": True,
            "request_id": "transfer-route-1",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["operation_type"] == "worker_transfer"
    assert payload["worker_id"] == "WKR00001"
    assert payload["assignment_id"] == "ASN000002"
    assert payload["position_id"] == "POS00003"
    assert payload["transfer_event_id"] == "TRN00001"
    assert payload["audit_metadata_ref"]["entity_id"] == payload["operation_id"]
    assignments = list(csv.DictReader((data_root / "adp" / "adp_worker_assignments.csv").open("r", encoding="utf-8", newline="")))
    positions = list(csv.DictReader((data_root / "adp" / "adp_positions.csv").open("r", encoding="utf-8", newline="")))
    transfer_events = list(csv.DictReader((data_root / "adp" / "adp_transfer_events.csv").open("r", encoding="utf-8", newline="")))
    old_assignment = next(row for row in assignments if row["assignment_id"] == "ASN000001")
    new_assignment = next(row for row in assignments if row["assignment_id"] == "ASN000002")
    new_position = next(row for row in positions if row["position_id"] == "POS00003")
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    generation_status = json.loads((data_root / "metadata" / "generation_status.json").read_text(encoding="utf-8"))
    assert old_assignment["is_current"] == "false"
    assert new_assignment["is_current"] == "true"
    assert new_assignment["department_id"] == "DPT0002"
    assert new_position["position_status"] == "filled"
    assert transfer_events[-1]["transfer_event_id"] == "TRN00001"
    assert audit_payload["operations"][0]["operation_type"] == "worker_transfer"
    assert generation_status["workflow"]["operation_type"] == "worker_transfer"


def test_worker_termination_commit_route_writes_rows_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/worker-termination/commit",
        headers={"X-Confirm-Generation": "true"},
        json={
            "worker_id": "WKR00001",
            "effective_date": "2026-08-01",
            "last_day_worked": "2026-08-01",
            "termination_type": "voluntary",
            "termination_reason": "career_growth",
            "eligible_for_rehire": True,
            "request_id": "termination-route-1",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["operation_type"] == "worker_termination"
    assert payload["worker_id"] == "WKR00001"
    assert payload["assignment_id"] == "ASN000001"
    assert payload["position_id"] == "POS00001"
    assert payload["termination_event_id"] == "TER00001"
    assert payload["employment_status_history_id"] == "ESH000001"
    assert payload["audit_metadata_ref"]["entity_id"] == payload["operation_id"]
    workers = list(csv.DictReader((data_root / "adp" / "adp_workers.csv").open("r", encoding="utf-8", newline="")))
    assignments = list(csv.DictReader((data_root / "adp" / "adp_worker_assignments.csv").open("r", encoding="utf-8", newline="")))
    positions = list(csv.DictReader((data_root / "adp" / "adp_positions.csv").open("r", encoding="utf-8", newline="")))
    managers = list(csv.DictReader((data_root / "adp" / "adp_managers.csv").open("r", encoding="utf-8", newline="")))
    status_history = list(csv.DictReader((data_root / "adp" / "adp_employment_status_history.csv").open("r", encoding="utf-8", newline="")))
    termination_events = list(csv.DictReader((data_root / "adp" / "adp_termination_events.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    generation_status = json.loads((data_root / "metadata" / "generation_status.json").read_text(encoding="utf-8"))
    assert workers[0]["current_status"] == "terminated"
    assert workers[0]["termination_date"] == "2026-08-01"
    assert assignments[0]["assignment_status"] == "closed"
    assert assignments[0]["is_current"] == "false"
    assert next(row for row in positions if row["position_id"] == "POS00001")["position_status"] == "open"
    assert managers[0]["is_current"] == "false"
    assert status_history[-1]["employment_status"] == "terminated"
    assert termination_events[-1]["termination_event_id"] == "TER00001"
    assert audit_payload["operations"][0]["operation_type"] == "worker_termination"
    assert generation_status["workflow"]["operation_type"] == "worker_termination"


def test_worker_lifecycle_commit_route_blocked_payload_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    adp_root = data_root / "adp"
    files_before = {path.name: path.read_text(encoding="utf-8") for path in adp_root.glob("*.csv")}
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/worker-transfer/commit",
        headers={"X-Confirm-Generation": "true"},
        json={
            "worker_id": "WKR00001",
            "target_department_id": "DPT0001",
            "effective_date": "07/01/2026",
            "transfer_reason": "",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "blocked"
    assert payload["audit_metadata_ref"] is None
    assert "Target department must differ from current department." in payload["blocking_errors"]
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_position_staffing_commit_route_requires_confirmation_and_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    adp_root = data_root / "adp"
    workers_before = (adp_root / "adp_workers.csv").read_text(encoding="utf-8")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/position-staffing/commit",
        json={
            "position_id": "POS00002",
            "worker_display_name": "Avery Taylor",
            "employee_type": "regular_full_time",
            "worker_type": "employee",
            "home_country": "United States",
            "effective_date": "2026-06-15",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Generation actions require header X-Confirm-Generation: true."
    assert (adp_root / "adp_workers.csv").read_text(encoding="utf-8") == workers_before
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_position_staffing_commit_route_writes_rows_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/position-staffing/commit",
        headers={"X-Confirm-Generation": "true"},
        json={
            "position_id": "POS00002",
            "worker_display_name": "Avery Taylor",
            "employee_type": "regular_full_time",
            "worker_type": "employee",
            "home_country": "United States",
            "effective_date": "2026-06-15",
            "request_id": "req-commit-1",
            "actor_label": "local reviewer",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["operation_type"] == "position_staffing"
    assert payload["worker_id"] == "WKR00002"
    assert payload["assignment_id"] == "ASN000002"
    assert payload["position_id"] == "POS00002"
    assert payload["validation_status"] == "not_run"
    assert payload["audit_metadata_ref"]["entity_id"] == payload["operation_id"]
    workers = list(csv.DictReader((data_root / "adp" / "adp_workers.csv").open("r", encoding="utf-8", newline="")))
    assignments = list(csv.DictReader((data_root / "adp" / "adp_worker_assignments.csv").open("r", encoding="utf-8", newline="")))
    positions = list(csv.DictReader((data_root / "adp" / "adp_positions.csv").open("r", encoding="utf-8", newline="")))
    audits_path = data_root / "metadata" / "workforce_operations.json"
    generation_status_path = data_root / "metadata" / "generation_status.json"
    assert workers[-1]["worker_id"] == "WKR00002"
    assert workers[-1]["current_status"] == "active"
    assert assignments[-1]["assignment_id"] == "ASN000002"
    assert assignments[-1]["worker_id"] == "WKR00002"
    assert assignments[-1]["position_id"] == "POS00002"
    assert next(row for row in positions if row["position_id"] == "POS00002")["position_status"] == "filled"
    assert audits_path.exists()
    assert generation_status_path.exists()


def test_position_staffing_commit_route_blocks_repeat_and_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)
    request_payload = {
        "position_id": "POS00002",
        "worker_display_name": "Avery Taylor",
        "employee_type": "regular_full_time",
        "worker_type": "employee",
        "home_country": "United States",
        "effective_date": "2026-06-15",
    }

    first = client.post(
        "/api/workforce/position-staffing/commit",
        headers={"X-Confirm-Generation": "true"},
        json=request_payload,
    )
    workers_after_first = (data_root / "adp" / "adp_workers.csv").read_text(encoding="utf-8")
    assignments_after_first = (data_root / "adp" / "adp_worker_assignments.csv").read_text(encoding="utf-8")
    second = client.post(
        "/api/workforce/position-staffing/commit",
        headers={"X-Confirm-Generation": "true"},
        json=request_payload,
    )

    assert first.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.status_code == 200
    assert second.json()["status"] == "blocked"
    assert "Position status must be open; found filled." in second.json()["blocking_errors"]
    assert (data_root / "adp" / "adp_workers.csv").read_text(encoding="utf-8") == workers_after_first
    assert (data_root / "adp" / "adp_worker_assignments.csv").read_text(encoding="utf-8") == assignments_after_first


def test_position_staffing_commit_route_returns_404_for_unknown_position(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/position-staffing/commit",
        headers={"X-Confirm-Generation": "true"},
        json={
            "position_id": "POS99999",
            "worker_display_name": "Avery Taylor",
            "employee_type": "regular_full_time",
            "worker_type": "employee",
            "home_country": "United States",
            "effective_date": "2026-06-15",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Position not found: POS99999"
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_pto_absence_request_route_requires_confirmation_and_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    adp_root = data_root / "adp"
    absence_before = (adp_root / "adp_absence_requests.csv").read_text(encoding="utf-8")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/pto-absence/request",
        json={
            "worker_id": "WKR00001",
            "absence_type": "pto",
            "absence_start_date": "2026-07-01",
            "absence_end_date": "2026-07-01",
            "hours_requested": "8",
            "reason_notes": "family trip",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Generation actions require header X-Confirm-Generation: true."
    assert (adp_root / "adp_absence_requests.csv").read_text(encoding="utf-8") == absence_before
    assert not (data_root / "metadata" / "workforce_operations.json").exists()


def test_pto_absence_request_route_writes_row_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/pto-absence/request",
        headers={"X-Confirm-Generation": "true"},
        json={
            "worker_id": "WKR00001",
            "absence_type": "pto",
            "absence_start_date": "2026-07-01",
            "absence_end_date": "2026-07-02",
            "hours_requested": "16",
            "reason_notes": "planned vacation",
            "request_date": "2026-06-20",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["operation_type"] == "pto_absence_request"
    assert payload["absence_request_id"] == "ABS000010"
    assert payload["pto_balance_updated"] is False
    absence_rows = list(csv.DictReader((data_root / "adp" / "adp_absence_requests.csv").open("r", encoding="utf-8", newline="")))
    balance_rows = list(csv.DictReader((data_root / "adp" / "adp_pto_balances.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert absence_rows[-1]["absence_request_id"] == "ABS000010"
    assert absence_rows[-1]["approval_status"] == "pending"
    assert balance_rows[0]["ending_balance_hours"] == "64.00"
    assert audit_payload["operations"][0]["operation_type"] == "pto_absence_request"
    assert audit_payload["operations"][0]["metadata"]["reason_notes"] == "planned vacation"


def test_pto_absence_decision_route_updates_status_balance_and_audit(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))

    response = TestClient(app).post(
        "/api/workforce/pto-absence/decision",
        headers={"X-Confirm-Generation": "true"},
        json={
            "absence_request_id": "ABS000009",
            "decision": "approved",
            "decision_date": "2026-06-05",
            "decision_notes": "approved by HR",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["operation_type"] == "pto_absence_decision"
    assert payload["pto_balance_updated"] is True
    absence_rows = list(csv.DictReader((data_root / "adp" / "adp_absence_requests.csv").open("r", encoding="utf-8", newline="")))
    balance_rows = list(csv.DictReader((data_root / "adp" / "adp_pto_balances.csv").open("r", encoding="utf-8", newline="")))
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert absence_rows[0]["approval_status"] == "approved"
    assert balance_rows[0]["hours_used_ytd"] == "24.00"
    assert balance_rows[0]["ending_balance_hours"] == "56.00"
    assert audit_payload["operations"][0]["operation_type"] == "pto_absence_decision"
    assert audit_payload["operations"][0]["metadata"]["decision_notes"] == "approved by HR"


def test_pto_absence_decision_route_blocks_repeat_and_writes_nothing(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_workforce_fixture(data_root)
    adp_root = data_root / "adp"
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    first = client.post(
        "/api/workforce/pto-absence/decision",
        headers={"X-Confirm-Generation": "true"},
        json={
            "absence_request_id": "ABS000009",
            "decision": "denied",
            "decision_date": "2026-06-05",
            "decision_notes": "coverage gap",
        },
    )
    absence_after_first = (adp_root / "adp_absence_requests.csv").read_text(encoding="utf-8")
    balance_after_first = (adp_root / "adp_pto_balances.csv").read_text(encoding="utf-8")
    audit_after_first = (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8")

    second = client.post(
        "/api/workforce/pto-absence/decision",
        headers={"X-Confirm-Generation": "true"},
        json={
            "absence_request_id": "ABS000009",
            "decision": "approved",
            "decision_date": "2026-06-06",
            "decision_notes": "try again",
        },
    )

    assert first.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.status_code == 200
    assert second.json()["status"] == "blocked"
    assert "Absence request status must be pending; found denied." in second.json()["blocking_errors"]
    assert (adp_root / "adp_absence_requests.csv").read_text(encoding="utf-8") == absence_after_first
    assert (adp_root / "adp_pto_balances.csv").read_text(encoding="utf-8") == balance_after_first
    assert (data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8") == audit_after_first
