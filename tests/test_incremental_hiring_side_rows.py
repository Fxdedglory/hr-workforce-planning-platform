from __future__ import annotations

import random
from copy import deepcopy
from datetime import date

from scripts.incremental_mutations import (
    SimulatorHiringSideRowInput,
    _append_new_hire,
    build_new_hire_side_rows,
)


def _base_tables() -> dict[str, list[dict[str, str]]]:
    return {
        "adp_workers": [
            {
                "worker_id": "WKR00001",
                "worker_display_name": "Morgan Manager",
                "hire_date": "2020-01-01",
                "current_status": "active",
            }
        ],
        "adp_worker_assignments": [
            {
                "assignment_id": "ASN000001",
                "worker_id": "WKR00001",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "position_id": "POS00001",
                "job_profile_id": "JP-MGR",
                "assignment_status": "active",
                "is_current": "true",
            }
        ],
        "adp_positions": [
            {
                "position_id": "POS00002",
                "company_id": "CMP-US",
                "site_id": "SITE-ALACHUA",
                "department_id": "DPT0001",
                "job_profile_id": "JP-MFG-OP1",
                "position_status": "open",
                "opened_date": "2026-05-01",
            }
        ],
        "adp_departments": [{"department_id": "DPT0001", "department_name": "Manufacturing"}],
        "adp_sites": [{"site_id": "SITE-ALACHUA", "country": "United States", "currency": "USD"}],
        "adp_job_profiles": [
            {
                "job_profile_id": "JP-MGR",
                "job_level": "L5",
                "pay_type": "salary",
                "rate_min": "120000",
                "rate_max": "150000",
                "controlled_role_flag": "false",
            },
            {
                "job_profile_id": "JP-MFG-OP1",
                "job_level": "L1",
                "pay_type": "hourly",
                "rate_min": "20",
                "rate_max": "30",
                "controlled_role_flag": "true",
            },
        ],
        "adp_employment_status_history": [
            {"employment_status_history_id": "ESH000001", "worker_id": "WKR00001"}
        ],
        "adp_compensation": [{"compensation_id": "CMPN000001", "worker_id": "WKR00001"}],
        "adp_hiring_events": [{"hiring_event_id": "HIR000001", "worker_id": "WKR00001"}],
        "adp_managers": [{"manager_relationship_id": "MGR000001", "worker_id": "WKR00001"}],
        "adp_benefit_enrollments": [{"benefit_enrollment_id": "BEN000001", "worker_id": "WKR00001"}],
        "adp_pto_balances": [{"pto_balance_id": "PTO000001", "worker_id": "WKR00001"}],
        "adp_training_records": [{"training_record_id": "TRNREC0000001", "worker_id": "WKR00001"}],
        "adp_compliance_certifications": [
            {"compliance_certification_id": "CRT0000001", "worker_id": "WKR00001"}
        ],
    }


def _side_row_context(tables: dict[str, list[dict[str, str]]]) -> SimulatorHiringSideRowInput:
    return SimulatorHiringSideRowInput(
        worker_id="WKR00002",
        assignment_id="ASN000002",
        employee_number="E100002",
        selected_position=tables["adp_positions"][0],
        selected_site=tables["adp_sites"][0],
        selected_department=tables["adp_departments"][0],
        selected_job_profile=tables["adp_job_profiles"][1],
        batch_id="incr_20260615T120000Z_c003",
        cycle=3,
        seed=20260529,
        business_date=date(2026, 6, 15),
        timestamp="2026-06-15T12:00:00Z",
    )


def test_build_new_hire_side_rows_returns_all_simulator_artifacts_without_writes() -> None:
    tables = _base_tables()
    before = deepcopy(tables)

    rows = build_new_hire_side_rows(random.Random(7), tables, _side_row_context(tables))

    assert tables == before
    assert {table_name: len(table_rows) for table_name, table_rows in rows.items()} == {
        "adp_employment_status_history": 1,
        "adp_compensation": 1,
        "adp_hiring_events": 1,
        "adp_managers": 1,
        "adp_benefit_enrollments": 1,
        "adp_pto_balances": 1,
        "adp_training_records": 1,
        "adp_compliance_certifications": 1,
    }
    assert rows["adp_employment_status_history"][0]["employment_status_history_id"] == "ESH000002"
    assert rows["adp_employment_status_history"][0]["status_reason"] == "hire"
    assert rows["adp_compensation"][0]["compensation_id"] == "CMPN000002"
    assert rows["adp_compensation"][0]["pay_type"] == "hourly"
    assert rows["adp_hiring_events"][0]["hiring_event_id"] == "HIR000002"
    assert rows["adp_hiring_events"][0]["hire_type"] == "incremental_new_hire"
    assert rows["adp_managers"][0]["manager_worker_id"] == "WKR00001"
    assert rows["adp_pto_balances"][0]["ending_balance_hours"] == "8.00"
    assert rows["adp_training_records"][0]["training_record_id"] == "TRNREC0000002"
    assert rows["adp_training_records"][0]["completion_date"] == "2026-06-13"
    assert rows["adp_compliance_certifications"][0]["compliance_certification_id"] == "CRT0000002"
    assert rows["adp_compliance_certifications"][0]["site_id"] == "SITE-ALACHUA"
    for table_rows in rows.values():
        for row in table_rows:
            assert row["worker_id"] == "WKR00002"
            assert row["source_system"] == "adp_like"
            assert row["ingestion_batch_id"] == "incr_20260615T120000Z_c003"
            assert row["extracted_at"] == "2026-06-15T12:00:00Z"


def test_build_new_hire_side_rows_is_deterministic_for_same_rng_seed() -> None:
    tables = _base_tables()
    context = _side_row_context(tables)

    first = build_new_hire_side_rows(random.Random(11), tables, context)
    second = build_new_hire_side_rows(random.Random(11), tables, context)

    assert first == second
    assert first["adp_benefit_enrollments"][0]["benefit_plan_code"] in {"PPO", "HDHP", "EPO"}
    assert first["adp_hiring_events"][0]["recruiting_source"] in {
        "direct_apply",
        "employee_referral",
        "agency",
    }


def test_build_new_hire_side_rows_skips_controlled_role_artifacts_when_not_required() -> None:
    tables = _base_tables()
    profile = dict(tables["adp_job_profiles"][1])
    profile["controlled_role_flag"] = "false"
    context = SimulatorHiringSideRowInput(
        **{
            **_side_row_context(tables).__dict__,
            "selected_job_profile": profile,
        }
    )

    rows = build_new_hire_side_rows(random.Random(7), tables, context)

    assert rows["adp_training_records"] == []
    assert rows["adp_compliance_certifications"] == []


def test_append_new_hire_keeps_current_incremental_side_row_behavior() -> None:
    tables = _base_tables()
    actions: list[dict[str, str]] = []

    worker_id = _append_new_hire(
        random.Random(7),
        tables,
        "incr_20260615T120000Z_c003",
        "2026-06-15T12:00:00Z",
        date(2026, 6, 15),
        actions,
    )

    assert worker_id == "WKR00002"
    assert tables["adp_positions"][0]["position_status"] == "filled"
    assert tables["adp_workers"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_worker_assignments"][-1]["assignment_id"] == "ASN000002"
    assert tables["adp_employment_status_history"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_compensation"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_hiring_events"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_managers"][-1]["manager_worker_id"] == "WKR00001"
    assert tables["adp_benefit_enrollments"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_pto_balances"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_training_records"][-1]["worker_id"] == "WKR00002"
    assert tables["adp_compliance_certifications"][-1]["worker_id"] == "WKR00002"
    assert actions == [{"action": "new_hire", "worker_id": "WKR00002", "position_id": "POS00002"}]
