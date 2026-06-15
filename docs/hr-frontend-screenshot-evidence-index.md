# HR Frontend Screenshot Evidence Index

Task: `HR-FRONTEND-QA-00`
Date: 2026-06-15

Evidence location: `metadata/visual_audit/hr/frontend_qa/current/`

The screenshot artifacts are local generated evidence and were not committed. The repository does not currently ignore `metadata/`, so only this index and the QA docs are staged for Git.

## Evidence Summary

| Item | Result |
| --- | --- |
| Manifest | `metadata/visual_audit/hr/frontend_qa/current/manifest.json` |
| Capture helper | `metadata/visual_audit/hr/frontend_qa/current/capture-hr-frontend-qa.mjs` |
| Browser | Installed Chrome through local CDP |
| Browser plugin | Not available |
| Playwright | Not installed; no dependency added |
| Route viewport checks | 54 |
| Screenshots | 61 |
| Route findings | QA-00 historical finding: 1 desktop overflow on `/training-compliance`; resolved by QA-01 focused CDP rerun |
| Modal failures | 0 |
| Console events | QA-00 historical finding: 2 missing `favicon.ico` 404 entries; resolved by QA-01 favicon fix |

## HR-FRONTEND-QA-01 Focused Evidence

QA-01 did not commit new PNG screenshots or generated metadata. It preserved the existing local QA evidence and added a focused Chrome/CDP rerun for the fixed route.

| Check | Result |
| --- | --- |
| Route | `/training-compliance` |
| Viewport | `1440x1000` |
| Document width | `1425px` |
| Viewport width | `1440px` |
| Page-level horizontal overflow | `0px` |
| Right-edge overflow elements | None |
| Intrinsic overflow elements | None |
| Raw JSON | None visible |
| Framework overlay | None |
| Console events | None after SVG favicon link/asset addition |

## Route Screenshot Inventory

| Route | Desktop | Tablet | Mobile | Status |
| --- | --- | --- | --- | --- |
| `/` | `hr-root-desktop.png` | `hr-root-tablet.png` | `hr-root-mobile.png` | Pass |
| `/dashboard` | `hr-dashboard-desktop.png` | `hr-dashboard-tablet.png` | `hr-dashboard-mobile.png` | Pass |
| `/workers` | `hr-workers-desktop.png` | `hr-workers-tablet.png` | `hr-workers-mobile.png` | Pass |
| `/departments` | `hr-departments-desktop.png` | `hr-departments-tablet.png` | `hr-departments-mobile.png` | Pass |
| `/positions` | `hr-positions-desktop.png` | `hr-positions-tablet.png` | `hr-positions-mobile.png` | Pass |
| `/payroll` | `hr-payroll-desktop.png` | `hr-payroll-tablet.png` | `hr-payroll-mobile.png` | Pass |
| `/time-attendance` | `hr-time-attendance-desktop.png` | `hr-time-attendance-tablet.png` | `hr-time-attendance-mobile.png` | Pass |
| `/benefits` | `hr-benefits-desktop.png` | `hr-benefits-tablet.png` | `hr-benefits-mobile.png` | Pass |
| `/pto-absence` | `hr-pto-absence-desktop.png` | `hr-pto-absence-tablet.png` | `hr-pto-absence-mobile.png` | Pass |
| `/hiring-terminations` | `hr-hiring-terminations-desktop.png` | `hr-hiring-terminations-tablet.png` | `hr-hiring-terminations-mobile.png` | Pass |
| `/training-compliance` | `hr-training-compliance-desktop.png` | `hr-training-compliance-tablet.png` | `hr-training-compliance-mobile.png` | Pass after QA-01 focused rerun |
| `/headcount-planning` | `hr-headcount-planning-desktop.png` | `hr-headcount-planning-tablet.png` | `hr-headcount-planning-mobile.png` | Pass |
| `/labor-budget` | `hr-labor-budget-desktop.png` | `hr-labor-budget-tablet.png` | `hr-labor-budget-mobile.png` | Pass |
| `/forecast-scenarios` | `hr-forecast-scenarios-desktop.png` | `hr-forecast-scenarios-tablet.png` | `hr-forecast-scenarios-mobile.png` | Pass |
| `/plan-vs-actual` | `hr-plan-vs-actual-desktop.png` | `hr-plan-vs-actual-tablet.png` | `hr-plan-vs-actual-mobile.png` | Pass |
| `/exports` | `hr-exports-desktop.png` | `hr-exports-tablet.png` | `hr-exports-mobile.png` | Pass |
| `/administration` | `hr-administration-desktop.png` | `hr-administration-tablet.png` | `hr-administration-mobile.png` | Pass |
| `/health` | `hr-health-desktop.png` | `hr-health-tablet.png` | `hr-health-mobile.png` | Pass |

The original QA-00 `/training-compliance` desktop screenshot was captured before the fix and measured 200px page-level horizontal overflow. QA-01 reran the focused desktop check after the CSS change and measured `0px` page-level overflow. Tablet and mobile captures already passed overflow checks.

## Modal Screenshot Inventory

| Route | Required evidence state | Screenshot | Status |
| --- | --- | --- | --- |
| `/dashboard` | Add Employee guarded modal | `modal-dashboard-add-employee-desktop.png` | Pass |
| `/positions` | Add Position guarded modal | `modal-positions-add-position-desktop.png` | Pass |
| `/payroll` | Create Payroll Run workflow modal | `modal-payroll-create-run-desktop.png` | Pass |
| `/time-attendance` | Approve Timesheets / Timecard modal | `modal-time-approve-timesheets-desktop.png` | Pass |
| `/benefits` | Add Benefit Plan workflow modal | `modal-benefits-add-plan-desktop.png` | Pass |
| `/headcount-planning` | Create Headcount Plan workflow modal | `modal-headcount-create-plan-desktop.png` | Pass |
| `/exports` | Custom Export guarded modal | `modal-exports-custom-export-desktop.png` | Pass |

## Evidence Interpretation

- All required routes rendered meaningful app content.
- All required routes returned HTTP 200 through Vite preview route smoke.
- No captured route displayed raw JSON, `[object Object]`, or a framework error overlay.
- Route launch-disabled and readiness indicators were visible.
- Representative guarded workflow modals opened and fit the desktop viewport.
- The desktop `/training-compliance` overflow was resolved by QA-01.
- The missing favicon console noise was resolved by QA-01.
- Remaining QA gaps are cross-browser, keyboard-only/focus-trap, and screen-reader passes.
