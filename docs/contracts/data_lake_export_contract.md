# HR Workforce Data Lake Export Contract

## Purpose

The HR Workforce Planning simulator can export ADP-like and Workday Adaptive-like source tables to a local bronze data lake layout using compressed Parquet. This prepares large historical and incremental batches for future Azure object storage and Snowflake ingestion.

## Layout

```text
datalake/
  bronze/
    source_system=hr/
      source_table=<table_name>/
        extraction_date=YYYY-MM-DD/
          extraction_batch_id=<batch_id>/
            part-00000.parquet
  manifests/
    source_system=hr/
      extraction_date=YYYY-MM-DD/
        <batch_id>.json
  _schemas/
    source_system=hr/
      source_table=<table_name>.json
```

## Inputs

`scripts/export_to_parquet_lake.py` reads generated CSV source tables from:

- `data/synthetic/adp`
- `data/synthetic/workday_adaptive`

It can also read a prior CSV export batch with `--export-root`, `--batch-id`, and `--input-mode batch`.

## Required Metadata Columns

Every Parquet file must include:

- `source_system`
- `source_table`
- `source_record_id`
- `source_created_at`
- `source_updated_at`
- `extraction_batch_id`
- `generated_at`
- `extraction_date`
- `is_deleted`
- `operation_type`

If a source CSV already contains an ADP or Workday Adaptive value in `source_system`, the exporter stores it as `source_subsystem` and normalizes the lake-level value to `hr`.

## Operation Types

Allowed values:

- `snapshot`
- `insert`
- `update`
- `delete`

The initial exporter writes `snapshot` unless source rows already provide a more specific operation type.

## Manifest

Each export writes a manifest with:

- `source_system`
- `extraction_batch_id`
- `generated_at`
- `lake_root`
- `file_count`
- `row_count`
- file-level row counts
- file-level SHA-256 checksums
- compression codec
- schema paths

## Validation

`scripts/validate_parquet_lake.py` verifies:

- manifests exist
- referenced Parquet files exist
- row counts match the manifest
- required metadata columns exist
- partition path components exist
- schema files exist

## Git Policy

Generated lake output is ignored:

- `datalake/`
- `data/datalake/`
- `data/lake/`
- `*.parquet`

Do not commit generated Parquet files, local manifests, local schemas, or large smoke-test output.
