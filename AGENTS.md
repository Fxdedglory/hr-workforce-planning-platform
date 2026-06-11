# AGENTS.md

## Project Purpose

This repository is the HR Workforce Planning Platform source-system simulator. It provides synthetic ADP-like workforce data, Workday Adaptive-like planning data, a FastAPI backend, and a React/Vite admin UI.

## Current Architecture

- Backend: FastAPI app at `app.backend.main:app`.
- Frontend: React/Vite app under `app/frontend`.
- Storage: CSV/JSON by default under `data/synthetic`; PostgreSQL is optional only.
- UI: real backend-connected admin interface, currently mostly read-only.
- Entity CRUD: not implemented.

## Product Source Of Truth

The Meridian HRIS Functional Specification and approved screenshots define the intended product. The existing repository is the current implementation, not the product definition.

Product priority order:

1. Approved Functional Specifications
2. Approved Figma / Meridian Screenshots
3. Approved Workflow Specifications
4. Approved Data Model Specifications
5. Existing Repository Implementation

When these conflict:

- Do not optimize for the current implementation.
- Do not hide buttons because backend support is missing.
- Do not rename primary actions into read-only labels.
- Do not remove screenshot-visible actions without explicit approval.
- Do not write fake persistence into unrelated tables.
- Do not implement generic CRUD as a shortcut.

Instead:

1. Identify intended product behavior.
2. Identify required workflow.
3. Identify required data tables.
4. Identify required API contracts.
5. Identify validation/audit/notification rules.
6. Identify what exists now.
7. Produce an implementation gap.
8. Implement toward the specification.

## Sprint Entry Requirements

Every development sprint must begin with:

1. Product alignment
2. Screenshot/button inventory
3. Workflow inventory
4. Data model inventory
5. Gap analysis
6. Explicit implementation scope

No coding should start until those are clear.

## Button And Form Policy

- Every screenshot-visible primary button must remain visible in the same general location unless explicitly approved.
- Every visible primary button must open a modal/form, navigate, export, or execute a real guarded action.
- No dead clicks.
- No fake buttons.
- No vague read-only replacements.
- If persistence is missing, the modal still opens and Save is disabled with the exact missing workflow/table reason.
- If persistence is safe, implement a workflow-specific endpoint and tests.
- Cancel always closes without mutation.
- Save must validate inputs.
- Mutating saves must write audit metadata where the project pattern supports it.

## Guardrails

- Do not infer missing architecture.
- Do not change product architecture without an approved plan.
- Do not add entity CRUD without an approved API, data, and audit plan.
- Do not add authentication or role management without an approved security plan.
- Do not make PostgreSQL mandatory.
- Do not add downstream warehouse, dbt, Snowflake, Power BI, orchestration, or Reverse ETL assets.
- Do not provision Azure resources unless explicitly requested.
- Do not add Docker, Kubernetes, cluster manifests, or deployment orchestration work.
- Do not commit generated data, logs, local build output, secrets, virtual environments, or node modules.
- Treat `data/synthetic`, `logs`, `build`, `.venv`, `app/frontend/node_modules`, and `app/frontend/dist` as local runtime/build artifacts.

## Local Environment Assumptions

- Use Windows PowerShell from the repository root: `E:\HR_Workforce_Planning_Platform`.
- Prefer the repo venv interpreter: `.\.venv\Scripts\python.exe`.
- Do not rely on bare `python` until the Windows Store alias issue is resolved.
- Frontend commands run from `app/frontend`.
- Backend default URL: `http://127.0.0.1:8000`.
- Frontend default Vite URL: `http://127.0.0.1:5173`.
- Default storage mode is CSV/JSON.
- PostgreSQL is optional and should not be required for Sprint 1 readiness.

## Verification Commands

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

```powershell
.\.venv\Scripts\python.exe scripts/preflight_check.py
```

```powershell
cd app\frontend
npm run build
```

Backend API startup:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Frontend startup:

```powershell
cd app\frontend
$env:VITE_SIMULATOR_API_BASE_URL="http://127.0.0.1:8000"
npm run dev -- --host 127.0.0.1 --port 5173
```

## Before-Code-Change Decisions

- Decide whether `.dockerignore` is intentional or should remain forbidden by preflight.
- Decide whether `Dockerfile.hr-job` is intentional App Service/job packaging support or stale container drift.
- Decide whether preflight should ignore heavy local runtime/build folders more aggressively.
- Decide whether Sprint 1 should regenerate the latest export or only display export staleness.
- Decide whether local documentation should require fixing global Python PATH aliases or standardize on the venv interpreter.
- Decide whether the frontend remains admin/read-only for Sprint 1, with CRUD deferred.

## Sprint 1 Boundaries

Sprint 1 should stabilize repository guardrails and local readiness without changing product architecture.

In scope:

- Maintain source-system simulator boundaries.
- Verify backend tests, preflight, and frontend build.
- Keep CSV/JSON as the default storage mode.
- Keep PostgreSQL optional.
- Improve readiness clarity around data freshness, validation status, and export staleness.
- Keep admin mutation actions guarded and explicit.

Out of scope:

- Entity CRUD.
- Authentication, roles, or audit workflows.
- Required PostgreSQL runtime storage.
- Azure provisioning.
- Snowflake, dbt, Power BI, downstream orchestration, or Reverse ETL.
- Docker, Kubernetes, or cluster deployment work.
- Data model redesign.
- Workflow approvals.
- Infinite or long-running generation changes.
