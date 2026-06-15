# HR Frontend QA Route Matrix

Task: `HR-FRONTEND-QA-00`
Date: 2026-06-15
Status: QA evidence package

## Boundaries

This task created HR frontend QA documentation and local screenshot evidence only. It did not deploy, create DNS records, activate `hr.teemails.com`, modify teemails/Clinical/ERP repos, change backend workflow logic, change database schema, weaken RBAC or workflow gating, add frontend dependencies, or alter package files.

## Source-Control Baseline

Initial command:

```powershell
git status --short
```

Initial result:

```text
?? hr_data_expansion_result.md
```

Protected file:

| File | Status | Handling |
| --- | --- | --- |
| `hr_data_expansion_result.md` | Untracked local evidence file | Preserved exactly; not modified, formatted, staged, or committed. |

Package files:

| File | Result |
| --- | --- |
| `app/frontend/package.json` | No diff before QA. |
| `app/frontend/package-lock.json` | No diff before QA. |

## Browser Evidence Environment

| Area | Value |
| --- | --- |
| Frontend | Vite dev server at `http://127.0.0.1:5190` |
| Backend | FastAPI at `http://127.0.0.1:8015` |
| API base | `VITE_SIMULATOR_API_BASE_URL=http://127.0.0.1:8015` |
| Demo user | `VITE_HRIS_USER_ID=USR_SYSTEM_ADMIN` |
| Browser | Installed Chrome through local Chrome DevTools Protocol |
| Browser plugin | Not available in this session |
| Playwright | Not installed; no browser dependency was added |
| Evidence path | `metadata/visual_audit/hr/frontend_qa/current/` |
| Manifest | `metadata/visual_audit/hr/frontend_qa/current/manifest.json` |

## Evidence Summary

| Check | Result |
| --- | --- |
| Route viewport checks | 54 checks: desktop, tablet, and mobile for 18 routes |
| Screenshots | 61 local PNG screenshots |
| Route failures | 1 route viewport finding |
| Modal failures | 0 |
| Console events | 2 missing `favicon.ico` 404 events |
| Raw JSON visible | No |
| Framework overlay | No |
| Route smoke | Passed HTTP 200 for every required route |

The original route finding was a desktop-only page-level overflow on `/training-compliance` at `1440x1000`, measured at 200px. Tablet and mobile captures rendered without page-level overflow.

## HR-FRONTEND-QA-01 Update

`HR-FRONTEND-QA-01` resolved the desktop `/training-compliance` overflow and favicon console noise.

| Check | Result |
| --- | --- |
| `/training-compliance` desktop focused CDP check | Passed at `1440x1000`; document width `1425px`, viewport width `1440px`, overflow `0px`. |
| Root cause | Course cards inherited a four-column `.metric-list.compact` with 150px minimum tracks, forcing a 600px intrinsic card width. |
| Fix | Course-card metric strips now use two flexible columns and explicit min-width containment. |
| Favicon | Added lightweight SVG favicon and HTML icon declaration; focused browser rerun captured no console events. |
| Deployment state | No deployment, DNS, or `hr.teemails.com` activation performed. |

## Route Matrix

| Route | Expected page title/context | Expected primary content | Expected actions | Expected status/readiness indicators | Expected disabled/deployment-gated messaging | Expected table/list behavior | Expected empty/loading/error behavior | Expected responsive behavior | QA status | Notes/blockers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `/` | Dashboard fallback; redirects to `/dashboard` | Workforce KPIs, payroll chart, workforce mix, PTO and open-position summaries | Export Report, Add Employee | Readiness chips, launch-disabled route metadata | HR launch remains disabled until hosting/DNS/TLS/approval | Dashboard cards/charts stack | Offline/loading states available through shared status banner | Desktop/tablet/mobile captured | Pass | Root resolved to `/dashboard`. |
| `/dashboard` | Dashboard | Workforce operating overview | Export Report, Add Employee guarded modal | Readiness banner and route metadata | Launch disabled visible | Cards/charts render without raw JSON | Shared readiness/offline messaging | Desktop/tablet/mobile captured | Pass | Dashboard Add Employee modal opened. |
| `/workers` | Workers | Employee directory and worker lifecycle context | Add Employee, transfer/termination workflow entries where data permits | Readiness and launch-disabled indicators | Guarded employee creation copy | Directory table/list rendered without page overflow | DataTable loading/offline/error states available | Desktop/tablet/mobile captured | Pass | Dense route check passed. |
| `/departments` | Departments | Department/site/cost-center structure and summaries | Add Department guarded modal | Readiness and launch-disabled indicators | Missing department workflow explanation | Department tables/lists render | Shared empty/error states available | Desktop/tablet/mobile captured | Pass | No raw JSON visible. |
| `/positions` | Positions | Position inventory, open positions, staffing context | Add Position guarded modal, Staff position where eligible | Readiness and launch-disabled indicators | Standalone position creation remains guarded | Position table renders and scrolls safely | Context warnings/error states visible when needed | Desktop/tablet/mobile captured | Pass | Add Position modal opened. |
| `/payroll` | Payroll | Payroll runs, adjustments, pay statements | Export Payroll, New Adjustment, Create Payroll Run | Readiness and launch-disabled indicators | Scoped payroll export and payroll actions remain guarded | Payroll tables render without page overflow | Shared loading/error states available | Desktop/tablet/mobile captured | Pass | Create Payroll Run modal opened. |
| `/time-attendance` | Time & Attendance | Timecards, attendance, overtime, schedules | Submit Timecard, Approve Timesheets, Add Overtime Request, Create Schedule | Readiness and launch-disabled indicators | Workflow saves guarded by backend/readiness state | Time tables render without page overflow | Route-level empty/error states available | Desktop/tablet/mobile captured | Pass | Approve Timesheets modal opened as `Approve Timecard`. |
| `/benefits` | Benefits | Benefit plans, enrollment periods, enrollments, life events | Add Plan, Open Enrollment, Report Life Event, Enroll Employee | Readiness and launch-disabled indicators | Benefits workflow commit is guarded | Benefit cards/panels render without page overflow | Modal/offline warnings available | Desktop/tablet/mobile captured | Pass | Add Plan workflow modal opened. |
| `/pto-absence` | PTO / Absence | PTO balances and absence requests | Approval/refresh workflow actions where available | Readiness and launch-disabled indicators | Saves remain guarded by workflow/backend state | PTO and absence tables render without page overflow | Shared empty/error states available | Desktop/tablet/mobile captured | Pass | Dense route check passed. |
| `/hiring-terminations` | Hiring & Terminations | Requisitions, candidates, offers, onboarding, lifecycle events | Create Requisition, Add Candidate, Extend Offer, Create Onboarding Task | Readiness and launch-disabled indicators | Talent workflows remain guarded | Talent tables and lists render | Empty/error states available | Desktop/tablet/mobile captured | Pass | No raw JSON visible. |
| `/training-compliance` | Training / Compliance | Training courses, assignments, reminders, certifications | Add Course, Assign Course, Add Certification | Readiness and launch-disabled indicators | Training workflow saves remain guarded | Training data renders | Empty/error states available | Desktop/tablet/mobile validated; QA-01 fixed desktop overflow | Pass | QA-01 focused CDP check at `1440x1000` shows `0px` page-level overflow. |
| `/headcount-planning` | Headcount Planning | Plans, plan lines, approval workflow context | Create Headcount Plan, Submit for Approval | Readiness and launch-disabled indicators | Adaptive write/approval workflow remains guarded | Planning tables render without page overflow | Workflow warnings available | Desktop/tablet/mobile captured | Pass | Create Headcount Plan modal opened. |
| `/labor-budget` | Labor Budget | Budget views, budget lines, finance planning context | Create Labor Budget, Export Budget | Readiness and launch-disabled indicators | Budget writes/exports guarded | Budget tables render without page overflow | Empty/error states available | Desktop/tablet/mobile captured | Pass | Dense route check passed. |
| `/forecast-scenarios` | Forecast Scenarios | Scenario assumptions, versions, forecast outputs | Create Scenario, Compare Scenarios | Readiness and launch-disabled indicators | Scenario write/promote workflows guarded | Forecast tables render without page overflow | Empty/error states available | Desktop/tablet/mobile captured | Pass | Dense route check passed. |
| `/plan-vs-actual` | Plan vs Actual | Variance chart/table and report context | Run Variance Report, Export Variance Report | Readiness and launch-disabled indicators | Export/report workflows guarded | Variance tables render without page overflow | Empty/error states available | Desktop/tablet/mobile captured | Pass | Dense route check passed. |
| `/exports` | Reports / Exports | Export readiness, latest manifest, templates | Custom Export, Create fresh export, template download actions | Readiness and launch-disabled indicators | Custom/scoped exports remain guarded | Export panels and table render without page overflow | Error/empty states available | Desktop/tablet/mobile captured | Pass | Custom Export modal opened. |
| `/administration` | Administration | Readiness, runtime, monitoring, control-plane, integrations, audit panels | Simulator/admin controls visible where supported | Readiness and launch-disabled indicators | Auth/RBAC and integration persistence remain guarded | Admin tables render without page overflow | 403/control-plane states handled in UI | Desktop/tablet/mobile captured | Pass | Captured with `USR_SYSTEM_ADMIN`. |
| `/health` | Administration alias | System health and administration context | Same as Administration | Readiness and launch-disabled indicators | Same as Administration | Admin panels render without page overflow | Same as Administration | Desktop/tablet/mobile captured | Pass | Alias renders Administration route. |

## Modal / Workflow Matrix

| Route | Workflow/modal | Result | Screenshot |
| --- | --- | --- | --- |
| `/dashboard` | Add Employee guarded modal | Pass | `modal-dashboard-add-employee-desktop.png` |
| `/positions` | Add Position guarded modal | Pass | `modal-positions-add-position-desktop.png` |
| `/payroll` | Create Payroll Run workflow modal | Pass | `modal-payroll-create-run-desktop.png` |
| `/time-attendance` | Approve Timesheets workflow modal | Pass | `modal-time-approve-timesheets-desktop.png` |
| `/benefits` | Add Plan workflow modal | Pass | `modal-benefits-add-plan-desktop.png` |
| `/headcount-planning` | Create Headcount Plan workflow modal | Pass | `modal-headcount-create-plan-desktop.png` |
| `/exports` | Custom Export guarded modal | Pass | `modal-exports-custom-export-desktop.png` |

## QA Findings

| Finding | Severity | Evidence | Recommendation |
| --- | --- | --- | --- |
| `/training-compliance` desktop page-level horizontal overflow | Resolved | QA-00 CDP route audit measured 200px overflow; QA-01 focused CDP rerun measured `0px` overflow. | Fixed with course-card metric-grid containment. |
| Missing favicon console noise | Resolved | QA-00 captured two `favicon.ico` 404 console entries; QA-01 focused browser rerun captured no console events. | Fixed with SVG favicon asset and HTML icon declaration. |
