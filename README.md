# HR Workforce Planning Platform

Enterprise HRIS and workforce planning source-system simulator for a regenerative medicine and manufacturing CDMO workforce scenario.

The `v1.0-hris-lifecycle` milestone turns this repository into a local, demo-ready HRIS platform with shared lifecycle workflows for hiring, transfer, and termination. The same business workflow layer is used by the human UI, FastAPI endpoints, and simulator-generated lifecycle events.

## Current Product State

This repository provides three connected surfaces:

- **Enterprise HRIS Platform**: a React/Vite HRIS interface with workforce, compensation/time, talent, planning, reports/export, and administration modules.
- **Workforce Planning Platform**: Workday Adaptive-like headcount, labor budget, scenario, and plan-vs-actual source data for planning and analytics demos.
- **Workforce Digital Twin / Simulator**: deterministic ADP-like and Adaptive-like source data generation, validation, export batches, and incremental workforce mutations.

The platform is intentionally source-system focused. It produces realistic HR, payroll, time/labor, benefits, lifecycle, planning, validation, and export behavior that can be ingested by a separate data platform later.

## v1.0 HRIS Lifecycle Milestone

`v1.0-hris-lifecycle` includes shared operational workflows for:

- **Hire / position staffing**: staff an open position with a new worker.
- **Worker transfer**: transfer an active worker to a target department or target position.
- **Worker termination**: terminate an active worker, close assignment state, reopen the position, and write lifecycle history.

Each lifecycle workflow supports:

- Dry-run preview before commit.
- Blocking validation and warnings.
- Guarded commit with `X-Confirm-Generation: true`.
- CSV/JSON-backed writes to the appropriate source tables.
- Workforce operation audit metadata under local simulator metadata.
- Shared use by the human HRIS UI, FastAPI APIs, and simulator automation.

Simulator-generated hire, transfer, and termination events now use these shared workflows by default. Direct simulator mutation paths remain available only as explicit fallback flags.

## Architecture

- **Backend**: FastAPI app at `app.backend.main:app`.
- **Frontend**: React/Vite app under `app/frontend`.
- **Storage**: CSV/JSON by default under `data/synthetic`; PostgreSQL remains optional only.
- **Service layer**: workforce services, readiness services, generator gateway, and workflow-specific business logic under `app/backend/services`.
- **Simulator**: historical seed generation plus incremental events under `scripts`.
- **Exports**: timestamped source batches and manifests under `data/synthetic/exports`.

The default local mode uses CSV/JSON files. PostgreSQL support exists for optional source-system testing but is not required for local development, tests, or v1.0 demos.

## Repository Layout

```text
app/
  backend/        FastAPI API, services, storage, and workflow layer
  frontend/       React/Vite Enterprise HRIS UI
data/
  synthetic/      Local generated source data and metadata artifacts
  reference/      Static reference inputs
docs/
  architecture/   Project architecture and backlog notes
  contracts/      Simulator, export, and integration contracts
  designs/        Meridian/Evergen HRIS design references
  mappings/       Source domain and future warehouse handoff notes
  releases/       Release notes
  runbooks/       Local generation and development runbooks
scripts/          Generation, validation, export, preflight, and startup scripts
sql/              Optional source DDL sketches
tests/            Backend, service, route, and simulator workflow tests
logs/             Local runtime logs, ignored except placeholders
```

## Enterprise HRIS UI

The frontend is an Evergen-style Enterprise HRIS shell with grouped navigation:

- Workforce: Dashboard, Workers, Departments, Positions.
- Compensation & Time: Payroll, Time & Attendance, Benefits, PTO / Absence.
- Talent: Hiring & Terminations, Training / Compliance.
- Planning & Analytics: Headcount Planning, Labor Budget, Forecast Scenarios, Plan vs Actual.
- System: Reports / Exports, Administration.

The UI is connected to real backend APIs. Unsupported mutation-like actions are disabled/read-only. Supported lifecycle actions are guarded and preview-first:

- Position staffing is launched from Positions.
- Worker transfer and termination are launched from Workers.
- Termination is also available from Hiring & Terminations.
- Export, validation, and simulator controls remain explicit admin actions.

## Workforce Digital Twin / Simulator

The simulator generates ADP-like and Workday Adaptive-like source data for a multi-site workforce:

- Workers, positions, assignments, departments, sites, managers, job profiles, and job families.
- Compensation, payroll, benefits, deductions, taxes, and pay statements.
- Timecards, shifts, attendance, PTO, absence, overtime, and corrections.
- Hiring, transfer, termination, promotion, manager, training, and compliance events.
- Headcount plans, labor budgets, forecast scenarios, plan-vs-actual, and variance explanations.

Incremental generation mutates the current source snapshot and now routes hire, transfer, and termination through the same workflow layer used by the UI/API.

Direct fallback flags are available for comparison and emergency bypass:

```powershell
.\.venv\Scripts\python.exe scripts\incremental_mutations.py --direct-hiring
.\.venv\Scripts\python.exe scripts\incremental_mutations.py --direct-transfer
.\.venv\Scripts\python.exe scripts\incremental_mutations.py --direct-termination
```

## Local Quickstart

Use Windows PowerShell from the repository root:

```powershell
cd E:\HR_Workforce_Planning_Platform
```

Use the repo virtual environment interpreter. Do not rely on bare `python` if the Windows Store alias is still active.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000
```

Run the frontend:

```powershell
cd app\frontend
$env:VITE_SIMULATOR_API_BASE_URL="http://127.0.0.1:8000"
npm run dev -- --host 127.0.0.1 --port 5173
```

Open:

```text
http://127.0.0.1:5173
```

## Verification Commands

From the repository root:

```powershell
.\.venv\Scripts\python.exe scripts\preflight_check.py
```

```powershell
.\.venv\Scripts\python.exe -m pytest
```

```powershell
cd app\frontend
npm run build
```

Latest verified v1.0 state:

- Preflight passed.
- Backend tests passed: 130 passed.
- Frontend build passed.

## API Highlights

Readiness and operational status:

- `GET /api/readiness`
- `GET /api/health`
- `GET /api/dashboard/summary`
- `GET /api/monitoring/source-freshness`
- `GET /api/monitoring/validation`
- `GET /api/monitoring/export-manifest`

Workforce context and lifecycle workflows:

- `GET /api/workforce/lookups`
- `GET /api/workforce/open-positions`
- `GET /api/workforce/positions/{position_id}/context`
- `GET /api/workforce/workers/{worker_id}/assignment-context`
- `POST /api/workforce/position-staffing/preview`
- `POST /api/workforce/position-staffing/commit`
- `POST /api/workforce/worker-transfer/preview`
- `POST /api/workforce/worker-transfer/commit`
- `POST /api/workforce/worker-termination/preview`
- `POST /api/workforce/worker-termination/commit`

Generation, validation, continuous generation, and exports:

- `GET /api/generation/status`
- `GET /api/generation/runs`
- `POST /api/generation/seed`
- `POST /api/generation/incremental`
- `POST /api/generation/validate`
- `POST /api/generation/export`
- `GET /api/exports`
- `GET /api/exports/latest`
- `GET /api/continuous/status`
- `POST /api/continuous/start`
- `POST /api/continuous/stop`

Source read APIs:

- `GET /api/adp/workers`
- `GET /api/adp/positions`
- `GET /api/adp/departments`
- `GET /api/adp/payroll`
- `GET /api/adp/timecards`
- `GET /api/adp/benefits`
- `GET /api/adp/pto`
- `GET /api/adp/absence`
- `GET /api/adp/lifecycle`
- `GET /api/adaptive/headcount`
- `GET /api/adaptive/labor-budget`
- `GET /api/adaptive/scenarios`
- `GET /api/adaptive/plan-actual`

Commit endpoints require the confirmation header:

```text
X-Confirm-Generation: true
```

## Generation and Export Commands

Generate seed source data:

```powershell
.\.venv\Scripts\python.exe scripts\generate_seed_data.py
```

Run one incremental cycle with workflow-backed hire, transfer, and termination defaults:

```powershell
.\.venv\Scripts\python.exe scripts\incremental_mutations.py --output-root data\synthetic --seed 42 --scale 1 --cycle 1
```

Validate source data:

```powershell
.\.venv\Scripts\python.exe scripts\validate_hr_data.py
```

Create an export batch:

```powershell
.\.venv\Scripts\python.exe scripts\export_source_batches.py
```

Run finite continuous generation:

```powershell
.\.venv\Scripts\python.exe scripts\run_continuous_generation.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --seed 42 `
  --scale 1 `
  --cycles 1 `
  --interval-seconds 1
```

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

PostgreSQL is optional and is not required for v1.0 operation.

## Generated Data Policy

Generated source rows, export batches, metadata files, logs, virtual environments, frontend build output, and node modules are local runtime/build artifacts. They should not be committed.

Examples of local artifact paths:

```text
data/synthetic
logs
build
.venv
app/frontend/node_modules
app/frontend/dist
```

`scripts/preflight_check.py` blocks tracked generated artifacts and common secret patterns.

## Out of Scope

The following are intentionally out of scope for this v1.0 repository state:

- HRIS authentication, RBAC, user provisioning, or security administration.
- Generic entity CRUD screens or table editors.
- Mandatory PostgreSQL storage.
- Azure provisioning.
- Snowflake, dbt, Power BI, downstream warehouse orchestration, or Reverse ETL.
- Docker, Kubernetes, cluster manifests, or container orchestration.
- Workflow approvals.
- Production deployment hardening.

## Known Deferred Work

- Migrate remaining simulator mutation paths to workflow-backed services: promotion, compensation, manager changes, PTO, payroll, training, and Adaptive planning changes.
- Add formal frontend end-to-end tests for the HRIS action flows.
- Add deeper audit/history views for workforce operation metadata.
- Add optional auth/RBAC only after a dedicated security plan.
- Add downstream data platform integration only in a separate planned project/scope.

## Documentation Index

- [v1.0 HRIS lifecycle release notes](docs/releases/v1.0-hris-lifecycle.md)
- [Project overview](docs/architecture/project_overview.md)
- [Implementation backlog](docs/architecture/implementation_backlog.md)
- [Persistence strategy](docs/architecture/persistence_strategy.md)
- [Simulator contract](docs/contracts/hr_workforce_simulator_contract.md)
- [ADP-like domain model](docs/mappings/adp_like_domain_model.md)
- [Workday Adaptive-like domain model](docs/mappings/workday_adaptive_like_domain_model.md)
- [Historical and incremental generation runbook](docs/runbooks/historical_and_incremental_generation_runbook.md)
- [Local development runbook](docs/runbooks/local_development_runbook.md)
- [Azure hosting plan](docs/azure/azure_hosting_plan.md)
