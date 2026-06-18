# Meridian HRIS /HR Deployment Readiness

## Target

Deploy the HR portfolio app to:

    https://teemails.com/HR

## Build command

From repo root:

    .\scripts\package_hr_frontend.ps1

The script builds the Vite frontend with /HR/ as the base path and creates:

    artifacts\teemails-HR\HR
    artifacts\teemails-HR.zip

## Deployment layout

Upload the contents of:

    artifacts\teemails-HR\HR

to the /HR directory or virtual application under teemails.com.

Expected production paths:

    /HR/index.html
    /HR/assets/*
    /HR/favicon.svg
    /HR/web.config

## SPA route fallback

The app uses client-side routes:

    /HR/login
    /HR/dashboard
    /HR/workers
    /HR/headcount
    /HR/positions
    /HR/pto
    /HR/payroll
    /HR/benefits
    /HR/reports
    /HR/administration

The included web.config rewrites direct route requests back to:

    /HR/index.html

This is required for IIS or Azure App Service Windows hosting.

## Smoke test after deployment

Verify these routes directly in the browser:

    https://teemails.com/HR/login
    https://teemails.com/HR/dashboard
    https://teemails.com/HR/workers
    https://teemails.com/HR/headcount
    https://teemails.com/HR/positions
    https://teemails.com/HR/pto
    https://teemails.com/HR/payroll
    https://teemails.com/HR/benefits
    https://teemails.com/HR/reports
    https://teemails.com/HR/administration

## Expected behavior

- Login screen renders.
- Sign in routes to Dashboard.
- Sidebar navigation works.
- Direct refresh on /HR/workers does not 404.
- Static assets load from /HR/assets.
- Favicon loads from /HR/favicon.svg.
- CSV export works on Workers and Reports.
- Add/View modals and drawers work across the HR app.

## Known demo limitations

- Authentication is local demo session state.
- Backend/API calls can fall back to polished demo data.
- Integrations are visual/demo-ready, not production-connected.
- The HR app is intended as a portfolio module, not a production HRIS.
