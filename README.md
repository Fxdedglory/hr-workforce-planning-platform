# HR Workforce Planning Platform

Enterprise HRIS and workforce planning source-system simulator for a regenerative medicine and manufacturing CDMO workforce scenario.

The current release-candidate state is **v1.1 HRIS Foundation RC1**. It expands the earlier `v1.0-hris-lifecycle` milestone into a broader Meridian/Evergen HRIS foundation covering workforce lifecycle, PTO, benefits, talent, time, payroll, training, planning, exports, and administration.

## Current Product State

This repository provides three connected surfaces:

- **Enterprise HRIS Platform**: a React/Vite HRIS interface with workforce, compensation/time, talent, planning, reports/export, and administration modules.
- **Workforce Planning Platform**: Workday Adaptive-like headcount, labor budget, forecast scenario, and plan-vs-actual data plus workflow-backed planning actions.
- **Workforce Digital Twin / Simulator**: deterministic ADP-like and Adaptive-like source data generation, validation, export batches, and incremental workforce mutations.

The platform is intentionally source-system focused. It produces realistic HR, payroll, time/labor, benefits, lifecycle, planning, validation, and export behavior that can be ingested by a separate data platform later.

## HRIS Foundation RC1

The release candidate includes workflow-backed foundations for:

- Hire / position staffing.
- Worker transfer.
- Worker termination.
- PTO / absence request and decision.
- Benefits plan master, enrollment periods, employee enrollments, and life events.
- Talent requisitions, candidates, offers, and onboarding tasks.
- Timecards, overtime requests, schedules, and schedule assignments.
- Payroll runs and payroll adjustments.
- Training courses, assignments, reminders, certifications, and renewals.
- Headcount plans, labor budgets, forecast scenarios, scenario comparison/promotion, and plan-vs-actual reporting.
- Guarded source exports and Administration readiness controls.

Workflow commits are preview-first, validation-backed, guarded by confirmation, and persist through CSV/JSON-backed source tables plus workflow operation metadata.

## Architecture

- **Backend**: FastAPI app at `app.backend.main:app`.
- **Frontend**: React/Vite app under `app/frontend`.
- **Storage**: CSV/JSON by default under `data/synthetic`; PostgreSQL remains optional only.
- **Service layer**: workflow-specific business services, workforce repositories, readiness services, generator gateway, and simulator service layer under `app/backend/services`.
- **Simulator**: historical seed generation plus incremental events under `scripts`.
- **Exports**: timestamped source batches and manifests under `data/synthetic/exports`.

The default local mode uses CSV/JSON files. PostgreSQL support exists for optional source-system testing but is not required for local development, tests, or RC1 demos.

## Repository Layout

```text
app/
  backend/        FastAPI API, services, storage, and workflow layer
  frontend/       React/Vite Enterprise HRIS UI
data/
  synthetic/      Local generated source data and metadata artifacts
docs/
  architecture/   Project OS, implementation matrix, architecture notes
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

The UI is connected to real backend APIs. Visible primary actions either open a real workflow form, navigate to a supported workflow, execute a guarded action, or remain explicitly read-only where the Meridian specification requires future platform support.

## Module Workflow Inventory

| Module | RC1 Workflow Coverage |
|---|---|
| Dashboard | Connected readiness, operational KPIs, and module navigation. |
| Workers | Worker directory, assignment context, transfer preview/commit, termination preview/commit. |
| Departments | Read-only department cards/tables with derived headcount and budget context. |
| Positions | Position context, open-position list, position staffing preview/commit. |
| Payroll | Payroll run preview/commit, calculate, submit, approve, reject, process, payroll adjustment preview/commit. |
| Time & Attendance | Timecard submit/approve/reject/override, overtime request preview/commit/approve/deny, schedule create, schedule assignment. |
| Benefits | Benefit plan master, enrollment periods, employee enrollments, life event report/approve/deny. |
| PTO / Absence | New request and approve/deny decision workflow. |
| Hiring & Terminations / Talent | Requisitions, candidates, stage advance/reject, offers, offer accept/decline, onboarding tasks/reminders, termination entry point. |
| Training / Compliance | Course create, assignment, completion, reminder metadata, certification create, renewal. |
| Headcount Planning | Plan create, line update, submit, Finance approval, HR approval, reject. |
| Labor Budget | Budget create, line update, submit, approve, reject. |
| Forecast Scenarios | Scenario create, compare scenarios, promote scenario to draft budget. |
| Plan vs Actual | Run variance report and export variance report metadata. |
| Reports / Exports | Guarded full source export and export freshness metadata. |
| Administration | Readiness, API/storage/runtime details, validation/export freshness, guarded simulator controls, read-only admin placeholders. |

## API Inventory By Module

Readiness and operations:

- `GET /api/readiness`
- `GET /api/health`
- `GET /api/dashboard/summary`
- `GET /api/monitoring/source-freshness`
- `GET /api/monitoring/run-history`
- `GET /api/monitoring/security-events`
- `GET /api/monitoring/user-access`

Workforce context and lifecycle:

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
- `POST /api/workforce/pto-absence/request`
- `POST /api/workforce/pto-absence/decision`

Benefits:

- `GET /api/benefits/plans`
- `POST /api/benefits/plans/preview`
- `POST /api/benefits/plans/commit`
- `GET /api/benefits/enrollment-periods`
- `POST /api/benefits/enrollment-periods/preview`
- `POST /api/benefits/enrollment-periods/commit`
- `GET /api/benefits/employee-enrollments`
- `POST /api/benefits/employee-enrollments/preview`
- `POST /api/benefits/employee-enrollments/commit`
- `GET /api/benefits/life-events`
- `POST /api/benefits/life-events/preview`
- `POST /api/benefits/life-events/commit`
- `POST /api/benefits/life-events/{event_id}/approve`
- `POST /api/benefits/life-events/{event_id}/deny`

Talent:

- `GET /api/talent/requisitions`
- `POST /api/talent/requisitions/preview`
- `POST /api/talent/requisitions/commit`
- `GET /api/talent/candidates`
- `POST /api/talent/candidates/preview`
- `POST /api/talent/candidates/commit`
- `POST /api/talent/candidates/{candidate_id}/advance-stage`
- `POST /api/talent/candidates/{candidate_id}/reject`
- `GET /api/talent/offers`
- `POST /api/talent/offers/preview`
- `POST /api/talent/offers/commit`
- `POST /api/talent/offers/{offer_id}/accept`
- `POST /api/talent/offers/{offer_id}/decline`
- `GET /api/talent/onboarding-tasks`
- `POST /api/talent/onboarding-tasks/preview`
- `POST /api/talent/onboarding-tasks/commit`
- `POST /api/talent/onboarding-tasks/{task_id}/complete`
- `POST /api/talent/onboarding-tasks/{task_id}/send-reminder`

Time and Payroll:

- `GET /api/time/timecards`
- `GET /api/time/attendance-events`
- `POST /api/time/timecards/{timecard_id}/submit`
- `POST /api/time/timecards/{timecard_id}/approve`
- `POST /api/time/timecards/{timecard_id}/reject`
- `POST /api/time/timecards/{timecard_id}/override`
- `GET /api/time/overtime-requests`
- `POST /api/time/overtime-requests/preview`
- `POST /api/time/overtime-requests/commit`
- `POST /api/time/overtime-requests/{request_id}/approve`
- `POST /api/time/overtime-requests/{request_id}/deny`
- `GET /api/time/work-schedules`
- `GET /api/time/schedule-assignments`
- `POST /api/time/work-schedules/preview`
- `POST /api/time/work-schedules/commit`
- `POST /api/time/schedule-assignments/commit`
- `GET /api/payroll/runs`
- `POST /api/payroll/runs/preview`
- `POST /api/payroll/runs/commit`
- `POST /api/payroll/runs/{payroll_run_id}/calculate`
- `POST /api/payroll/runs/{payroll_run_id}/submit`
- `POST /api/payroll/runs/{payroll_run_id}/approve`
- `POST /api/payroll/runs/{payroll_run_id}/reject`
- `POST /api/payroll/runs/{payroll_run_id}/process`
- `GET /api/payroll/adjustments`
- `POST /api/payroll/adjustments/preview`
- `POST /api/payroll/adjustments/commit`

Training and Planning:

- `GET /api/training/courses`
- `POST /api/training/courses/preview`
- `POST /api/training/courses/commit`
- `GET /api/training/course-assignments`
- `POST /api/training/course-assignments/preview`
- `POST /api/training/course-assignments/commit`
- `POST /api/training/course-assignments/{assignment_id}/complete`
- `POST /api/training/course-assignments/{assignment_id}/send-reminder`
- `GET /api/training/reminders`
- `GET /api/training/certifications`
- `POST /api/training/certifications/preview`
- `POST /api/training/certifications/commit`
- `POST /api/training/certifications/{certification_id}/renew`
- `GET /api/planning/headcount-plans`
- `GET /api/planning/headcount-plan-lines`
- `POST /api/planning/headcount-plans/preview`
- `POST /api/planning/headcount-plans/commit`
- `POST /api/planning/headcount-plans/{plan_id}/line-update`
- `POST /api/planning/headcount-plans/{plan_id}/submit`
- `POST /api/planning/headcount-plans/{plan_id}/approve`
- `POST /api/planning/headcount-plans/{plan_id}/reject`
- `GET /api/planning/labor-budgets`
- `GET /api/planning/labor-budget-lines`
- `POST /api/planning/labor-budgets/preview`
- `POST /api/planning/labor-budgets/commit`
- `POST /api/planning/labor-budgets/{budget_id}/line-update`
- `POST /api/planning/labor-budgets/{budget_id}/submit`
- `POST /api/planning/labor-budgets/{budget_id}/approve`
- `POST /api/planning/labor-budgets/{budget_id}/reject`
- `GET /api/planning/forecast-scenarios`
- `GET /api/planning/forecast-outputs`
- `POST /api/planning/forecast-scenarios/preview`
- `POST /api/planning/forecast-scenarios/commit`
- `POST /api/planning/forecast-scenarios/compare`
- `POST /api/planning/forecast-scenarios/{scenario_id}/promote-to-budget`
- `POST /api/planning/plan-vs-actual/report`
- `POST /api/planning/plan-vs-actual/export`
- `GET /api/planning/report-requests`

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
- `GET /api/continuous/logs`
- `POST /api/continuous/start`
- `POST /api/continuous/stop`

Source read APIs remain available under `/api/adp/*` and `/api/adaptive/*` for generated HRIS and planning tables.

Commit endpoints require the confirmation header:

```text
X-Confirm-Generation: true
```

## Workforce Digital Twin / Simulator

The simulator generates ADP-like and Workday Adaptive-like source data for a multi-site workforce:

- Workers, positions, assignments, departments, sites, managers, job profiles, and job families.
- Compensation, payroll, benefits, deductions, taxes, and pay statements.
- Timecards, shifts, attendance, PTO, absence, overtime, and corrections.
- Hiring, transfer, termination, promotion, manager, training, and compliance events.
- Headcount plans, labor budgets, forecast scenarios, plan-vs-actual, and variance explanations.

Incremental generation routes hire, transfer, and termination through the same workflow layer used by the UI/API by default.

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

For disposable browser/demo runs, set a temp data root before starting the backend:

```powershell
$env:SIMULATOR_DATA_ROOT="E:\temp\hris_foundation_demo\synthetic"
$env:SIMULATOR_EXPORT_ROOT="E:\temp\hris_foundation_demo\synthetic\exports"
.\.venv\Scripts\python.exe -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000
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

Latest verified RC1 state:

- Preflight passed.
- Backend tests passed: `202 passed`.
- Frontend build passed.
- Browser/demo QA passed for the latest Planning flow after the labor-budget preview performance fix.

## Release Candidate Notes

Recommended RC tag:

```text
v1.1-hris-foundation-rc1
```

Release notes are available at:

- [v1.1 HRIS Foundation RC1](docs/releases/v1.1-hris-foundation-rc1.md)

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

PostgreSQL is optional and is not required for RC1 operation.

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

## Known Deferred Platform Capabilities

The following remain intentionally out of scope for the HRIS Foundation release candidate:

- HRIS authentication, RBAC, user provisioning, or security administration.
- Durable cross-module approval engine.
- Notification delivery infrastructure.
- Universal `audit_events` table.
- Integration credential storage.
- ACH, PDF, email, carrier feed, and external output delivery.
- True document/file attachment storage.
- Generic entity CRUD screens or table editors.
- Mandatory database backend.
- Azure provisioning.
- Snowflake, dbt, Power BI, downstream warehouse orchestration, or Reverse ETL.
- Docker, Kubernetes, cluster manifests, or container orchestration.

## Documentation Index

- [v1.1 HRIS Foundation RC1 release notes](docs/releases/v1.1-hris-foundation-rc1.md)
- [v1.0 HRIS lifecycle release notes](docs/releases/v1.0-hris-lifecycle.md)
- [Project OS](docs/architecture/project_os.md)
- [Meridian implementation matrix](docs/architecture/meridian_implementation_matrix.md)
- [Project overview](docs/architecture/project_overview.md)
- [Implementation backlog](docs/architecture/implementation_backlog.md)
- [Persistence strategy](docs/architecture/persistence_strategy.md)
- [Simulator contract](docs/contracts/hr_workforce_simulator_contract.md)
- [ADP-like domain model](docs/mappings/adp_like_domain_model.md)
- [Workday Adaptive-like domain model](docs/mappings/workday_adaptive_like_domain_model.md)
- [Historical and incremental generation runbook](docs/runbooks/historical_and_incremental_generation_runbook.md)
- [Local development runbook](docs/runbooks/local_development_runbook.md)
