# HR Frontend QA-01 Overflow And Favicon Fix

Task: `HR-FRONTEND-QA-01`
Date: 2026-06-15
Status: implemented and validated

## Scope

This task fixed the focused findings from `HR-FRONTEND-QA-00` without deployment, DNS, `hr.teemails.com` activation, backend workflow changes, database schema changes, UI library changes, package changes, or cross-repo changes.

Protected local evidence was preserved:

| File or path | Handling |
| --- | --- |
| `hr_data_expansion_result.md` | Preserved exactly; not modified, formatted, staged, or committed. |
| `metadata/visual_audit/hr/frontend_qa/current/` | Preserved as local generated QA evidence; not staged. |

Package state remained clean:

| File | Result |
| --- | --- |
| `app/frontend/package.json` | No diff. |
| `app/frontend/package-lock.json` | No diff. |

## Root Cause

`/training-compliance` rendered three catalog cards at desktop `1440x1000`. Each card was approximately 382px wide, but the nested `.metric-list.compact` used four fixed minimum tracks:

```css
grid-template-columns: repeat(4, minmax(150px, 1fr));
```

That forced a 600px intrinsic grid inside each card. The card content widened the course-card grid, and the third desktop card extended 200px beyond the viewport.

Focused CDP diagnosis before the fix:

| Measurement | Result |
| --- | --- |
| Viewport | `1440x1000` |
| Document width | `1640px` |
| Overflow | `200px` |
| Culprit | `.course-card .metric-list.compact` fixed 600px intrinsic width |
| Raw JSON | No |
| Framework overlay | No |
| Console | One `favicon.ico` 404 during the focused run |

## Fix Applied

Frontend CSS was scoped to course cards:

| File | Change |
| --- | --- |
| `app/frontend/src/styles.css` | Added `min-width: 0` containment to `.course-card-grid`, `.course-card`, and direct card children. |
| `app/frontend/src/styles.css` | Changed `.course-card .metric-list.compact` to two flexible columns with `repeat(2, minmax(0, 1fr))`. |

This preserves the global compact metric grid for wider panels while making course catalog cards fit their actual desktop card width.

## Favicon Fix

The Vite app did not have a `public` asset directory or favicon declaration. Chrome therefore requested `/favicon.ico` and logged low-priority 404 events.

| File | Change |
| --- | --- |
| `app/frontend/index.html` | Added a `<link rel="icon" type="image/svg+xml" href="/favicon.svg" />` declaration. |
| `app/frontend/public/favicon.svg` | Added a lightweight SVG favicon with no dependency or package-file change. |

## Focused Browser Evidence

Browser plugin support was unavailable in this session, and Playwright is not installed. The existing HR QA approach uses installed Chrome through the Chrome DevTools Protocol; no heavy browser tooling or dependency was added.

Focused CDP verification after the fix:

| Check | Result |
| --- | --- |
| Route | `/training-compliance` |
| Viewport | `1440x1000` |
| Title | `HR Workforce Simulator` |
| Heading | `Training / Compliance` |
| Document width | `1425px` |
| Viewport width | `1440px` |
| Page-level horizontal overflow | Pass: `0px` |
| Right-edge overflow elements | Pass: none |
| Intrinsic overflow elements | Pass: none |
| Raw JSON visible | Pass: no |
| Framework overlay | Pass: no |
| Console events | Pass: none |

No new large screenshots or generated metadata were committed.

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed: `Preflight passed.` |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 250 tests passed in 209.27s. |
| `cd app\frontend; npm run build` | Passed under Vite 8.0.16; known advisory large JS chunk warning remains at 653.50 kB. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed: frontend serving enabled, `status=ok`. |
| Vite preview route smoke | Passed: all 18 required routes returned 200 and included the SPA root. |
| Focused Chrome/CDP layout check | Passed: `/training-compliance` desktop overflow fixed and favicon console noise absent. |
| `npm run check` | Not defined in `app/frontend/package.json`; no check script was invented. |
| `git diff --check` | Passed after final documentation updates. |
| `git diff --cached --check` | Passed before commit. |

## Remaining QA Gaps

| Gap | Status |
| --- | --- |
| Cross-browser QA | Deferred dedicated pass. |
| Keyboard-only and focus-trap QA | Deferred accessibility pass. |
| Screen-reader QA | Deferred accessibility pass. |
| Production host QA | Blocked until HR hosting, DNS, TLS, health checks, and approvals. |
| `hr.teemails.com` launch activation | Not performed; remains blocked by deployment approval scope. |

## Next Step Recommendation

Recommended next step: `HR accessibility/focus QA`.

`ERP-FRONTEND-QA-00`, HR deployment provisioning, and a committed visual QA tooling decision are also valid follow-ups, but the remaining HR frontend risk after QA-01 is now accessibility and cross-browser behavior rather than the training catalog overflow.
