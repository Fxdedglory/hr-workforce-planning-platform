# HR Site Integration Handoff

Task: `HR-MANIFEST-00`

Status: manifest handoff package for the teemails app launcher. This document does not deploy HR, create DNS records, create cloud resources, modify teemails.com, or activate `hr.teemails.com`.

## Platform Summary

The HR Workforce Planning Platform is an Enterprise HRIS and workforce planning source-system simulator. It combines synthetic ADP-like workforce data, Workday Adaptive-like planning data, a FastAPI backend, and a React/Vite Enterprise HRIS UI.

Current release baseline:

| Item | Value |
| --- | --- |
| Baseline commit | `2f21618 Release HR enterprise hardening RC1` |
| App slug | `hr` |
| Recommended future URL | `https://hr.teemails.com` |
| Local frontend | `http://127.0.0.1:5173` |
| Local backend | `http://127.0.0.1:8000` |
| Health endpoint | `/api/health` |
| Monitoring health endpoint | `/api/monitoring/health` |
| Manifest | `docs/hr-site-integration-manifest.json` |

The recommended first production hosting shape is a single Azure App Service-style app serving FastAPI plus the built React frontend from `app/frontend/dist`.

## Completed Capability Summary

Release evidence in `docs/releases/v1.2-enterprise-hardening-rc1.md` and `docs/releases/v1.1-hris-foundation-rc1.md` shows the following platform areas are implemented or release-candidate hardened:

- Workforce dashboard, workers, departments, and positions.
- Position staffing, worker transfer, worker termination, and PTO/absence workflows.
- Payroll runs and payroll adjustments.
- Timecards, overtime requests, schedules, and schedule assignments.
- Benefits plan master, enrollment periods, employee enrollments, and life events.
- Talent requisitions, candidates, offers, onboarding, and termination entry points.
- Training courses, assignments, reminders, certifications, and renewals.
- Headcount planning, labor budgets, forecast scenarios, and plan-vs-actual.
- Reports/exports, readiness, monitoring, guarded simulator controls, and Administration.
- Enterprise hardening foundations for control plane, permissions, audit/data events, reporting security, notification stubs, integration stubs, and workflow reliability.

## Frontend Route Inventory

Routes are implemented as React/Vite SPA routes from `app/frontend/src/App.jsx`.

| Route | Navigation label |
| --- | --- |
| `/` | Dashboard fallback |
| `/dashboard` | Dashboard |
| `/workers` | Workers |
| `/departments` | Departments |
| `/positions` | Positions |
| `/payroll` | Payroll |
| `/time-attendance` | Time & Attendance |
| `/benefits` | Benefits |
| `/pto-absence` | PTO / Absence |
| `/hiring-terminations` | Hiring & Terminations |
| `/training-compliance` | Training / Compliance |
| `/headcount-planning` | Headcount Planning |
| `/labor-budget` | Labor Budget |
| `/forecast-scenarios` | Forecast Scenarios |
| `/plan-vs-actual` | Plan vs Actual |
| `/exports` | Reports / Exports |
| `/administration` | Administration |
| `/health` | Administration alias |

## API Inventory

Primary backend namespaces are implemented in `app/backend/main.py`.

| Namespace | Purpose |
| --- | --- |
| `/api/health`, `/api/readiness` | Health and readiness. |
| `/api/dashboard` | Dashboard summary. |
| `/api/workforce` | Workforce lookups, position staffing, worker transfer, termination, PTO/absence. |
| `/api/benefits` | Plan, enrollment, employee enrollment, and life-event workflows. |
| `/api/talent` | Requisitions, candidates, offers, and onboarding workflows. |
| `/api/time` | Timecards, overtime, work schedules, and schedule assignments. |
| `/api/payroll` | Payroll runs and payroll adjustment workflows. |
| `/api/training` | Courses, assignments, reminders, certifications, renewals. |
| `/api/planning` | Headcount plans, labor budgets, forecasts, plan-vs-actual. |
| `/api/generation`, `/api/continuous` | Guarded seed/incremental/validate/export and continuous generation controls. |
| `/api/exports` | Export manifest access. |
| `/api/adp`, `/api/adaptive` | Source read APIs for generated HRIS and planning tables. |
| `/api/monitoring` | Health, freshness, validation, export, run history, security, user access, schema drift. |
| `/api/control-plane` | Permissions, roles, users, audit, reporting, approvals, notifications, integrations, workflow definitions, security settings. |
| `/api/workflows` | Employee workflow requests and manager/promotion/compensation/rehire/leave workflows. |
| `/api/schedules` | Schedule Builder routes. |
| `/api/operations` | Operational smoke actions such as ADLS upload checks. |

Commit and generation actions use confirmation guards, including `X-Confirm-Generation: true` where applicable.

## Deployment Readiness Summary

Current status for site-wide launcher purposes:

```text
release_candidate_ready
```

Evidence:

- `docs/releases/v1.2-enterprise-hardening-rc1.md` records passed preflight, backend tests, frontend build, and browser smoke for Enterprise Hardening RC1.
- `docs/azure/azure_hosting_plan.md` defines the preferred future Azure App Service shape.
- `docs/azure/final_azure_deployment_execution_plan.md` defines local validation gates and post-deployment smoke targets.
- `docs/azure/app_settings_reference.md` defines app settings and secret-handling expectations.

No Azure resources, DNS records, TLS bindings, or live site-wide links are created by this handoff.

## Local Validation Commands

From the repository root:

```powershell
.\.venv\Scripts\python.exe scripts\preflight_check.py
```

```powershell
.\.venv\Scripts\python.exe -m pytest
```

```powershell
cd app\frontend
npm run build
```

Startup commands:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
cd app\frontend
$env:VITE_SIMULATOR_API_BASE_URL="http://127.0.0.1:8000"
npm run dev -- --host 127.0.0.1 --port 5173
```

## Production Environment Needs

Required non-secret settings are listed in `docs/hr-site-integration-manifest.json` and `docs/azure/app_settings_reference.md`. Key settings include:

- `SIMULATOR_ENV`
- `SIMULATOR_STORAGE_BACKEND`
- `SIMULATOR_DATA_ROOT`
- `SIMULATOR_EXPORT_ROOT`
- `SIMULATOR_SERVE_FRONTEND`
- `SIMULATOR_FRONTEND_DIST`
- `SIMULATOR_REQUIRE_CONFIRMATION`
- `SIMULATOR_CORS_ORIGINS`
- `PORT`
- `VITE_SIMULATOR_API_BASE_URL`

Secret or sensitive configuration categories:

- `SIMULATOR_DATABASE_URL` credential material if PostgreSQL is enabled.
- `APPLICATIONINSIGHTS_CONNECTION_STRING` if Application Insights is enabled.
- `MONITOR_API_TOKEN` if monitor publishing is enabled.
- Integration credentials if external integration sync is enabled.

Production dependencies:

- Python App Service or equivalent managed Python host.
- Node/npm frontend build step.
- Durable data/export storage decision: mounted CSV/JSON storage, Azure Storage, or optional PostgreSQL.
- TLS-enabled public endpoint.
- Approved app settings and secret management.
- Optional Application Insights.

## DNS And Domain Recommendation

Use the subdomain-first model:

```text
https://hr.teemails.com
```

Do not activate this URL from teemails.com until:

1. Hosting target exists.
2. DNS owner approves the record.
3. TLS is bound.
4. `/api/health` and primary SPA refresh routes pass smoke checks.
5. Product Owner, Security, and Operations approve the launch action.

Path routing under `https://teemails.com/hr` should remain a later gateway decision because it requires SPA fallback, static asset routing, API routing, CORS, and cookie/session review.

## teemails Launcher Card Copy

Recommended card content:

| Field | Copy |
| --- | --- |
| Title | HR Workforce Planning Platform |
| Status | Manifest ready |
| Summary | Enterprise HRIS and workforce planning simulator with workflow-backed workforce, payroll, time, benefits, talent, planning, reporting, and administration foundations. |
| Recommended URL | `hr.teemails.com` |
| Active CTA | `View details` to `/apps/hr` |
| Disabled launch label | Launch pending |

Launcher behavior:

- Keep production launch disabled.
- Show `https://hr.teemails.com` as recommended future URL text only.
- Use `/apps/hr` as the current site-wide status/detail route.

## Known Blockers

- Production HR hosting target is not provisioned.
- `hr.teemails.com` DNS record is not approved or created.
- TLS certificate binding is not configured.
- Production persistence choice is pending for durable CSV/JSON storage versus optional PostgreSQL.
- Production CORS and same-origin frontend build mode need final approval.
- Full authentication/session identity remains outside the release candidate.
- External notification provider is not configured.
- External integration sync remains deterministic stub execution.
- Product Owner, Security, and Operations signoff are pending.

## Site-Wide Next Steps

1. Ingest `docs/hr-site-integration-manifest.json` into the teemails site-wide launcher catalog.
2. Update `/apps/hr` status from `Manifest needed` to `Manifest ready`.
3. Keep the live launch action disabled until hosting, DNS, TLS, and signoff are complete.
4. Continue with `ERP-MANIFEST-00` for the ERP platform.
5. Start HR deployment provisioning only after Product Owner approval for hosting and domain work.
