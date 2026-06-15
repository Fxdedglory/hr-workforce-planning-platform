# HR-FE-02 Mobile Dense Route Summary

Task: `HR-FE-02`
Date: 2026-06-15
Status: implemented and validated

## Scope

`HR-FE-02` implemented frontend-only responsive usability polish for the HR workforce app. The sprint preserved the current route map, backend workflow contracts, database schema, package files, and production launch gating.

Out of scope items remained untouched: deployment, DNS, `hr.teemails.com` activation, backend workflow logic, database schema, UI library additions, dependency remediation, and unrelated local files.

## Initial Dirty State

Initial command:

```powershell
git status --short
```

Initial result:

```text
?? hr_data_expansion_result.md
```

Protected file handling:

| File | Status | Handling |
| --- | --- | --- |
| `hr_data_expansion_result.md` | Untracked local evidence file | Preserved exactly; not modified, formatted, staged, or committed. |

Package protection:

| File | Result |
| --- | --- |
| `app/frontend/package.json` | No diff before implementation; not modified. |
| `app/frontend/package-lock.json` | No diff before implementation; not modified. |

## Implemented Frontend Changes

Changed file:

| File | Change summary |
| --- | --- |
| `app/frontend/src/styles.css` | Added responsive dense-route polish for narrow tablets and phones. |

Implemented improvements:

| Area | HR-FE-02 behavior |
| --- | --- |
| Viewport containment | Added root/body overflow protections so dense route content does not create page-level horizontal drift. |
| Touch usability | Added mobile tap sizing for page actions, icon buttons, row actions, modal actions, and workflow controls. |
| Header and shell | Allowed breadcrumbs, topbar actions, profile controls, and route metadata chips to wrap cleanly. |
| Mobile navigation | Converted grouped sidebar navigation into a horizontally scrollable grouped rail on phone widths while preserving all route entries. |
| Dense tables | Strengthened table shell min-width behavior, mobile cell padding, horizontal scrolling, and touch momentum. |
| Tabs and selectors | Added horizontal scroll behavior for module tabs, PTO tabs, export category tabs, scenario selectors, and Administration subnav. |
| Modals and forms | Collapsed wide workflow fields, improved modal padding, and made modal action controls stack at mobile widths. |
| Status and badges | Allowed status badges, readiness chips, route metadata, format badges, and level pills to wrap rather than overflow. |
| Chart-heavy routes | Added responsive overflow handling for dashboard and payroll chart areas. |

No React route logic, API client behavior, backend contracts, or package files were changed.

## Route Inventory Preserved

All existing routes remained visible and smoke-testable:

| Route | Result |
| --- | --- |
| `/` | 200 |
| `/dashboard` | 200 |
| `/workers` | 200 |
| `/departments` | 200 |
| `/positions` | 200 |
| `/payroll` | 200 |
| `/time-attendance` | 200 |
| `/benefits` | 200 |
| `/pto-absence` | 200 |
| `/hiring-terminations` | 200 |
| `/training-compliance` | 200 |
| `/headcount-planning` | 200 |
| `/labor-budget` | 200 |
| `/forecast-scenarios` | 200 |
| `/plan-vs-actual` | 200 |
| `/exports` | 200 |
| `/administration` | 200 |
| `/health` | 200 |

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed: `Preflight passed.` |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 250 tests passed in 205.95s. |
| `cd app\frontend; npm run build` | Passed under Vite 8.0.16. Warning remains: JS chunk `653.50 kB` exceeds the 500 kB advisory threshold. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed: startup target `app.backend.main:app`, frontend serving enabled, `status=ok`. |
| Local Vite preview route smoke | Passed for all listed routes; each returned 200 and the SPA root. |
| `npm run check` | Not defined in `app/frontend/package.json`; no check script was invented. |
| `git diff --check` | Passed after final documentation updates. |
| `git diff --cached --check` | Passed before commit. |

## Remaining Backlog

The responsive foundation is improved, but the following items remain appropriate for later sprints:

| Item | Classification | Notes |
| --- | --- | --- |
| Desktop `/training-compliance` overflow | `resolved` | Resolved in `HR-FRONTEND-QA-01`; focused CDP rerun at desktop `1440x1000` measured `0px` page-level overflow. |
| Route-specific mobile card alternatives for very wide tables | `needs_design_decision` | HR-FE-02 preserved table contracts and added scroll affordances; converting tables to cards needs product approval. |
| Workflow modal content hierarchy by domain | `safe_now` | HR-FE-02 improved mobile stacking; HR-FE-03 can refine copy and preview sections per workflow family. |
| Worker profile/detail routes | `needs_backend_contract` | Requires route and API contract decisions. |
| Durable notifications, preferences, and integration credentials | `needs_backend_contract` | Requires persistence and security scope. |
| Auth/RBAC/session behavior | `needs_auth/deployment_approval` | Still explicitly out of frontend polish scope. |
| `hr.teemails.com` launch activation | `needs_auth/deployment_approval` | Requires hosting, DNS, TLS, CORS/session review, and approval. |
| Vite bundle splitting | `defer` | Build passes; single bundle warning remains advisory. |

## Recommended Next Sprint

Recommended next implementation sprint: `HR-FE-03` workflow modal consistency pass.

Suggested scope:

- Normalize workflow modal titles, preview summaries, dependency messages, and commit-result language.
- Preserve all existing preview and commit API contracts.
- Keep unavailable or auth/deployment-gated actions visible with clear operational copy.
- Avoid backend logic, schema, package, deployment, DNS, and launch-link changes.

## Current Browser QA Evidence

`HR-FRONTEND-QA-00` refreshed post-FE-02 evidence:

| Evidence | Result |
| --- | --- |
| Route viewport checks | 54 checks across desktop, tablet, and mobile |
| Screenshots | 61 local PNG artifacts under `metadata/visual_audit/hr/frontend_qa/current/` |
| Route smoke | Passed HTTP 200 for all required routes |
| Modal checks | 7 representative modals, 0 failures |
| Route findings | 1 desktop `/training-compliance` overflow finding |
| Console events | 2 missing `favicon.ico` 404 entries |
| Large chunk warning | Still present: Vite JS chunk `653.50 kB` exceeds the 500 kB advisory threshold |
| Evidence docs | `docs/hr-frontend-qa-route-matrix.md`, `docs/hr-frontend-manual-browser-qa.md`, `docs/hr-frontend-screenshot-evidence-index.md` |

`HR-FRONTEND-QA-01` added the focused follow-up:

| Evidence | Result |
| --- | --- |
| `/training-compliance` desktop overflow | Resolved: document width `1425px` inside `1440px` viewport, overflow `0px`. |
| Favicon console noise | Resolved: SVG favicon asset and icon declaration added; focused rerun captured no console events. |
| Package files | Remained clean; no dependency or package lock change. |
| Deployment gating | Preserved; no deployment, DNS, or `hr.teemails.com` activation. |
