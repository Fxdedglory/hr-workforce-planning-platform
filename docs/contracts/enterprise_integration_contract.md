# Enterprise Integration Contract

This HR Workforce Planning Platform is a source-system simulator for ADP-like workforce/payroll/time data and Workday Adaptive-like planning data. It must emit data that can later conform to ERP, Clinical, and HubSpot sources in an EDW without implementing Snowflake, dbt, or BI in this repo.

## Conformed Dimensions

| Dimension | HR source tables | Required alignment |
|---|---|---|
| Site/location | `adp_sites`, Adaptive level/site fields | `site_id` must use `SITE-ALACHUA`, `SITE-WLAF`, `SITE-EP`, `SITE-GLENCOE`, `SITE-NEUNK`, `SITE-GLASGOW`, `SITE-MARTON`. |
| Department | `adp_departments`, `adaptive_departments` | ADP `department_id` remains the HR source key; `department_code` is the stable business code. |
| Cost center | `adp_departments.cost_center` | HR cost centers must be stable for later alignment to ERP cost centers. |
| Worker/employee | `adp_workers`, `adp_worker_assignments`, `adp_managers` | `worker_id` is the source worker key and can later map to Clinical internal users/reviewers. |
| Manager | `adp_managers` | `manager_worker_id` must reference a valid `worker_id`. |
| Fiscal period | `adaptive_planning_periods` | Planning periods use a consistent `YYYY-MM` period label. |
| Planning version/scenario | `adaptive_versions`, `adaptive_scenarios` | Version and scenario keys remain Adaptive-like source keys. |
| Source metadata | All generated CSV tables | `source_system`, `source_record_id`, `created_at`, `updated_at`, `extracted_at`, and `ingestion_batch_id` are required. |
| Batch/run/extraction metadata | Metadata JSON and exports | Export manifests preserve `extraction_batch_id`, `generated_at`, row counts, checksums, and source systems. |

## Common Column Expectations

Use these columns where applicable:

```text
source_system
source_record_id
created_at
updated_at
extracted_at
ingestion_batch_id
record_status
effective_start_date
effective_end_date
is_current
site_id
department_id
department_code
cost_center
worker_id
manager_worker_id
company_id
job_family_id
job_profile_id
planning_period_id
period_name
fiscal_year
currency
country
```

`worker_id`, `department_id`, `site_id`, `version_id`, and `scenario_id` are source-native keys. Downstream EDW surrogate keys belong outside this repo.

## Cross-System Rules

- HR `SITE-EP` is the conformed Eden Prairie site id and aligns to ERP `SITE-EP`.
- HR employees can later map to Clinical internal users by email or an explicit worker/user crosswalk.
- HR departments and cost centers provide the workforce side of ERP cost-center and department analytics.
- Adaptive planning periods must align to ERP accounting periods by fiscal year and `YYYY-MM` period labels.
- ADP actuals and Adaptive plan/actual bridge rows preserve enough site, department, job-family, and period context for future variance marts.

## Validation

`scripts/validate_hr_data.py` checks required files, foreign keys, manager cycles, payroll/timecard/PTO reconciliation, plan/actual relationships, source metadata, fiscal-period format, and conformed site ids.
