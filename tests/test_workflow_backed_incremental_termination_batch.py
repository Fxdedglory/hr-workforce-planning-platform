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
    WorkflowBackedIncrementalTerminationBatch,
    _persist_workflow_termination_audits,
    _terminate_worker,
    _terminate_worker_workflow_backed,
    build_termination_decision,
)
from scripts.simulator_common import csv_path, metadata_root, read_csv, read_json
from scripts.simulator_generator import generate_all
from scripts.validate_hr_data import validate_all


def _termination_tables() -> dict[str, list[dict[str, str]]]:
    return {
        "adp_workers": [
            {
                "worker_id": "WKR00001",
                "employee_number": "E100001",
                "worker_display_name": "Morgan Manager",
                "first_name": "Morgan",
                "last_name": "Manager",
                "hire_date": "2020-01-01",
                "termination_date": "",
                "current_status": "active",
            }
        ],
        "adp_worker_assignments": [
            {
                "assignment_id": "ASN000009",
                "worker_id": "WKR00001",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "position_id": "POS00009",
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
                "position_id": "POS00009",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "job_profile_id": "JP-MGR",
                "position_code": "P-00009",
                "position_title": "Manufacturing Manager",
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
            }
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
        "adp_managers": [
            {
                "manager_relationship_id": "MGR000001",
                "worker_id": "WKR00001",
                "manager_worker_id": "WKR00002",
                "relationship_type": "primary",
                "effective_start_date": "2020-01-01",
                "effective_end_date": "",
                "is_current": "true",
            }
        ],
        "adp_employment_status_history": [
            {
                "employment_status_history_id": "ESH000009",
                "worker_id": "WKR00001",
                "employment_status": "active",
                "status_reason": "hire",
                "effective_start_date": "2020-01-01",
                "effective_end_date": "",
                "is_current": "true",
            }
        ],
        "adp_termination_events": [
            {
                "termination_event_id": "TER00009",
                "worker_id": "WKR00099",
                "event_date": "2025-01-01",
                "last_day_worked": "2025-01-01",
                "termination_type": "voluntary",
                "termination_reason": "career_growth",
                "eligible_for_rehire": "true",
            }
        ],
    }


def _workflow_termination_batch(
    tables: dict[str, list[dict[str, str]]],
    tmp_path: Path,
) -> WorkflowBackedIncrementalTerminationBatch:
    repository = InMemoryWorkforceBatchRepository(tables, data_root=tmp_path / "synthetic")
    return WorkflowBackedIncrementalTerminationBatch(
        tables,
        batch_id="incr_20260801T120000Z_c005",
        cycle=5,
        seed=20260529,
        repository=repository,
    )


def _termination_summary(tables: dict[str, list[dict[str, str]]], worker_id: str = "WKR00001") -> dict[str, object]:
    workers = tables["adp_workers"]
    assignments = tables["adp_worker_assignments"]
    positions = tables["adp_positions"]
    managers = tables["adp_managers"]
    status_history = tables["adp_employment_status_history"]
    termination_events = tables["adp_termination_events"]
    worker = next(row for row in workers if row.get("worker_id") == worker_id)
    worker_assignments = [row for row in assignments if row.get("worker_id") == worker_id]
    position_ids = {row.get("position_id") for row in worker_assignments}
    worker_positions = [row for row in positions if row.get("position_id") in position_ids]
    manager_relationships = [row for row in managers if row.get("worker_id") == worker_id]
    worker_status_rows = [row for row in status_history if row.get("worker_id") == worker_id]
    worker_termination_events = [row for row in termination_events if row.get("worker_id") == worker_id]
    latest_status = worker_status_rows[-1] if worker_status_rows else {}
    latest_termination_event = worker_termination_events[-1] if worker_termination_events else {}
    latest_position = worker_positions[-1] if worker_positions else {}
    return {
        "worker_count": len(workers),
        "assignment_count": len(assignments),
        "employment_status_history_count": len(status_history),
        "termination_event_count": len(termination_events),
        "terminated_worker_count": sum(1 for row in workers if row.get("current_status") == "terminated"),
        "worker_status": worker.get("current_status"),
        "worker_termination_date": worker.get("termination_date"),
        "current_assignment_count": sum(1 for row in worker_assignments if row.get("is_current") == "true"),
        "closed_assignment_count": sum(1 for row in worker_assignments if row.get("assignment_status") == "closed"),
        "reopened_position_count": sum(1 for row in worker_positions if row.get("position_status") == "open"),
        "latest_position_worker_id": latest_position.get("worker_id", ""),
        "current_manager_count": sum(1 for row in manager_relationships if row.get("is_current") == "true"),
        "closed_manager_count": sum(1 for row in manager_relationships if row.get("is_current") == "false"),
        "latest_status_worker_id": latest_status.get("worker_id"),
        "latest_status": latest_status.get("employment_status"),
        "latest_status_reason": latest_status.get("status_reason"),
        "latest_termination_worker_id": latest_termination_event.get("worker_id"),
        "latest_termination_event_id": latest_termination_event.get("termination_event_id"),
        "latest_termination_reason": latest_termination_event.get("termination_reason"),
    }


def _root_termination_summary(root: Path, worker_id: str) -> dict[str, object]:
    return _termination_summary(
        {
            "adp_workers": read_csv(csv_path("adp", "adp_workers", root)),
            "adp_worker_assignments": read_csv(csv_path("adp", "adp_worker_assignments", root)),
            "adp_positions": read_csv(csv_path("adp", "adp_positions", root)),
            "adp_managers": read_csv(csv_path("adp", "adp_managers", root)),
            "adp_employment_status_history": read_csv(csv_path("adp", "adp_employment_status_history", root)),
            "adp_termination_events": read_csv(csv_path("adp", "adp_termination_events", root)),
        },
        worker_id=worker_id,
    )


def _summary_delta(before: dict[str, object], after: dict[str, object]) -> dict[str, int]:
    count_keys = [
        "worker_count",
        "assignment_count",
        "employment_status_history_count",
        "termination_event_count",
        "terminated_worker_count",
    ]
    return {key: int(after[key]) - int(before[key]) for key in count_keys}


def _termination_actions(result: dict[str, object]) -> list[dict[str, object]]:
    actions = result["actions"]
    assert isinstance(actions, list)
    return [action for action in actions if action.get("action") == "termination"]


def test_build_termination_decision_is_deterministic_for_same_rng_seed() -> None:
    first = build_termination_decision(random.Random(7))
    second = build_termination_decision(random.Random(7))

    assert first == second
    assert first.termination_type in {"voluntary", "involuntary"}
    assert first.termination_reason in {"career_growth", "attendance", "relocation", "performance", "retirement"}
    assert first.employment_status_reason in {"voluntary_resignation", "involuntary", "relocation", "retirement"}
    assert isinstance(first.eligible_for_rehire, bool)


def test_workflow_backed_termination_batch_updates_in_memory_tables(tmp_path: Path) -> None:
    tables = _termination_tables()
    batch = _workflow_termination_batch(tables, tmp_path)

    result = batch.terminate_selected_assignment(
        random.Random(17),
        selected_assignment=tables["adp_worker_assignments"][0],
        business_date=date(2026, 8, 1),
        timestamp="2026-08-01T12:00:00Z",
        step=0,
    )

    assert result.termination_result.status == "completed"
    assert tables["adp_workers"][0]["current_status"] == "terminated"
    assert tables["adp_workers"][0]["termination_date"] == "2026-08-01"
    assert tables["adp_worker_assignments"][0]["assignment_status"] == "closed"
    assert tables["adp_worker_assignments"][0]["effective_end_date"] == "2026-08-01"
    assert tables["adp_worker_assignments"][0]["is_current"] == "false"
    assert tables["adp_positions"][0]["position_status"] == "open"
    assert tables["adp_positions"][0]["opened_date"] == "2026-08-01"
    assert tables["adp_positions"][0]["worker_id"] == ""
    assert tables["adp_managers"][0]["is_current"] == "false"
    assert tables["adp_managers"][0]["effective_end_date"] == "2026-08-01"
    assert tables["adp_employment_status_history"][-1]["employment_status_history_id"] == "ESH000010"
    assert tables["adp_employment_status_history"][-1]["employment_status"] == "terminated"
    assert tables["adp_termination_events"][-1]["termination_event_id"] == "TER00010"
    assert tables["adp_termination_events"][-1]["worker_id"] == "WKR00001"
    assert len(batch.repository.read_workforce_operation_audits()) == 1
    assert batch.repository.read_workforce_operation_audits()[0]["operation_type"] == "worker_termination"
    assert batch.repository.read_workforce_operation_audits()[0]["trigger"] == "automation"
    assert batch.repository.read_workforce_operation_audits()[0]["source"] == "incremental_mutations"
    assert batch.repository.read_metadata("generation_status.json")["generation_mode"] == "workflow"
    assert not batch.repository.audit_path.exists()


def test_workflow_backed_termination_wrapper_preserves_action_shape(tmp_path: Path) -> None:
    tables = _termination_tables()
    batch = _workflow_termination_batch(tables, tmp_path)
    actions: list[dict[str, str]] = []

    worker_id = _terminate_worker_workflow_backed(
        random.Random(19),
        tables,
        batch,
        "2026-08-01T12:00:00Z",
        date(2026, 8, 1),
        actions,
        step=0,
    )

    assert worker_id == "WKR00001"
    assert actions == [{"action": "termination", "worker_id": "WKR00001"}]
    assert tables["adp_termination_events"][-1]["worker_id"] == "WKR00001"


def test_workflow_backed_termination_blocks_repeated_stale_termination(tmp_path: Path) -> None:
    tables = _termination_tables()
    batch = _workflow_termination_batch(tables, tmp_path)
    selected_assignment = tables["adp_worker_assignments"][0]
    first = batch.terminate_selected_assignment(
        random.Random(23),
        selected_assignment=selected_assignment,
        business_date=date(2026, 8, 1),
        timestamp="2026-08-01T12:00:00Z",
    )
    counts_after_first = {table_name: len(rows) for table_name, rows in tables.items()}
    audit_count_after_first = len(batch.repository.read_workforce_operation_audits())

    second = batch.terminate_selected_assignment(
        random.Random(23),
        selected_assignment=selected_assignment,
        business_date=date(2026, 8, 2),
        timestamp="2026-08-02T12:00:00Z",
    )

    assert first.termination_result.status == "completed"
    assert second.termination_result.status == "blocked"
    assert "Worker status must be active; found terminated." in second.termination_result.metadata["blocking_errors"]
    assert "Worker has no current assignment." in second.termination_result.metadata["blocking_errors"]
    assert {table_name: len(rows) for table_name, rows in tables.items()} == counts_after_first
    assert len(batch.repository.read_workforce_operation_audits()) == audit_count_after_first


def test_persist_workflow_termination_audits_appends_pending_operations(tmp_path: Path) -> None:
    tables = _termination_tables()
    batch = _workflow_termination_batch(tables, tmp_path)
    batch.terminate_selected_assignment(
        random.Random(29),
        selected_assignment=tables["adp_worker_assignments"][0],
        business_date=date(2026, 8, 1),
        timestamp="2026-08-01T12:00:00Z",
    )

    persisted = _persist_workflow_termination_audits(
        tmp_path / "synthetic",
        batch,
        batch_id="incr_20260801T120000Z_c005",
        cycle=5,
        seed=20260529,
    )
    payload = read_json(tmp_path / "synthetic" / "metadata" / "workforce_operations.json")

    assert persisted == 1
    assert len(payload["operations"]) == 1
    operation = payload["operations"][0]
    assert operation["operation_type"] == "worker_termination"
    assert operation["trigger"] == "automation"
    assert operation["source"] == "incremental_mutations"
    assert operation["request_id"] == "incr_20260801T120000Z_c005"
    assert operation["metadata"]["batch_id"] == "incr_20260801T120000Z_c005"
    assert operation["metadata"]["cycle"] == 5
    assert operation["metadata"]["seed"] == 20260529
    assert operation["metadata"]["workflow_backed_termination"] is True
    assert operation["metadata"]["worker_id"] == "WKR00001"
    assert operation["metadata"]["assignment_id"] == "ASN000009"
    assert operation["metadata"]["position_id"] == "POS00009"
    assert operation["metadata"]["termination_event_id"] == "TER00010"


def test_direct_termination_mutation_remains_available() -> None:
    tables = _termination_tables()
    before = deepcopy(tables)
    actions: list[dict[str, str]] = []

    worker_id = _terminate_worker(
        random.Random(31),
        tables,
        "incr_20260801T120000Z_c005",
        "2026-08-01T12:00:00Z",
        date(2026, 8, 1),
        actions,
    )

    assert worker_id == "WKR00001"
    assert actions == [{"action": "termination", "worker_id": "WKR00001"}]
    assert tables != before
    assert tables["adp_workers"][0]["current_status"] == "terminated"
    assert tables["adp_worker_assignments"][0]["is_current"] == "false"
    assert tables["adp_positions"][0]["position_status"] == "open"
    assert tables["adp_termination_events"][-1]["termination_event_id"] == "TER00010"


def test_direct_and_workflow_backed_single_termination_have_operational_parity(tmp_path: Path) -> None:
    direct_tables = _termination_tables()
    workflow_tables = deepcopy(direct_tables)
    direct_actions: list[dict[str, str]] = []
    workflow_actions: list[dict[str, str]] = []
    before_direct = _termination_summary(direct_tables)
    before_workflow = _termination_summary(workflow_tables)
    workflow_batch = _workflow_termination_batch(workflow_tables, tmp_path)

    direct_worker_id = _terminate_worker(
        random.Random(37),
        direct_tables,
        "incr_20260801T120000Z_c005",
        "2026-08-01T12:00:00Z",
        date(2026, 8, 1),
        direct_actions,
    )
    workflow_worker_id = _terminate_worker_workflow_backed(
        random.Random(37),
        workflow_tables,
        workflow_batch,
        "2026-08-01T12:00:00Z",
        date(2026, 8, 1),
        workflow_actions,
        step=0,
    )
    after_direct = _termination_summary(direct_tables)
    after_workflow = _termination_summary(workflow_tables)

    assert direct_worker_id == workflow_worker_id == "WKR00001"
    assert direct_actions == workflow_actions == [{"action": "termination", "worker_id": "WKR00001"}]
    assert _summary_delta(before_direct, after_direct) == _summary_delta(before_workflow, after_workflow)
    assert _summary_delta(before_workflow, after_workflow) == {
        "worker_count": 0,
        "assignment_count": 0,
        "employment_status_history_count": 1,
        "termination_event_count": 1,
        "terminated_worker_count": 1,
    }
    for key in [
        "worker_status",
        "worker_termination_date",
        "current_assignment_count",
        "closed_assignment_count",
        "reopened_position_count",
        "current_manager_count",
        "closed_manager_count",
        "latest_status_worker_id",
        "latest_status",
        "latest_termination_worker_id",
        "latest_termination_event_id",
        "latest_termination_reason",
    ]:
        assert after_direct[key] == after_workflow[key]
    assert after_workflow["worker_status"] == "terminated"
    assert after_workflow["current_assignment_count"] == 0
    assert after_workflow["reopened_position_count"] == 1
    assert after_workflow["current_manager_count"] == 0
    assert after_workflow["closed_manager_count"] == 1

    # Intentional differences: workflow-backed termination records pending
    # workflow audit metadata, may clear stale position.worker_id, and uses the
    # workflow request termination_reason for status history. Direct mutation has
    # no workflow audit surface and may leave position.worker_id untouched.
    assert after_direct["latest_position_worker_id"] == "WKR00001"
    assert after_workflow["latest_position_worker_id"] == ""
    audits = workflow_batch.repository.read_workforce_operation_audits()
    assert len(audits) == 1
    assert audits[0]["operation_type"] == "worker_termination"
    assert audits[0]["trigger"] == "automation"
    assert audits[0]["source"] == "incremental_mutations"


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
    monkeypatch.setattr(incremental_mutations, "now_utc_iso", lambda: "2026-08-01T12:00:00Z")
    monkeypatch.setattr(incremental_mutations, "_latest_watermark_date", lambda loaded_tables: date(2026, 7, 31))
    for name in [
        "_append_new_hire_workflow_backed",
        "_append_new_hire",
        "_transfer_worker_workflow_backed",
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


def test_run_incremental_uses_direct_termination_when_explicitly_disabled(monkeypatch, tmp_path: Path) -> None:
    assert inspect.signature(incremental_mutations.run_incremental).parameters["workflow_backed_termination"].default is True
    tables = _termination_tables()
    _patch_run_incremental_io(monkeypatch, tables)
    calls = {"direct": 0}

    def direct_termination(rng, loaded_tables, batch_id, timestamp, business_date, actions):
        calls["direct"] += 1
        actions.append({"action": "termination", "worker_id": "WKR-DIRECT"})
        return "WKR-DIRECT"

    def workflow_termination(*args, **kwargs):
        raise AssertionError("workflow-backed termination should not run by default")

    monkeypatch.setattr(incremental_mutations, "_terminate_worker", direct_termination)
    monkeypatch.setattr(incremental_mutations, "_terminate_worker_workflow_backed", workflow_termination)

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
    assert result["actions"] == [{"action": "termination", "worker_id": "WKR-DIRECT"}]
    assert "workflow_backed_termination" not in result
    assert "workflow_termination_audit_count" not in result
    assert not (metadata_root(tmp_path) / "workforce_operations.json").exists()


def test_run_incremental_uses_workflow_termination_by_default(monkeypatch, tmp_path: Path) -> None:
    tables = _termination_tables()
    _patch_run_incremental_io(monkeypatch, tables)

    def direct_termination(*args, **kwargs):
        raise AssertionError("direct termination should not run by default")

    monkeypatch.setattr(incremental_mutations, "_terminate_worker", direct_termination)

    result = incremental_mutations.run_incremental(
        root=tmp_path,
        seed=42,
        scale=1,
        cycle=5,
        workflow_backed_hiring=False,
        workflow_backed_transfer=False,
    )
    audit_payload = read_json(metadata_root(tmp_path) / "workforce_operations.json")

    assert result["actions"] == [{"action": "termination", "worker_id": "WKR00001"}]
    assert result["workflow_backed_termination"] is True
    assert result["workflow_termination_audit_count"] == 1
    assert result["workforce_operations_path"] == str(metadata_root(tmp_path) / "workforce_operations.json")
    assert tables["adp_workers"][0]["current_status"] == "terminated"
    assert tables["adp_worker_assignments"][0]["is_current"] == "false"
    assert tables["adp_positions"][0]["position_status"] == "open"
    operation = audit_payload["operations"][0]
    assert operation["operation_type"] == "worker_termination"
    assert operation["trigger"] == "automation"
    assert operation["source"] == "incremental_mutations"
    assert operation["request_id"] == result["generation_run_id"]
    assert operation["metadata"]["batch_id"] == result["generation_run_id"]
    assert operation["metadata"]["cycle"] == 5
    assert operation["metadata"]["seed"] == 42
    assert operation["metadata"]["workflow_backed_termination"] is True
    assert operation["metadata"]["worker_id"] == "WKR00001"
    assert operation["metadata"]["assignment_id"] == "ASN000009"
    assert operation["metadata"]["position_id"] == "POS00009"
    assert operation["metadata"]["termination_event_id"] == "TER00010"


def test_direct_and_workflow_backed_incremental_termination_runs_have_summary_parity(tmp_path: Path) -> None:
    assert inspect.signature(incremental_mutations.run_incremental).parameters["workflow_backed_termination"].default is True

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
        workflow_backed_transfer=False,
    )
    direct_validation = validate_all(root=direct_root)
    workflow_validation = validate_all(root=workflow_root)
    direct_termination_actions = _termination_actions(direct_result)
    workflow_termination_actions = _termination_actions(workflow_result)

    assert direct_result["action_count"] == workflow_result["action_count"]
    assert [
        {key: action[key] for key in ["action", "worker_id"]}
        for action in direct_termination_actions
    ] == [
        {key: action[key] for key in ["action", "worker_id"]}
        for action in workflow_termination_actions
    ]
    assert len(direct_termination_actions) == len(workflow_termination_actions) == 1
    terminated_worker_id = str(direct_termination_actions[0]["worker_id"])
    before_summary = _root_termination_summary(baseline_root, terminated_worker_id)
    direct_summary = _root_termination_summary(direct_root, terminated_worker_id)
    workflow_summary = _root_termination_summary(workflow_root, terminated_worker_id)

    assert _summary_delta(before_summary, direct_summary) == _summary_delta(before_summary, workflow_summary)
    assert direct_summary["worker_status"] == workflow_summary["worker_status"] == "terminated"
    assert direct_summary["current_assignment_count"] == workflow_summary["current_assignment_count"] == 0
    assert direct_summary["closed_assignment_count"] == workflow_summary["closed_assignment_count"]
    assert direct_summary["reopened_position_count"] == workflow_summary["reopened_position_count"]
    assert direct_summary["current_manager_count"] == workflow_summary["current_manager_count"]
    assert direct_summary["closed_manager_count"] == workflow_summary["closed_manager_count"]
    assert direct_summary["latest_status_worker_id"] == workflow_summary["latest_status_worker_id"] == terminated_worker_id
    assert direct_summary["latest_status"] == workflow_summary["latest_status"] == "terminated"
    assert direct_summary["latest_termination_worker_id"] == workflow_summary["latest_termination_worker_id"] == terminated_worker_id
    assert direct_summary["latest_termination_reason"] == workflow_summary["latest_termination_reason"]
    assert direct_validation["validation_status"] == "passed"
    assert workflow_validation["validation_status"] == "passed"
    assert direct_validation["error_count"] == 0
    assert workflow_validation["error_count"] == 0
    assert not (metadata_root(direct_root) / "workforce_operations.json").exists()

    audit_payload = read_json(metadata_root(workflow_root) / "workforce_operations.json")
    operations = audit_payload["operations"]
    assert workflow_result["workflow_backed_termination"] is True
    assert workflow_result["workflow_termination_audit_count"] == len(operations) == 1
    assert workflow_result["workforce_operations_path"] == str(metadata_root(workflow_root) / "workforce_operations.json")
    operation = operations[0]
    assert operation["operation_type"] == "worker_termination"
    assert operation["trigger"] == "automation"
    assert operation["source"] == "incremental_mutations"
    assert operation["request_id"] == workflow_result["generation_run_id"]
    assert operation["metadata"]["batch_id"] == workflow_result["generation_run_id"]
    assert operation["metadata"]["cycle"] == 4
    assert operation["metadata"]["seed"] == 99
    assert operation["metadata"]["workflow_backed_termination"] is True
    assert operation["metadata"]["worker_id"] == terminated_worker_id
    assert operation["metadata"]["assignment_id"]
    assert operation["metadata"]["position_id"]
    assert operation["metadata"]["termination_event_id"]

    # Intentional differences from the direct mutation path are not compared
    # byte-for-byte: workflow audit metadata exists only in the workflow path,
    # workflow may clear stale position.worker_id, and status history reason may
    # differ because the workflow uses the request termination_reason.
