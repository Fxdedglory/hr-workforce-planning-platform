# Implementation Backlog

This backlog is intentionally staged. The current implementation includes the first working local simulator pass, row-level continuous activity, optional PostgreSQL persistence, and App Service readiness scaffolding.

## Milestone 0: First-Pass Docs and Scaffold

Status: complete when this repository contains the required structure, documents, guardrails, and lightweight app shells.

Deliverables:

- README and local setup notes.
- Hard-constraint documentation.
- ADP-like domain model documentation.
- Workday Adaptive-like domain model documentation.
- Data contract.
- Future downstream handoff mapping.
- Azure hosting plan.
- FastAPI route scaffold.
- React/Vite admin UI scaffold.
- `.gitignore` rules for generated data, logs, secrets, and build output.
- Preflight script.

## Milestone 1: Deterministic Seed Data

Status: implemented for the first working local pass.

Completed:

- Implement `scripts/generate_seed_data.py`.
- Generate reference company, site, department, job family, job profile, position, and manager hierarchy data.
- Generate worker lifecycle, payroll, timecard, absence, and training history suitable for local ingestion testing.
- Generate Adaptive-like fiscal periods, versions, scenarios, accounts, levels, and baseline planning data.
- Write data to CSV/JSON under `data/synthetic`.
- Produce generation run metadata and source freshness metadata.

Acceptance:

- Re-running with the same seed produces stable keys and counts.
- Generated files are ignored by Git.
- Primary and foreign keys are populated.
- Watermark fields exist in every generated table.

## Milestone 2: ADP-Like Generator

Status: implemented for the first working local pass.

Completed:

- Implement `scripts/generate_adp_workforce_data.py`.
- Model worker lifecycle events, assignment history, compensation history, payroll, benefits, time/labor, absence, overtime, reviews, and training.
- Include manufacturing-specific role patterns and site-level staffing pressure.

Acceptance:

- Payroll statements reconcile.
- Active workers have current assignments.
- Terminated workers have closed assignments.
- Timecards and overtime are plausible by worker, site, and shift.

## Milestone 3: Adaptive-Like Generator

Status: implemented for the first working local pass.

Completed:

- Implement `scripts/generate_workday_adaptive_planning_data.py`.
- Generate versions, scenarios, accounts, planning periods, levels, headcount plans, labor budgets, hiring plans, attrition plans, and plan/actual bridge outputs.
- Model budget, forecast, and what-if versions.

Acceptance:

- Plans tie to fiscal periods.
- Labor budget reflects compensation and benefit assumptions.
- Plan/actual bridge can map ADP-like actuals to Adaptive-like planning dimensions.

## Milestone 4: Incremental Activity and Corrections

Status: implemented for the first living-source-system pass.

Completed:

- Implement `scripts/generate_incremental_events.py`.
- Support row-level changes for hires, terminations, transfers, promotions, compensation, manager changes, timecard corrections, PTO, payroll adjustments, training, and Adaptive planning records.
- Implement `scripts/run_continuous_generation.py`.
- Support guarded finite continuous cycles.
- Support explicit infinite mode opt-in.
- Support stop-file shutdown.
- Track continuous logs and status metadata.
- Track batch metadata, extraction timestamps, and freshness state.

Acceptance:

- Incremental files can be consumed by future ingestion tooling.
- Historical correction behavior is visible and documented.
- Schema drift can be toggled on for controlled simulations.

## Milestone 5: Validation

Status: implemented for the first working local pass.

Completed:

- Implement `scripts/validate_hr_data.py`.
- Add validation checks for referential integrity, pay reconciliation, manager cycles, active assignments, plausible hours, PTO balances, and planning alignment.
- Return machine-readable validation results.

Acceptance:

- Validation can run locally without PostgreSQL.
- Validation output can be viewed through the backend and frontend.
- Intentional anomalies are flagged with clear reasons.

## Milestone 6: Backend API

Status: implemented for local CSV read endpoints.

Completed:

- Replace scaffold responses with real storage-backed data.
- Add generation run orchestration with confirmation gates.
- Add export inventory, source freshness, schema drift, and validation status endpoints.
- Add pagination and filtering for large source collections.

Acceptance:

- API can operate against local CSV/JSON data.
- Write/generation actions require explicit confirmation.
- API exposes enough metadata for source freshness and downstream ingestion testing.

## Milestone 7: Frontend Admin UI

Status: implemented for the first working local pass.

Completed:

- Connect React/Vite UI to the backend API.
- Build pages for dashboard, workers, departments, payroll, timecards, benefits, training, headcount planning, labor budget, forecast scenarios, exports, and health.
- Add operator controls for seed, incremental, validation, and export actions.

Acceptance:

- UI shows real simulator state.
- Generation controls are confirmation gated.
- Source freshness and validation status are visible.
- Layout remains usable on desktop and tablet widths.

## Milestone 8: Optional PostgreSQL Mode

Status: implemented as an optional mode.

Completed:

- Add PostgreSQL storage adapter while keeping CSV/JSON as default.
- Add source DDL and persistence notes.
- Add database initialization script.
- Add seed CSV load script.
- Add database-backed export batch script.
- Add PostgreSQL health details when the API is configured for database mode.
- Keep local tests independent of PostgreSQL.

Acceptance:

- `SIMULATOR_STORAGE_BACKEND=csv` remains the default.
- `SIMULATOR_STORAGE_BACKEND=postgresql` can be enabled with `SIMULATOR_DATABASE_URL`.
- PostgreSQL is not required for local smoke tests.

## Milestone 9: Azure Readiness

Status: implemented as deployment readiness documentation and startup support.

Completed:

- Add App Service deployment notes.
- Add app settings checklist.
- Add Application Insights notes.
- Add quota and naming checks.
- Add FastAPI static frontend serving support.
- Add `scripts/start_app_service.py`.

Acceptance:

- No cloud resources are provisioned by default.
- Documentation explains how to avoid duplicate resources and quota surprises.

## Milestone 10: GitHub and Pre-Deploy Hardening

Status: implemented for repository readiness.

Completed:

- Add GitHub-ready README purpose, architecture, setup, run command, generated data, and Azure readiness sections.
- Add recommended repository name and description.
- Add final Azure deployment execution plan.
- Add quota unblock warning.
- Expose version and build metadata through `/api/health`.
- Show version/build/storage status in the admin UI.
- Improve frontend loading, offline, empty, and operations status presentation.
- Expand preflight checks for staged generated data, staged secrets, required docs, and frontend build readiness.

Acceptance:

- Git branch, history, and remote state can be reported before publish.
- Repo can be committed locally without generated data or secrets.
- Azure deployment remains planning-only until explicitly approved.

## Suggested Commit Sequence

1. `initial docs and scaffold`
2. `data contracts`
3. `ADP generator`
4. `Adaptive generator`
5. `backend API`
6. `frontend UI`
7. `validation`
8. `continuous generation`
9. `PostgreSQL option`
10. `Azure readiness`

Before any push:

- Run tests if present.
- Run frontend build if dependencies are installed.
- Run `python scripts/preflight_check.py`.
- Check for secrets.
- Check generated data size.
- Update README when behavior changes.
- Update tree snapshot if a tree sync tool is available.
