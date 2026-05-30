# HR Workforce Data Scale Profiles

The HR simulator supports named data profiles for ADP-like workforce history and Workday Adaptive-like planning data.

| Profile | Date range | Incremental scale | Expected rows | Azure suitability | EDW/BI suitability |
|---|---:|---:|---|---|---|
| `demo` | 2026-01-01 to 2026-05-29 | 1 | ~3K-8K logical source rows, higher after planning-line expansion | Safe for App Service CSV | Schema, freshness, and dashboard smoke tests |
| `small` | 2025-07-01 to 2026-05-29 | 3 | ~10K-25K+ after incremental enrichment | Feasible on App Service CSV | Good for plan-vs-actual and workforce trends |
| `medium` | 2024-01-01 to 2026-05-29 | 20 | ~100K-300K depending on cycles | Use cautiously; prefer external export storage | Snowflake/dbt rehearsal |
| `large` | 2021-01-01 to 2026-05-29 | 100 | Target path to 500K+ timecards and 1M+ payroll lines | Not recommended for local App Service disk | Performance/history testing |
| `enterprise` | 2019-01-01 to 2026-05-29 | 500 | Target: 5K workers, 500K+ timecards, 1M+ payroll lines, 250K+ forecast lines | Requires PostgreSQL/object storage | Enterprise workforce EDW rehearsal |

## Generation Modes

Historical baseline generation creates the full ADP-like and Adaptive-like source snapshot, then distributes metadata watermarks across the configured range. Incremental generation reads the current generated state, starts after the latest watermark, and mutates existing workers/plans while creating new hires, lifecycle events, payroll/time corrections, training changes, and planning variances.

## EDW Metadata

Rows include the conformed metadata columns needed by future Fivetran/dlt-style ingestion and Snowflake landing:

- `source_system`
- `source_record_id`
- `created_at`
- `updated_at`
- `source_created_at`
- `source_updated_at`
- `ingestion_batch_id`
- `extraction_batch_id`
- `generated_at`
- `extracted_at`

Conformed site IDs remain aligned with ERP and Clinical:

- `SITE-ALACHUA`
- `SITE-WLAF`
- `SITE-EP`
- `SITE-GLENCOE`
- `SITE-NEUNK`
- `SITE-GLASGOW`
- `SITE-MARTON`
