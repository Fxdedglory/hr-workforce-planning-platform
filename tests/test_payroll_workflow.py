from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    PayrollAdjustmentRequest,
    PayrollRunActionRequest,
    PayrollRunRequest,
    PayrollWorkflowService,
    WorkforceCsvRepository,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_payroll_fixture(data_root: Path, *, include_existing_run: bool = True) -> None:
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
                "current_status": "active",
            },
            {
                "worker_id": "WKR00002",
                "employee_number": "E100002",
                "worker_display_name": "Inactive Worker",
                "worker_type": "employee",
                "employee_type": "regular_full_time",
                "current_status": "terminated",
            },
        ],
        ["worker_id", "employee_number", "worker_display_name", "worker_type", "employee_type", "current_status"],
    )
    _write_csv(
        adp_root / "adp_payroll_runs.csv",
        [
            {
                "payroll_run_id": "PAYRUN00001",
                "company_id": "CMP-US",
                "pay_group": "biweekly",
                "period_start_date": "2026-05-10",
                "period_end_date": "2026-05-23",
                "check_date": "2026-05-28",
                "run_status": "completed",
                "run_type": "regular",
                "record_status": "active",
            }
        ]
        if include_existing_run
        else [],
        [
            "payroll_run_id",
            "company_id",
            "pay_group",
            "period_start_date",
            "period_end_date",
            "check_date",
            "run_status",
            "run_type",
            "record_status",
        ],
    )
    _write_csv(
        adp_root / "adp_pay_statements.csv",
        [
            {
                "pay_statement_id": "PST00000001",
                "payroll_run_id": "PAYRUN00001",
                "worker_id": "WKR00001",
                "period_start_date": "2026-05-10",
                "period_end_date": "2026-05-23",
                "check_date": "2026-05-28",
                "gross_pay": "3200.00",
                "deduction_amount": "250.00",
                "tax_amount": "800.00",
                "net_pay": "2150.00",
                "regular_hours": "80.00",
                "overtime_hours": "0.00",
                "record_status": "active",
            }
        ],
        [
            "pay_statement_id",
            "payroll_run_id",
            "worker_id",
            "period_start_date",
            "period_end_date",
            "check_date",
            "gross_pay",
            "deduction_amount",
            "tax_amount",
            "net_pay",
            "regular_hours",
            "overtime_hours",
            "record_status",
        ],
    )


def _run_payload(**overrides) -> dict:
    payload = {
        "payroll_group": "biweekly",
        "pay_period_start": "2026-06-07",
        "pay_period_end": "2026-06-20",
        "pay_date": "2026-06-25",
        "include_salaried": True,
        "include_hourly": True,
        "off_cycle_run": False,
        "notes": "standard run",
        "status": "Draft",
    }
    payload.update(overrides)
    return payload


def _adjustment_payload(**overrides) -> dict:
    payload = {
        "worker_id": "WKR00001",
        "adjustment_type": "Bonus",
        "amount": "1250.00",
        "tax_treatment": "Taxable",
        "apply_to_run_id": "",
        "justification": "Retention bonus approved for payroll test.",
        "status": "Draft",
    }
    payload.update(overrides)
    return payload


def test_payroll_run_preview_commit_duplicate_and_audit(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_payroll_fixture(data_root, include_existing_run=False)
    repository = WorkforceCsvRepository(data_root)
    service = PayrollWorkflowService(repository)

    preview = service.preview_payroll_run(PayrollRunRequest(**_run_payload()))
    created = service.commit_payroll_run(PayrollRunRequest(**_run_payload()))
    duplicate = service.preview_payroll_run(PayrollRunRequest(**_run_payload()))

    assert preview.status == "ok"
    assert created.status == "completed"
    assert created.metadata["payroll_run_id"] == "PAYRUN00001"
    assert duplicate.status == "blocked"
    assert "duplicate non-voided payroll run exists for payroll_group and pay period." in duplicate.metadata["blocking_errors"]
    events = repository.read_rows("payroll_run_workflow_events")
    audits = repository.read_workforce_operation_audits()
    assert events[0]["event_type"] == "create"
    assert events[0]["run_status"] == "Draft"
    assert audits[0]["metadata"]["audit_event_type"] == "PAYROLL_RUN_CREATED"


def test_payroll_run_validation_blocks_bad_request_and_generated_duplicate(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_payroll_fixture(data_root, include_existing_run=True)
    service = PayrollWorkflowService(WorkforceCsvRepository(data_root))

    blocked = service.preview_payroll_run(
        PayrollRunRequest(
            **_run_payload(
                payroll_group="",
                pay_period_start="2026-05-10",
                pay_period_end="2026-05-23",
                pay_date="2026-05-20",
                include_salaried=False,
                include_hourly=False,
                status="Unknown",
            )
        )
    )

    assert blocked.status == "blocked"
    assert "payroll_group is required." in blocked.metadata["blocking_errors"]
    assert "pay_date must be on or after pay_period_end." in blocked.metadata["blocking_errors"]
    assert "at least one of include_salaried or include_hourly must be true." in blocked.metadata["blocking_errors"]
    assert not service.repository.table_path("payroll_run_workflow_events").exists()

    duplicate = service.preview_payroll_run(
        PayrollRunRequest(**_run_payload(pay_period_start="2026-05-10", pay_period_end="2026-05-23", pay_date="2026-05-28"))
    )
    assert "duplicate non-voided payroll run exists for payroll_group and pay period." in duplicate.metadata["blocking_errors"]


def test_payroll_run_lifecycle_transitions_and_invalid_transition(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_payroll_fixture(data_root, include_existing_run=False)
    repository = WorkforceCsvRepository(data_root)
    service = PayrollWorkflowService(repository)
    service.commit_payroll_run(PayrollRunRequest(**_run_payload()))

    invalid = service.process_payroll_run("PAYRUN00001", PayrollRunActionRequest(notes="too soon"))
    calculated = service.calculate_payroll_run("PAYRUN00001", PayrollRunActionRequest(notes="calculate"))
    submitted = service.submit_payroll_run("PAYRUN00001", PayrollRunActionRequest(notes="submit"))
    approved = service.approve_payroll_run("PAYRUN00001", PayrollRunActionRequest(notes="approve"))
    processed = service.process_payroll_run("PAYRUN00001", PayrollRunActionRequest(notes="process"))

    assert invalid.status == "blocked"
    assert calculated.status == "completed"
    assert calculated.metadata["updated_run"]["run_status"] == "Calculated"
    assert calculated.metadata["updated_run"]["estimated_employee_count"] == "1"
    assert submitted.metadata["updated_run"]["run_status"] == "Pending Approval"
    assert approved.metadata["updated_run"]["run_status"] == "Approved"
    assert processed.metadata["updated_run"]["run_status"] == "Processed"
    audit_types = [row["metadata"]["audit_event_type"] for row in repository.read_workforce_operation_audits()]
    assert audit_types == [
        "PAYROLL_RUN_CREATED",
        "PAYROLL_RUN_CALCULATED",
        "PAYROLL_SUBMITTED_FOR_APPROVAL",
        "PAYROLL_RUN_APPROVED",
        "PAYROLL_RUN_PROCESSED",
    ]


def test_payroll_run_reject_requires_reason_and_route_requires_confirmation(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_payroll_fixture(data_root, include_existing_run=False)
    repository = WorkforceCsvRepository(data_root)
    service = PayrollWorkflowService(repository)
    service.commit_payroll_run(PayrollRunRequest(**_run_payload()))
    service.calculate_payroll_run("PAYRUN00001", PayrollRunActionRequest())
    service.submit_payroll_run("PAYRUN00001", PayrollRunActionRequest())

    blocked = service.reject_payroll_run("PAYRUN00001", PayrollRunActionRequest())
    rejected = service.reject_payroll_run("PAYRUN00001", PayrollRunActionRequest(rejection_reason="manager rejected totals"))

    assert blocked.status == "blocked"
    assert "rejection_reason is required." in blocked.metadata["blocking_errors"]
    assert rejected.status == "completed"
    assert rejected.metadata["updated_run"]["run_status"] == "Rejected"

    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    response = TestClient(app).post("/api/payroll/runs/commit", json=_run_payload(pay_period_start="2026-07-01", pay_period_end="2026-07-14", pay_date="2026-07-17"))
    assert response.status_code == 409


def test_payroll_routes_list_create_and_calculate(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_payroll_fixture(data_root, include_existing_run=False)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    assert client.get("/api/payroll/runs").json()["count"] == 0
    preview = client.post("/api/payroll/runs/preview", json=_run_payload())
    created = client.post("/api/payroll/runs/commit", headers={"X-Confirm-Generation": "true"}, json=_run_payload())
    calculated = client.post(
        "/api/payroll/runs/PAYRUN00001/calculate",
        headers={"X-Confirm-Generation": "true"},
        json={"notes": "calculate"},
    )

    assert preview.status_code == 200
    assert preview.json()["status"] == "ok"
    assert created.status_code == 200
    assert created.json()["created_run"]["payroll_run_id"] == "PAYRUN00001"
    assert calculated.status_code == 200
    assert calculated.json()["updated_run"]["run_status"] == "Calculated"
    assert client.get("/api/payroll/runs").json()["rows"][0]["run_status"] == "Calculated"


def test_payroll_adjustment_preview_commit_validation_and_route(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_payroll_fixture(data_root, include_existing_run=False)
    repository = WorkforceCsvRepository(data_root)
    service = PayrollWorkflowService(repository)

    valid = service.preview_adjustment(PayrollAdjustmentRequest(**_adjustment_payload()))
    invalid = service.preview_adjustment(
        PayrollAdjustmentRequest(
            **_adjustment_payload(worker_id="WKR00002", amount="-10", adjustment_type="Bonus", tax_treatment="Bad", justification="")
        )
    )
    committed = service.commit_adjustment(PayrollAdjustmentRequest(**_adjustment_payload(amount="6000")))

    assert valid.status == "ok"
    assert invalid.status == "blocked"
    assert "worker must be active." in invalid.metadata["blocking_errors"]
    assert "negative amount is only allowed for Correction, Deduction Correction, Tax Correction, or Reversal adjustments." in invalid.metadata["blocking_errors"]
    assert "tax_treatment must be Taxable, Pre-Tax, Post-Tax, or Non-Taxable." in invalid.metadata["blocking_errors"]
    assert "justification is required." in invalid.metadata["blocking_errors"]
    assert committed.status == "completed"
    assert "Adjustment amount exceeds 5000; approval should be recorded before payroll processing." in committed.warnings
    assert repository.read_rows("payroll_adjustments")[0]["adjustment_id"] == "PAD000001"
    assert repository.read_workforce_operation_audits()[0]["metadata"]["audit_event_type"] == "PAYROLL_ADJUSTMENT_CREATED"

    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)
    assert client.get("/api/payroll/adjustments").json()["count"] == 1
    route_preview = client.post("/api/payroll/adjustments/preview", json=_adjustment_payload(amount="100"))
    assert route_preview.status_code == 200
    assert route_preview.json()["status"] == "ok"
    missing_confirmation = client.post("/api/payroll/adjustments/commit", json=_adjustment_payload(amount="100"))
    assert missing_confirmation.status_code == 409
    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    assert len(audit_payload["operations"]) == 1
