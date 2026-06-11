from __future__ import annotations

from datetime import date, datetime

import pytest

from app.backend.services import (
    SimulatorTerminationAdapter,
    SimulatorTerminationInput,
    SimulatorTransferAdapter,
    SimulatorTransferInput,
)


def _worker() -> dict[str, str]:
    return {
        "worker_id": "WKR00042",
        "worker_display_name": "Riley Nguyen",
        "current_status": "active",
        "hire_date": "2025-01-15",
    }


def _assignment() -> dict[str, str]:
    return {
        "assignment_id": "ASN000042",
        "worker_id": "WKR00042",
        "company_id": "CMP-US",
        "site_id": "SITE-ALACHUA",
        "department_id": "DPT0001",
        "position_id": "POS00042",
        "job_profile_id": "JP-MFG-OP1",
        "is_current": "true",
    }


def _position() -> dict[str, str]:
    return {
        "position_id": "POS00042",
        "company_id": "CMP-US",
        "site_id": "SITE-ALACHUA",
        "department_id": "DPT0001",
        "job_profile_id": "JP-MFG-OP1",
        "position_status": "filled",
    }


def _target_department() -> dict[str, str]:
    return {
        "department_id": "DPT0002",
        "company_id": "CMP-US",
        "site_id": "SITE-ALACHUA",
        "department_name": "Quality",
    }


def test_simulator_transfer_adapter_maps_selection_to_workflow_request_and_context() -> None:
    adapter = SimulatorTransferAdapter()
    transfer_input = SimulatorTransferInput(
        selected_worker=_worker(),
        current_assignment=_assignment(),
        current_position=_position(),
        target_department=_target_department(),
        business_date=date(2026, 7, 1),
        batch_id="incr_20260701T120000Z_c004",
        cycle=4,
        seed=20260529,
        step=3,
        metadata={"selection_rank": 2},
    )

    request = adapter.to_worker_transfer_request(transfer_input)
    context = adapter.to_operation_context(transfer_input)

    assert request.worker_id == "WKR00042"
    assert request.target_department_id == "DPT0002"
    assert request.effective_date == "2026-07-01"
    assert request.transfer_reason == "Incremental site staffing balance"
    assert request.create_position is True
    assert request.target_position_id is None
    assert request.trigger == "automation"
    assert request.source == "incremental_mutations"
    assert request.request_id == "incr_20260701T120000Z_c004"
    assert request.actor_label == "incremental_simulator"
    assert request.metadata["batch_id"] == "incr_20260701T120000Z_c004"
    assert request.metadata["cycle"] == 4
    assert request.metadata["seed"] == 20260529
    assert request.metadata["business_date"] == "2026-07-01"
    assert request.metadata["assignment_id"] == "ASN000042"
    assert request.metadata["current_position_id"] == "POS00042"
    assert request.metadata["current_department_id"] == "DPT0001"
    assert request.metadata["target_department_id"] == "DPT0002"
    assert request.metadata["target_site_id"] == "SITE-ALACHUA"
    assert request.metadata["selected_worker"]["worker_id"] == "WKR00042"
    assert request.metadata["current_assignment"]["assignment_id"] == "ASN000042"
    assert request.metadata["current_position"]["position_id"] == "POS00042"
    assert request.metadata["target_department"]["department_name"] == "Quality"
    assert request.metadata["selection_rank"] == 2
    assert context.trigger == "automation"
    assert context.source == "incremental_mutations"
    assert context.metadata["worker_id"] == "WKR00042"


def test_simulator_transfer_adapter_can_map_explicit_target_position() -> None:
    request = SimulatorTransferAdapter().to_worker_transfer_request(
        SimulatorTransferInput(
            selected_worker=_worker(),
            current_assignment=_assignment(),
            current_position=_position(),
            target_department=_target_department(),
            target_position={
                "position_id": "POS00099",
                "department_id": "DPT0002",
                "position_status": "open",
            },
            business_date=datetime(2026, 7, 1, 14, 30),
            batch_id="incr_20260701T120000Z_c004",
            cycle=4,
            seed=20260529,
            transfer_reason="capacity balancing",
            create_position=False,
        )
    )

    assert request.target_position_id == "POS00099"
    assert request.create_position is False
    assert request.transfer_reason == "capacity balancing"
    assert request.effective_date == "2026-07-01"
    assert request.metadata["target_position_id"] == "POS00099"
    assert request.metadata["target_position"]["position_status"] == "open"


def test_simulator_termination_adapter_maps_selection_to_workflow_request_and_context() -> None:
    adapter = SimulatorTerminationAdapter()
    termination_input = SimulatorTerminationInput(
        selected_worker=_worker(),
        current_assignment=_assignment(),
        current_position=_position(),
        manager_relationship={
            "manager_relationship_id": "MGR000007",
            "worker_id": "WKR00042",
            "manager_worker_id": "WKR00001",
            "is_current": "true",
        },
        business_date="2026-08-01",
        batch_id="incr_20260801T120000Z_c005",
        cycle=5,
        seed=20260529,
        step=1,
        termination_type="voluntary",
        termination_reason="career_growth",
        eligible_for_rehire="true",
        metadata={"candidate_pool_size": 14},
    )

    request = adapter.to_worker_termination_request(termination_input)
    context = adapter.to_operation_context(termination_input)

    assert request.worker_id == "WKR00042"
    assert request.effective_date == "2026-08-01"
    assert request.last_day_worked == "2026-08-01"
    assert request.termination_type == "voluntary"
    assert request.termination_reason == "career_growth"
    assert request.eligible_for_rehire is True
    assert request.trigger == "automation"
    assert request.source == "incremental_mutations"
    assert request.request_id == "incr_20260801T120000Z_c005"
    assert request.actor_label == "incremental_simulator"
    assert request.metadata["batch_id"] == "incr_20260801T120000Z_c005"
    assert request.metadata["cycle"] == 5
    assert request.metadata["seed"] == 20260529
    assert request.metadata["business_date"] == "2026-08-01"
    assert request.metadata["assignment_id"] == "ASN000042"
    assert request.metadata["position_id"] == "POS00042"
    assert request.metadata["department_id"] == "DPT0001"
    assert request.metadata["manager_relationship"]["manager_relationship_id"] == "MGR000007"
    assert request.metadata["candidate_pool_size"] == 14
    assert context.trigger == "automation"
    assert context.metadata["worker_id"] == "WKR00042"


def test_simulator_termination_adapter_allows_explicit_last_day_and_false_rehire() -> None:
    request = SimulatorTerminationAdapter().to_worker_termination_request(
        SimulatorTerminationInput(
            selected_worker=_worker(),
            current_assignment=_assignment(),
            current_position=_position(),
            business_date=date(2026, 8, 1),
            last_day_worked=datetime(2026, 7, 31, 17, 0),
            batch_id="incr_20260801T120000Z_c005",
            cycle=5,
            seed=20260529,
            termination_type="involuntary",
            termination_reason="performance",
            eligible_for_rehire=False,
        )
    )

    assert request.effective_date == "2026-08-01"
    assert request.last_day_worked == "2026-07-31"
    assert request.eligible_for_rehire is False


def test_simulator_lifecycle_adapters_require_worker_and_target_department_ids() -> None:
    with pytest.raises(ValueError, match="selected_worker.worker_id or current_assignment.worker_id is required"):
        SimulatorTransferAdapter().to_worker_transfer_request(
            SimulatorTransferInput(
                selected_worker={},
                current_assignment={},
                current_position=_position(),
                target_department=_target_department(),
                business_date="2026-07-01",
                batch_id="incr_20260701T120000Z_c004",
                cycle=4,
                seed=20260529,
            )
        )

    with pytest.raises(ValueError, match="target_department.department_id is required"):
        SimulatorTransferAdapter().to_worker_transfer_request(
            SimulatorTransferInput(
                selected_worker=_worker(),
                current_assignment=_assignment(),
                current_position=_position(),
                target_department={},
                business_date="2026-07-01",
                batch_id="incr_20260701T120000Z_c004",
                cycle=4,
                seed=20260529,
            )
        )

    with pytest.raises(ValueError, match="selected_worker.worker_id or current_assignment.worker_id is required"):
        SimulatorTerminationAdapter().to_worker_termination_request(
            SimulatorTerminationInput(
                selected_worker={},
                current_assignment={},
                current_position=_position(),
                business_date="2026-08-01",
                batch_id="incr_20260801T120000Z_c005",
                cycle=5,
                seed=20260529,
                termination_type="voluntary",
                termination_reason="career_growth",
                eligible_for_rehire=True,
            )
        )
