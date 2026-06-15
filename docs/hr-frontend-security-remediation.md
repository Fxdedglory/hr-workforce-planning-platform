# HR Frontend Security Remediation

Task: `HR-FRONTEND-SEC-00`
Date: 2026-06-15
Status: completed

## Boundary

This task remediated frontend npm audit findings only. It did not deploy HR, create DNS records, activate `hr.teemails.com`, modify `teemails_website`, Clinical, or ERP, change backend workflow logic, change database schema, introduce UI libraries, or implement `HR-FE-01`.

## Source-Control Baseline

Initial command:

```powershell
git status --short
```

Initial result:

```text
?? hr_data_expansion_result.md
```

Package state before remediation:

```powershell
git diff -- app/frontend/package.json
git diff -- app/frontend/package-lock.json
```

Both package files had no pre-existing diff.

Protected local file:

| File | Status | Handling |
| --- | --- | --- |
| `hr_data_expansion_result.md` | Untracked | Preserved exactly; not modified, formatted, staged, or committed. |

## Audit Findings Before Remediation

Commands:

```powershell
cd app\frontend
npm audit --audit-level=high
npm audit --json
```

Initial findings:

| Package | Direct? | Severity | Path | Advisory / range | npm fix guidance |
| --- | --- | --- | --- | --- | --- |
| `vite` | Yes | High | root devDependency -> `node_modules/vite` | `vite <=6.4.2`, including Windows `server.fs.deny` bypass and launch-editor UNC handling advisory | `fixAvailable: true` |
| `esbuild` | No | High | `vite` -> `esbuild` | `esbuild >=0.17.0 <0.28.1` binary integrity advisory | `fixAvailable: true` |

Starting versions:

| Package | Version |
| --- | --- |
| `vite` | `6.4.2` resolved from root range `^6.0.5` |
| `@vitejs/plugin-react` | `4.7.0` resolved from root range `^4.3.4` |
| `esbuild` | `0.25.12` transitive through Vite |

## Remediation Evaluation

`npm audit fix --dry-run --json` showed a non-force patch to `vite@6.4.3`, but after applying `npm audit fix` without force the audit still failed. The remaining clean fix required a Vite major upgrade.

| Attempt | Result |
| --- | --- |
| `npm audit fix --dry-run --json` | Proposed `vite 6.4.2 => 6.4.3`. |
| `npm audit fix` | Updated Vite to `6.4.3` but audit still failed and reported that full remediation would require `vite@8.0.16` through `npm audit fix --force`. |
| Temporary clean worktree test with `npm install vite@8.0.16 @vitejs/plugin-react@6.0.2 --save-dev` | Audit passed, build passed, route smoke passed. |

`npm audit fix --force` was not run. The final remediation used a targeted install of explicit package versions.

## Package Changes Committed

Command:

```powershell
cd app\frontend
npm install vite@8.0.16 @vitejs/plugin-react@6.0.2 --save-dev
```

Committed package changes:

| Package | Before | After | Reason |
| --- | --- | --- | --- |
| `vite` | `^6.0.5` / resolved `6.4.2` | `^8.0.16` / resolved `8.0.16` | Removes vulnerable Vite/esbuild path. |
| `@vitejs/plugin-react` | `^4.3.4` / resolved `4.7.0` | `^6.0.2` / resolved `6.0.2` | Keeps React plugin compatible with Vite 8. |

No React runtime dependency, backend package, database, or workflow logic changes were made.

Local Node/npm used for validation:

```text
node v24.11.0
npm 11.6.1
```

Vite 8 and `@vitejs/plugin-react` 6 require Node `^20.19.0 || >=22.12.0`, which is compatible with the local validation environment.

## Audit Result After Remediation

Command:

```powershell
cd app\frontend
npm audit --audit-level=high
```

Result:

```text
found 0 vulnerabilities
```

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 250 tests passed in 203.94s. |
| `cd app\frontend; npm run build` | Passed under Vite `8.0.16`; single JS chunk warning remains at 651.02 kB. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed with `status=ok`. |
| Local Vite preview route smoke | Passed for all manifest routes with HTTP 200 and app root present. |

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

## HR-FE-01 Readiness

`HR-FE-01` is unblocked from the frontend audit perspective. It should still stay frontend-only and preserve disabled HR launch behavior.

Remaining blockers outside HR-FE-01:

- HR hosting target is not provisioned.
- `hr.teemails.com` DNS, TLS, and health checks are not approved.
- Product/Security/Ops approval is still required before activation.
- HRIS auth/RBAC/session behavior remains out of scope until a separate security plan is approved.
- The Vite build still reports a large single JS chunk; this is a performance and maintainability follow-up, not an audit blocker.

## Recommended Next Step

Proceed to:

```text
HR-FE-01 - HR route-level refinement and enterprise usability polish
```

Do not proceed to deployment or launch activation from this package/security task.
