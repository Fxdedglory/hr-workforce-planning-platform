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

Simulator new-hire events use the shared position staffing workflow by default. Simulator transfer events use the shared worker transfer workflow by default. Simulator termination events use the shared worker termination workflow by default. These are the same business workflows available through the human/API lifecycle endpoints, so generated hiring, transfer, and termination now write workers, assignments, positions, simulator side rows, lifecycle events, and workflow operation audit metadata through shared workflow-backed paths.

```powershell
.\.venv\Scripts\python.exe scripts\incremental_mutations.py `
  --output-root data\synthetic `
  --seed 43 `
  --scale 2 `
  --cycle 1
```

Workflow-backed hiring, transfer, and termination persist audit records to:

```text
data/synthetic/metadata/workforce_operations.json
```

Use the temporary legacy fallback only when investigating workflow parity issues:

```powershell
.\.venv\Scripts\python.exe scripts\incremental_mutations.py `
  --output-root E:\temp\hr-direct-fallback `
  --seed 43 `
  --scale 1 `
  --cycle 1 `
  --direct-hiring `
  --direct-transfer `
  --direct-termination
```

The direct fallback flags do not write workflow operation audit metadata for the bypassed lifecycle path. Remaining simulator mutation paths still use direct simulator logic for now, including promotion, compensation, manager changes, timecard corrections, PTO changes, payroll adjustments, training updates, and Adaptive planning changes.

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
