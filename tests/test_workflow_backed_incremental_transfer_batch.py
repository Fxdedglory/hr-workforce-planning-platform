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
    WorkflowBackedIncrementalTransferBatch,
    _persist_workflow_transfer_audits,
    _transfer_worker,
    _transfer_worker_workflow_backed,
)
from scripts.simulator_common import csv_path, metadata_root, read_csv, read_json
from scripts.simulator_generator import generate_all
from scripts.validate_hr_data import validate_all


def _transfer_tables() -> dict[str, list[dict[str, str]]]:
    return {
        "adp_workers": [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Morgan Manager",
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
            }
        ],
        "adp_departments": [
            {
                "department_id": "DPT0001",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_name": "Manufacturing",
            },
            {
                "department_id": "DPT0002",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_name": "Quality",
            },
        ],
        "adp_sites": [{"site_id": "SITE-ALACHUA", "country": "United States", "currency": "USD"}],
        "adp_job_profiles": [
            {
                "job_profile_id": "JP-MGR",
                "job_title": "Manufacturing Manager",
                "job_level": "L5",
                "pay_type": "salary",
                "controlled_role_flag": "false",
            }
        ],
        "adp_transfer_events": [],
    }


def _workflow_transfer_batch(
    tables: dict[str, list[dict[str, str]]],
    tmp_path: Path,
) -> WorkflowBackedIncrementalTransferBatch:
    repository = InMemoryWorkforceBatchRepository(tables, data_root=tmp_path / "synthetic")
    return WorkflowBackedIncrementalTransferBatch(
        tables,
        batch_id="incr_20260701T120000Z_c004",
        cycle=4,
        seed=20260529,
        repository=repository,
    )


def _transfer_summary(tables: dict[str, list[dict[str, str]]], worker_id: str = "WKR00001") -> dict[str, object]:
    assignments = tables["adp_worker_assignments"]
    positions = tables["adp_positions"]
    transfer_events = tables["adp_transfer_events"]
    current_assignments = [
        row for row in assignments if row.get("worker_id") == worker_id and row.get("is_current") == "true"
    ]
    closed_assignments = [
        row for row in assignments if row.get("worker_id") == worker_id and row.get("assignment_status") == "closed"
    ]
    old_position = next(row for row in positions if row.get("position_id") == "POS00001")
    newest_assignment = assignments[-1]
    newest_position = positions[-1]
    newest_transfer_event = transfer_events[-1] if transfer_events else {}
    return {
        "worker_count": len(tables["adp_workers"]),
        "assignment_count": len(assignments),
        "position_count": len(positions),
        "transfer_event_count": len(transfer_events),
        "current_assignment_count": len(current_assignments),
        "closed_assignment_count": len(closed_assignments),
        "old_assignment_closed": assignments[0].get("assignment_status") == "closed",
        "old_assignment_not_current": assignments[0].get("is_current") == "false",
        "old_position_reopened": old_position.get("position_status") == "open",
        "new_assignment_worker_id": newest_assignment.get("worker_id"),
        "new_assignment_department_id": newest_assignment.get("department_id"),
        "new_assignment_current": newest_assignment.get("is_current"),
        "new_position_department_id": newest_position.get("department_id"),
        "new_position_filled": newest_position.get("position_status") == "filled",
        "transfer_event_worker_id": newest_transfer_event.get("worker_id"),
        "transfer_event_to_department_id": newest_transfer_event.get("to_department_id"),
    }


def _summary_delta(before: dict[str, object], after: dict[str, object]) -> dict[str, int]:
    count_keys = ["worker_count", "assignment_count", "position_count", "transfer_event_count"]
    return {key: int(after[key]) - int(before[key]) for key in count_keys}


def _root_transfer_summary(root: Path, worker_id: str) -> dict[str, object]:
    workers = read_csv(csv_path("adp", "adp_workers", root))
    assignments = read_csv(csv_path("adp", "adp_worker_assignments", root))
    positions = read_csv(csv_path("adp", "adp_positions", root))
    transfer_events = read_csv(csv_path("adp", "adp_transfer_events", root))
    worker_assignments = [row for row in assignments if row.get("worker_id") == worker_id]
    current_assignments = [row for row in worker_assignments if row.get("is_current") == "true"]
    closed_assignments = [row for row in worker_assignments if row.get("assignment_status") == "closed"]
    worker_transfer_events = [row for row in transfer_events if row.get("worker_id") == worker_id]
    latest_event = worker_transfer_events[-1] if worker_transfer_events else {}
    target_department_id = latest_event.get("to_department_id", "")
    target_positions = [
        row
        for row in positions
        if row.get("department_id") == target_department_id and row.get("position_status") == "filled"
    ]
    return {
        "worker_count": len(workers),
        "assignment_count": len(assignments),
        "position_count": len(positions),
        "transfer_event_count": len(transfer_events),
        "current_assignment_count": len(current_assignments),
        "closed_assignment_count": len(closed_assignments),
        "latest_transfer_worker_id": latest_event.get("worker_id"),
        "latest_transfer_to_department_id": target_department_id,
        "target_filled_position_count": len(target_positions),
    }


def _transfer_actions(result: dict[str, object]) -> list[dict[str, object]]:
    actions = result["actions"]
    assert isinstance(actions, list)
    return [action for action in actions if action.get("action") == "transfer"]


def test_workflow_backed_transfer_batch_updates_in_memory_tables(tmp_path: Path) -> None:
    tables = _transfer_tables()
    batch = _workflow_transfer_batch(tables, tmp_path)

    result = batch.transfer_selected_assignment(
        selected_assignment=tables["adp_worker_assignments"][0],
        target_department=tables["adp_departments"][1],
        business_date=date(2026, 7, 1),
        timestamp="2026-07-01T12:00:00Z",
        step=0,
    )

    assert result.transfer_result.status == "completed"
    assert tables["adp_worker_assignments"][0]["assignment_status"] == "closed"
    assert tables["adp_worker_assignments"][0]["effective_end_date"] == "2026-06-30"
    assert tables["adp_worker_assignments"][0]["is_current"] == "false"
    assert tables["adp_positions"][0]["position_status"] == "open"
    assert tables["adp_positions"][-1]["position_id"] == "POS00002"
    assert tables["adp_positions"][-1]["department_id"] == "DPT0002"
    assert tables["adp_positions"][-1]["position_status"] == "filled"
    assert tables["adp_worker_assignments"][-1]["assignment_id"] == "ASN000002"
    assert tables["adp_worker_assignments"][-1]["worker_id"] == "WKR00001"
    assert tables["adp_worker_assignments"][-1]["department_id"] == "DPT0002"
    assert tables["adp_worker_assignments"][-1]["is_current"] == "true"
    assert tables["adp_transfer_events"][-1]["transfer_event_id"] == "TRN00001"
    assert tables["adp_transfer_events"][-1]["to_department_id"] == "DPT0002"
    assert len(batch.repository.read_workforce_operation_audits()) == 1
    assert batch.repository.read_workforce_operation_audits()[0]["operation_type"] == "worker_transfer"
    assert batch.repository.read_metadata("generation_status.json")["generation_mode"] == "workflow"
    assert not batch.repository.audit_path.exists()


def test_workflow_backed_transfer_wrapper_preserves_action_shape(tmp_path: Path) -> None:
    tables = _transfer_tables()
    batch = _workflow_transfer_batch(tables, tmp_path)
    actions: list[dict[str, str]] = []

    worker_id = _transfer_worker_workflow_backed(
        random.Random(17),
        tables,
        batch,
        "2026-07-01T12:00:00Z",
        date(2026, 7, 1),
        actions,
        step=0,
    )

    assert worker_id == "WKR00001"
    assert actions == [{"action": "transfer", "worker_id": "WKR00001", "to_department_id": "DPT0002"}]
    assert tables["adp_transfer_events"][-1]["worker_id"] == "WKR00001"


def test_workflow_backed_transfer_blocks_repeated_stale_transfer(tmp_path: Path) -> None:
    tables = _transfer_tables()
    batch = _workflow_transfer_batch(tables, tmp_path)
    selected_assignment = tables["adp_worker_assignments"][0]
    target_department = tables["adp_departments"][1]
    first = batch.transfer_selected_assignment(
        selected_assignment=selected_assignment,
        target_department=target_department,
        business_date=date(2026, 7, 1),
        timestamp="2026-07-01T12:00:00Z",
    )
    counts_after_first = {table_name: len(rows) for table_name, rows in tables.items()}

    second = batch.transfer_selected_assignment(
        selected_assignment=selected_assignment,
        target_department=target_department,
        business_date=date(2026, 7, 2),
        timestamp="2026-07-02T12:00:00Z",
    )

    assert first.transfer_result.status == "completed"
    assert second.transfer_result.status == "blocked"
    assert "Target department must differ from current department." in second.transfer_result.metadata["blocking_errors"]
    assert {table_name: len(rows) for table_name, rows in tables.items()} == counts_after_first
    assert sum(1 for row in tables["adp_worker_assignments"] if row.get("is_current") == "true") == 1


def test_persist_workflow_transfer_audits_appends_pending_operations(tmp_path: Path) -> None:
    tables = _transfer_tables()
    batch = _workflow_transfer_batch(tables, tmp_path)
    batch.transfer_selected_assignment(
        selected_assignment=tables["adp_worker_assignments"][0],
        target_department=tables["adp_departments"][1],
        business_date=date(2026, 7, 1),
        timestamp="2026-07-01T12:00:00Z",
    )

    persisted = _persist_workflow_transfer_audits(
        tmp_path / "synthetic",
        batch,
        batch_id="incr_20260701T120000Z_c004",
        cycle=4,
        seed=20260529,
    )
    payload = read_json(tmp_path / "synthetic" / "metadata" / "workforce_operations.json")

    assert persisted == 1
    assert len(payload["operations"]) == 1
    operation = payload["operations"][0]
    assert operation["operation_type"] == "worker_transfer"
    assert operation["trigger"] == "automation"
    assert operation["source"] == "incremental_mutations"
    assert operation["metadata"]["batch_id"] == "incr_20260701T120000Z_c004"
    assert operation["metadata"]["cycle"] == 4
    assert operation["metadata"]["seed"] == 20260529
    assert operation["metadata"]["workflow_backed_transfer"] is True
    assert operation["metadata"]["worker_id"] == "WKR00001"
    assert operation["metadata"]["transfer_event_id"] == "TRN00001"


def test_direct_transfer_mutation_remains_available() -> None:
    tables = _transfer_tables()
    actions: list[dict[str, str]] = []

    worker_id = _transfer_worker(
        random.Random(19),
        tables,
        "incr_20260701T120000Z_c004",
        "2026-07-01T12:00:00Z",
        date(2026, 7, 1),
        actions,
    )

    assert worker_id == "WKR00001"
    assert actions == [{"action": "transfer", "worker_id": "WKR00001", "to_department_id": "DPT0002"}]
    assert tables["adp_worker_assignments"][0]["is_current"] == "false"
    assert tables["adp_worker_assignments"][-1]["is_current"] == "true"
    assert tables["adp_transfer_events"][-1]["transfer_event_id"] == "TRN00001"


def test_direct_and_workflow_backed_single_transfer_have_operational_parity(tmp_path: Path) -> None:
    direct_tables = _transfer_tables()
    workflow_tables = deepcopy(direct_tables)
    direct_actions: list[dict[str, str]] = []
    workflow_actions: list[dict[str, str]] = []
    before_direct = _transfer_summary(direct_tables)
    before_workflow = _transfer_summary(workflow_tables)
    workflow_batch = _workflow_transfer_batch(workflow_tables, tmp_path)

    direct_worker_id = _transfer_worker(
        random.Random(23),
        direct_tables,
        "incr_20260701T120000Z_c004",
        "2026-07-01T12:00:00Z",
        date(2026, 7, 1),
        direct_actions,
    )
    workflow_worker_id = _transfer_worker_workflow_backed(
        random.Random(23),
        workflow_tables,
        workflow_batch,
        "2026-07-01T12:00:00Z",
        date(2026, 7, 1),
        workflow_actions,
        step=0,
    )
    after_direct = _transfer_summary(direct_tables)
    after_workflow = _transfer_summary(workflow_tables)

    assert direct_worker_id == workflow_worker_id == "WKR00001"
    assert direct_actions == workflow_actions == [
        {"action": "transfer", "worker_id": "WKR00001", "to_department_id": "DPT0002"}
    ]
    assert _summary_delta(before_direct, after_direct) == _summary_delta(before_workflow, after_workflow)
    assert _summary_delta(before_workflow, after_workflow) == {
        "worker_count": 0,
        "assignment_count": 1,
        "position_count": 1,
        "transfer_event_count": 1,
    }
    for key in [
        "current_assignment_count",
        "closed_assignment_count",
        "old_assignment_closed",
        "old_assignment_not_current",
        "old_position_reopened",
        "new_assignment_worker_id",
        "new_assignment_department_id",
        "new_assignment_current",
        "new_position_department_id",
        "new_position_filled",
        "transfer_event_worker_id",
        "transfer_event_to_department_id",
    ]:
        assert after_direct[key] == after_workflow[key]
    assert after_workflow["current_assignment_count"] == 1
    assert after_workflow["closed_assignment_count"] == 1
    assert after_workflow["old_assignment_closed"] is True
    assert after_workflow["old_position_reopened"] is True
    assert after_workflow["new_position_filled"] is True

    # Intentional difference: workflow-backed transfer records pending workflow
    # audit metadata in the in-memory batch repository; direct mutation has no
    # corresponding audit surface.
    audits = workflow_batch.repository.read_workforce_operation_audits()
    assert len(audits) == 1
    assert audits[0]["operation_type"] == "worker_transfer"
    assert audits[0]["trigger"] == "automation"
    assert audits[0]["source"] == "incremental_mutations"


def test_direct_and_workflow_backed_incremental_transfer_runs_have_summary_parity(tmp_path: Path) -> None:
    assert inspect.signature(incremental_mutations.run_incremental).parameters["workflow_backed_transfer"].default is True

    baseline_root = tmp_path / "baseline"
    direct_root = tmp_path / "direct"
    workflow_root = tmp_path / "workflow"
    generate_all(root=baseline_root, seed=42, profile="demo", start_date="2026-01-01", end_date="2026-05-29")
    shutil.copytree(baseline_root, direct_root)
    shutil.copytree(baseline_root, workflow_root)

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
        workflow_backed_hiring=False,
        workflow_backed_termination=False,
    )
    direct_validation = validate_all(root=direct_root)
    workflow_validation = validate_all(root=workflow_root)
    direct_transfer_actions = _transfer_actions(direct_result)
    workflow_transfer_actions = _transfer_actions(workflow_result)

    assert direct_result["action_count"] == workflow_result["action_count"]
    assert [
        {key: action[key] for key in ["action", "worker_id", "to_department_id"]}
        for action in direct_transfer_actions
    ] == [
        {key: action[key] for key in ["action", "worker_id", "to_department_id"]}
        for action in workflow_transfer_actions
    ]
    assert len(direct_transfer_actions) == len(workflow_transfer_actions) == 1
    transfer_worker_id = str(direct_transfer_actions[0]["worker_id"])
    before_summary = _root_transfer_summary(baseline_root, transfer_worker_id)
    direct_summary = _root_transfer_summary(direct_root, transfer_worker_id)
    workflow_summary = _root_transfer_summary(workflow_root, transfer_worker_id)

    assert _summary_delta(before_summary, direct_summary) == _summary_delta(before_summary, workflow_summary)
    assert direct_summary["current_assignment_count"] == workflow_summary["current_assignment_count"] == 1
    assert direct_summary["closed_assignment_count"] == workflow_summary["closed_assignment_count"]
    assert direct_summary["latest_transfer_worker_id"] == workflow_summary["latest_transfer_worker_id"] == transfer_worker_id
    assert direct_summary["latest_transfer_to_department_id"] == workflow_summary["latest_transfer_to_department_id"]
    assert direct_summary["target_filled_position_count"] == workflow_summary["target_filled_position_count"]
    assert direct_validation["validation_status"] == "passed"
    assert workflow_validation["validation_status"] == "passed"
    assert direct_validation["error_count"] == 0
    assert workflow_validation["error_count"] == 0
    assert not (metadata_root(direct_root) / "workforce_operations.json").exists()

    audit_payload = read_json(metadata_root(workflow_root) / "workforce_operations.json")
    operations = audit_payload["operations"]
    assert workflow_result["workflow_backed_transfer"] is True
    assert workflow_result["workflow_transfer_audit_count"] == len(operations) == 1
    assert workflow_result["workforce_operations_path"] == str(metadata_root(workflow_root) / "workforce_operations.json")
    operation = operations[0]
    assert operation["operation_type"] == "worker_transfer"
    assert operation["trigger"] == "automation"
    assert operation["source"] == "incremental_mutations"
    assert operation["request_id"] == workflow_result["generation_run_id"]
    assert operation["metadata"]["batch_id"] == workflow_result["generation_run_id"]
    assert operation["metadata"]["cycle"] == 4
    assert operation["metadata"]["seed"] == 99
    assert operation["metadata"]["workflow_backed_transfer"] is True
    assert operation["metadata"]["worker_id"] == transfer_worker_id
    assert operation["metadata"]["transfer_event_id"]


def _patch_run_incremental_io(monkeypatch, tables: dict[str, list[dict[str, str]]]) -> None:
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
    monkeypatch.setattr(incremental_mutations, "now_utc_iso", lambda: "2026-07-01T12:00:00Z")
    monkeypatch.setattr(incremental_mutations, "_latest_watermark_date", lambda loaded_tables: date(2026, 6, 30))
    for name in [
        "_append_new_hire_workflow_backed",
        "_append_new_hire",
        "_terminate_worker",
        "_promote_worker",
        "_compensation_change",
        "_manager_change",
        "_timecard_correction",
        "_pto_change",
        "_payroll_adjustment",
        "_training_change",
        "_adaptive_changes",
        "_persist_workflow_hiring_audits",
        "_persist_workflow_transfer_audits",
    ]:
        monkeypatch.setattr(incremental_mutations, name, lambda *args, **kwargs: None)


def test_run_incremental_uses_workflow_transfer_by_default(monkeypatch, tmp_path: Path) -> None:
    assert inspect.signature(incremental_mutations.run_incremental).parameters["workflow_backed_transfer"].default is True
    tables: dict[str, list[dict[str, str]]] = {"adp_workers": [{"worker_id": "WKR00001"}]}
    _patch_run_incremental_io(monkeypatch, tables)
    calls = {"workflow": 0}

    def direct_transfer(*args, **kwargs):
        raise AssertionError("direct transfer should not run by default")

    def workflow_transfer(rng, loaded_tables, transfer_batch, timestamp, business_date, actions, *, step=None):
        calls["workflow"] += 1
        assert isinstance(transfer_batch, WorkflowBackedIncrementalTransferBatch)
        assert step == 0
        actions.append({"action": "transfer", "worker_id": "WKR-WORKFLOW", "to_department_id": "DPT-WORKFLOW"})
        return "WKR-WORKFLOW"

    monkeypatch.setattr(incremental_mutations, "_transfer_worker", direct_transfer)
    monkeypatch.setattr(incremental_mutations, "_transfer_worker_workflow_backed", workflow_transfer)
    monkeypatch.setattr(incremental_mutations, "_persist_workflow_transfer_audits", lambda *args, **kwargs: 1)

    result = incremental_mutations.run_incremental(
        root=tmp_path,
        seed=42,
        scale=1,
        cycle=1,
        workflow_backed_termination=False,
    )

    assert calls["workflow"] == 1
    assert result["actions"] == [
        {"action": "transfer", "worker_id": "WKR-WORKFLOW", "to_department_id": "DPT-WORKFLOW"}
    ]
    assert result["workflow_backed_transfer"] is True
    assert result["workflow_transfer_audit_count"] == 1


def test_run_incremental_uses_direct_transfer_when_explicitly_disabled(monkeypatch, tmp_path: Path) -> None:
    tables: dict[str, list[dict[str, str]]] = {"adp_workers": [{"worker_id": "WKR00001"}]}
    _patch_run_incremental_io(monkeypatch, tables)
    calls = {"direct": 0}

    def direct_transfer(rng, loaded_tables, batch_id, timestamp, business_date, actions):
        calls["direct"] += 1
        actions.append({"action": "transfer", "worker_id": "WKR-DIRECT", "to_department_id": "DPT-DIRECT"})
        return "WKR-DIRECT"

    def workflow_transfer(*args, **kwargs):
        raise AssertionError("workflow-backed transfer should not run when explicitly disabled")

    monkeypatch.setattr(incremental_mutations, "_transfer_worker", direct_transfer)
    monkeypatch.setattr(incremental_mutations, "_transfer_worker_workflow_backed", workflow_transfer)

    result = incremental_mutations.run_incremental(
        root=tmp_path,
        seed=42,
        scale=1,
        cycle=1,
        workflow_backed_transfer=False,
        workflow_backed_termination=False,
    )

    assert calls["direct"] == 1
    assert result["actions"] == [{"action": "transfer", "worker_id": "WKR-DIRECT", "to_department_id": "DPT-DIRECT"}]
    assert "workflow_backed_transfer" not in result
