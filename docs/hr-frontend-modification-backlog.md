# HR Frontend Modification Backlog

Task: `HR-FRONTEND-MOD-00`
Date: 2026-06-15
Status: recommended backlog for future frontend implementation sprints

## HR-FE-01 Completion Note

`HR-FE-01` completed the first safe frontend polish layer: shared route headers, readiness launch-disabled messaging, generic table readability, toolbar wrapping, status badge token consistency, disabled-action modal copy, focus-visible styling, and mobile wrapping improvements.

## HR-FE-02 Completion Note

`HR-FE-02` completed the next safe frontend polish layer: mobile dense-route interaction hardening, table overflow affordances, horizontally scrollable mobile navigation/tabs, stacked mobile action clusters, narrow modal/form behavior, and badge/chip wrapping safeguards.

## HR-FRONTEND-QA-00 Evidence Note

`HR-FRONTEND-QA-00` added the current manual browser QA and screenshot evidence package:

- `docs/hr-frontend-qa-route-matrix.md`
- `docs/hr-frontend-manual-browser-qa.md`
- `docs/hr-frontend-screenshot-evidence-index.md`
- Local generated evidence at `metadata/visual_audit/hr/frontend_qa/current/`

The evidence captured 54 route viewport checks, 61 screenshots, 0 modal failures, 2 missing favicon console events, and 1 desktop `/training-compliance` overflow finding.

## HR-FRONTEND-QA-01 Completion Note

`HR-FRONTEND-QA-01` resolved the documented desktop `/training-compliance` overflow and missing favicon console noise. The fix was frontend-only, preserved package files, and did not deploy or activate `hr.teemails.com`.

The next frontend implementation sprint should focus on workflow modal consistency or accessibility/focus QA before broad redesign.

## Classification

| Class | Meaning |
| --- | --- |
| `safe_now` | Frontend-only, preserves route/API contracts, suitable for the next sprint. |
| `needs_backend_contract` | Requires API, persistence, workflow, or schema agreement before UI implementation. |
| `needs_design_decision` | Requires product/design decision before implementation. |
| `needs_auth/deployment_approval` | Requires approved auth, hosting, DNS, TLS, or production launch decision. |
| `blocked_by_dirty_worktree` | Must not depend on protected local/untracked files or unrelated dirty state. |
| `defer` | Valuable later, but not needed for the next frontend polish sprint. |

## Prioritized Backlog

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Standardize route headings and action clusters | `safe_now` | Completed first pass in `HR-FE-01`; future work can refine per-route action order. |
| 2 | Normalize empty/loading/error/fallback states | `safe_now` | Completed shared `DataTable` pass in `HR-FE-01`; bespoke module tables still need route-by-route copy review. |
| 3 | Improve status badge vocabulary | `safe_now` | Completed shared token/styling pass in `HR-FE-01`; module-specific statuses can continue to align. |
| 4 | Table scanability pass | `safe_now` | Completed shared table shell/scroll-note pass in `HR-FE-01`; dense route tables remain for `HR-FE-02`. |
| 5 | Modal copy and dependency guard polish | `safe_now` | Completed generic disabled-action modal pass in `HR-FE-01`; domain workflow modals can be refined later. |
| 6 | Dashboard density refinement | `safe_now` | Preserve current dashboard components while tightening KPI, chart, and source-note hierarchy. |
| 7 | Workers route usability pass | `safe_now` | Improve assignment context, lifecycle actions, and filter/empty-state language. |
| 8 | Positions route staffing workflow polish | `safe_now` | Make open-position eligibility and preview/commit state easier to scan. |
| 9 | Departments route clarity | `safe_now` | Clarify partial implementation and distinguish derived data from unavailable workflows. |
| 10 | Payroll route workflow presentation | `safe_now` | Improve payroll run, adjustment, pay statement, and export action copy. |
| 11 | Time & Attendance route polish | `safe_now` | Improve timecard, overtime, schedule, and attendance-state grouping. |
| 12 | Benefits route workflow polish | `safe_now` | Align plan/enrollment/life-event modal messaging and dependency summaries. |
| 13 | PTO / Absence route polish | `safe_now` | Clarify approval actions and refresh behavior. |
| 14 | Talent route polish | `safe_now` | Make requisition, candidate, offer, onboarding, and termination groupings easier to parse. |
| 15 | Training / Compliance route polish | `safe_now` | Desktop catalog overflow was resolved in `HR-FRONTEND-QA-01`; future work can clarify training status, reminders, certification renewal, and compliance labels. |
| 16 | Planning routes visual consistency | `safe_now` | Align Headcount Planning, Labor Budget, Forecast Scenarios, and Plan vs Actual card/table patterns. |
| 17 | Reports / Exports gating copy | `safe_now` | Separate export readiness, templates, latest manifest, and custom export placeholders. |
| 18 | Administration panel organization | `safe_now` | Separate release readiness, simulator controls, audit, reports, notifications, integrations, and security placeholders. |
| 19 | Accessibility contrast/focus review | `safe_now` | Manual QA first; avoid new tooling until approved. |
| 20 | Responsive table/mobile route pass | `safe_now` | Completed foundational CSS and interaction pass in `HR-FE-02`; compact table-to-card substitutions still need product/design approval. |
| 21 | Worker profile/detail routes | `needs_backend_contract` | Requires route model, API contract, and product scope for tabs/documents/contacts/compensation. |
| 22 | Department and position create/edit/freeze | `needs_backend_contract` | Needs workflow and persistence contracts. |
| 23 | Durable approval inbox and notification delivery | `needs_backend_contract` | Current stubs/read-only panels should remain guarded. |
| 24 | Persistent settings, security, integration credentials | `needs_backend_contract` | Requires backend persistence and security plan. |
| 25 | HRIS auth/RBAC/session rollout | `needs_auth/deployment_approval` | Explicitly out of current scope; profile/security screens are visual/reference only. |
| 26 | Activate `https://hr.teemails.com` launch behavior | `needs_auth/deployment_approval` | Requires hosting, DNS, TLS, CORS/session review, and signoff. |
| 27 | Add screenshot/visual-regression automation | `needs_design_decision` | QA-00 added local CDP screenshot evidence; committed automation ownership still needs a tooling decision. |
| 28 | Split `App.jsx` into route modules | `defer` | Helpful maintainability work, but higher regression risk than route-level UX polish. |
| 29 | Code-split Vite bundle | `defer` | Build passes under Vite 8 but warns about a 651.02 kB JS chunk; consider after route modules are stable. |
| 30 | Dependency remediation for Vite/esbuild audit | `safe_now` | Completed by `HR-FRONTEND-SEC-00`; audit now reports 0 vulnerabilities. Keep future package work explicitly scoped. |
| 31 | Use or commit `hr_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local file; not part of committed frontend baseline. |

## Recommended Sprint Sequence

| Sprint | Recommended scope |
| --- | --- |
| `HR-FE-01` | Route-level refinement and enterprise usability polish: headings, actions, statuses, tables, modals, empty/loading/error states. |
| `HR-FE-02` | Completed mobile/responsive dense-route and table interaction polish without route, backend, package, or launch changes. |
| `HR-FE-03` | Workflow modal consistency pass across workforce, payroll, time, benefits, talent, training, and planning; the QA-00 `/training-compliance` desktop overflow fix is already complete in `HR-FRONTEND-QA-01`. |
| `HR-FE-04` | Administration, exports, reporting, integration, notification, and security placeholder hardening. |
| `HR-FE-05` | Visual QA automation and screenshot refresh workflow if approved. |
| `HR-CONTRACT-01` | Backend/product contract pass for worker profiles, org admin, persistent settings, approvals, notifications, and integrations. |
| `HR-LAUNCH-01` | Hosting/DNS/TLS/CORS/session approval and launch-link activation after deployment signoff. |

## Recommended HR-FE-01 Scope

`HR-FE-01` should be a frontend-only sprint with the following acceptance criteria:

- All current routes remain visible and route-smokeable.
- No production launch links are activated.
- No auth/RBAC behavior is introduced.
- No backend workflow logic or schema is changed.
- Existing screenshot-visible actions remain present.
- Unavailable workflows are labeled with clear operational copy rather than hidden.
- Build, preflight, backend tests, route smoke, and `git diff --check` are rerun.
- `npm audit --audit-level=high` remains clean after the `HR-FRONTEND-SEC-00` package update.

## Recommended HR-FE-03 Scope

`HR-FE-03` should be a frontend-only workflow modal consistency sprint with the following acceptance criteria:

- Existing preview and commit API contracts remain unchanged.
- Workflow modal titles, intent notes, dependency messages, preview summaries, and result states use consistent operational copy.
- Save and commit buttons remain disabled or guarded where backend, auth, or deployment support is unavailable.
- No backend workflow logic, database schema, package, deployment, DNS, or launch-link changes are introduced.
- Route smoke, npm audit, build, preflight, backend tests, and diff checks continue to pass.
