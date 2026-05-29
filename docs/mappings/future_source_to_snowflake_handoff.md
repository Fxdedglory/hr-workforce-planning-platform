# Future Source-to-Snowflake Handoff

## Intent

This document captures future downstream compatibility only. It must not create warehouse models, dbt files, Power BI assets, ingestion jobs, or orchestration files in this repository.

Future downstream work is expected in:

```text
E:\Data_Platform_Engineer_Cloud_Platform
```

## Source Export Contract

The simulator should eventually emit source batches that a downstream ingestion project can consume through file loads, dlt, Fivetran-like mocks, or managed connector simulation.

Expected export traits:

- Stable file naming by source system, table, and batch.
- Full seed exports.
- Daily incremental exports.
- Watermark fields in every table.
- Run metadata with row counts and source freshness.
- Optional schema drift events documented by batch.
- No downstream transformation logic.

Example future export layout:

```text
data/synthetic/exports/batch_20260529_090000/
  metadata/generation_run.json
  adp/adp_workers.csv
  adp/adp_payroll_runs.csv
  adp/adp_pay_statements.csv
  workday_adaptive/adaptive_versions.csv
  workday_adaptive/adaptive_headcount_plan.csv
```

## Future L2 Dimensions

The downstream platform may later map source data into:

| Dimension | Source candidates |
| --- | --- |
| `dim_worker` | `adp_workers`, `adp_worker_assignments`, `adp_employment_status_history` |
| `dim_employee` | `adp_workers`, `adp_compensation`, `adp_worker_assignments` |
| `dim_position` | `adp_positions`, `adp_job_profiles`, `adaptive_workforce_plan_lines` |
| `dim_department` | `adp_departments`, `adaptive_departments`, `adaptive_levels` |
| `dim_site` | `adp_sites`, `adaptive_levels` |
| `dim_manager` | `adp_managers`, `adp_workers` |
| `dim_job_family` | `adp_job_families`, `adp_job_profiles` |
| `dim_pay_code` | `adp_earnings`, `adp_deductions`, `adp_taxes`, `adp_timecard_lines` |
| `dim_benefit_plan` | `adp_benefit_enrollments` |
| `dim_planning_version` | `adaptive_versions` |
| `dim_scenario` | `adaptive_scenarios` |
| `dim_date` | Source date fields and planning periods |

## Future Facts

The downstream platform may later map source data into:

| Fact | Source candidates |
| --- | --- |
| `fact_worker_status` | `adp_employment_status_history`, lifecycle event tables |
| `fact_payroll` | `adp_payroll_runs`, `adp_pay_statements` |
| `fact_pay_statement_line` | `adp_pay_statement_lines`, earnings, deductions, taxes |
| `fact_timecard` | `adp_timecards`, `adp_timecard_lines` |
| `fact_absence` | `adp_absence_requests`, `adp_pto_balances` |
| `fact_overtime` | `adp_overtime_events`, `adp_timecard_lines` |
| `fact_training_compliance` | `adp_training_records`, `adp_compliance_certifications` |
| `fact_headcount_plan` | `adaptive_headcount_plan`, `adaptive_workforce_plan_lines` |
| `fact_labor_budget` | `adaptive_labor_budget`, compensation and benefit forecast tables |
| `fact_plan_actual_variance` | `adaptive_plan_actual_bridge`, `adaptive_variance_explanations` |

## Future Marts

Potential downstream marts:

- `workforce_overview`
- `payroll_cost`
- `overtime_analysis`
- `headcount_plan`
- `labor_budget_vs_actual`
- `turnover_retention`
- `training_compliance`
- `site_workforce_scorecard`
- `executive_hr_summary`

## Source-to-Warehouse Design Notes

The simulator should help downstream work demonstrate:

- Managed connector thinking.
- Incremental loads.
- Source freshness.
- Schema drift handling.
- Business trust in data.
- Finance and HR alignment.
- Workforce planning variance analysis.

The source simulator should not pre-solve downstream modeling. Its role is to provide believable source data with enough complexity to make ingestion and transformation work meaningful.

