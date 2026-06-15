# HR Frontend Manual Browser QA

Task: `HR-FRONTEND-QA-00`
Date: 2026-06-15
Status: manual browser QA checklist and evidence summary

## Scope And Guardrails

This QA pass covered the current HR frontend after `HR-FE-01` and `HR-FE-02`. No deployment, DNS, `hr.teemails.com` launch activation, backend workflow change, database schema change, package change, or cross-repo change was performed.

Protected local file:

| File | Handling |
| --- | --- |
| `hr_data_expansion_result.md` | Preserved exactly; not modified, formatted, staged, or committed. |

## Browser QA Setup

| Step | Value |
| --- | --- |
| Backend | `.\.venv\Scripts\python.exe -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8015` |
| Frontend | `node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5190 --strictPort` from `app/frontend` |
| API env | `VITE_SIMULATOR_API_BASE_URL=http://127.0.0.1:8015` |
| User env | `VITE_HRIS_USER_ID=USR_SYSTEM_ADMIN` |
| Browser evidence | Installed Chrome through local CDP |
| Screenshot path | `metadata/visual_audit/hr/frontend_qa/current/` |

Browser plugin support was unavailable and Playwright is not installed in the repository. No heavy tooling or dependency was introduced.

## HR-FRONTEND-QA-01 Focused Rerun

`HR-FRONTEND-QA-01` reran the `/training-compliance` desktop browser check through installed Chrome/CDP after the focused CSS and favicon fixes.

| Check | Result |
| --- | --- |
| Route and viewport | `/training-compliance` at `1440x1000` |
| Page identity | Pass: title `HR Workforce Simulator`, heading `Training / Compliance` |
| Page-level horizontal overflow | Pass: document width `1425px`, viewport width `1440px`, overflow `0px` |
| Raw JSON | Pass: no raw JSON or `[object Object]` visible |
| Framework overlay | Pass: none |
| Console health | Pass: no console events captured after favicon link/asset addition |
| Deployment gating | Preserved: no deployment, DNS, or `hr.teemails.com` activation |

## Checklist

| Section | Manual QA focus | Result | Notes |
| --- | --- | --- | --- |
| Shell/navigation | Sidebar groups, active route state, topbar, search/profile/notifications, footer metadata | Pass | All required routes navigable; route smoke returned 200. |
| Route headers | Page title, route group, route path, helper text, action bar | Pass | Route metadata captured on all routes. |
| Readiness and deployment-disabled messaging | Readiness chips, launch-disabled route metadata, no live `hr.teemails.com` action | Pass | Launch remains disabled; no deployment activation performed. |
| Tables and dense lists | Table shells, row/list summaries, horizontal containment, no raw JSON | Pass | QA-01 fixed the desktop `/training-compliance` overflow. |
| Mobile responsive layout | Header stacking, action wrapping, nav rail behavior, table/card scrolling | Pass | Mobile captures passed without page-level overflow. |
| Worker/department/position workflows | Add Employee, Add Department, Add Position, staffing/lifecycle guarded actions | Pass | Representative Add Employee and Add Position modals opened with guard copy. |
| Payroll/time/benefits/PTO workflows | Payroll run, timesheet/timecard, benefits, PTO/absence flows | Pass | Payroll, time, benefits representative modals opened; PTO route rendered. |
| Planning, budget, forecast, and plan-vs-actual routes | Headcount, labor budget, forecast, variance views and actions | Pass | Planning routes rendered and Headcount modal opened. |
| Export/admin panels | Export readiness, templates, custom export, admin readiness/control-plane panels | Pass | Custom Export modal opened; admin route rendered with system admin user. |
| Modal/workflow clarity | Guard messages, preview/save/commit language, action footers, modal fit | Pass | Seven representative modals opened and fit desktop viewport. |
| Status badge consistency | Readiness chips, status badges, route launch-disabled status | Pass | Status/readiness indicators captured. |
| Loading/empty/error/offline states | Shared table states and warning/error banners | Pass | Shared states documented; no framework overlay observed. |
| Keyboard/focus/disabled states | Visible disabled/guarded actions, focus styling exists | Not fully tested | Requires dedicated keyboard-only accessibility pass. |
| No raw JSON visible to normal users | Object values should not leak as raw JSON or `[object Object]` | Pass | CDP audit found no raw JSON on captured routes. |

## Responsive QA

| Behavior | Result |
| --- | --- |
| Route header stacking | Pass |
| Readiness banner wrapping | Pass |
| Action-bar wrapping | Pass |
| Mobile table/card behavior | Pass with table scroll affordances |
| Modal body scroll and action containment | Pass for representative modals |
| Workflow panel readability | Pass in captured routes |
| Planning/report/export cards on small screens | Pass |
| No horizontal page overflow | Pass after QA-01 focused rerun |

## Manual QA Findings

| Finding | Status |
| --- | --- |
| Desktop `/training-compliance` page-level overflow | Resolved in `HR-FRONTEND-QA-01` |
| Missing `favicon.ico` produces two console 404 entries | Resolved in `HR-FRONTEND-QA-01` |
| Cross-browser QA | Deferred |
| Keyboard-only and screen-reader QA | Deferred accessibility pass |
| Production host QA | Blocked until HR hosting, DNS, TLS, health checks, and approvals |
| Durable workflow mutation QA | Out of scope for this frontend route/modal evidence pass |

## Result

Manual browser QA is sufficient for route visibility, guarded workflow/modal entry, launch-disabled messaging, responsive smoke evidence, and the QA-01 focused `/training-compliance` overflow fix. Production visual signoff should keep cross-browser, keyboard-only, focus-trap, and screen-reader passes as remaining frontend QA items.
