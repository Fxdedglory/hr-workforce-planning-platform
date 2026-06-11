from __future__ import annotations

from datetime import date, datetime

import pytest

from app.backend.services import SimulatorStaffingAdapter, SimulatorStaffingInput


def test_simulator_staffing_adapter_maps_hiring_selection_to_workflow_request() -> None:
    adapter = SimulatorStaffingAdapter()
    staffing_input = SimulatorStaffingInput(
        selected_position={
            "position_id": "POS00042",
            "site_id": "SITE-ALACHUA",
            "department_id": "DPT0007",
            "job_profile_id": "JP-MFG-OP2",
            "position_status": "open",
        },
        generated_worker_name=("Avery", "Taylor"),
        effective_date=date(2026, 6, 15),
        batch_id="incr_20260615T120000Z_c003",
        cycle=3,
        seed=20260529,
        step=2,
        site_by_id={
            "SITE-ALACHUA": {
                "site_id": "SITE-ALACHUA",
                "country": "United States",
            }
        },
        metadata={
            "recruiting_source": "employee_referral",
        },
    )

    request = adapter.to_position_staffing_request(staffing_input)
    context = request.operation_context()

    assert request.position_id == "POS00042"
    assert request.worker_display_name == "Avery Taylor"
    assert request.employee_type == "regular_full_time"
    assert request.worker_type == "employee"
    assert request.home_country == "United States"
    assert request.effective_date == "2026-06-15"
    assert request.trigger == "automation"
    assert request.source == "incremental_mutations"
    assert request.request_id == "incr_20260615T120000Z_c003"
    assert request.actor_label == "incremental_simulator"
    assert request.metadata == {
        "batch_id": "incr_20260615T120000Z_c003",
        "cycle": 3,
        "seed": 20260529,
        "step": 2,
        "position_id": "POS00042",
        "site_id": "SITE-ALACHUA",
        "department_id": "DPT0007",
        "job_profile_id": "JP-MFG-OP2",
        "home_country_source": "site_lookup",
        "home_country": "United States",
        "recruiting_source": "employee_referral",
    }
    assert context.trigger == "automation"
    assert context.source == "incremental_mutations"
    assert context.request_id == "incr_20260615T120000Z_c003"
    assert context.actor_label == "incremental_simulator"
    assert context.metadata["seed"] == 20260529


def test_simulator_staffing_adapter_is_deterministic_for_same_input() -> None:
    adapter = SimulatorStaffingAdapter()
    staffing_input = SimulatorStaffingInput(
        selected_position={
            "position_id": "POS00042",
            "site_id": "SITE-ALACHUA",
            "department_id": "DPT0007",
            "job_profile_id": "JP-MFG-OP2",
        },
        generated_worker_name=" Avery Taylor ",
        effective_date=datetime(2026, 6, 15, 14, 30),
        batch_id="incr_20260615T120000Z_c003",
        cycle=3,
        seed=20260529,
        site_by_id={"SITE-ALACHUA": {"country": "United States"}},
    )

    first = adapter.to_position_staffing_request(staffing_input)
    second = adapter.to_position_staffing_request(staffing_input)

    assert first == second
    assert first.worker_display_name == "Avery Taylor"
    assert first.effective_date == "2026-06-15"


def test_simulator_staffing_adapter_prefers_position_home_country() -> None:
    request = SimulatorStaffingAdapter().to_position_staffing_request(
        SimulatorStaffingInput(
            selected_position={
                "position_id": "POS00043",
                "site_id": "SITE-MONTREAL",
                "department_id": "DPT0008",
                "job_profile_id": "JP-QA-1",
                "home_country": "Canada",
            },
            generated_worker_name=("Riley", "Morgan"),
            effective_date="2026-06-16",
            batch_id="incr_20260615T120000Z_c003",
            cycle=3,
            seed=20260529,
            site_by_id={"SITE-MONTREAL": {"country": "United States"}},
        )
    )

    assert request.home_country == "Canada"
    assert request.metadata["home_country_source"] == "position"


def test_simulator_staffing_adapter_allows_missing_site_country_for_workflow_validation() -> None:
    request = SimulatorStaffingAdapter().to_position_staffing_request(
        SimulatorStaffingInput(
            selected_position={
                "position_id": "POS00044",
                "site_id": "SITE-MISSING",
                "department_id": "DPT0009",
                "job_profile_id": "JP-QA-2",
            },
            generated_worker_name=("Jordan", "Lee"),
            effective_date="2026-06-17",
            batch_id="incr_20260615T120000Z_c003",
            cycle=3,
            seed=20260529,
        )
    )

    assert request.home_country == ""
    assert request.metadata["home_country_source"] == "site_lookup"


def test_simulator_staffing_adapter_requires_selected_position_id() -> None:
    with pytest.raises(ValueError, match="selected_position.position_id is required"):
        SimulatorStaffingAdapter().to_position_staffing_request(
            SimulatorStaffingInput(
                selected_position={"site_id": "SITE-ALACHUA"},
                generated_worker_name=("Avery", "Taylor"),
                effective_date="2026-06-15",
                batch_id="incr_20260615T120000Z_c003",
                cycle=3,
                seed=20260529,
            )
        )
