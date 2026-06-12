from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.main import app
from app.backend.services import (
    ForecastScenarioCompareRequest,
    ForecastScenarioPromoteRequest,
    ForecastScenarioRequest,
    HeadcountPlanApprovalRequest,
    HeadcountPlanLineUpdateRequest,
    HeadcountPlanRequest,
    HeadcountPlanSubmitRequest,
    LaborBudgetApprovalRequest,
    LaborBudgetLineUpdateRequest,
    LaborBudgetRequest,
    LaborBudgetSubmitRequest,
    PlanVsActualExportRequest,
    PlanVsActualReportRequest,
    PlanningWorkflowService,
    WorkforceCsvRepository,
)


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_planning_fixture(data_root: Path) -> None:
    _write_csv(
        data_root / "adp" / "adp_departments.csv",
        [
            {"department_id": "DPT001", "department_name": "Manufacturing", "record_status": "active"},
            {"department_id": "DPT002", "department_name": "Quality", "record_status": "active"},
        ],
        ["department_id", "department_name", "record_status"],
    )
    _write_csv(
        data_root / "adp" / "adp_positions.csv",
        [
            {"position_id": "POS00001", "department_id": "DPT001", "position_status": "filled", "record_status": "active"},
            {"position_id": "POS00002", "department_id": "DPT001", "position_status": "filled", "record_status": "active"},
            {"position_id": "POS00003", "department_id": "DPT002", "position_status": "filled", "record_status": "active"},
            {"position_id": "POS00004", "department_id": "DPT002", "position_status": "open", "record_status": "active"},
        ],
        ["position_id", "department_id", "position_status", "record_status"],
    )
    _write_csv(
        data_root / "workday_adaptive" / "adaptive_departments.csv",
        [
            {"adaptive_department_id": "ADPT-DPT001", "source_department_id": "DPT001"},
            {"adaptive_department_id": "ADPT-DPT002", "source_department_id": "DPT002"},
        ],
        ["adaptive_department_id", "source_department_id"],
    )
    _write_csv(
        data_root / "workday_adaptive" / "adaptive_headcount_plan.csv",
        [
            {
                "headcount_plan_id": "HCP001",
                "scenario_id": "SCN-BASE",
                "planning_period_id": "PER-2026-01",
                "source_department_id": "DPT001",
                "planned_headcount": "2",
                "record_status": "active",
            },
            {
                "headcount_plan_id": "HCP002",
                "scenario_id": "SCN-BASE",
                "planning_period_id": "PER-2026-01",
                "source_department_id": "DPT002",
                "planned_headcount": "1",
                "record_status": "active",
            },
        ],
        ["headcount_plan_id", "scenario_id", "planning_period_id", "source_department_id", "planned_headcount", "record_status"],
    )
    _write_csv(
        data_root / "workday_adaptive" / "adaptive_labor_budget.csv",
        [
            {
                "labor_budget_id": "LAB001",
                "scenario_id": "SCN-BASE",
                "planning_period_id": "PER-2026-01",
                "adaptive_department_id": "ADPT-DPT001",
                "budget_amount": "200000.00",
                "record_status": "active",
            },
            {
                "labor_budget_id": "LAB002",
                "scenario_id": "SCN-BASE",
                "planning_period_id": "PER-2026-01",
                "adaptive_department_id": "ADPT-DPT002",
                "budget_amount": "120000.00",
                "record_status": "active",
            },
        ],
        ["labor_budget_id", "scenario_id", "planning_period_id", "adaptive_department_id", "budget_amount", "record_status"],
    )
    _write_csv(
        data_root / "workday_adaptive" / "adaptive_plan_actual_bridge.csv",
        [
            {
                "plan_actual_bridge_id": "PAB001",
                "scenario_id": "SCN-BASE",
                "planning_period_id": "PER-2026-01",
                "site_id": "SITE001",
                "adaptive_department_id": "ADPT-DPT001",
                "source_department_id": "DPT001",
                "planned_headcount": "2",
                "actual_headcount": "2",
                "planned_labor_cost": "200000.00",
                "actual_labor_cost": "210000.00",
            },
            {
                "plan_actual_bridge_id": "PAB002",
                "scenario_id": "SCN-BASE",
                "planning_period_id": "PER-2026-01",
                "site_id": "SITE001",
                "adaptive_department_id": "ADPT-DPT002",
                "source_department_id": "DPT002",
                "planned_headcount": "1",
                "actual_headcount": "1",
                "planned_labor_cost": "120000.00",
                "actual_labor_cost": "118000.00",
            },
        ],
        [
            "plan_actual_bridge_id",
            "scenario_id",
            "planning_period_id",
            "site_id",
            "adaptive_department_id",
            "source_department_id",
            "planned_headcount",
            "actual_headcount",
            "planned_labor_cost",
            "actual_labor_cost",
        ],
    )
    _write_csv(
        data_root / "workday_adaptive" / "adaptive_scenarios.csv",
        [
            {
                "scenario_id": "SCN-BASE",
                "scenario_name": "Base forecast",
                "scenario_description": "Current operating plan",
                "scenario_status": "active",
                "record_status": "active",
            }
        ],
        ["scenario_id", "scenario_name", "scenario_description", "scenario_status", "record_status"],
    )


def _headcount_request(**overrides: str) -> HeadcountPlanRequest:
    payload = {
        "plan_name": "FY27 Workforce Plan",
        "plan_period": "Annual",
        "fiscal_year": "2027",
        "plan_start_date": "2027-01-01",
        "plan_end_date": "2027-12-31",
        "baseline_method": "Current Headcount",
        "notes": "baseline planning cycle",
    }
    payload.update(overrides)
    return HeadcountPlanRequest(**payload)


def _labor_request(**overrides) -> LaborBudgetRequest:
    payload = {
        "budget_name": "FY27 Labor Budget",
        "fiscal_year": "2027",
        "budget_period": "Annual",
        "import_from_headcount_plan": False,
        "headcount_plan_id": None,
        "notes": "baseline budget",
    }
    payload.update(overrides)
    return LaborBudgetRequest(**payload)


def _forecast_request(**overrides: str) -> ForecastScenarioRequest:
    payload = {
        "scenario_name": "FY27 Growth Case",
        "description": "Growth planning scenario",
        "base_period": "PER-2026-01",
        "headcount_growth_assumption": "0.1000",
        "compensation_inflation_assumption": "0.0400",
        "benefits_cost_inflation_assumption": "0.0200",
        "attrition_rate_assumption": "0.0200",
        "new_hire_ramp_months": "3",
        "status": "Calculated",
    }
    payload.update(overrides)
    return ForecastScenarioRequest(**payload)


def test_headcount_plan_workflow_commit_line_update_approval_and_audit(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_planning_fixture(data_root)
    service = PlanningWorkflowService(WorkforceCsvRepository(data_root))

    preview = service.preview_headcount_plan(_headcount_request())
    assert preview.status == "ok"
    assert preview.metadata["line_count"] == 2

    committed = service.commit_headcount_plan(_headcount_request())
    assert committed.status == "completed"
    assert committed.metadata["created_plan"]["plan_id"] == "HPLAN000001"
    assert len(service.repository.read_rows("headcount_plan_lines")) == 2

    update = service.update_headcount_plan_line(
        "HPLAN000001",
        HeadcountPlanLineUpdateRequest(
            department_id="DPT001",
            q1_target="2",
            q2_target="3",
            q3_target="3",
            q4_target="3",
            justification="capacity expansion",
        ),
    )
    assert update.status == "completed"
    assert update.metadata["updated_line"]["q4_target"] == "3"

    submitted = service.submit_headcount_plan("HPLAN000001", HeadcountPlanSubmitRequest(submission_notes="ready"))
    finance = service.approve_headcount_plan(
        "HPLAN000001",
        HeadcountPlanApprovalRequest(approver_role="Finance Director", approval_notes="ok"),
    )
    hr = service.approve_headcount_plan(
        "HPLAN000001",
        HeadcountPlanApprovalRequest(approver_role="HR Admin", approval_notes="ok"),
    )
    assert submitted.metadata["updated_plan"]["status"] == "Pending Finance"
    assert finance.metadata["updated_plan"]["status"] == "Pending HR"
    assert hr.metadata["updated_plan"]["status"] == "Approved"

    blocked = service.update_headcount_plan_line(
        "HPLAN000001",
        HeadcountPlanLineUpdateRequest(department_id="DPT001", q1_target="4", q2_target="4", q3_target="4", q4_target="4"),
    )
    assert blocked.status == "blocked"
    assert "Draft or Rejected" in blocked.metadata["blocking_errors"][0]

    audit_types = [row["metadata"]["audit_event_type"] for row in service.repository.read_workforce_operation_audits()]
    assert "HEADCOUNT_PLAN_CREATED" in audit_types
    assert "HEADCOUNT_PLAN_LINE_UPDATED" in audit_types
    assert "HEADCOUNT_PLAN_SUBMITTED" in audit_types
    assert "HEADCOUNT_PLAN_APPROVED_FINANCE" in audit_types
    assert "HEADCOUNT_PLAN_APPROVED_HR" in audit_types


def test_labor_budget_workflow_commit_line_update_reject_and_audit(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_planning_fixture(data_root)
    service = PlanningWorkflowService(WorkforceCsvRepository(data_root))
    headcount = service.commit_headcount_plan(_headcount_request())
    plan_id = headcount.metadata["plan_id"]

    preview = service.preview_labor_budget(_labor_request(import_from_headcount_plan=True, headcount_plan_id=plan_id))
    assert preview.status == "ok"
    assert preview.metadata["line_count"] == 2

    committed = service.commit_labor_budget(_labor_request(import_from_headcount_plan=True, headcount_plan_id=plan_id))
    assert committed.status == "completed"
    assert committed.metadata["created_budget"]["budget_id"] == "LBUD000001"

    line = service.repository.read_rows("labor_budget_lines")[0]
    updated = service.update_labor_budget_line(
        "LBUD000001",
        LaborBudgetLineUpdateRequest(
            department_id=line["department_id"],
            salaries_budget="100000.00",
            benefits_budget="25000.00",
            overtime_budget="5000.00",
            contractor_budget="0.00",
            total_budget="130000.00",
            revision_reason="rebalanced budget",
        ),
    )
    assert updated.status == "completed"
    assert updated.metadata["updated_line"]["total_budget"] == "130000.00"

    submitted = service.submit_labor_budget("LBUD000001", LaborBudgetSubmitRequest(submission_notes="ready"))
    rejected = service.reject_labor_budget("LBUD000001", LaborBudgetApprovalRequest(rejection_reason="revise timing"))
    assert submitted.metadata["updated_budget"]["status"] == "Pending Finance"
    assert rejected.metadata["updated_budget"]["status"] == "Rejected"

    audit_types = [row["metadata"]["audit_event_type"] for row in service.repository.read_workforce_operation_audits()]
    assert "LABOR_BUDGET_CREATED" in audit_types
    assert "LABOR_BUDGET_LINE_UPDATED" in audit_types
    assert "LABOR_BUDGET_SUBMITTED" in audit_types
    assert "LABOR_BUDGET_REJECTED" in audit_types


def test_forecast_scenario_compare_promote_plan_actual_report_export(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_planning_fixture(data_root)
    service = PlanningWorkflowService(WorkforceCsvRepository(data_root))

    forecast = service.commit_forecast_scenario(_forecast_request())
    assert forecast.status == "completed"
    assert forecast.metadata["scenario_id"] == "FSC000001"
    assert len(service.repository.read_rows("forecast_outputs")) == 2

    compare = service.compare_forecast_scenarios(
        ForecastScenarioCompareRequest(scenario_ids=["FSC000001", "SCN-BASE"], base_scenario_id="SCN-BASE")
    )
    assert compare.status == "completed"
    assert len(compare.metadata["comparison"]) == 2

    promoted = service.promote_forecast_scenario(
        "FSC000001",
        ForecastScenarioPromoteRequest(budget_name="FY27 Growth Budget", fiscal_year="2027", budget_period="Annual"),
    )
    assert promoted.status == "completed"
    assert promoted.metadata["created_budget"]["budget_id"] == "LBUD000001"

    report = service.run_plan_vs_actual_report(
        PlanVsActualReportRequest(report_period_start="2026-01-01", report_period_end="2026-12-31", departments=["DPT001"])
    )
    assert report.status == "completed"
    assert report.metadata["summary"]["planned_headcount"] == 2

    exported = service.export_plan_vs_actual_report(
        PlanVsActualExportRequest(report_period_start="2026-01-01", report_period_end="2026-12-31", departments=["DPT001"], format="CSV")
    )
    assert exported.status == "completed"
    assert exported.metadata["created_report_request"]["report_request_id"] == "PRR000001"

    audit_types = [row["metadata"]["audit_event_type"] for row in service.repository.read_workforce_operation_audits()]
    assert "FORECAST_SCENARIO_CREATED" in audit_types
    assert "SCENARIO_PROMOTED_TO_BUDGET" in audit_types
    assert "PLAN_VS_ACTUAL_REPORT_GENERATED" in audit_types
    assert "PLAN_VS_ACTUAL_EXPORTED" in audit_types


def test_planning_routes_and_missing_confirmation(monkeypatch, tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    _write_planning_fixture(data_root)
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, data_root=data_root))
    client = TestClient(app)

    assert client.get("/api/planning/headcount-plans").status_code == 200
    preview = client.post("/api/planning/headcount-plans/preview", json=_headcount_request().__dict__)
    missing_confirmation = client.post("/api/planning/headcount-plans/commit", json=_headcount_request().__dict__)
    committed = client.post(
        "/api/planning/headcount-plans/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_headcount_request().__dict__,
    )
    line_update = client.post(
        "/api/planning/headcount-plans/HPLAN000001/line-update",
        headers={"X-Confirm-Generation": "true"},
        json=HeadcountPlanLineUpdateRequest(
            department_id="DPT001",
            q1_target="2",
            q2_target="2",
            q3_target="2",
            q4_target="2",
        ).__dict__,
    )
    submitted = client.post(
        "/api/planning/headcount-plans/HPLAN000001/submit",
        headers={"X-Confirm-Generation": "true"},
        json=HeadcountPlanSubmitRequest(submission_notes="ready").__dict__,
    )
    finance = client.post(
        "/api/planning/headcount-plans/HPLAN000001/approve",
        headers={"X-Confirm-Generation": "true"},
        json=HeadcountPlanApprovalRequest(approver_role="Finance Director").__dict__,
    )
    hr = client.post(
        "/api/planning/headcount-plans/HPLAN000001/approve",
        headers={"X-Confirm-Generation": "true"},
        json=HeadcountPlanApprovalRequest(approver_role="HR Admin").__dict__,
    )

    assert preview.status_code == 200
    assert preview.json()["status"] == "ok"
    assert missing_confirmation.status_code == 409
    assert committed.status_code == 200
    assert committed.json()["created_plan"]["plan_id"] == "HPLAN000001"
    assert line_update.status_code == 200
    assert submitted.status_code == 200
    assert finance.status_code == 200
    assert hr.status_code == 200
    assert client.get("/api/planning/headcount-plan-lines").json()["count"] == 2

    labor = client.post(
        "/api/planning/labor-budgets/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_labor_request().__dict__,
    )
    labor_submit = client.post(
        "/api/planning/labor-budgets/LBUD000001/submit",
        headers={"X-Confirm-Generation": "true"},
        json=LaborBudgetSubmitRequest(submission_notes="ready").__dict__,
    )
    labor_approve = client.post(
        "/api/planning/labor-budgets/LBUD000001/approve",
        headers={"X-Confirm-Generation": "true"},
        json=LaborBudgetApprovalRequest(approver_role="Finance Director").__dict__,
    )
    assert labor.status_code == 200
    assert labor.json()["created_budget"]["budget_id"] == "LBUD000001"
    assert labor_submit.status_code == 200
    assert labor_approve.status_code == 200

    forecast = client.post(
        "/api/planning/forecast-scenarios/commit",
        headers={"X-Confirm-Generation": "true"},
        json=_forecast_request().__dict__,
    )
    compare = client.post(
        "/api/planning/forecast-scenarios/compare",
        json=ForecastScenarioCompareRequest(scenario_ids=["FSC000001", "SCN-BASE"]).__dict__,
    )
    promote = client.post(
        "/api/planning/forecast-scenarios/FSC000001/promote-to-budget",
        headers={"X-Confirm-Generation": "true"},
        json=ForecastScenarioPromoteRequest(budget_name="Promoted Budget", fiscal_year="2027").__dict__,
    )
    report = client.post(
        "/api/planning/plan-vs-actual/report",
        json=PlanVsActualReportRequest(report_period_start="2026-01-01", report_period_end="2026-12-31").__dict__,
    )
    export = client.post(
        "/api/planning/plan-vs-actual/export",
        headers={"X-Confirm-Generation": "true"},
        json=PlanVsActualExportRequest(report_period_start="2026-01-01", report_period_end="2026-12-31").__dict__,
    )
    assert forecast.status_code == 200
    assert compare.status_code == 200
    assert promote.status_code == 200
    assert report.status_code == 200
    assert export.status_code == 200
    assert client.get("/api/planning/report-requests").json()["count"] == 1

    audit_payload = json.loads((data_root / "metadata" / "workforce_operations.json").read_text(encoding="utf-8"))
    audit_types = [row["metadata"]["audit_event_type"] for row in audit_payload["operations"]]
    assert "HEADCOUNT_PLAN_CREATED" in audit_types
    assert "LABOR_BUDGET_APPROVED" in audit_types
    assert "FORECAST_SCENARIO_CREATED" in audit_types
    assert "PLAN_VS_ACTUAL_EXPORTED" in audit_types
