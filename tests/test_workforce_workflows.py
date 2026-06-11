from __future__ import annotations

import csv
from pathlib import Path

import pytest

from app.backend.services import (
    AffectedEntityRef,
    PositionStaffingPreview,
    PositionStaffingRequest,
    PositionStaffingResult,
    WorkforceContextNotFoundError,
    WorkforceCsvRepository,
    WorkforceOperationAudit,
    WorkforceWorkflowService,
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
                "current_status": "active",
            },
            {
                "worker_id": "WKR00002",
                "employee_number": "E100002",
                "worker_display_name": "Jordan Smith",
                "current_status": "terminated",
            },
        ],
        ["worker_id", "employee_number", "worker_display_name", "current_status"],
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
                "position_status": "filled",
            },
            {
                "position_id": "POS00002",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "job_profile_id": "JP-MFG-OP1",
                "position_status": "open",
            },
        ],
        ["position_id", "company_id", "site_id", "department_id", "job_profile_id", "position_status"],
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
                "is_current": "true",
            },
            {
                "assignment_id": "ASN000002",
                "worker_id": "WKR00002",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "position_id": "POS00002",
                "job_profile_id": "JP-MFG-OP1",
                "assignment_status": "closed",
                "is_current": "false",
            },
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
            "is_current",
        ],
    )
    _write_csv(
        adp_root / "adp_departments.csv",
        [{"department_id": "DPT0001", "site_id": "SITE-ALACHUA", "department_name": "Manufacturing Operations"}],
        ["department_id", "site_id", "department_name"],
    )
    _write_csv(
        adp_root / "adp_job_profiles.csv",
        [{"job_profile_id": "JP-MFG-OP1", "job_title": "Manufacturing Operator I", "job_level": "L1"}],
        ["job_profile_id", "job_title", "job_level"],
    )
    _write_csv(
        adp_root / "adp_sites.csv",
        [{"site_id": "SITE-ALACHUA", "site_name": "Alachua", "country": "United States"}],
        ["site_id", "site_name", "country"],
    )
    return WorkforceCsvRepository(data_root)


def test_position_staffing_models_instantiate() -> None:
    request = PositionStaffingRequest(
        position_id="POS00002",
        worker_display_name="Avery Taylor",
        employee_type="regular_full_time",
        worker_type="employee",
        home_country="United States",
        effective_date="2026-06-15",
        trigger="automation",
        source="incremental_mutations",
        request_id="req-123",
        actor_label="simulator",
    )
    position_ref = AffectedEntityRef(
        entity_type="position",
        entity_id="POS00002",
        table_name="adp_positions",
    )
    preview = PositionStaffingPreview(
        operation_id="staff-1",
        status="preview",
        request=request,
        warnings=("Controlled role requires training follow-up.",),
        affected_entities=(position_ref,),
        before_refs=(position_ref,),
    )
    result = PositionStaffingResult(
        operation_id="staff-1",
        status="completed",
        warnings=preview.warnings,
        affected_entities=preview.affected_entities,
        before_refs=preview.before_refs,
        after_refs=(AffectedEntityRef("worker", "WKR00003", "adp_workers"),),
    )
    audit = WorkforceOperationAudit(
        operation_id=result.operation_id,
        operation_type="position_staffing",
        status=result.status,
        trigger=request.trigger,
        source=request.source,
        occurred_at="2026-06-15T12:00:00Z",
        effective_date=request.effective_date,
        actor_label=request.actor_label,
        request_id=request.request_id,
        warnings=result.warnings,
        affected_entities=result.affected_entities,
    )

    assert request.operation_context().trigger == "automation"
    assert request.operation_context().source == "incremental_mutations"
    assert preview.affected_entities[0].entity_id == "POS00002"
    assert result.after_refs[0].entity_id == "WKR00003"
    assert audit.operation_type == "position_staffing"


def test_repository_reads_and_finds_workforce_rows(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)

    assert len(repository.read_rows("adp_workers")) == 2
    assert repository.find_worker("WKR00001")["worker_display_name"] == "Riley Nguyen"
    assert repository.find_position("POS00002")["position_status"] == "open"
    assert repository.find_current_assignment_by_position("POS00001")["worker_id"] == "WKR00001"
    assert repository.find_current_assignment_by_position("POS00002") is None
    assert repository.find_current_assignment_by_worker("WKR00001")["position_id"] == "POS00001"
    assert repository.find_current_assignment_by_worker("WKR00002") is None
    assert repository.find_department("DPT0001")["department_name"] == "Manufacturing Operations"
    assert repository.find_site("SITE-ALACHUA")["country"] == "United States"
    assert repository.find_job_profile("JP-MFG-OP1")["job_level"] == "L1"


def test_repository_generates_deterministic_next_ids(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)

    assert repository.generate_next_worker_id() == "WKR00003"
    assert repository.generate_next_employee_number() == "E100003"
    assert repository.generate_next_assignment_id() == "ASN000003"


def test_repository_writes_target_tables_safely(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    positions = repository.read_rows("adp_positions")
    positions.append(
        {
            "position_id": "POS00003",
            "company_id": "CMP-US",
            "site_id": "SITE-ALACHUA",
            "department_id": "DPT0001",
            "job_profile_id": "JP-MFG-OP1",
            "position_status": "open",
        }
    )

    repository.write_rows("adp_positions", positions)

    assert repository.find_position("POS00003")["position_status"] == "open"
    with pytest.raises(ValueError, match="Unsupported workforce table"):
        repository.write_rows("not_a_workflow_table", [])


def test_repository_appends_and_reads_workforce_operation_audits(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    audit = WorkforceOperationAudit(
        operation_id="staff-1",
        operation_type="position_staffing",
        status="preview",
        trigger="human_admin",
        source="api",
        occurred_at="2026-06-15T12:00:00Z",
        effective_date="2026-06-15",
        affected_entities=(AffectedEntityRef("position", "POS00002", "adp_positions"),),
    )

    path = repository.append_workforce_operation_audit(audit)
    rows = repository.read_workforce_operation_audits()

    assert path == tmp_path / "synthetic" / "metadata" / "workforce_operations.json"
    assert rows[0]["operation_id"] == "staff-1"
    assert rows[0]["affected_entities"][0]["entity_id"] == "POS00002"


def test_workflow_service_returns_lookup_and_open_position_context(tmp_path: Path) -> None:
    service = WorkforceWorkflowService(_fixture_repository(tmp_path))

    lookups = service.get_lookups()
    open_positions = service.list_open_positions(limit=1, offset=0)

    assert lookups["status"] == "ok"
    assert lookups["counts"] == {
        "sites": 1,
        "departments": 1,
        "job_profiles": 1,
        "open_positions": 1,
    }
    assert lookups["sites"][0]["site_id"] == "SITE-ALACHUA"
    assert lookups["departments"][0]["department_name"] == "Manufacturing Operations"
    assert lookups["job_profiles"][0]["job_title"] == "Manufacturing Operator I"
    assert lookups["open_positions"][0]["position_id"] == "POS00002"
    assert open_positions["count"] == 1
    assert open_positions["rows"][0]["position"]["position_id"] == "POS00002"
    assert open_positions["rows"][0]["department"]["department_id"] == "DPT0001"
    assert open_positions["rows"][0]["site"]["site_id"] == "SITE-ALACHUA"
    assert open_positions["rows"][0]["job_profile"]["job_profile_id"] == "JP-MFG-OP1"
    assert open_positions["rows"][0]["staffing_eligible"] is True
    assert open_positions["rows"][0]["warnings"] == []


def test_workflow_service_returns_position_context(tmp_path: Path) -> None:
    service = WorkforceWorkflowService(_fixture_repository(tmp_path))

    open_context = service.get_position_context("POS00002")
    filled_context = service.get_position_context("POS00001")

    assert open_context["position"]["position_id"] == "POS00002"
    assert open_context["current_assignment"] is None
    assert open_context["current_worker"] is None
    assert open_context["staffing_eligible"] is True
    assert open_context["warnings"] == []
    assert filled_context["current_assignment"]["assignment_id"] == "ASN000001"
    assert filled_context["current_worker"]["worker_id"] == "WKR00001"
    assert filled_context["staffing_eligible"] is False
    assert "Position status is filled." in filled_context["warnings"]
    assert "Position already has a current assignment." in filled_context["warnings"]


def test_workflow_service_returns_worker_assignment_context(tmp_path: Path) -> None:
    service = WorkforceWorkflowService(_fixture_repository(tmp_path))

    active_context = service.get_worker_assignment_context("WKR00001")
    terminated_context = service.get_worker_assignment_context("WKR00002")

    assert active_context["worker"]["worker_id"] == "WKR00001"
    assert active_context["current_assignment"]["position_id"] == "POS00001"
    assert active_context["position"]["position_id"] == "POS00001"
    assert active_context["department"]["department_id"] == "DPT0001"
    assert active_context["site"]["site_id"] == "SITE-ALACHUA"
    assert active_context["job_profile"]["job_profile_id"] == "JP-MFG-OP1"
    assert active_context["warnings"] == []
    assert terminated_context["worker"]["worker_id"] == "WKR00002"
    assert terminated_context["current_assignment"] is None
    assert terminated_context["warnings"] == []


def test_workflow_service_warns_on_missing_related_lookup_rows(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    positions = repository.read_rows("adp_positions")
    positions.append(
        {
            "position_id": "POS00003",
            "company_id": "CMP-US",
            "site_id": "SITE-MISSING",
            "department_id": "DPT-MISSING",
            "job_profile_id": "JP-MISSING",
            "position_status": "open",
        }
    )
    repository.write_rows("adp_positions", positions)
    service = WorkforceWorkflowService(repository)

    context = service.get_position_context("POS00003")

    assert context["department"] is None
    assert context["site"] is None
    assert context["job_profile"] is None
    assert context["staffing_eligible"] is True
    assert context["warnings"] == [
        "Position references missing department.",
        "Position references missing site.",
        "Position references missing job profile.",
    ]


def test_workflow_service_raises_for_unknown_context_roots(tmp_path: Path) -> None:
    service = WorkforceWorkflowService(_fixture_repository(tmp_path))

    with pytest.raises(WorkforceContextNotFoundError, match="Position not found"):
        service.get_position_context("POS99999")
    with pytest.raises(WorkforceContextNotFoundError, match="Worker not found"):
        service.get_worker_assignment_context("WKR99999")


def test_workflow_service_previews_position_staffing_without_writes(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    request = PositionStaffingRequest(
        position_id="POS00002",
        worker_display_name="Avery Taylor",
        employee_type="regular_full_time",
        worker_type="employee",
        home_country="United States",
        effective_date="2026-06-15",
    )
    workers_before = repository.table_path("adp_workers").read_text(encoding="utf-8")
    assignments_before = repository.table_path("adp_worker_assignments").read_text(encoding="utf-8")

    preview = service.preview_position_staffing(request)

    assert preview.status == "ok"
    assert preview.metadata["operation_type"] == "position_staffing"
    assert preview.metadata["can_commit"] is True
    assert preview.metadata["blocking_errors"] == []
    assert preview.metadata["proposed_worker"] == {
        "worker_id": "WKR00003",
        "employee_number": "E100003",
        "first_name": "Avery",
        "last_name": "Taylor",
        "worker_display_name": "Avery Taylor",
        "worker_type": "employee",
        "employee_type": "regular_full_time",
        "hire_date": "2026-06-15",
        "termination_date": "",
        "current_status": "active",
        "home_country": "United States",
    }
    assert preview.metadata["proposed_assignment"]["assignment_id"] == "ASN000003"
    assert preview.metadata["proposed_assignment"]["position_id"] == "POS00002"
    assert preview.metadata["position_context"]["staffing_eligible"] is True
    assert [ref.entity_id for ref in preview.affected_entities] == ["POS00002", "WKR00003", "ASN000003"]
    assert repository.table_path("adp_workers").read_text(encoding="utf-8") == workers_before
    assert repository.table_path("adp_worker_assignments").read_text(encoding="utf-8") == assignments_before
    assert not repository.audit_path.exists()


def test_workflow_service_blocks_invalid_position_staffing_preview(tmp_path: Path) -> None:
    service = WorkforceWorkflowService(_fixture_repository(tmp_path))
    request = PositionStaffingRequest(
        position_id="POS00001",
        worker_display_name="",
        employee_type="",
        worker_type="employee",
        home_country="United States",
        effective_date="2026/06/15",
    )

    preview = service.preview_position_staffing(request)

    assert preview.status == "blocked"
    assert preview.metadata["can_commit"] is False
    assert "Position status must be open; found filled." in preview.metadata["blocking_errors"]
    assert "Position already has a current assignment." in preview.metadata["blocking_errors"]
    assert "worker_display_name is required." in preview.metadata["blocking_errors"]
    assert "employee_type is required." in preview.metadata["blocking_errors"]
    assert "effective_date must be an ISO date in YYYY-MM-DD format." in preview.metadata["blocking_errors"]


def test_workflow_service_blocks_preview_when_related_rows_are_missing(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    positions = repository.read_rows("adp_positions")
    positions.append(
        {
            "position_id": "POS00003",
            "company_id": "CMP-US",
            "site_id": "SITE-MISSING",
            "department_id": "DPT-MISSING",
            "job_profile_id": "JP-MISSING",
            "position_status": "open",
        }
    )
    repository.write_rows("adp_positions", positions)
    service = WorkforceWorkflowService(repository)

    preview = service.preview_position_staffing(
        PositionStaffingRequest(
            position_id="POS00003",
            worker_display_name="Avery Taylor",
            employee_type="regular_full_time",
            worker_type="employee",
            home_country="United States",
            effective_date="2026-06-15",
        )
    )

    assert preview.status == "blocked"
    assert preview.metadata["blocking_errors"] == [
        "Position references missing department.",
        "Position references missing site.",
        "Position references missing job profile.",
    ]


def test_workflow_service_commits_position_staffing(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    request = PositionStaffingRequest(
        position_id="POS00002",
        worker_display_name="Avery Taylor",
        employee_type="regular_full_time",
        worker_type="employee",
        home_country="United States",
        effective_date="2026-06-15",
        request_id="req-commit-1",
        actor_label="local reviewer",
    )

    result = service.commit_position_staffing(request)
    workers = repository.read_rows("adp_workers")
    assignments = repository.read_rows("adp_worker_assignments")
    position = repository.find_position("POS00002")
    audits = repository.read_workforce_operation_audits()
    generation_status = repository.read_metadata("generation_status.json")

    assert result.status == "completed"
    assert result.operation_id == "position_staffing_POS00002_WKR00003_ASN000003"
    assert result.metadata["worker_id"] == "WKR00003"
    assert result.metadata["assignment_id"] == "ASN000003"
    assert result.metadata["position_id"] == "POS00002"
    assert result.metadata["validation_status"] == "not_run"
    assert result.audit_ref.entity_id == result.operation_id
    assert workers[-1]["worker_id"] == "WKR00003"
    assert workers[-1]["worker_display_name"] == "Avery Taylor"
    assert workers[-1]["current_status"] == "active"
    assert assignments[-1]["assignment_id"] == "ASN000003"
    assert assignments[-1]["worker_id"] == "WKR00003"
    assert assignments[-1]["position_id"] == "POS00002"
    assert assignments[-1]["is_current"] == "true"
    assert position["position_status"] == "filled"
    assert len(audits) == 1
    assert audits[0]["operation_id"] == result.operation_id
    assert audits[0]["operation_type"] == "position_staffing"
    assert audits[0]["metadata"]["validation_status"] == "not_run"
    assert generation_status["generation_run_id"] == result.operation_id
    assert generation_status["generation_mode"] == "workflow"
    assert generation_status["workflow"]["operation_type"] == "position_staffing"


def test_workflow_service_blocks_repeated_position_staffing_commit(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    request = PositionStaffingRequest(
        position_id="POS00002",
        worker_display_name="Avery Taylor",
        employee_type="regular_full_time",
        worker_type="employee",
        home_country="United States",
        effective_date="2026-06-15",
    )

    first = service.commit_position_staffing(request)
    worker_count = len(repository.read_rows("adp_workers"))
    assignment_count = len(repository.read_rows("adp_worker_assignments"))
    audit_count = len(repository.read_workforce_operation_audits())
    second = service.commit_position_staffing(request)

    assert first.status == "completed"
    assert second.status == "blocked"
    assert "Position status must be open; found filled." in second.metadata["blocking_errors"]
    assert "Position already has a current assignment." in second.metadata["blocking_errors"]
    assert len(repository.read_rows("adp_workers")) == worker_count
    assert len(repository.read_rows("adp_worker_assignments")) == assignment_count
    assert len(repository.read_workforce_operation_audits()) == audit_count


def test_workflow_service_blocked_commit_writes_nothing(tmp_path: Path) -> None:
    repository = _fixture_repository(tmp_path)
    service = WorkforceWorkflowService(repository)
    request = PositionStaffingRequest(
        position_id="POS00001",
        worker_display_name="Avery Taylor",
        employee_type="regular_full_time",
        worker_type="employee",
        home_country="United States",
        effective_date="2026-06-15",
    )
    workers_before = repository.table_path("adp_workers").read_text(encoding="utf-8")
    assignments_before = repository.table_path("adp_worker_assignments").read_text(encoding="utf-8")
    positions_before = repository.table_path("adp_positions").read_text(encoding="utf-8")

    result = service.commit_position_staffing(request)

    assert result.status == "blocked"
    assert "Position status must be open; found filled." in result.metadata["blocking_errors"]
    assert repository.table_path("adp_workers").read_text(encoding="utf-8") == workers_before
    assert repository.table_path("adp_worker_assignments").read_text(encoding="utf-8") == assignments_before
    assert repository.table_path("adp_positions").read_text(encoding="utf-8") == positions_before
    assert not repository.audit_path.exists()
