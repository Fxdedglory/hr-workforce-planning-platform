# HR Workforce Parquet Lake Export Runbook

## Local Setup

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`pyarrow` is required for Parquet read/write support. The preferred compression is Snappy. If Snappy is not available locally, rerun with `--compression zstd` or `--compression none` and document the fallback.

## Demo Smoke Export

```powershell
$sourceRoot = "E:\temp\hr-parquet-src"
$lakeRoot = "E:\temp\hr-parquet-lake"

Remove-Item -Recurse -Force $sourceRoot,$lakeRoot -ErrorAction SilentlyContinue

.\.venv\Scripts\python.exe scripts\simulator_generator.py `
  --output-root $sourceRoot `
  --profile demo `
  --seed 42

.\.venv\Scripts\python.exe scripts\export_to_parquet_lake.py `
  --output-root $sourceRoot `
  --lake-root $lakeRoot `
  --batch-id hr_demo_parquet `
  --source-system hr

.\.venv\Scripts\python.exe scripts\validate_parquet_lake.py `
  --lake-root $lakeRoot `
  --source-system hr `
  --batch-id hr_demo_parquet
```

## Existing CSV Export Batch

```powershell
.\.venv\Scripts\python.exe scripts\export_to_parquet_lake.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --batch-id <existing_batch_id> `
  --input-mode batch `
  --lake-root data\datalake `
  --source-system hr
```

## Expected Result

The command writes:

- partitioned bronze Parquet files
- one manifest JSON per batch
- one schema JSON per table

The exporter does not delete or mutate source CSV files.

## Troubleshooting

- `pyarrow is required`: install dependencies from `requirements.txt`.
- `No manifest files found`: confirm `--lake-root`, `--source-system`, and `--batch-id`.
- `Export batch not found`: use `--input-mode source` or provide a real batch path.
- Row count mismatch: delete the local smoke-test lake output and rerun the export.
