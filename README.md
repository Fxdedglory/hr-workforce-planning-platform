# HR Workforce Planning Platform

Synthetic ADP-like and Workday Adaptive-like source-system simulator for a regenerative medicine and manufacturing CDMO workforce scenario.

This repository is the source-system side only. It is designed to generate realistic HR, payroll, time/labor, workforce planning, and labor budget data that can later be ingested by a separate data platform project.

## Simulator Status

This repo now includes a working local simulator pass. It generates deterministic ADP-like and Workday Adaptive-like CSV source data, validates generated relationships, creates export batches, exposes FastAPI read endpoints, provides a React/Vite admin dashboard, and includes optional PostgreSQL persistence for source-system testing.

## Project Purpose

This project is a portfolio-grade source-system simulator for HR, payroll, time/labor, workforce planning, and labor budget data. It is meant to behave like an enterprise ADP + Workday Adaptive source pair for a regenerative medicine / manufacturing CDMO environment.

The simulator is intentionally upstream-only. It creates realistic source data and source-system operational behavior that a later data platform can ingest, but it does not implement Snowflake, dbt, Power BI, SharePoint Reverse ETL, or downstream orchestration.

Recommended GitHub repository name:

```text
hr-workforce-planning-platform
```

Recommended GitHub description:

```text
ADP + Workday Adaptive-style HR workforce source-system simulator with synthetic payroll, time/labor, planning, validation, exports, FastAPI, React, PostgreSQL option, and Azure App Service readiness.
```

Current scope:

- ADP-like HR, payroll, time, labor, benefits, and worker lifecycle source domains.
- Workday Adaptive-like workforce planning, headcount, labor budget, and scenario planning domains.
- Local file-based simulator storage using CSV/JSON under `data/synthetic`.
- Optional PostgreSQL persistence using JSONB source payload tables.
- FastAPI backend using a storage abstraction with CSV as the default.
- React/Vite admin UI with simulator sections and dashboard metrics.
- Azure hosting readiness notes for simple App Service deployment later.
- Future handoff notes for the downstream data platform.

Out of scope for this repo:

- Snowflake loading.
- dbt models.
- Power BI reports.
- SharePoint Reverse ETL.
- ERP simulator work.
- Clinical donor platform work.
- Domain integration.
- Any work in other `E:\` directories.

## Hard Constraints

- Do not use Docker or create container build/compose files.
- Do not use `uv`; use `python -m venv .venv` and `pip install -r requirements.txt`.
- Do not add cluster-orchestrated hosting, manifests, or related deployment configuration.
- Do not provision Azure resources in this first pass.
- Do not commit secrets, generated synthetic data, logs, virtual environments, or frontend build output.

## Architecture

The simulator has four local layers:

- Data generation scripts create deterministic ADP-like and Workday Adaptive-like CSV source tables.
- Validation and export scripts produce source freshness, run history, validation results, and batch manifests.
- FastAPI exposes health, dashboard, source entity, generation, export, validation, source freshness, and storage metadata endpoints.
- React/Vite provides an internal admin interface for portfolio review and simulator operation.

Persistence is CSV/JSON by default. PostgreSQL is optional and uses JSONB source payload tables so schema drift can remain source-like without requiring frequent relational migrations.

## Domain Scenario

The simulator models a multi-site regenerative medicine manufacturing company with locations in:

- Alachua, Florida
- West Lafayette, Indiana
- Eden Prairie, Minnesota
- Glencoe, Minnesota
- Neunkirchen, Germany
- Glasgow, United Kingdom
- Marton, New Zealand

Primary workforce areas:

- Workers, positions, departments, managers, job families, and job levels.
- Compensation, payroll, benefits, taxes, deductions, and pay statements.
- Timecards, shifts, attendance, PTO, absence, and overtime.
- Hiring, termination, transfer, promotion, performance, training, and compliance events.
- Headcount planning, labor budget planning, forecast versions, and planning scenarios.

## Repository Layout

```text
app/
  backend/        FastAPI API and storage abstraction
  frontend/       React/Vite admin UI
data/
  synthetic/      Generated ADP-like, Adaptive-like, and export data
  reference/      Static reference inputs
docs/
  architecture/   Project overview and implementation backlog
  contracts/      Data contract and simulator behavior
  mappings/       Source domain and future warehouse handoff notes
  runbooks/       Local development workflow
  azure/          Hosting and app settings planning
scripts/          Generator, export, validation, and preflight entrypoints
sql/              Future source DDL and sample query sketches
tests/            Smoke tests
logs/             Local simulator logs, ignored except .gitkeep
tree/             Optional tree snapshots
```

## Local Setup

On this machine, `python` and `python3` may resolve to Windows Store app execution aliases instead of a real interpreter. If that happens, install Python from python.org or winget, reopen PowerShell, and confirm:

```powershell
where.exe python
python --version
```

The `where.exe python` result should point to an installed Python directory, not only:

```text
C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python.exe
```

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts/preflight_check.py
```

## Run Commands

Generate, validate, and export local source data:

```powershell
python scripts/generate_seed_data.py
python scripts/validate_hr_data.py
python scripts/export_source_batches.py
```

Run the backend:

```powershell
uvicorn app.backend.main:app --reload
```

Run the frontend scaffold:

```powershell
cd app/frontend
npm install
npm run dev
```

For local split frontend/backend development, set `VITE_SIMULATOR_API_BASE_URL` to the backend URL. If it is omitted, the frontend uses same-origin API calls, which is useful when FastAPI serves the built React app.

## Backend API

The FastAPI application reads local CSV/JSON files and uses confirmation gates for generation actions.

Route groups:

- `/api/health`
- `/api/simulator/config`
- `/api/dashboard/summary`
- `/api/generation/status`
- `/api/generation/runs`
- `/api/generation/seed`
- `/api/generation/incremental`
- `/api/generation/validate`
- `/api/adp/workers`
- `/api/adp/payroll`
- `/api/adp/timecards`
- `/api/adp/departments`
- `/api/adp/benefits`
- `/api/adp/training`
- `/api/adaptive/versions`
- `/api/adaptive/headcount`
- `/api/adaptive/labor-budget`
- `/api/adaptive/scenarios`
- `/api/exports`
- `/api/monitoring/source-freshness`
- `/api/monitoring/schema-drift`

## Storage Modes

Default local mode:

```text
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
```

Optional PostgreSQL mode:

```text
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<database>
```

PostgreSQL is optional and is not required for local tests. Initialize and load it only when you have an existing database available:

```powershell
python scripts/init_postgresql_database.py --database-url $env:SIMULATOR_DATABASE_URL
python scripts/load_seed_data_to_postgresql.py --database-url $env:SIMULATOR_DATABASE_URL --generate-first
python scripts/export_postgresql_batches.py --database-url $env:SIMULATOR_DATABASE_URL --batch-id pg_smoke_batch
```

The DDL lives at `sql/source_ddl/hr_source_postgresql.sql`. It stores each source row as a JSONB payload plus source metadata columns so controlled schema drift remains easy to simulate.

## Implemented Local Scripts

```text
scripts/generate_seed_data.py
scripts/generate_adp_workforce_data.py
scripts/generate_workday_adaptive_planning_data.py
scripts/generate_incremental_events.py
scripts/validate_hr_data.py
scripts/export_source_batches.py
scripts/init_postgresql_database.py
scripts/load_seed_data_to_postgresql.py
scripts/export_postgresql_batches.py
scripts/start_app_service.py
scripts/preflight_check.py
```

`scripts/generate_incremental_events.py` now applies real row-level changes across ADP-like and Adaptive-like source tables.

Incremental behavior includes:

- New hires.
- Terminations.
- Transfers.
- Promotions.
- Compensation changes.
- Manager changes.
- Timecard corrections.
- PTO accrual and usage.
- Payroll adjustments.
- Training expirations and completions.
- Adaptive forecast, headcount, labor budget, and variance explanation changes.

Run one incremental cycle:

```powershell
python scripts/generate_incremental_events.py --output-root data\synthetic --seed 42 --scale 1 --cycle 1
```

Run continuous generation for one guarded cycle:

```powershell
python scripts/run_continuous_generation.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --seed 42 `
  --scale 1 `
  --cycles 1 `
  --interval-seconds 1
```

Continuous generation is finite by default. Infinite mode requires explicit `--infinite`, and runs with more than one cycle enforce a minimum interval guardrail.

## Export Batches

`scripts/export_source_batches.py` creates timestamped ignored folders under:

```text
data/synthetic/exports
```

Each batch includes `manifest.json`, row counts, SHA-256 checksums, `generated_at`, `source_system`, and `extraction_batch_id`.

PostgreSQL-backed exports use `scripts/export_postgresql_batches.py` and write the same export folder/manifest shape.

## Generated Data Policy

Generated source rows, metadata, exports, logs, virtual environments, and frontend build output are local runtime artifacts. Git should only track `.gitkeep` placeholders in generated data directories.

Tracked or staged generated data is blocked by `scripts/preflight_check.py`.

## App Service Packaging

For simple Azure App Service hosting, build the frontend and start FastAPI with:

```powershell
cd app/frontend
npm run build
cd ..\..
python scripts/start_app_service.py
```

The startup helper reads `PORT`, binds to `0.0.0.0`, and can serve `app/frontend/dist` when `SIMULATOR_SERVE_FRONTEND=true`.

## Azure Readiness

Azure support is readiness-only. This repo includes App Service startup support, app settings documentation, optional PostgreSQL persistence scripts, and final deployment checklists. It does not provision Azure resources.

Before any future deployment, review:

- [Azure hosting plan](docs/azure/azure_hosting_plan.md)
- [App settings reference](docs/azure/app_settings_reference.md)
- [No duplicate resource strategy](docs/azure/no_duplicate_resource_strategy.md)
- [Final Azure deployment execution plan](docs/azure/final_azure_deployment_execution_plan.md)
- [Quota unblock warning](docs/azure/quota_unblock_warning.md)

## Run History

Run metadata is written under ignored local metadata paths:

```text
data/synthetic/metadata/generation_status.json
data/synthetic/metadata/validation_latest.json
data/synthetic/metadata/run_history.json
data/synthetic/metadata/continuous_status.json
```

Continuous logs are written to:

```text
logs/continuous_generation.log
```

These files are generated runtime state and are not committed.

## Documentation Index

- [Project overview](docs/architecture/project_overview.md)
- [Implementation backlog](docs/architecture/implementation_backlog.md)
- [Persistence strategy](docs/architecture/persistence_strategy.md)
- [Simulator contract](docs/contracts/hr_workforce_simulator_contract.md)
- [ADP-like domain model](docs/mappings/adp_like_domain_model.md)
- [Workday Adaptive-like domain model](docs/mappings/workday_adaptive_like_domain_model.md)
- [Future source-to-Snowflake handoff](docs/mappings/future_source_to_snowflake_handoff.md)
- [Local development runbook](docs/runbooks/local_development_runbook.md)
- [Azure hosting plan](docs/azure/azure_hosting_plan.md)
- [Azure app settings reference](docs/azure/app_settings_reference.md)
- [No duplicate resource strategy](docs/azure/no_duplicate_resource_strategy.md)
- [Final Azure deployment execution plan](docs/azure/final_azure_deployment_execution_plan.md)
- [Quota unblock warning](docs/azure/quota_unblock_warning.md)

## First-Pass Acceptance Checklist

- Repo structure exists.
- README exists.
- Hard constraints are documented.
- ADP-like model is documented.
- Workday Adaptive-like model is documented.
- Synthetic data behavior is documented.
- Frontend/admin UI architecture is documented.
- Backend/API architecture is documented.
- Future handoff to `E:\Data_Platform_Engineer_Cloud_Platform` is documented.
- Azure hosting plan exists.
- Implementation backlog exists.
- Generated data is ignored except `.gitkeep`.
- No forbidden container files, uv lockfiles, cluster deployment config, or secrets are committed.
