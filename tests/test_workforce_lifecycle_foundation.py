from __future__ import annotations

import csv
from pathlib import Path

from app.backend.services import (
    AffectedEntityRef,
    PtoAbsenceDecisionRequest,
    PtoAbsenceRequest,
    PtoAbsenceResult,
    WorkforceCsvRepository,
    WorkforceOperationAudit,
    WorkforceWorkflowService,
    WorkerTerminationPreview,
    WorkerTerminationRequest,
    WorkerTerminationResult,
    WorkerTransferPreview,
    WorkerTransferRequest,
    WorkerTransferResult,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _fixture_repository(tmp_path: Path) -> WorkforceCsvRepository:
    data_root = tmp_path / "synthetic"
    adp_root = data_root / "adp"
    _write_csv(
        adp_root / "adp_workers.csv",
        [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Riley Nguyen",
                "hire_date": "2025-01-15",
                "current_status": "active",
            }
        ],
        ["worker_id", "employee_number", "worker_display_name", "hire_date", "current_status"],
    )
    _write_csv(
        adp_root / "adp_positions.csv",
        [
            {
                "position_id": "POS00009",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "job_profile_id": "JP-MFG-OP1",
                "position_status": "filled",
            }
        ],
        ["position_id", "company_id", "site_id", "department_id", "job_profile_id", "position_status"],
    )
    _write_csv(
        adp_root / "adp_worker_assignments.csv",
        [
            {
                "assignment_id": "ASN000009",
                "worker_id": "WKR00001",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "position_id": "POS00009",
                "job_profile_id": "JP-MFG-OP1",
                "assignment_status": "active",
                "effective_start_date": "2025-01-15",
                "effective_end_date": "",
                "is_current": "true",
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
        ],
    )
    _write_csv(
        adp_root / "adp_departments.csv",
        [
            {
                "department_id": "DPT0001",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_name": "Manufacturing Operations",
            },
            {
                "department_id": "DPT0002",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_name": "Quality",
            },
        ],
        ["department_id", "company_id", "site_id", "department_name"],
    )
    _write_csv(
        adp_root / "adp_job_profiles.csv",
        [{"job_profile_id": "JP-MFG-OP1", "job_title": "Manufacturing Operator I"}],
        ["job_profile_id", "job_title"],
    )
    _write_csv(
        adp_root / "adp_sites.csv",
        [{"site_id": "SITE-ALACHUA", "site_name": "Alachua", "country": "United States"}],
        ["site_id", "site_name", "country"],
    )
    _write_csv(
        adp_root / "adp_transfer_events.csv",
        [{"transfer_event_id": "TRN00009", "worker_id": "WKR00001", "event_date": "2025-06-01"}],
        ["transfer_event_id", "worker_id", "event_date", "from_department_id", "to_department_id", "reason"],
    )
    _write_csv(
        adp_root / "adp_termination_events.csv",
        [{"termination_event_id": "TER00009", "worker_id": "WKR00001", "event_date": "2025-06-01"}],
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
        [
            {
                "employment_status_history_id": "ESH000009",
                "worker_id": "WKR00001",
                "employment_status": "active",
                "status_reason": "hire",
                "is_current": "true",
            }
        ],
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
        adp_root / "adp_managers.csv",
        [
            {
                "manager_relationship_id": "MGR000001",
                "worker_id": "WKR00001",
                "manager_worker_id": "WKR00001",
                "relationship_type": "primary",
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
    return WorkforceCsvRepository(data_root)


def test_transfer_and_termination_models_instantiate() -> None:
    transfer_request = WorkerTransferRequest(
        worker_id="WKR00001",
        target_department_id="DPT0002",
        effective_date="2026-07-01",
        transfer_reason="site staffing balance",
        target_position_id="POS00010",
        trigger="automation",
        source="incremental_mutations",
        request_id="transfer-req-1",
        actor_label="simulator",
        metadata={"cycle": 3},
    )
    termination_request = WorkerTerminationRequest(
        worker_id="WKR00001",
        effective_date="2026-08-01",
        last_day_worked="2026-08-01",
        termination_type="voluntary",
        termination_reason="career_growth",
        eligible_for_rehire=True,
        trigger="human_admin",
        source="api",
        request_id="term-req-1",
    )
    worker_ref = AffectedEntityRef("worker", "WKR00001", "adp_workers")
    transfer_preview = WorkerTransferPreview(
        operation_id="transfer-preview-1",
        status="ok",
        request=transfer_request,
        affected_entities=(worker_ref,),
    )
    transfer_result = WorkerTransferResult(
        operation_id="transfer-commit-1",
        status="completed",
        affected_entities=transfer_preview.affected_entities,
        audit_ref=AffectedEntityRef("workforce_operation", "transfer-commit-1", "workforce_operations"),
    )
    termination_preview = WorkerTerminationPreview(
        operation_id="termination-preview-1",
        status="ok",
        request=termination_request,
        affected_entities=(worker_ref,),
    )
    termination_result = WorkerTerminationResult(
        operation_id="termination-commit-1",
        status="completed",
        affected_entities=termination_preview.affected_entities,
        audit_ref=AffectedEntityRef("workforce_operation", "termination-commit-1", "workforce_operations"),
    )
    pto_request = PtoAbsenceRequest(
        worker_id="WKR00001",
        absence_type="pto",
        absence_start_date="2026-06-15",
        absence_end_date="2026-06-15",
        hours_requested="8.00",
        reason_notes="family trip",
    )
    pto_result = PtoAbsenceResult(
        operation_id="pto-commit-1",
        status="completed",
        affected_entities=(worker_ref,),
    )
    decision_request = PtoAbsenceDecisionRequest(
        absence_request_id="ABS000001",
        decision="approved",
        decision_date="2026-06-02",
        decision_notes="covered",
    )

    assert transfer_request.operation_context().trigger == "automation"
    assert transfer_request.operation_context().metadata == {"cycle": 3}
    assert transfer_preview.request.target_department_id == "DPT0002"
    assert transfer_result.audit_ref.entity_id == "transfer-commit-1"
    assert termination_request.operation_context().source == "api"
    assert termination_preview.request.eligible_for_rehire is True
    assert termination_result.status == "completed"
    assert pto_request.operation_context().trigger == "human_admin"
    assert pto_result.status == "completed"
    assert decision_request.decision == "approved"


def test_repository_finds_current_assignment_for_transfer_and_termination(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)

    assignment = repository.find_current_assignment_by_worker("WKR00001")

    assert repository.find_worker("WKR00001")["current_status"] == "active"
    assert assignment["assignment_id"] == "ASN000009"
    assert assignment["position_id"] == "POS00009"
    assert repository.find_position("POS00009")["position_status"] == "filled"
    assert repository.find_department("DPT0002")["department_name"] == "Quality"
    assert repository.find_site("SITE-ALACHUA")["country"] == "United States"
    assert repository.find_job_profile("JP-MFG-OP1")["job_title"] == "Manufacturing Operator I"


def test_repository_generates_transfer_and_termination_ids_deterministically(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)

    assert repository.generate_next_assignment_id() == "ASN000010"
    assert repository.generate_next_position_id() == "POS00010"
    assert repository.generate_next_transfer_event_id() == "TRN00010"
    assert repository.generate_next_termination_event_id() == "TER00010"
    assert repository.generate_next_employment_status_history_id() == "ESH000010"


def test_repository_append_helpers_support_lifecycle_tables(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)

    repository.append_rows(
        "adp_transfer_events",
        [
            {
                "transfer_event_id": "TRN00010",
                "worker_id": "WKR00001",
                "event_date": "2026-07-01",
                "from_department_id": "DPT0001",
                "to_department_id": "DPT0002",
                "reason": "site staffing balance",
            }
        ],
    )
    repository.append_many(
        {
            "adp_termination_events": [
                {
                    "termination_event_id": "TER00010",
                    "worker_id": "WKR00001",
                    "event_date": "2026-08-01",
                    "last_day_worked": "2026-08-01",
                    "termination_type": "voluntary",
                    "termination_reason": "career_growth",
                    "eligible_for_rehire": "true",
                }
            ],
            "adp_employment_status_history": [
                {
                    "employment_status_history_id": "ESH000010",
                    "worker_id": "WKR00001",
                    "employment_status": "terminated",
                    "status_reason": "career_growth",
                    "effective_start_date": "2026-08-01",
                    "effective_end_date": "",
                    "is_current": "true",
                }
            ],
            "adp_managers": [
                {
                    "manager_relationship_id": "MGR000002",
                    "worker_id": "WKR00002",
                    "manager_worker_id": "WKR00001",
                    "relationship_type": "primary",
                    "effective_start_date": "2026-07-01",
                    "effective_end_date": "",
                    "is_current": "true",
                }
            ],
        }
    )
    repository.append_workforce_operation_audit(
        WorkforceOperationAudit(
            operation_id="transfer-commit-1",
            operation_type="worker_transfer",
            status="completed",
            trigger="automation",
            source="incremental_mutations",
            occurred_at="2026-07-01T12:00:00Z",
            effective_date="2026-07-01",
            affected_entities=(AffectedEntityRef("worker", "WKR00001", "adp_workers"),),
        )
    )

    assert len(repository.read_rows("adp_transfer_events")) == 2
    assert repository.read_rows("adp_transfer_events")[-1]["transfer_event_id"] == "TRN00010"
    assert len(repository.read_rows("adp_termination_events")) == 2
    assert repository.read_rows("adp_termination_events")[-1]["termination_event_id"] == "TER00010"
    assert len(repository.read_rows("adp_employment_status_history")) == 2
    assert repository.read_rows("adp_employment_status_history")[-1]["employment_status"] == "terminated"
    assert len(repository.read_rows("adp_managers")) == 2
    assert repository.read_rows("adp_managers")[-1]["manager_relationship_id"] == "MGR000002"
    assert repository.read_workforce_operation_audits()[0]["operation_type"] == "worker_transfer"


def test_workflow_service_previews_worker_transfer_without_writes(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    adp_root = repository.data_root / "adp"
    files_before = {path.name: path.read_text(encoding="utf-8") for path in adp_root.glob("*.csv")}

    preview = service.preview_worker_transfer(
        WorkerTransferRequest(
            worker_id="WKR00001",
            target_department_id="DPT0002",
            effective_date="2026-07-01",
            transfer_reason="site staffing balance",
            create_position=True,
            trigger="automation",
            source="incremental_mutations",
        )
    )

    assert preview.status == "ok"
    assert preview.metadata["operation_type"] == "worker_transfer"
    assert preview.metadata["can_commit"] is True
    assert preview.metadata["blocking_errors"] == []
    assert preview.metadata["proposed_current_assignment"]["assignment_status"] == "closed"
    assert preview.metadata["proposed_current_assignment"]["effective_end_date"] == "2026-06-30"
    assert preview.metadata["proposed_current_position"]["position_status"] == "open"
    assert preview.metadata["proposed_position"]["position_id"] == "POS00010"
    assert preview.metadata["proposed_position"]["department_id"] == "DPT0002"
    assert preview.metadata["proposed_assignment"]["assignment_id"] == "ASN000010"
    assert preview.metadata["proposed_assignment"]["department_id"] == "DPT0002"
    assert preview.metadata["proposed_transfer_event"]["transfer_event_id"] == "TRN00010"
    assert [ref.entity_id for ref in preview.before_refs] == ["WKR00001", "ASN000009", "POS00009"]
    assert "TRN00010" in [ref.entity_id for ref in preview.after_refs]
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not repository.audit_path.exists()


def test_workflow_service_blocks_invalid_worker_transfer_preview(tmp_path: Path) -> None:
    service = WorkforceWorkflowService(_fixture_repository(tmp_path))

    preview = service.preview_worker_transfer(
        WorkerTransferRequest(
            worker_id="WKR00001",
            target_department_id="DPT0001",
            effective_date="07/01/2026",
            transfer_reason="",
        )
    )

    assert preview.status == "blocked"
    assert preview.metadata["can_commit"] is False
    assert "Target department must differ from current department." in preview.metadata["blocking_errors"]
    assert "transfer_reason is required." in preview.metadata["blocking_errors"]
    assert "effective_date must be an ISO date in YYYY-MM-DD format." in preview.metadata["blocking_errors"]
    assert "target_position_id is required unless create_position is true." in preview.metadata["blocking_errors"]


def test_workflow_service_previews_worker_termination_without_writes(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    adp_root = repository.data_root / "adp"
    files_before = {path.name: path.read_text(encoding="utf-8") for path in adp_root.glob("*.csv")}

    preview = service.preview_worker_termination(
        WorkerTerminationRequest(
            worker_id="WKR00001",
            effective_date="2026-08-01",
            last_day_worked="2026-08-01",
            termination_type="voluntary",
            termination_reason="career_growth",
            eligible_for_rehire=True,
        )
    )

    assert preview.status == "ok"
    assert preview.metadata["operation_type"] == "worker_termination"
    assert preview.metadata["can_commit"] is True
    assert preview.metadata["blocking_errors"] == []
    assert preview.warnings == ("Current manager relationship will be closed on commit.",)
    assert preview.metadata["proposed_worker"]["current_status"] == "terminated"
    assert preview.metadata["proposed_worker"]["termination_date"] == "2026-08-01"
    assert preview.metadata["proposed_assignment"]["assignment_status"] == "closed"
    assert preview.metadata["proposed_position"]["position_status"] == "open"
    assert preview.metadata["proposed_employment_status_history"]["employment_status_history_id"] == "ESH000010"
    assert preview.metadata["proposed_termination_event"]["termination_event_id"] == "TER00010"
    assert preview.metadata["proposed_manager_relationships"][0]["is_current"] == "false"
    assert "TER00010" in [ref.entity_id for ref in preview.after_refs]
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not repository.audit_path.exists()


def test_workflow_service_blocks_invalid_worker_termination_preview(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    workers = repository.read_rows("adp_workers")
    workers[0]["current_status"] = "terminated"
    repository.write_rows("adp_workers", workers)
    service = WorkforceWorkflowService(repository)

    preview = service.preview_worker_termination(
        WorkerTerminationRequest(
            worker_id="WKR00001",
            effective_date="2024-12-31",
            last_day_worked="not-a-date",
            termination_type="",
            termination_reason="",
            eligible_for_rehire=False,
        )
    )

    assert preview.status == "blocked"
    assert preview.metadata["can_commit"] is False
    assert "Worker status must be active; found terminated." in preview.metadata["blocking_errors"]
    assert "last_day_worked must be an ISO date in YYYY-MM-DD format." in preview.metadata["blocking_errors"]
    assert "termination_type is required." in preview.metadata["blocking_errors"]
    assert "termination_reason is required." in preview.metadata["blocking_errors"]
    assert "effective_date cannot be before worker hire_date." in preview.metadata["blocking_errors"]


def test_workflow_service_commits_worker_transfer(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)

    result = service.commit_worker_transfer(
        WorkerTransferRequest(
            worker_id="WKR00001",
            target_department_id="DPT0002",
            effective_date="2026-07-01",
            transfer_reason="site staffing balance",
            create_position=True,
            request_id="transfer-commit-1",
            actor_label="local reviewer",
        )
    )
    assignments = repository.read_rows("adp_worker_assignments")
    positions = repository.read_rows("adp_positions")
    transfer_events = repository.read_rows("adp_transfer_events")
    audits = repository.read_workforce_operation_audits()
    generation_status = repository.read_metadata("generation_status.json")

    assert result.status == "completed"
    assert result.operation_id == "worker_transfer_WKR00001_POS00010_ASN000010_TRN00010"
    assert result.metadata["assignment_id"] == "ASN000010"
    assert result.metadata["position_id"] == "POS00010"
    assert result.metadata["transfer_event_id"] == "TRN00010"
    assert result.audit_ref.entity_id == result.operation_id
    old_assignment = next(row for row in assignments if row["assignment_id"] == "ASN000009")
    new_assignment = next(row for row in assignments if row["assignment_id"] == "ASN000010")
    old_position = next(row for row in positions if row["position_id"] == "POS00009")
    new_position = next(row for row in positions if row["position_id"] == "POS00010")
    assert old_assignment["assignment_status"] == "closed"
    assert old_assignment["effective_end_date"] == "2026-06-30"
    assert old_assignment["is_current"] == "false"
    assert new_assignment["worker_id"] == "WKR00001"
    assert new_assignment["department_id"] == "DPT0002"
    assert new_assignment["is_current"] == "true"
    assert old_position["position_status"] == "open"
    assert new_position["position_status"] == "filled"
    assert new_position["worker_id"] == "WKR00001"
    assert transfer_events[-1]["transfer_event_id"] == "TRN00010"
    assert transfer_events[-1]["to_department_id"] == "DPT0002"
    assert audits[0]["operation_type"] == "worker_transfer"
    assert audits[0]["metadata"]["transfer_event_id"] == "TRN00010"
    assert generation_status["generation_mode"] == "workflow"
    assert generation_status["workflow"]["operation_type"] == "worker_transfer"


def test_workflow_service_blocks_repeated_worker_transfer_commit(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    request = WorkerTransferRequest(
        worker_id="WKR00001",
        target_department_id="DPT0002",
        effective_date="2026-07-01",
        transfer_reason="site staffing balance",
        create_position=True,
    )

    first = service.commit_worker_transfer(request)
    assignment_count = len(repository.read_rows("adp_worker_assignments"))
    position_count = len(repository.read_rows("adp_positions"))
    transfer_event_count = len(repository.read_rows("adp_transfer_events"))
    audit_count = len(repository.read_workforce_operation_audits())
    second = service.commit_worker_transfer(request)

    assert first.status == "completed"
    assert second.status == "blocked"
    assert "Target department must differ from current department." in second.metadata["blocking_errors"]
    assert len(repository.read_rows("adp_worker_assignments")) == assignment_count
    assert len(repository.read_rows("adp_positions")) == position_count
    assert len(repository.read_rows("adp_transfer_events")) == transfer_event_count
    assert len(repository.read_workforce_operation_audits()) == audit_count


def test_workflow_service_blocked_worker_transfer_commit_writes_nothing(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    adp_root = repository.data_root / "adp"
    files_before = {path.name: path.read_text(encoding="utf-8") for path in adp_root.glob("*.csv")}

    result = service.commit_worker_transfer(
        WorkerTransferRequest(
            worker_id="WKR00001",
            target_department_id="DPT0001",
            effective_date="07/01/2026",
            transfer_reason="",
        )
    )

    assert result.status == "blocked"
    assert "Target department must differ from current department." in result.metadata["blocking_errors"]
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not repository.audit_path.exists()


def test_workflow_service_commits_worker_termination(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)

    result = service.commit_worker_termination(
        WorkerTerminationRequest(
            worker_id="WKR00001",
            effective_date="2026-08-01",
            last_day_worked="2026-08-01",
            termination_type="voluntary",
            termination_reason="career_growth",
            eligible_for_rehire=True,
            request_id="term-commit-1",
        )
    )
    worker = repository.find_worker("WKR00001")
    assignment = next(row for row in repository.read_rows("adp_worker_assignments") if row["assignment_id"] == "ASN000009")
    position = repository.find_position("POS00009")
    manager = repository.read_rows("adp_managers")[0]
    status_history = repository.read_rows("adp_employment_status_history")
    termination_events = repository.read_rows("adp_termination_events")
    audits = repository.read_workforce_operation_audits()
    generation_status = repository.read_metadata("generation_status.json")

    assert result.status == "completed"
    assert result.operation_id == "worker_termination_WKR00001_TER00010"
    assert result.metadata["termination_event_id"] == "TER00010"
    assert result.metadata["employment_status_history_id"] == "ESH000010"
    assert worker["current_status"] == "terminated"
    assert worker["termination_date"] == "2026-08-01"
    assert assignment["assignment_status"] == "closed"
    assert assignment["effective_end_date"] == "2026-08-01"
    assert assignment["is_current"] == "false"
    assert position["position_status"] == "open"
    assert manager["is_current"] == "false"
    assert manager["effective_end_date"] == "2026-08-01"
    assert status_history[-1]["employment_status_history_id"] == "ESH000010"
    assert status_history[-1]["employment_status"] == "terminated"
    assert termination_events[-1]["termination_event_id"] == "TER00010"
    assert termination_events[-1]["eligible_for_rehire"] == "true"
    assert audits[0]["operation_type"] == "worker_termination"
    assert audits[0]["metadata"]["termination_event_id"] == "TER00010"
    assert generation_status["generation_mode"] == "workflow"
    assert generation_status["workflow"]["operation_type"] == "worker_termination"


def test_workflow_service_blocks_repeated_worker_termination_commit(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    request = WorkerTerminationRequest(
        worker_id="WKR00001",
        effective_date="2026-08-01",
        last_day_worked="2026-08-01",
        termination_type="voluntary",
        termination_reason="career_growth",
        eligible_for_rehire=True,
    )

    first = service.commit_worker_termination(request)
    worker_count = len(repository.read_rows("adp_workers"))
    assignment_count = len(repository.read_rows("adp_worker_assignments"))
    termination_event_count = len(repository.read_rows("adp_termination_events"))
    audit_count = len(repository.read_workforce_operation_audits())
    second = service.commit_worker_termination(request)

    assert first.status == "completed"
    assert second.status == "blocked"
    assert "Worker status must be active; found terminated." in second.metadata["blocking_errors"]
    assert "Worker has no current assignment." in second.metadata["blocking_errors"]
    assert len(repository.read_rows("adp_workers")) == worker_count
    assert len(repository.read_rows("adp_worker_assignments")) == assignment_count
    assert len(repository.read_rows("adp_termination_events")) == termination_event_count
    assert len(repository.read_workforce_operation_audits()) == audit_count


def test_workflow_service_blocked_worker_termination_commit_writes_nothing(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    adp_root = repository.data_root / "adp"
    files_before = {path.name: path.read_text(encoding="utf-8") for path in adp_root.glob("*.csv")}

    result = service.commit_worker_termination(
        WorkerTerminationRequest(
            worker_id="WKR00001",
            effective_date="2024-12-31",
            last_day_worked="2026-08-01",
            termination_type="",
            termination_reason="",
            eligible_for_rehire=False,
        )
    )

    assert result.status == "blocked"
    assert "effective_date cannot be before worker hire_date." in result.metadata["blocking_errors"]
    for path_name, content in files_before.items():
        assert (adp_root / path_name).read_text(encoding="utf-8") == content
    assert not repository.audit_path.exists()


def test_workflow_service_commits_pto_absence_request_without_balance_update(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)

    result = service.commit_pto_absence_request(
        PtoAbsenceRequest(
            worker_id="WKR00001",
            absence_type="pto",
            absence_start_date="2026-07-01",
            absence_end_date="2026-07-02",
            hours_requested="16",
            reason_notes="planned vacation",
            request_date="2026-06-20",
        )
    )

    rows = repository.read_rows("adp_absence_requests")
    assert result.status == "completed"
    assert result.metadata["operation_type"] == "pto_absence_request"
    assert result.metadata["pto_balance_updated"] is False
    assert rows[-1]["absence_request_id"] == "ABS000010"
    assert rows[-1]["approval_status"] == "pending"
    assert rows[-1]["hours_requested"] == "16.00"
    assert repository.read_rows("adp_pto_balances")[0]["ending_balance_hours"] == "64.00"
    audits = repository.read_workforce_operation_audits()
    assert audits[0]["operation_type"] == "pto_absence_request"
    assert audits[0]["metadata"]["reason_notes"] == "planned vacation"


def test_workflow_service_approves_pto_absence_and_updates_balance(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)

    result = service.commit_pto_absence_decision(
        PtoAbsenceDecisionRequest(
            absence_request_id="ABS000009",
            decision="approved",
            decision_date="2026-06-05",
            decision_notes="approved by HR",
        )
    )

    absence = repository.find_absence_request("ABS000009")
    balance = repository.find_pto_balance_by_worker("WKR00001")
    assert result.status == "completed"
    assert result.metadata["operation_type"] == "pto_absence_decision"
    assert result.metadata["pto_balance_updated"] is True
    assert absence["approval_status"] == "approved"
    assert balance["hours_used_ytd"] == "24.00"
    assert balance["ending_balance_hours"] == "56.00"
    assert balance["balance_as_of_date"] == "2026-06-05"
    audits = repository.read_workforce_operation_audits()
    assert audits[0]["operation_type"] == "pto_absence_decision"
    assert audits[0]["metadata"]["decision_notes"] == "approved by HR"


def test_workflow_service_blocks_repeated_pto_absence_decision(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    first = service.commit_pto_absence_decision(
        PtoAbsenceDecisionRequest(
            absence_request_id="ABS000009",
            decision="denied",
            decision_date="2026-06-05",
            decision_notes="coverage gap",
        )
    )
    absence_after_first = repository.read_rows("adp_absence_requests")
    balance_after_first = repository.read_rows("adp_pto_balances")

    second = service.commit_pto_absence_decision(
        PtoAbsenceDecisionRequest(
            absence_request_id="ABS000009",
            decision="approved",
            decision_date="2026-06-06",
            decision_notes="try again",
        )
    )

    assert first.status == "completed"
    assert second.status == "blocked"
    assert "Absence request status must be pending; found denied." in second.metadata["blocking_errors"]
    assert repository.read_rows("adp_absence_requests") == absence_after_first
    assert repository.read_rows("adp_pto_balances") == balance_after_first
