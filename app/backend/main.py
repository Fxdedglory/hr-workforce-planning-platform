"""FastAPI scaffold for the HR workforce source-system simulator."""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .storage import SourceStorage
from .version import build_metadata

app = FastAPI(
    title="HR Workforce Planning Platform Simulator",
    version="0.1.0",
    description="ADP-like and Workday Adaptive-like source-system simulator scaffold.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

storage = SourceStorage(settings)
storage.ensure_roots()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_confirmation(x_confirm_generation: str | None) -> None:
    if not settings.require_confirmation:
        return
    if (x_confirm_generation or "").strip().lower() != "true":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Generation actions require header X-Confirm-Generation: true.",
        )


def _as_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def _money(value: float) -> str:
    return f"{value:.2f}"


def _pct(numerator: float, denominator: float) -> str:
    if denominator == 0:
        return "0.0000"
    return f"{numerator / denominator:.4f}"


def _table(domain: str, table_name: str, limit: int, offset: int) -> dict[str, Any]:
    return storage.read_table(domain, table_name, limit=limit, offset=offset)


def _postgres_enabled() -> bool:
    return storage.backend == "postgresql"


def _sync_postgres_from_csv() -> None:
    if not _postgres_enabled():
        return
    from scripts.load_seed_data_to_postgresql import load_csv_root_to_postgresql

    load_csv_root_to_postgresql(
        database_url=settings.database_url,
        root=settings.data_root,
        replace=True,
        initialize=True,
    )


def _dashboard_metrics() -> dict[str, Any]:
    workers = storage.read_all("adp", "adp_workers")
    positions = storage.read_all("adp", "adp_positions")
    pay_statements = storage.read_all("adp", "adp_pay_statements")
    payroll_runs = storage.read_all("adp", "adp_payroll_runs")
    timecards = storage.read_all("adp", "adp_timecards")
    pto_balances = storage.read_all("adp", "adp_pto_balances")
    compensation = storage.read_all("adp", "adp_compensation")
    certifications = storage.read_all("adp", "adp_compliance_certifications")
    bridge = storage.read_all("workday_adaptive", "adaptive_plan_actual_bridge")
    validation = storage.read_metadata("validation_latest.json")

    active_workers = [row for row in workers if row.get("current_status") == "active"]
    terminated_workers = [row for row in workers if row.get("current_status") == "terminated"]
    open_positions = [row for row in positions if row.get("position_status") == "open"]
    latest_period = max((row.get("period_end_date", "") for row in payroll_runs), default="")
    latest_run_ids = {row["payroll_run_id"] for row in payroll_runs if row.get("period_end_date") == latest_period}
    latest_pay = [row for row in pay_statements if row.get("payroll_run_id") in latest_run_ids]
    latest_timecards = [row for row in timecards if row.get("period_end_date") == latest_period]
    hourly_by_worker = {
        row["worker_id"]: _as_float(row.get("hourly_rate"))
        for row in compensation
        if row.get("is_current") == "true"
    }
    pto_liability = sum(_as_float(row.get("ending_balance_hours")) * hourly_by_worker.get(row["worker_id"], 0.0) for row in pto_balances)
    valid_certs = [row for row in certifications if row.get("certification_status") == "valid"]
    bridge_planned = sum(_as_float(row.get("planned_headcount")) for row in bridge)
    bridge_actual = sum(_as_float(row.get("actual_headcount")) for row in bridge)

    return {
        "status": "ok" if workers else "no_data",
        "active_workers": len(active_workers),
        "open_positions": len(open_positions),
        "headcount_plan_variance": _pct(bridge_actual - bridge_planned, bridge_planned),
        "payroll_cost": _money(sum(_as_float(row.get("gross_pay")) for row in latest_pay)),
        "overtime_hours": _money(sum(_as_float(row.get("overtime_hours")) for row in latest_timecards)),
        "turnover_rate": _pct(len(terminated_workers), len(workers)),
        "vacancy_rate": _pct(len(open_positions), len(positions)),
        "pto_liability": _money(pto_liability),
        "training_compliance_rate": _pct(len(valid_certs), len(certifications)),
        "latest_generation_run": storage.read_metadata("generation_status.json").get("generation_run_id"),
        "latest_validation_status": validation.get("validation_status", "not_run"),
        "validation_error_count": validation.get("error_count", 0),
        "source_freshness": _source_freshness_payload(),
    }


def _source_freshness_payload() -> dict[str, Any]:
    generation = storage.read_metadata("generation_status.json")
    freshness = storage.read_metadata("source_freshness.json")
    tables = generation.get("tables_written", freshness.get("tables_written", []))
    adp_rows = sum(row.get("row_count", 0) for row in tables if row.get("source_system") == "adp_like")
    adaptive_rows = sum(row.get("row_count", 0) for row in tables if row.get("source_system") == "workday_adaptive_like")
    return {
        "status": "ok" if tables else "no_data",
        "last_generated_at": generation.get("generated_at"),
        "generation_run_id": generation.get("generation_run_id"),
        "adp_like": {"row_count": adp_rows},
        "workday_adaptive_like": {"row_count": adaptive_rows},
        "table_count": len(tables),
        "watermark_fields": ["created_at", "updated_at", "extracted_at"],
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    storage_health = storage.health().__dict__
    health_status = "ok"
    if storage.backend == "postgresql" and storage_health.get("database_status") != "ok":
        health_status = "degraded"
    build = build_metadata()
    return {
        "status": health_status,
        "service": "hr-workforce-simulator",
        "version": build["app_version"],
        "build": build,
        "timestamp_utc": _now_iso(),
        "storage": storage_health,
        "active_storage_backend": storage.backend,
        "data_status": _source_freshness_payload()["status"],
    }


@app.get("/api/simulator/config")
def simulator_config() -> dict[str, Any]:
    return {
        "environment": settings.simulator_env,
        "version": build_metadata()["app_version"],
        "storage_backend": storage.backend,
        "data_root": str(settings.data_root),
        "export_root": str(settings.export_root),
        "database_url_configured": bool(settings.database_url),
        "serve_frontend": settings.serve_frontend,
        "frontend_dist": str(settings.frontend_dist),
        "cors_origins": list(settings.cors_origins),
        "default_company_code": settings.default_company_code,
        "fiscal_year_start_month": settings.fiscal_year_start_month,
        "require_confirmation": settings.require_confirmation,
        "allow_schema_drift": settings.allow_schema_drift,
        "allow_late_arriving_records": settings.allow_late_arriving_records,
        "allow_retro_payroll_adjustments": settings.allow_retro_payroll_adjustments,
    }


@app.get("/api/dashboard/summary")
def dashboard_summary() -> dict[str, Any]:
    return _dashboard_metrics()


@app.get("/api/generation/status")
def generation_status() -> dict[str, Any]:
    status_payload = storage.read_metadata("generation_status.json")
    if status_payload:
        status_payload["continuous"] = storage.read_metadata("continuous_status.json") or {"status": "stopped"}
        return status_payload
    return {"status": "no_data", "last_run": None, "next_steps": ["Run scripts/generate_seed_data.py"]}


@app.get("/api/generation/runs")
def generation_runs() -> dict[str, Any]:
    runs = storage.read_run_history()
    return {"runs": list(reversed(runs)), "status": "ok" if runs else "no_data"}


@app.get("/api/runs")
def all_runs() -> dict[str, Any]:
    return generation_runs()


@app.post("/api/generation/seed")
def generation_seed(x_confirm_generation: str | None = Header(default=None)) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    from scripts.simulator_generator import generate_all

    result = generate_all(seed=settings.random_seed, root=settings.data_root)
    _sync_postgres_from_csv()
    return {
        "status": "completed",
        "action": "seed_generation",
        "storage_backend": storage.backend,
        "row_counts": result["status"]["row_counts"],
    }


@app.post("/api/generation/incremental")
def generation_incremental(
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    from scripts.incremental_mutations import run_incremental

    result = run_incremental(seed=settings.random_seed, root=settings.data_root, scale=1)
    _sync_postgres_from_csv()
    return {
        "status": "completed",
        "action": "incremental_generation",
        "storage_backend": storage.backend,
        "action_count": result["action_count"],
        "actions": result["actions"],
    }


@app.post("/api/generation/validate")
def generation_validate(x_confirm_generation: str | None = Header(default=None)) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    from scripts.validate_hr_data import validate_all

    return validate_all(root=settings.data_root)


@app.get("/api/validation/latest")
def validation_latest() -> dict[str, Any]:
    payload = storage.read_metadata("validation_latest.json")
    return payload or {"validation_status": "not_run", "issues": []}


@app.post("/api/generation/export")
def generation_export(
    batch_id: str | None = Query(default=None),
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    from scripts.export_source_batches import create_export_batch

    if _postgres_enabled():
        from scripts.export_postgresql_batches import create_postgresql_export_batch

        return create_postgresql_export_batch(
            database_url=settings.database_url,
            export_root_override=settings.export_root,
            batch_id=batch_id,
        )
    return create_export_batch(root=settings.data_root, export_root_override=settings.export_root, batch_id=batch_id)


@app.get("/api/exports/latest")
def exports_latest() -> dict[str, Any]:
    return storage.latest_export_manifest() or {"status": "no_data"}


@app.get("/api/continuous/status")
def continuous_status() -> dict[str, Any]:
    from scripts.run_continuous_generation import read_continuous_status

    return read_continuous_status(settings.data_root)


@app.get("/api/continuous/logs")
def continuous_logs(limit: int = Query(100, ge=1, le=500)) -> dict[str, Any]:
    path = Path("logs") / "continuous_generation.log"
    if not path.exists():
        return {"status": "no_data", "log_path": str(path), "lines": []}
    lines = path.read_text(encoding="utf-8").splitlines()
    return {"status": "ok", "log_path": str(path), "lines": lines[-limit:]}


@app.post("/api/continuous/start")
def continuous_start(
    interval_seconds: int = Query(5, ge=1),
    cycles: int = Query(1, ge=1, le=100),
    seed: int = Query(20260529),
    scale: int = Query(1, ge=1, le=1),
    infinite: bool = Query(False),
    x_confirm_generation: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    from scripts.run_continuous_generation import MAX_CYCLES, MIN_INTERVAL_SECONDS, read_continuous_status

    if infinite and interval_seconds < MIN_INTERVAL_SECONDS:
        raise HTTPException(status_code=400, detail=f"Infinite mode requires interval_seconds >= {MIN_INTERVAL_SECONDS}.")
    if not infinite and cycles > MAX_CYCLES:
        raise HTTPException(status_code=400, detail=f"Cycles must be <= {MAX_CYCLES}.")
    if not infinite and cycles > 1 and interval_seconds < MIN_INTERVAL_SECONDS:
        raise HTTPException(status_code=400, detail=f"More than one cycle requires interval_seconds >= {MIN_INTERVAL_SECONDS}.")
    current = read_continuous_status(settings.data_root)
    if current.get("status") == "running":
        raise HTTPException(status_code=409, detail="Continuous generation is already running.")

    args = [
        sys.executable,
        "-m",
        "scripts.run_continuous_generation",
        "--interval-seconds",
        str(interval_seconds),
        "--cycles",
        str(cycles),
        "--seed",
        str(seed),
        "--scale",
        str(scale),
        "--output-root",
        str(settings.data_root),
        "--export-root",
        str(settings.export_root),
    ]
    if infinite:
        args.append("--infinite")
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0
    process = subprocess.Popen(args, cwd=Path.cwd(), creationflags=creationflags)
    return {
        "status": "started",
        "pid": process.pid,
        "interval_seconds": interval_seconds,
        "cycles": "infinite" if infinite else cycles,
        "seed": seed,
        "scale": scale,
    }


@app.post("/api/continuous/stop")
def continuous_stop(x_confirm_generation: str | None = Header(default=None)) -> dict[str, Any]:
    _require_confirmation(x_confirm_generation)
    from scripts.run_continuous_generation import request_continuous_stop

    return request_continuous_stop(settings.data_root)


@app.get("/api/adp/workers")
def adp_workers(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_workers", limit, offset)


@app.get("/api/adp/payroll")
def adp_payroll(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    response = _table("adp", "adp_pay_statements", limit, offset)
    response["payroll_runs"] = storage.read_table("adp", "adp_payroll_runs", limit=50, offset=0)["rows"]
    return response


@app.get("/api/adp/timecards")
def adp_timecards(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_timecards", limit, offset)


@app.get("/api/adp/departments")
def adp_departments(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_departments", limit, offset)


@app.get("/api/adp/benefits")
def adp_benefits(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_benefit_enrollments", limit, offset)


@app.get("/api/adp/training")
def adp_training(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_training_records", limit, offset)


@app.get("/api/adp/positions")
def adp_positions(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_positions", limit, offset)


@app.get("/api/adp/pto")
def adp_pto(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_pto_balances", limit, offset)


@app.get("/api/adp/absence")
def adp_absence(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("adp", "adp_absence_requests", limit, offset)


@app.get("/api/adp/lifecycle")
def adp_lifecycle(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return {
        "hiring_events": storage.read_table("adp", "adp_hiring_events", limit, offset),
        "termination_events": storage.read_table("adp", "adp_termination_events", limit, offset),
        "transfer_events": storage.read_table("adp", "adp_transfer_events", limit, offset),
        "promotion_events": storage.read_table("adp", "adp_promotion_events", limit, offset),
    }


@app.get("/api/adaptive/versions")
def adaptive_versions(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_versions", limit, offset)


@app.get("/api/adaptive/headcount")
def adaptive_headcount(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_headcount_plan", limit, offset)


@app.get("/api/adaptive/labor-budget")
def adaptive_labor_budget(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_labor_budget", limit, offset)


@app.get("/api/adaptive/scenarios")
def adaptive_scenarios(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_scenarios", limit, offset)


@app.get("/api/adaptive/plan-actual")
def adaptive_plan_actual(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    return _table("workday_adaptive", "adaptive_plan_actual_bridge", limit, offset)


@app.get("/api/exports")
def exports() -> dict[str, Any]:
    latest = storage.latest_export_manifest()
    return {
        "status": "ok" if latest else "no_data",
        "export_root": str(settings.export_root),
        "latest_manifest": latest,
        "batches": storage.list_export_batches(),
    }


@app.get("/api/monitoring/source-freshness")
def source_freshness() -> dict[str, Any]:
    return _source_freshness_payload()


@app.get("/api/monitoring/schema-drift")
def schema_drift() -> dict[str, Any]:
    return {
        "status": "planned",
        "enabled": settings.allow_schema_drift,
        "planned_modes": ["nullable_column_addition", "enum_expansion", "late_field_population"],
    }


frontend_dist = settings.frontend_dist
if settings.serve_frontend and frontend_dist.exists():
    assets_path = frontend_dist / "assets"
    if assets_path.exists():
        app.mount("/assets", StaticFiles(directory=assets_path), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        requested_path = frontend_dist / full_path
        if requested_path.is_file():
            return FileResponse(requested_path)
        index_path = frontend_dist / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Frontend build not found")
        return FileResponse(index_path)
