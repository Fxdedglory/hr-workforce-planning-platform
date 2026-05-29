# Local Development Runbook

## Prerequisites

- Python 3.11 or newer.
- Node.js 20 or newer for the frontend scaffold.
- PowerShell.

No container runtime is required.

## Windows Python Alias Issue

In this shell, `python` and `python3` may resolve to the Windows Store aliases:

```text
C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python.exe
C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python3.exe
```

Those aliases do not run the simulator. Install a real Python interpreter, then reopen PowerShell.

Recommended checks:

```powershell
where.exe python
python --version
```

The interpreter should resolve to a real installation path such as:

```text
C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe
```

If Windows still opens the Store, disable app execution aliases in Windows Settings or place the real Python install earlier in `PATH`.

See [Python environment diagnostics](python_environment_diagnostics.md) for the exact local discovery result from the verification pass.

## Python Setup

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Environment Setup

Copy `.env.example` to `.env` for local work, then adjust local values as needed.

Do not add real ADP, Workday, payroll, certificate, private key, or employee data.

Default values:

```text
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
SIMULATOR_REQUIRE_CONFIRMATION=true
```

## Preflight

Run:

```powershell
python scripts/preflight_check.py
```

The preflight checks for:

- Forbidden container and uv lock files.
- Generated data accidentally placed in tracked source paths.
- Generated data accidentally staged for commit.
- Secret-like patterns in working tree and staged text files.
- Required docs, DDL, and startup helper files.
- Frontend build inputs and build script readiness.

## Backend

Run:

```powershell
uvicorn app.backend.main:app --reload
```

Useful endpoints:

```text
http://127.0.0.1:8000/api/health
http://127.0.0.1:8000/api/simulator/config
http://127.0.0.1:8000/api/dashboard/summary
```

Generation actions are confirmation gated:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/generation/seed `
  -Headers @{ "X-Confirm-Generation" = "true" }
```

These actions run against local CSV/JSON simulator storage.

## Optional PostgreSQL Mode

CSV remains the default and is the only storage mode required for local tests.
When you already have a PostgreSQL database available, set:

```powershell
$env:SIMULATOR_STORAGE_BACKEND = "postgresql"
$env:SIMULATOR_DATABASE_URL = "postgresql://<user>:<password>@<host>:5432/<database>"
```

Initialize the optional source schema:

```powershell
python scripts/init_postgresql_database.py --database-url $env:SIMULATOR_DATABASE_URL
```

Generate CSV seed data and load it into PostgreSQL:

```powershell
python scripts/load_seed_data_to_postgresql.py `
  --database-url $env:SIMULATOR_DATABASE_URL `
  --output-root data\synthetic `
  --generate-first
```

Export a database-backed batch:

```powershell
python scripts/export_postgresql_batches.py `
  --database-url $env:SIMULATOR_DATABASE_URL `
  --export-root data\synthetic\exports `
  --batch-id pg_smoke_batch
```

Do not commit the connection string or database exports.

## Frontend

Run:

```powershell
cd app/frontend
npm install
npm run dev
```

Then open the Vite URL shown in the terminal, usually:

```text
http://localhost:5173
```

The UI reads the FastAPI endpoints when the backend is running and falls back to an offline preview state when it is not.

For local split frontend/backend development, set:

```powershell
$env:VITE_SIMULATOR_API_BASE_URL = "http://127.0.0.1:8000"
```

For same-origin hosting through FastAPI, leave `VITE_SIMULATOR_API_BASE_URL`
empty during the frontend build.

## Data Generation

Generate a complete deterministic local seed:

```powershell
python scripts/generate_seed_data.py
```

Generate each source family separately:

```powershell
python scripts/generate_adp_workforce_data.py
python scripts/generate_workday_adaptive_planning_data.py
```

Apply one incremental source-system mutation cycle:

```powershell
python scripts/generate_incremental_events.py
```

The incremental script applies row-level source changes for hires, terminations, transfers, promotions, compensation, managers, timecards, PTO, payroll, training, and Adaptive planning records.

Run continuous generation for one cycle:

```powershell
python scripts/run_continuous_generation.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --seed 42 `
  --scale 1 `
  --cycles 1 `
  --interval-seconds 1
```

For more than one cycle, `--interval-seconds` must be at least `5`. Infinite mode requires explicit `--infinite`; use the stop file under `data/synthetic/metadata/STOP_CONTINUOUS` or the API stop endpoint to request shutdown.

Validate local data:

```powershell
python scripts/validate_hr_data.py
```

Create an export batch:

```powershell
python scripts/export_source_batches.py
```

Continuous mutation is implemented for local CSV/JSON mode. Larger scenario tuning and richer schema drift remain future milestones.

## App Service Startup Helper

After building the frontend, FastAPI can serve the built React app:

```powershell
cd app/frontend
npm run build
cd ..\..
$env:SIMULATOR_SERVE_FRONTEND = "true"
python scripts/start_app_service.py
```

The helper uses `PORT` when it is supplied by App Service and otherwise falls
back to `SIMULATOR_API_PORT`.

## Generated Data Rules

Generated data must live under:

```text
data/synthetic/adp
data/synthetic/workday_adaptive
data/synthetic/exports
```

These directories are ignored by Git except `.gitkeep`.

Generated metadata is also ignored under:

```text
data/synthetic/metadata
```

## Python Checks

When Python is available:

```powershell
python -m pytest
python scripts/generate_seed_data.py
python scripts/validate_hr_data.py
python scripts/export_source_batches.py
python scripts/preflight_check.py
```

The smoke test generates into a temporary directory, validates the data, and creates an export manifest without committing generated data.

## First-Pass Sanity Checklist

Before asking for review:

- Run `python scripts/preflight_check.py`.
- Confirm no generated data was added.
- Confirm no secrets were added.
- Confirm no forbidden container files or uv lockfiles exist.
- Confirm docs cover ADP-like and Adaptive-like source behavior.
- Confirm cloud docs are planning-only and do not provision resources.
