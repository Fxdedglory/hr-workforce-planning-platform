from __future__ import annotations

import inspect
import random
import shutil
from copy import deepcopy
from datetime import date
from pathlib import Path

from app.backend.services import InMemoryWorkforceBatchRepository
import scripts.incremental_mutations as incremental_mutations
from scripts.incremental_mutations import (
    WorkflowBackedIncrementalHiringBatch,
    _append_new_hire,
    _append_new_hire_workflow_backed,
    _persist_workflow_hiring_audits,
)
from scripts.simulator_common import csv_path, metadata_root, read_csv, read_json
from scripts.simulator_generator import generate_all
from scripts.validate_hr_data import validate_all


def _batch_tables() -> dict[str, list[dict[str, str]]]:
    return {
        "adp_workers": [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Morgan Manager",
                "first_name": "Morgan",
                "last_name": "Manager",
                "hire_date": "2020-01-01",
                "current_status": "active",
            }
        ],
        "adp_worker_assignments": [
            {
                "assignment_id": "ASN000001",
                "worker_id": "WKR00001",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "position_id": "POS00001",
                "job_profile_id": "JP-MGR",
                "assignment_status": "active",
                "effective_start_date": "2020-01-01",
                "effective_end_date": "",
                "is_current": "true",
                "fte": "1.00",
            }
        ],
        "adp_positions": [
            {
                "position_id": "POS00001",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "job_profile_id": "JP-MGR",
                "position_status": "filled",
                "opened_date": "",
                "worker_id": "WKR00001",
                "planned_fte": "1.00",
            },
            {
                "position_id": "POS00002",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "job_profile_id": "JP-MFG-OP1",
                "position_status": "open",
                "opened_date": "2026-05-01",
                "worker_id": "",
                "planned_fte": "1.00",
            },
        ],
        "adp_departments": [{"department_id": "DPT0001", "department_name": "Manufacturing"}],
        "adp_sites": [{"site_id": "SITE-ALACHUA", "country": "United States", "currency": "USD"}],
        "adp_job_profiles": [
            {
                "job_profile_id": "JP-MGR",
                "job_title": "Manufacturing Manager",
                "job_level": "L5",
                "pay_type": "salary",
                "rate_min": "120000",
                "rate_max": "150000",
                "controlled_role_flag": "false",
            },
            {
                "job_profile_id": "JP-MFG-OP1",
                "job_title": "Manufacturing Operator I",
                "job_level": "L1",
                "pay_type": "hourly",
                "rate_min": "20",
                "rate_max": "30",
                "controlled_role_flag": "true",
            },
        ],
        "adp_employment_status_history": [],
        "adp_compensation": [],
        "adp_hiring_events": [],
        "adp_managers": [],
        "adp_benefit_enrollments": [],
        "adp_pto_balances": [],
        "adp_training_records": [],
        "adp_compliance_certifications": [],
    }


def _workflow_batch(
    tables: dict[str, list[dict[str, str]]],
    tmp_path: Path,
) -> WorkflowBackedIncrementalHiringBatch:
    repository = InMemoryWorkforceBatchRepository(tables, data_root=tmp_path / "synthetic")
    return WorkflowBackedIncrementalHiringBatch(
        tables,
        batch_id="incr_20260615T120000Z_c003",
        cycle=3,
        seed=20260529,
        repository=repository,
    )


def test_workflow_backed_batch_staffing_updates_in_memory_core_tables(tmp_path: Path) -> None:
    tables = _batch_tables()
    batch = _workflow_batch(tables, tmp_path)

    result = batch.staff_selected_position(
        random.Random(17),
        selected_position=tables["adp_positions"][1],
        generated_worker_name=("Avery", "Taylor"),
        business_date=date(2026, 6, 15),
        timestamp="2026-06-15T12:00:00Z",
        step=1,
    )

    assert result.staffing_result.status == "completed"
    assert tables["adp_workers"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_workers"][-1]["worker_display_name"] == "Avery Taylor"
    assert tables["adp_worker_assignments"][-1]["assignment_id"] == "ASN000002"
    assert tables["adp_worker_assignments"][-1]["position_id"] == "POS00002"
    assert tables["adp_positions"][1]["position_status"] == "filled"
    assert tables["adp_positions"][1]["worker_id"] == "WKR00002"
    assert len(batch.repository.read_workforce_operation_audits()) == 1
    assert batch.repository.read_metadata("generation_status.json")["generation_mode"] == "workflow"
    assert not batch.repository.audit_path.exists()


def test_workflow_backed_batch_adds_side_rows_to_same_in_memory_batch(tmp_path: Path) -> None:
    tables = _batch_tables()
    batch = _workflow_batch(tables, tmp_path)

    result = batch.staff_selected_position(
        random.Random(19),
        selected_position=tables["adp_positions"][1],
        generated_worker_name="Avery Taylor",
        business_date=date(2026, 6, 15),
        timestamp="2026-06-15T12:00:00Z",
    )

    assert result.staffing_result.status == "completed"
    assert set(result.side_rows) == {
        "adp_employment_status_history",
        "adp_compensation",
        "adp_hiring_events",
        "adp_managers",
        "adp_benefit_enrollments",
        "adp_pto_balances",
        "adp_training_records",
        "adp_compliance_certifications",
    }
    assert tables["adp_employment_status_history"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_compensation"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_hiring_events"][-1]["position_id"] == "POS00002"
    assert tables["adp_managers"][-1]["manager_worker_id"] == "WKR00001"
    assert tables["adp_benefit_enrollments"][-1]["ingestion_batch_id"] == "incr_20260615T120000Z_c003"
    assert tables["adp_pto_balances"][-1]["ending_balance_hours"] == "8.00"
    assert tables["adp_training_records"][-1]["course_code"] == "TR-GMP"
    assert tables["adp_compliance_certifications"][-1]["certification_code"] == "GMP"


def test_workflow_backed_batch_blocks_repeated_staffing_of_same_position(tmp_path: Path) -> None:
    tables = _batch_tables()
    batch = _workflow_batch(tables, tmp_path)
    selected_position = tables["adp_positions"][1]
    first = batch.staff_selected_position(
        random.Random(23),
        selected_position=selected_position,
        generated_worker_name="Avery Taylor",
        business_date=date(2026, 6, 15),
        timestamp="2026-06-15T12:00:00Z",
    )
    counts_after_first = {table_name: len(rows) for table_name, rows in tables.items()}

    second = batch.staff_selected_position(
        random.Random(23),
        selected_position=selected_position,
        generated_worker_name="Riley Lee",
        business_date=date(2026, 6, 16),
        timestamp="2026-06-16T12:00:00Z",
    )

    assert first.staffing_result.status == "completed"
    assert second.staffing_result.status == "blocked"
    assert "Position status must be open; found filled." in second.staffing_result.metadata["blocking_errors"]
    assert {table_name: len(rows) for table_name, rows in tables.items()} == counts_after_first


def test_default_incremental_new_hire_path_does_not_use_workflow_batch(monkeypatch) -> None:
    tables = _batch_tables()

    def fail_if_called(*args, **kwargs):
        raise AssertionError("direct new-hire helper should not use the workflow batch")

    monkeypatch.setattr(WorkflowBackedIncrementalHiringBatch, "staff_selected_position", fail_if_called)
    actions: list[dict[str, str]] = []

    worker_id = _append_new_hire(
        random.Random(29),
        tables,
        "incr_20260615T120000Z_c003",
        "2026-06-15T12:00:00Z",
        date(2026, 6, 15),
        actions,
    )

    assert worker_id == "WKR00002"
    assert tables["adp_positions"][1]["position_status"] == "filled"
    assert tables["adp_workers"][-1]["worker_id"] == "WKR00002"
    assert actions == [{"action": "new_hire", "worker_id": "WKR00002", "position_id": "POS00002"}]


def test_workflow_backed_new_hire_wrapper_adds_compatible_action(tmp_path: Path) -> None:
    tables = _batch_tables()
    batch = _workflow_batch(tables, tmp_path)
    actions: list[dict[str, str]] = []

    worker_id = _append_new_hire_workflow_backed(
        random.Random(31),
        tables,
        batch,
        "2026-06-15T12:00:00Z",
        date(2026, 6, 15),
        actions,
        step=0,
    )

    assert worker_id == "WKR00002"
    assert tables["adp_positions"][1]["position_status"] == "filled"
    assert tables["adp_workers"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_worker_assignments"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_hiring_events"][-1]["worker_id"] == "WKR00002"
    assert actions == [{"action": "new_hire", "worker_id": "WKR00002", "position_id": "POS00002"}]


def _patch_run_incremental_io(monkeypatch, tmp_path: Path, tables: dict[str, list[dict[str, str]]]) -> None:
    class ExistingPath:
        def exists(self) -> bool:
            return True

    monkeypatch.setattr(incremental_mutations, "ensure_data_roots", lambda root: None)
    monkeypatch.setattr(incremental_mutations, "csv_path", lambda *args, **kwargs: ExistingPath())
    monkeypatch.setattr(
        incremental_mutations,
        "generate_all",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("seed generation should not run")),
    )
    monkeypatch.setattr(incremental_mutations, "_load_tables", lambda root: tables)
    monkeypatch.setattr(incremental_mutations, "_write_tables", lambda root, loaded_tables: None)
    monkeypatch.setattr(incremental_mutations, "table_inventory", lambda root: [])
    monkeypatch.setattr(incremental_mutations, "write_generation_status", lambda status, root: None)
    monkeypatch.setattr(incremental_mutations, "write_json", lambda path, payload: None)
    monkeypatch.setattr(incremental_mutations, "append_run_history", lambda payload, root: None)
    monkeypatch.setattr(incremental_mutations, "now_utc_iso", lambda: "2026-06-15T12:00:00Z")
    monkeypatch.setattr(incremental_mutations, "_latest_watermark_date", lambda loaded_tables: date(2026, 6, 14))
    for name in [
        "_terminate_worker",
        "_transfer_worker",
        "_promote_worker",
        "_compensation_change",
        "_manager_change",
        "_timecard_correction",
        "_pto_change",
        "_payroll_adjustment",
        "_training_change",
        "_adaptive_changes",
    ]:
        monkeypatch.setattr(incremental_mutations, name, lambda *args, **kwargs: None)


def test_run_incremental_uses_workflow_hiring_by_default(monkeypatch, tmp_path: Path) -> None:
    tables: dict[str, list[dict[str, str]]] = {"adp_workers": [{"worker_id": "WKR00001"}]}
    _patch_run_incremental_io(monkeypatch, tmp_path, tables)
    calls = {"workflow": 0}

    def direct_hire(*args, **kwargs):
        raise AssertionError("direct hiring should not run by default")

    def workflow_hire(rng, loaded_tables, hiring_batch, timestamp, business_date, actions, *, step=None):
        calls["workflow"] += 1
        assert isinstance(hiring_batch, WorkflowBackedIncrementalHiringBatch)
        assert step == 0
        actions.append({"action": "new_hire", "worker_id": "WKR-WORKFLOW", "position_id": "POS-WORKFLOW"})
        return "WKR-WORKFLOW"

    monkeypatch.setattr(incremental_mutations, "_append_new_hire", direct_hire)
    monkeypatch.setattr(incremental_mutations, "_append_new_hire_workflow_backed", workflow_hire)

    result = incremental_mutations.run_incremental(
        root=tmp_path,
        seed=42,
        scale=1,
        cycle=1,
        workflow_backed_transfer=False,
        workflow_backed_termination=False,
    )

    assert calls["workflow"] == 1
    assert result["actions"] == [
        {"action": "new_hire", "worker_id": "WKR-WORKFLOW", "position_id": "POS-WORKFLOW"}
    ]


def test_run_incremental_uses_direct_hiring_when_explicitly_disabled(monkeypatch, tmp_path: Path) -> None:
    tables: dict[str, list[dict[str, str]]] = {"adp_workers": [{"worker_id": "WKR00001"}]}
    _patch_run_incremental_io(monkeypatch, tmp_path, tables)
    calls = {"direct": 0}

    def direct_hire(rng, loaded_tables, batch_id, timestamp, business_date, actions):
        calls["direct"] += 1
        actions.append({"action": "new_hire", "worker_id": "WKR-DIRECT", "position_id": "POS-DIRECT"})
        return "WKR-DIRECT"

    def workflow_hire(*args, **kwargs):
        raise AssertionError("workflow-backed hiring should not run when explicitly disabled")

    monkeypatch.setattr(incremental_mutations, "_append_new_hire", direct_hire)
    monkeypatch.setattr(incremental_mutations, "_append_new_hire_workflow_backed", workflow_hire)

    result = incremental_mutations.run_incremental(
        root=tmp_path,
        seed=42,
        scale=1,
        cycle=1,
        workflow_backed_hiring=False,
        workflow_backed_transfer=False,
        workflow_backed_termination=False,
    )

    assert calls["direct"] == 1
    assert result["actions"] == [{"action": "new_hire", "worker_id": "WKR-DIRECT", "position_id": "POS-DIRECT"}]


def _hiring_summary(tables: dict[str, list[dict[str, str]]]) -> dict[str, object]:
    positions = tables["adp_positions"]
    return {
        "workers": len(tables["adp_workers"]),
        "assignments": len(tables["adp_worker_assignments"]),
        "open_positions": sum(1 for row in positions if row.get("position_status") == "open"),
        "filled_positions": sum(1 for row in positions if row.get("position_status") == "filled"),
        "hiring_events": len(tables["adp_hiring_events"]),
        "compensation": len(tables["adp_compensation"]),
        "benefit_enrollments": len(tables["adp_benefit_enrollments"]),
        "pto_balances": len(tables["adp_pto_balances"]),
        "training_records": len(tables["adp_training_records"]),
        "compliance_certifications": len(tables["adp_compliance_certifications"]),
    }


def _summary_delta(before: dict[str, object], after: dict[str, object]) -> dict[str, object]:
    return {key: after[key] - before[key] for key in before}


def test_direct_and_workflow_backed_single_hire_have_operational_parity(tmp_path: Path) -> None:
    direct_tables = _batch_tables()
    workflow_tables = deepcopy(direct_tables)
    direct_actions: list[dict[str, str]] = []
    workflow_actions: list[dict[str, str]] = []
    before_direct = _hiring_summary(direct_tables)
    before_workflow = _hiring_summary(workflow_tables)
    workflow_batch = _workflow_batch(workflow_tables, tmp_path)

    direct_worker_id = _append_new_hire(
        random.Random(37),
        direct_tables,
        "incr_20260615T120000Z_c003",
        "2026-06-15T12:00:00Z",
        date(2026, 6, 15),
        direct_actions,
    )
    workflow_worker_id = _append_new_hire_workflow_backed(
        random.Random(37),
        workflow_tables,
        workflow_batch,
        "2026-06-15T12:00:00Z",
        date(2026, 6, 15),
        workflow_actions,
        step=0,
    )

    assert direct_worker_id == workflow_worker_id == "WKR00002"
    assert direct_actions == workflow_actions == [
        {"action": "new_hire", "worker_id": "WKR00002", "position_id": "POS00002"}
    ]
    assert _summary_delta(before_direct, _hiring_summary(direct_tables)) == _summary_delta(
        before_workflow,
        _hiring_summary(workflow_tables),
    )
    assert _summary_delta(before_workflow, _hiring_summary(workflow_tables)) == {
        "workers": 1,
        "assignments": 1,
        "open_positions": -1,
        "filled_positions": 1,
        "hiring_events": 1,
        "compensation": 1,
        "benefit_enrollments": 1,
        "pto_balances": 1,
        "training_records": 1,
        "compliance_certifications": 1,
    }

    # Intentional difference: workflow-backed hiring records pending workflow audit
    # metadata in the in-memory batch repository; direct mutation has no audit.
    audits = workflow_batch.repository.read_workforce_operation_audits()
    assert len(audits) == 1
    assert audits[0]["operation_type"] == "position_staffing"
    assert audits[0]["trigger"] == "automation"
    assert audits[0]["source"] == "incremental_mutations"


def _root_hiring_summary(root: Path) -> dict[str, object]:
    return _hiring_summary(
        {
            "adp_workers": read_csv(csv_path("adp", "adp_workers", root)),
            "adp_worker_assignments": read_csv(csv_path("adp", "adp_worker_assignments", root)),
            "adp_positions": read_csv(csv_path("adp", "adp_positions", root)),
            "adp_hiring_events": read_csv(csv_path("adp", "adp_hiring_events", root)),
            "adp_compensation": read_csv(csv_path("adp", "adp_compensation", root)),
            "adp_benefit_enrollments": read_csv(csv_path("adp", "adp_benefit_enrollments", root)),
            "adp_pto_balances": read_csv(csv_path("adp", "adp_pto_balances", root)),
            "adp_training_records": read_csv(csv_path("adp", "adp_training_records", root)),
            "adp_compliance_certifications": read_csv(csv_path("adp", "adp_compliance_certifications", root)),
        }
    )


def _new_hire_actions(result: dict[str, object]) -> list[dict[str, object]]:
    actions = result["actions"]
    assert isinstance(actions, list)
    return [action for action in actions if action.get("action") == "new_hire"]


def test_direct_and_workflow_backed_incremental_runs_have_summary_parity(tmp_path: Path) -> None:
    assert inspect.signature(incremental_mutations.run_incremental).parameters["workflow_backed_hiring"].default is True

    baseline_root = tmp_path / "baseline"
    direct_root = tmp_path / "direct"
    workflow_root = tmp_path / "workflow"
    generate_all(root=baseline_root, seed=42, profile="demo", start_date="2026-01-01", end_date="2026-05-29")
    shutil.copytree(baseline_root, direct_root)
    shutil.copytree(baseline_root, workflow_root)
    before_direct = _root_hiring_summary(direct_root)
    before_workflow = _root_hiring_summary(workflow_root)

    direct_result = incremental_mutations.run_incremental(
        root=direct_root,
        seed=99,
        cycle=4,
        scale=1,
        workflow_backed_hiring=False,
        workflow_backed_transfer=False,
        workflow_backed_termination=False,
    )
    workflow_result = incremental_mutations.run_incremental(
        root=workflow_root,
        seed=99,
        cycle=4,
        scale=1,
        workflow_backed_transfer=False,
        workflow_backed_termination=False,
    )
    direct_validation = validate_all(root=direct_root)
    workflow_validation = validate_all(root=workflow_root)

    assert direct_result["action_count"] == workflow_result["action_count"]
    assert [
        {key: action[key] for key in ["action", "worker_id", "position_id"]}
        for action in _new_hire_actions(direct_result)
    ] == [
        {key: action[key] for key in ["action", "worker_id", "position_id"]}
        for action in _new_hire_actions(workflow_result)
    ]
    assert _summary_delta(before_direct, _root_hiring_summary(direct_root)) == _summary_delta(
        before_workflow,
        _root_hiring_summary(workflow_root),
    )
    assert direct_validation["validation_status"] == "passed"
    assert workflow_validation["validation_status"] == "passed"
    assert direct_validation["error_count"] == 0
    assert workflow_validation["error_count"] == 0
    assert not (metadata_root(direct_root) / "workforce_operations.json").exists()

    audit_payload = read_json(metadata_root(workflow_root) / "workforce_operations.json")
    operations = audit_payload["operations"]
    new_hires = _new_hire_actions(workflow_result)
    assert workflow_result["workflow_backed_hiring"] is True
    assert workflow_result["workflow_hiring_audit_count"] == len(new_hires) == len(operations)
    assert workflow_result["workforce_operations_path"] == str(metadata_root(workflow_root) / "workforce_operations.json")
    operation = operations[0]
    assert operation["operation_type"] == "position_staffing"
    assert operation["trigger"] == "automation"
    assert operation["source"] == "incremental_mutations"
    assert operation["request_id"] == workflow_result["generation_run_id"]
    assert operation["metadata"]["batch_id"] == workflow_result["generation_run_id"]
    assert operation["metadata"]["cycle"] == 4
    assert operation["metadata"]["seed"] == 99
    assert operation["metadata"]["workflow_backed_hiring"] is True
    assert operation["metadata"]["worker_id"] == new_hires[0]["worker_id"]
    assert operation["metadata"]["position_id"] == new_hires[0]["position_id"]
    assert operation["metadata"]["assignment_id"]


def test_persist_workflow_hiring_audits_appends_pending_operations(tmp_path: Path) -> None:
    tables = _batch_tables()
    tables["adp_positions"].append(
        {
            "position_id": "POS00003",
            "company_id": "CMP-US",
            "site_id": "SITE-ALACHUA",
            "department_id": "DPT0001",
            "job_profile_id": "JP-MFG-OP1",
            "position_status": "open",
            "opened_date": "2026-05-01",
            "worker_id": "",
            "planned_fte": "1.00",
        }
    )
    batch = _workflow_batch(tables, tmp_path)
    batch.staff_selected_position(
        random.Random(41),
        selected_position=tables["adp_positions"][1],
        generated_worker_name="Avery Taylor",
        business_date=date(2026, 6, 15),
        timestamp="2026-06-15T12:00:00Z",
    )
    batch.staff_selected_position(
        random.Random(43),
        selected_position=tables["adp_positions"][2],
        generated_worker_name="Riley Lee",
        business_date=date(2026, 6, 16),
        timestamp="2026-06-16T12:00:00Z",
    )

    persisted = _persist_workflow_hiring_audits(
        tmp_path / "synthetic",
        batch,
        batch_id="incr_20260615T120000Z_c003",
        cycle=3,
        seed=20260529,
    )
    payload = read_json(tmp_path / "synthetic" / "metadata" / "workforce_operations.json")

    assert persisted == 2
    assert len(payload["operations"]) == 2
    assert [operation["metadata"]["position_id"] for operation in payload["operations"]] == ["POS00002", "POS00003"]
    assert {operation["metadata"]["batch_id"] for operation in payload["operations"]} == {
        "incr_20260615T120000Z_c003"
    }
