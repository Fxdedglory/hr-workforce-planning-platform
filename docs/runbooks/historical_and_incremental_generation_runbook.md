# Historical And Incremental Generation Runbook

Use a temp output root for scale tests. Do not run large or enterprise profiles on Azure App Service local CSV storage until external storage or PostgreSQL staging is approved.

## Historical Baseline

```powershell
.\.venv\Scripts\python.exe scripts\simulator_generator.py `
  --output-root data\synthetic `
  --profile demo `
  --seed 42
```

Override dates:

```powershell
.\.venv\Scripts\python.exe scripts\simulator_generator.py `
  --output-root E:\temp\hr-small `
  --profile small `
  --start-date 2025-07-01 `
  --end-date 2026-05-29 `
  --seed 42
```

## Incremental Cycle

Incremental generation references existing workers, assignments, managers, timecards, payroll runs, and Adaptive planning rows. The business date advances after the latest existing metadata watermark.

```powershell
.\.venv\Scripts\python.exe scripts\incremental_mutations.py `
  --output-root data\synthetic `
  --seed 43 `
  --scale 2 `
  --cycle 1
```

## Validate And Export

```powershell
.\.venv\Scripts\python.exe scripts\validate_hr_data.py `
  --output-root data\synthetic `
  --start-date 2026-01-01 `
  --end-date 2026-05-29

.\.venv\Scripts\python.exe scripts\export_source_batches.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --batch-id hr_demo_export
```

## Continuous Mode

```powershell
.\.venv\Scripts\python.exe scripts\run_continuous_generation.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --cycles 1 `
  --scale 1 `
  --seed 42
```

Use `demo`/`small` for hosted demonstrations. Treat `medium`, `large`, and `enterprise` as controlled local or external-storage batches.
