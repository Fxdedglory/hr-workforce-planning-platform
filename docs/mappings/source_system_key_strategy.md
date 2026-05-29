# Source System Key Strategy

## Rules

- Preserve ADP-like and Adaptive-like source keys as generated.
- Add or retain conformed business keys such as `site_id`, `department_code`, and `cost_center`.
- Do not create EDW surrogate keys in this repo.
- Use export manifests and metadata JSON for source freshness and batch lineage.

## HR Key Columns

| Concept | Source key | EDW natural key strategy |
|---|---|---|
| Source record | `source_system`, `source_record_id` | Composite source row identity for raw/staging uniqueness |
| Worker | `worker_id` | Natural key inside `adp_like` |
| Assignment | `assignment_id` | Worker/site/department/position history grain |
| Manager relationship | `worker_id`, `manager_worker_id`, effective dates | Current and historical hierarchy |
| Site | `site_id` | Conformed portfolio site key |
| Department | `department_id`, `department_code` | `department_id` is source key; `department_code` is business code |
| Cost center | `cost_center` | HR planning/workforce cost-center key |
| Planning version | `version_id` | Natural key inside `workday_adaptive_like` |
| Planning scenario | `scenario_id` | Natural key inside `workday_adaptive_like` |
| Planning period | `planning_period_id`, `period_name` | `period_name` aligns to ERP `YYYY-MM` periods |

## Metadata Semantics

| Column | Meaning |
|---|---|
| `source_system` | `adp_like` or `workday_adaptive_like` |
| `source_record_id` | Best available source row key derived from the generated primary/business id |
| `created_at`, `updated_at` | Source-system lifecycle timestamps |
| `extracted_at` | Simulated extraction timestamp |
| `ingestion_batch_id` | Simulated source batch id |
| `record_status` | Source row status |
| `extraction_batch_id` | Export batch id in export manifests |
