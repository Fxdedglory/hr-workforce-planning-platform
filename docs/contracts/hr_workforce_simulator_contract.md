# HR Workforce Simulator Contract

## Contract Intent

This contract defines the source-system behavior expected from the simulator. It is not a downstream warehouse model and must not introduce dbt, Power BI, or Snowflake implementation files in this repository.

The simulator should feel like two enterprise SaaS sources:

- ADP-like workforce operations system.
- Workday Adaptive-like planning system.

The working implementation writes CSV source tables locally, JSON run metadata, JSON validation metadata, and timestamped export batches. Optional PostgreSQL mode can persist the same source rows as JSONB payloads while preserving CSV as the default local mode.

## Global Record Contract

Every generated source table should include:

| Field | Type | Requirement |
| --- | --- | --- |
| Source primary key | string | Stable within the source table |
| Natural business key | string | Present when the source would expose one |
| `source_system` | string | `adp_like` or `workday_adaptive_like` |
| `created_at` | timestamp | Source creation timestamp |
| `updated_at` | timestamp | Source update timestamp |
| `extracted_at` | timestamp | Simulated extraction timestamp |
| `ingestion_batch_id` | string | Simulated source batch identifier |
| `record_status` | string | `active`, `inactive`, `corrected`, `voided`, or similar |

Tables with effective-dated history should also include:

- `effective_start_date`
- `effective_end_date`
- `is_current`

Financial and hour fields should use numeric values, not preformatted strings.

## Source-System Batch Contract

Each generation run should eventually produce metadata:

| Field | Description |
| --- | --- |
| `generation_run_id` | Unique run identifier |
| `generation_mode` | `seed`, `incremental`, or `continuous` |
| `random_seed` | Deterministic seed value |
| `started_at` | Run start timestamp |
| `completed_at` | Run completion timestamp |
| `source_systems` | Systems included in the run |
| `tables_written` | Table names and row counts |
| `watermark_min` | Minimum updated/extracted timestamp |
| `watermark_max` | Maximum updated/extracted timestamp |
| `late_arriving_count` | Count of intentionally delayed records |
| `correction_count` | Count of historical corrections |
| `schema_drift_events` | Controlled drift events emitted |
| `validation_status` | `not_run`, `passed`, `warning`, or `failed` |

Implemented export manifests include:

- `extraction_batch_id`
- `generated_at`
- `batch_path`
- `source_systems`
- `file_count`
- `row_count`
- per-file row counts
- per-file SHA-256 checksums

Optional PostgreSQL-backed exports must use the same manifest shape and batch
folder layout.

## Persistence Contract

Default persistence:

- `SIMULATOR_STORAGE_BACKEND=csv`
- CSV source tables under `data/synthetic/adp` and `data/synthetic/workday_adaptive`
- JSON metadata under `data/synthetic/metadata`
- Export batches under `data/synthetic/exports`

Optional PostgreSQL persistence:

- `SIMULATOR_STORAGE_BACKEND=postgresql`
- `SIMULATOR_DATABASE_URL` must be supplied outside source control
- Source rows are stored in `adp_like` and `workday_adaptive_like` schemas
- Metadata is stored in `simulator_metadata`
- Source row payloads are JSONB to preserve source-style schema drift
- PostgreSQL is not required for local automated tests

## ADP-Like Domains

Required domains:

- Companies, sites, departments, managers, positions, job families, and job profiles.
- Workers, assignments, status history, compensation, payroll, pay statements, pay lines, earnings, deductions, and taxes.
- Benefits, timecards, timecard lines, attendance, absence, PTO, shifts, and overtime.
- Hiring, termination, transfer, promotion, performance, training, and compliance events.

Priority behavior:

- Worker lifecycle history should be coherent across workers, assignments, status, compensation, and events.
- Payroll and time/labor records should support pay reconciliation and overtime analysis.
- Benefits and PTO should have realistic eligibility, enrollment, accrual, and change patterns.
- Training and compliance should reflect controlled manufacturing roles.

## Workday Adaptive-Like Domains

Required domains:

- Versions, scenarios, accounts, levels, departments, and planning periods.
- Headcount plan, workforce plan lines, labor budget, compensation plan, hiring plan, and attrition plan.
- Overtime forecast, benefits forecast, payroll tax forecast, department budget, site workforce forecast, plan/actual bridge, and variance explanations.

Priority behavior:

- Budget, forecast, and scenario versions must be clearly distinguishable.
- Planning periods must align to the fiscal calendar.
- Headcount, labor budget, and compensation assumptions must tie together.
- Plan/actual bridge must connect Adaptive-like plans to ADP-like actuals.

## Incremental and Correction Behavior

The simulator should support:

- Full seed generation.
- Daily incremental generation.
- Continuous fake activity mode.
- Deterministic seed mode.
- Late-arriving records.
- Historical corrections.
- Retro payroll adjustments.
- Worker status changes.
- Hires, terminations, transfers, promotions, and manager changes.
- Timecard corrections.
- Benefit changes.
- PTO accruals.
- Forecast version changes.
- Scenario changes.
- Source freshness metadata.
- Controlled schema drift.

Current implementation status:

- Full deterministic seed generation is implemented.
- Row-level incremental mutation is implemented.
- Continuous finite-cycle generation is implemented.
- Explicit infinite mode opt-in is implemented.
- Stop-file support is implemented.
- Validation is implemented.
- Export batch creation is implemented.
- Run history is implemented under generated metadata.
- Optional PostgreSQL DDL, seed loading, database export, and API health support are implemented.
- Richer schema drift scenarios remain a future milestone.

## Confirmation Gates

Generation and validation actions should require explicit confirmation by API header or equivalent UI confirmation:

```text
X-Confirm-Generation: true
```

This applies to:

- Seed generation.
- Incremental generation.
- Validation runs when they write result files.
- Export batch creation.
- Continuous activity start/stop.

## Planned Validation Rules

Worker and organization:

- Worker belongs to a valid company, site, and department.
- Worker has a valid current position when active.
- Manager hierarchy has no cycles.
- Assignment history has no overlapping current assignments.
- Terminations close active assignments.
- Transfers create assignment history.

Payroll:

- Pay statement belongs to a valid payroll run.
- Pay statement lines reconcile to gross and net pay.
- Earnings, deductions, and taxes tie to valid pay statements.
- Retro adjustments reference valid prior pay periods.

Time and labor:

- Timecards belong to active workers.
- Timecard hours are plausible.
- Overtime aligns with weekly hours and pay code rules.
- Attendance events tie to scheduled shifts where applicable.

Benefits and PTO:

- Benefit enrollments tie to valid workers and benefit plans.
- PTO balances do not go negative unless intentionally flagged.
- Absence requests tie to PTO balances and worker status.

Planning:

- Planning periods align to the fiscal calendar.
- Headcount plan ties to department, site, and job family.
- Labor budget ties to compensation assumptions.
- Plan/actual bridge ties ADP-like actuals to Adaptive-like planning data.
- Variance explanations reference valid scenario, version, department, and period combinations.

## Schema Drift Simulation

Schema drift should be controlled and explicit:

- Nullable column additions.
- New enum values such as a new pay code or worker status reason.
- Late population of a field that was previously blank.
- Deprecated field emitted for a limited number of batches.

Drift events must be recorded in run metadata and exposed through `/api/monitoring/schema-drift`.

## Security Posture

No real ADP, Workday, payroll, employee, certificate, or private key material should be used.

The simulator may model enterprise authentication prerequisites in documentation and metadata, but all credentials must be fake placeholders or omitted from generated output.
