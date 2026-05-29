# Project Overview

## Purpose

The HR Workforce Planning Platform is a local-first source-system simulator for ADP-like workforce operations data and Workday Adaptive-like planning data. It supports a Data Platform Engineer portfolio scenario where the downstream project will later ingest source data, model it, and report on it.

This repository owns only source-system simulation:

- Synthetic HR and worker lifecycle data.
- Synthetic payroll, time, labor, benefits, absence, and compliance data.
- Synthetic workforce planning, headcount, labor budget, and scenario data.
- Backend/admin API for monitoring and operating simulator runs.
- Frontend/admin interface for source-system operations.
- Azure hosting readiness documentation.

Downstream ingestion, warehouse models, semantic reporting, and reverse ETL are explicitly deferred to `E:\Data_Platform_Engineer_Cloud_Platform`.

## Business Setting

The simulator models a regenerative medicine and manufacturing CDMO with multiple operational sites:

| Site | Region | Workforce emphasis |
| --- | --- | --- |
| Alachua, Florida | United States | Manufacturing operations, quality, warehouse, donor services support |
| West Lafayette, Indiana | United States | Quality labs, manufacturing, operations support |
| Eden Prairie, Minnesota | United States | Supply chain, finance, planning, shared services |
| Glencoe, Minnesota | United States | Operations support, production support, training |
| Neunkirchen, Germany | Germany | Manufacturing, regulatory, quality |
| Glasgow, United Kingdom | United Kingdom | Clinical operations support, regulatory, finance |
| Marton, New Zealand | New Zealand | Production support, site operations, shift coverage |

The scenario should feel like an enterprise HR/payroll source used by finance, operations, and workforce planning teams. Data should include ordinary business noise: corrections, late records, retro pay, turnover, vacancy pressure, overtime spikes, training expirations, and planning forecast changes.

## Architecture Shape

```text
Local operator
  -> React/Vite admin UI
  -> FastAPI simulator API
  -> storage abstraction
  -> CSV/JSON source-system files under data/synthetic
  -> export batches under data/synthetic/exports
```

Default persistence is file based. PostgreSQL is a future optional storage backend and must not be required for local tests.

## Backend/API Architecture

The backend is a FastAPI application under `app/backend`.

Initial modules:

- `main.py`: API route scaffold and confirmation gates.
- `config.py`: environment-driven settings.
- `storage.py`: storage root abstraction for CSV/JSON now and PostgreSQL later.

Planned route groups:

| Route | Intent |
| --- | --- |
| `/api/health` | Service and storage health |
| `/api/simulator/config` | Runtime configuration view |
| `/api/dashboard/summary` | Admin dashboard metrics |
| `/api/generation/status` | Current generator state |
| `/api/generation/runs` | Historical generation runs |
| `/api/generation/seed` | Confirmation-gated seed run |
| `/api/generation/incremental` | Confirmation-gated incremental run |
| `/api/generation/validate` | Confirmation-gated validation run |
| `/api/adp/workers` | Worker source collection |
| `/api/adp/payroll` | Payroll source collection |
| `/api/adp/timecards` | Time and labor source collection |
| `/api/adp/departments` | Department source collection |
| `/api/adp/benefits` | Benefits source collection |
| `/api/adp/training` | Training and compliance source collection |
| `/api/adaptive/versions` | Planning versions |
| `/api/adaptive/headcount` | Headcount planning data |
| `/api/adaptive/labor-budget` | Labor budget planning data |
| `/api/adaptive/scenarios` | Planning scenarios |
| `/api/exports` | Export batch inventory |
| `/api/monitoring/source-freshness` | Watermark and freshness state |
| `/api/monitoring/schema-drift` | Planned drift events and controls |

Generation endpoints require a confirmation header:

```text
X-Confirm-Generation: true
```

This keeps local experiments deliberate and mirrors enterprise change-control behavior.

## Frontend/Admin UI Architecture

The frontend is a React/Vite app under `app/frontend`.

Target sections:

- Dashboard
- Workers
- Departments
- Positions
- Payroll
- Time & Attendance
- Benefits
- PTO / Absence
- Hiring & Terminations
- Training / Compliance
- Headcount Planning
- Labor Budget
- Forecast Scenarios
- Plan vs Actual
- Exports
- Simulator Health

Dashboard metrics:

- Active workers
- Open positions
- Headcount plan variance
- Payroll cost
- Overtime hours
- Turnover rate
- Vacancy rate
- PTO liability
- Training compliance rate
- Latest generation run
- Latest validation status
- Source freshness

The first-pass UI is a scaffold. Later passes should connect it to real API responses, generation controls, validation summaries, export inventory, freshness monitors, and schema drift events.

## Storage Architecture

Default local configuration:

```text
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
SIMULATOR_DATABASE_URL=
```

Planned file layout:

```text
data/synthetic/adp/
  adp_workers.csv
  adp_payroll_runs.csv
  adp_timecards.csv
  ...

data/synthetic/workday_adaptive/
  adaptive_versions.csv
  adaptive_headcount_plan.csv
  adaptive_labor_budget.csv
  ...

data/synthetic/exports/
  batch_YYYYMMDD_HHMMSS/
```

Generated files are ignored by Git except `.gitkeep`.

## Synthetic Data Behavior

Planned behavior:

- Full deterministic seed generation.
- Daily incremental generation.
- Continuous fake activity mode.
- Late-arriving records.
- Historical corrections.
- Retro payroll adjustments.
- Worker status changes.
- New hires, terminations, transfers, promotions, and manager changes.
- Timecard corrections and overtime events.
- Benefit changes and PTO accruals.
- Forecast version and scenario changes.
- Source freshness metadata.
- Schema drift simulation.
- Primary keys, foreign keys, `created_at`, `updated_at`, `source_system`, `ingestion_batch_id`, and extraction timestamps.

## Data Quality Expectations

Validation should eventually confirm:

- Workers belong to valid company, site, and department records.
- Workers have valid current positions.
- Manager hierarchy has no cycles.
- Pay statements belong to valid payroll runs.
- Pay statement lines reconcile to gross and net pay.
- Timecards belong to active workers.
- Timecard hours are plausible.
- Overtime aligns with weekly hours.
- PTO balances do not go negative unless intentionally flagged.
- Terminations close active assignments.
- Transfers create assignment history.
- Compensation history has effective dates.
- Planning periods align to the fiscal calendar.
- Headcount plans tie to department, site, and job family.
- Labor budget ties to compensation assumptions.
- Plan/actual bridge ties ADP-like actuals to Adaptive-like planning data.

## Azure Readiness

The simple future hosting target is:

- Azure App Service for the backend.
- Static frontend hosting through App Service or a separate static web option if selected later.
- Azure Database for PostgreSQL as an optional future persistence mode.
- Azure Storage for export batches or logs if local files become insufficient.
- Application Insights for simple telemetry.

The first pass does not provision cloud resources.

