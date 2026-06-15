# HR Frontend Modification Baseline

Task: `HR-FRONTEND-MOD-00`
Date: 2026-06-15
Status: baseline and planning only

## Boundaries

This baseline prepares the next HR frontend modification sprint. The original `HR-FRONTEND-MOD-00` pass did not implement `HR-FE-01`, deploy, create DNS records, activate `hr.teemails.com`, modify other repos, change backend workflow logic, change database schema, add UI libraries, or remediate dependencies. The follow-up `HR-FRONTEND-SEC-00` audit remediation is recorded below.

The repository remains implementation evidence, not the source of truth. Product decisions, deployment approvals, and auth/security scope must remain explicit before production launch behavior changes.

## Source-Control Baseline

Initial command:

```powershell
git status --short
```

Initial result:

```text
?? hr_data_expansion_result.md
```

Protected local file:

| File | Status | Handling |
| --- | --- | --- |
| `hr_data_expansion_result.md` | Untracked local evidence file | Preserve exactly; do not modify, format, stage, or commit. |

No other dirty files were present at task start.

## Frontend Stack

| Area | Current implementation |
| --- | --- |
| App framework | React 19 with Vite 8 under `app/frontend` after `HR-FRONTEND-SEC-00`. |
| Entry points | `app/frontend/src/main.jsx`, `app/frontend/src/App.jsx`. |
| Routing model | Browser-history SPA routing implemented in `App.jsx`; no file-system router. |
| Styling | Single CSS stylesheet at `app/frontend/src/styles.css` using enterprise HRIS tokens and responsive media queries. |
| Data access | `app/frontend/src/api.js` fetches FastAPI endpoints and supports `/HR` path-base detection. |
| Fallback data | `app/frontend/src/mockData.js` supports offline preview and labeled degraded states. |
| Build output | `app/frontend/dist`; ignored as generated build output. |
| Local frontend | `http://127.0.0.1:5173` with `npm run dev -- --host 127.0.0.1 --port 5173`. |
| Local backend | `http://127.0.0.1:8000` with `.\.venv\Scripts\python.exe -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000`. |
| API base override | `VITE_SIMULATOR_API_BASE_URL`. |
| User id override | `VITE_HRIS_USER_ID`, defaulting to `USR_HR_ADMIN`. |

## Route Inventory

Routes are documented in `docs/hr-site-integration-manifest.json` and rendered by `renderSection` in `app/frontend/src/App.jsx`.

| Route | Nav label | Component | Current status |
| --- | --- | --- | --- |
| `/` | Dashboard fallback | `Dashboard` after redirect to `/dashboard` | Implemented SPA fallback. |
| `/dashboard` | Dashboard | `Dashboard` | Implemented with KPIs, payroll chart, workforce mix, PTO, and open positions. |
| `/workers` | Workers | `Workers` | Implemented directory with assignment context, transfer, and termination workflow entry points. |
| `/departments` | Departments | `Departments` | Partially implemented operational summary and table views. |
| `/positions` | Positions | `Positions` | Implemented inventory, open position context, and staffing workflow entry points. |
| `/payroll` | Payroll | `Payroll` | Implemented payroll runs, adjustments, and guarded payroll actions. |
| `/time-attendance` | Time & Attendance | `TimeAttendance` | Implemented timecards, attendance events, overtime, schedules, and workflow actions. |
| `/benefits` | Benefits | `Benefits` | Implemented benefit plans, enrollment periods, employee enrollments, life events, and workflow modals. |
| `/pto-absence` | PTO / Absence | `PtoAbsence` | Implemented PTO and absence request views with approval actions. |
| `/hiring-terminations` | Hiring & Terminations | `HiringTerminations` | Implemented requisitions, candidates, offers, onboarding, lifecycle actions. |
| `/training-compliance` | Training / Compliance | `TrainingCompliance` | Implemented training courses, assignments, reminders, certifications, and compliance views. |
| `/headcount-planning` | Headcount Planning | `HeadcountPlanning` | Implemented planning workflow entry points and planning data views. |
| `/labor-budget` | Labor Budget | `LaborBudget` | Implemented budget views and planning workflow actions. |
| `/forecast-scenarios` | Forecast Scenarios | `ForecastScenarios` | Implemented forecast scenario views and compare actions. |
| `/plan-vs-actual` | Plan vs Actual | `PlanActual` | Implemented variance chart/table and report/export actions. |
| `/exports` | Reports / Exports | `Exports` | Implemented export readiness, templates, and guarded export actions. |
| `/administration` | Administration | `Administration` | Partially implemented readiness, runtime, monitoring, control-plane, integration, audit, and simulator controls. |
| `/health` | Administration alias | `Administration` | Implemented as a route alias for system health context. |

## Layout And Component Inventory

| Surface | Components / files | Notes |
| --- | --- | --- |
| App shell | `App`, `AppSidebar`, `AppTopbar`, `AppFooter` | Two-column enterprise shell with grouped navigation, sticky topbar, footer build metadata. |
| Navigation | `navGroups`, `sectionRoutes`, `routeAliases`, `NavIcon`, `UtilityIcon` | Grouped HRIS navigation: Workforce, Compensation & Time, Talent, Planning & Analytics, System. |
| Header actions | `PageHeading`, `SearchShell`, `NotificationPopover`, `ProfileMenu` | Visible actions open modals or read-only shells. Search and profile/auth behavior are intentionally visual or guarded. |
| Status/readiness | `StatusBanner`, `ReadinessOverview`, `StatusBadge`, `WorkflowMessages` | Explicit connected/loading/offline/fallback/readiness messaging. |
| Data views | `DataTable`, `DataSection`, module-specific tables | Shared fallback/loading/error/empty states exist; many module tables are bespoke for richer operational context. |
| Dashboard | `DashboardKpiCard`, `PayrollPlanChart`, `WorkforceTypeCard`, `DepartmentHeadcountCard`, `RecentPtoCard`, `OpenPositionsCard` | Strongest visual landing route; derives summaries from live or fallback data. |
| Workforce workflows | `StaffingWorkflowPanel`, `WorkerLifecyclePanel` | Preview/commit panels for staffing, transfer, and termination. |
| Benefits workflows | `BenefitPlanModal`, `EnrollmentPeriodModal`, `EmployeeEnrollmentModal`, `LifeEventModal`, `LifeEventDecisionModal` | Dedicated benefits workflow modals with dependency guards. |
| Domain workflow modals | `TalentWorkflowModal`, `TimeWorkflowModal`, `PayrollWorkflowModal`, `TrainingWorkflowModal`, `PlanningWorkflowModal` | Shared preview/commit pattern by domain. |
| Export/admin | `ExportActionPanel`, `ExportTemplateCard`, `IntegrationCard`, `Administration` | Readiness, templates, integration stubs, audit, reporting, control-plane panels. |
| API client | `app/frontend/src/api.js` | Central endpoint inventory and commit helpers. Commit helpers send `X-Confirm-Generation: true` where required. |

## Visual Evidence

Existing visual reference and screenshot evidence:

| Location | Contents |
| --- | --- |
| `docs/designs/meridian-hris/enterprise-hris-design-spec.md` | Navigation groups, portfolio/login boundary, auth/RBAC out-of-scope notes. |
| `docs/designs/meridian-hris/ui-mapping.md` | Screenshot-to-route/module mapping and reference-only login/profile/security handling. |
| `docs/designs/meridian-hris/screenshots/` | Dashboard, workers, departments, positions, payroll, time, benefits, PTO, talent, training, planning, exports, administration, login/profile/notification references. |
| `docs/hr-frontend-qa-route-matrix.md` | Current HR-FRONTEND-QA-00 route matrix and browser QA findings. |
| `docs/hr-frontend-manual-browser-qa.md` | Current manual browser QA checklist and responsive QA summary. |
| `docs/hr-frontend-screenshot-evidence-index.md` | Current screenshot evidence index for local generated artifacts. |
| `docs/hr-frontend-qa01-overflow-favicon-fix.md` | Focused QA-01 root-cause, fix, browser evidence, and validation record for `/training-compliance` and favicon noise. |
| `metadata/visual_audit/hr/frontend_qa/current/manifest.json` | Local generated manifest: 54 route viewport checks, 61 screenshots, 1 route finding, 0 modal failures, 2 favicon console events. |

Screenshots were refreshed in `HR-FRONTEND-QA-00` using installed Chrome through local CDP. The Browser plugin was not available and Playwright is not installed; no heavy screenshot tooling or dependency was added.

## Frontend Health Validation

Validation was run from the current worktree, preserving the untracked protected file.

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed: `Preflight passed.` |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 250 tests passed in 207.21s. |
| `cd app\frontend; npm run build` | Passed: Vite build completed in 2.01s. Warning: JS chunk `661.82 kB` exceeds Vite's 500 kB warning threshold. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed: startup target `app.backend.main:app`, frontend serving enabled, `status=ok`. |
| Local Vite preview route smoke | Passed: all manifest routes returned HTTP 200 and included the app root. |
| `cd app\frontend; npm audit --audit-level=high` | Failed: 2 high findings via `esbuild` through `vite`; dependency remediation is out of scope for this baseline. |
| `git diff --check` | Passed. |
| `git diff --cached --check` | Passed. |

Route smoke coverage:

```text
/ -> 200
/dashboard -> 200
/workers -> 200
/departments -> 200
/positions -> 200
/payroll -> 200
/time-attendance -> 200
/benefits -> 200
/pto-absence -> 200
/hiring-terminations -> 200
/training-compliance -> 200
/headcount-planning -> 200
/labor-budget -> 200
/forecast-scenarios -> 200
/plan-vs-actual -> 200
/exports -> 200
/administration -> 200
/health -> 200
```

### HR-FRONTEND-SEC-00 Update

The npm audit blocker identified during `HR-FRONTEND-MOD-00` has been remediated in `HR-FRONTEND-SEC-00` with a targeted frontend toolchain update:

| Package | Before | After |
| --- | --- | --- |
| `vite` | `^6.0.5` / resolved `6.4.2` | `^8.0.16` / resolved `8.0.16` |
| `@vitejs/plugin-react` | `^4.3.4` / resolved `4.7.0` | `^6.0.2` / resolved `6.0.2` |

Updated validation:

| Command | Result |
| --- | --- |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `cd app\frontend; npm run build` | Passed under Vite `8.0.16`; large single JS chunk warning remains at 651.02 kB. |
| Local Vite preview route smoke | Passed for all manifest routes. |

`HR-FE-01` is now unblocked from the frontend audit perspective. Deployment, DNS, TLS, launch activation, Product/Security/Ops approval, and auth/RBAC remain separate blockers.

### HR-FE-01 Update

`HR-FE-01` implemented route-level frontend polish using shared shell components. The implementation added consistent route metadata, launch-disabled context, stronger readiness messaging, safer generic table rendering, wrapped toolbar controls, normalized status badge tokens, clearer disabled-action modal copy, and responsive/focus polish.

Changed frontend surfaces:

- `PageHeading`
- `StatusBanner`
- `StatusBadge`
- `DataTable`
- `WorkforceToolbar`
- `ActionFormModal`
- `app/frontend/src/styles.css`

No deployment, DNS, launch activation, backend workflow logic, database schema, backend API contract, dependency remediation, or UI library changes were made.

Whitespace validation passed for both unstaged and staged diffs before commit.

### HR-FE-02 Update

`HR-FE-02` implemented frontend-only mobile dense-route and table usability polish in `app/frontend/src/styles.css`. The implementation added viewport overflow protections, stronger wrapping for route metadata and header controls, a horizontally scrollable grouped mobile navigation rail, tablet/mobile table overflow affordances, horizontally scrollable module tabs/selectors, stacked mobile row/modal actions, collapsed wide workflow form fields, and safer status/badge wrapping.

Preserved boundaries:

- No deployment, DNS, or `hr.teemails.com` activation.
- No backend workflow logic, database schema, or API contract changes.
- No package file, dependency, or UI library changes.
- No unrelated dirty file changes.
- Protected untracked `hr_data_expansion_result.md` remained unmodified and unstaged.

Updated validation:

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed: `Preflight passed.` |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 250 tests passed in 205.95s. |
| `cd app\frontend; npm run build` | Passed under Vite `8.0.16`; large single JS chunk warning remains at 653.50 kB. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed: startup target `app.backend.main:app`, frontend serving enabled, `status=ok`. |
| Local Vite preview route smoke | Passed for all manifest routes. |
| `npm run check` | Not defined in `app/frontend/package.json`; no check script was invented. |

### HR-FRONTEND-QA-00 Update

`HR-FRONTEND-QA-00` added the current manual browser QA and screenshot evidence package.

| Area | Result |
| --- | --- |
| Route coverage | 54 route viewport checks across desktop, tablet, and mobile for all required routes. |
| Screenshot evidence | 61 local PNG screenshots under `metadata/visual_audit/hr/frontend_qa/current/`. |
| Route findings | 1 desktop `/training-compliance` page-level horizontal overflow finding. |
| Modal evidence | 7 representative guarded/workflow modals opened and fit the desktop viewport. |
| Console evidence | 2 missing `favicon.ico` 404 events; no framework overlay or app exception captured. |
| Raw JSON visibility | No raw JSON or `[object Object]` found in captured routes. |
| Deployment gating | `hr.teemails.com` launch remained disabled; no deployment, DNS, or launch-link activation occurred. |
| Evidence docs | `docs/hr-frontend-qa-route-matrix.md`, `docs/hr-frontend-manual-browser-qa.md`, `docs/hr-frontend-screenshot-evidence-index.md` |

### HR-FRONTEND-QA-01 Update

`HR-FRONTEND-QA-01` resolved the two focused QA-00 findings:

| Area | Result |
| --- | --- |
| `/training-compliance` root cause | Course cards inherited a four-column `.metric-list.compact` with 150px minimum tracks, forcing a 600px intrinsic metric strip inside approximately 382px cards. |
| Overflow fix | Course-card metric strips now use two flexible columns with explicit min-width containment on the grid and card children. |
| Focused browser evidence | Chrome/CDP rerun at `1440x1000` measured document width `1425px`, viewport width `1440px`, and `0px` overflow. |
| Favicon fix | Added `app/frontend/public/favicon.svg` and an HTML icon declaration; focused rerun captured no console events. |
| Validation | Preflight, 250 backend tests, frontend build, npm audit, App Service startup check, Vite preview route smoke, focused browser check, and diff checks passed. |
| Package files | `app/frontend/package.json` and `app/frontend/package-lock.json` remained clean. |
| Deployment gating | No deployment, DNS, or `hr.teemails.com` launch activation occurred. |

## UX Inventory

| Area | Current observation | Recommended handling |
| --- | --- | --- |
| Navigation | All primary routes are visible and navigable. `/health` is an Administration alias. | Keep route labels stable; add polish only after preserving current route contract. |
| Layout density | Dashboard is polished; operational pages are dense and table-heavy. | Improve scan hierarchy route by route without broad redesign. |
| Mobile/responsive | `HR-FE-02` strengthened tablet and phone behavior for the shell, nav, dense tables, tabs, action clusters, and workflow modals. Dense tables still use horizontal scroll rather than product-specific card substitutions. | Use later design/product approval for route-specific compact card alternatives. |
| Empty/loading/error states | Shared `DataTable` and status components provide basic states; bespoke module tables vary. | Standardize wording and badge treatment for route-specific empty/error states. |
| Disabled actions | Visual-only, backend-pending, and auth/RBAC-pending actions are guarded through modals or disabled buttons. | Preserve visible workflows; clarify "read-only", "visual only", and "requires backend contract" copy. |
| Modal behavior | Most domains use preview/commit modals; generic action forms disable save when persistence is missing. `HR-FE-02` improved narrow-viewport modal padding, form stacking, and action sizing. | Normalize modal titles, dependency messages, preview summaries, and save button states in `HR-FE-03`. |
| Tables | Shared and bespoke tables expose real source columns but vary in density and action placement. `HR-FE-02` improved table shell overflow, cell padding, touch scroll behavior, and mobile action stacking. `HR-FRONTEND-QA-01` fixed the desktop training catalog card overflow. | Prioritize route-specific scanability and optional compact summaries after design approval. |
| Status badges | `StatusBadge`, `status-pill`, readiness chips, and module-specific statuses are all used. `HR-FE-02` reduced mobile overflow risk for badges and chips. | Continue converging on a shared status vocabulary before adding more statuses. |
| Forms | Workflow modals are comprehensive but can be long and dependency-heavy. | Improve grouping, helper copy, and validation summaries without backend changes. |
| Accessibility | Core semantic elements exist, but icon-only buttons, contrast, focus, and dense tables need manual QA. | Add an accessibility pass after route-level polish. |
| Copy clarity | The app already labels offline preview and out-of-scope auth. Some module messages remain technical. | Rewrite user-facing blockers in operational language. |
| Deployment gating | `hr.teemails.com` launch remains disabled outside this repo; HR app is not deployed. | Do not activate live launch links until hosting, DNS, TLS, and approval tasks complete. |

## Safe Changes

The following can be handled in the next frontend sprint without backend schema or workflow changes:

- Refine page headings, action grouping, and module descriptions.
- Standardize empty/loading/error/fallback messages.
- Normalize status badge labels and colors across modules.
- Improve table density, responsive scroll affordances, and record summaries.
- Tighten modal copy, dependency messages, and preview summaries.
- Polish Administration read-only/foundation panels.
- Reference existing screenshots for visual alignment without adding new design tooling.

## Risky Or Blocked Changes

| Change type | Reason |
| --- | --- |
| Live `hr.teemails.com` activation | Requires hosting, DNS, TLS, and Product/Security/Ops approval. |
| HRIS auth/RBAC/session behavior | Explicitly out of current scope and requires security architecture. |
| Worker profile deep detail routes | Needs backend contract and route/product decisions. |
| Persistent settings, notification preferences, integration credentials | Needs backend persistence and security contracts. |
| Broad React route modularization | Useful later, but high risk before route-level polish and test coverage. |
| Dependency remediation | Resolved by `HR-FRONTEND-SEC-00`; keep future package changes explicitly scoped. |
| Use of `hr_data_expansion_result.md` | Protected untracked local file; do not stage or rely on it for committed evidence. |

## Recommended Next Sprint

Recommended next implementation sprint:

```text
HR-FE-01 - HR route-level refinement and enterprise usability polish
```

Scope should be frontend-only and should target visible, low-risk polish: route headings, action grouping, status language, table scanability, modal dependency copy, and consistent empty/loading/error states. It should not activate production links, implement auth/RBAC, add dependencies, or change backend workflow logic.
