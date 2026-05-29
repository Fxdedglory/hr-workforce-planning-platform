# Azure Hosting Plan

## Intent

This document records simple Azure hosting readiness for a later pass. It does not provision resources and does not require cloud deployment for local development.

## Preferred Future Shape

| Component | Preferred Azure option | Notes |
| --- | --- | --- |
| Backend API | Azure App Service | Host FastAPI with `python scripts/start_app_service.py` |
| Frontend | Same App Service | Build React with Vite and let FastAPI serve `app/frontend/dist` when `SIMULATOR_SERVE_FRONTEND=true` |
| Persistence | CSV/JSON by default, Azure Database for PostgreSQL optional | Use PostgreSQL only when durable database state is needed |
| Exports/logs | Azure Storage | Optional for batch exports and durable logs |
| Observability | Application Insights | Optional simple telemetry |

## First-Pass Boundaries

This repository currently contains:

- App settings plan.
- Runtime configuration variables.
- Local-first storage abstraction with optional PostgreSQL mode.
- API and frontend scaffolds.
- Preflight guardrails.
- App Service startup helper.
- Final deployment execution checklist.
- Quota unblock warning.

This repository does not currently contain:

- Azure resource provisioning.
- Resource deployment scripts.
- Production auth.
- Managed database migrations beyond the optional source DDL.
- Cloud storage upload implementation.

## App Service Notes

Future App Service setup should:

- Use a Python runtime compatible with the local version.
- Set app settings from `docs/azure/app_settings_reference.md`.
- Keep generated data out of source control.
- Use external storage or PostgreSQL if generated data must persist beyond App Service instance lifecycle.
- Configure CORS only for the selected frontend origin.
- Enable Application Insights if available and simple.
- Use `python scripts/start_app_service.py` as the startup command.
- Build the frontend before deployment if serving the admin UI from FastAPI.

## Quota Warning

A prior simulator deployment was blocked by App Service quota. Before provisioning later, check:

- App Service plan quota in the selected subscription and region.
- Existing App Service plans and their SKU usage.
- Regional availability.
- Naming collisions.
- Whether a shared existing plan can be reused safely.

Do not create duplicate resources when an existing approved resource can be reused.

## Future Deployment Checklist

Before any Azure deployment pass:

- Confirm subscription and region.
- Confirm available App Service quota.
- Confirm naming prefix and environment suffix.
- Confirm whether PostgreSQL is needed or CSV/JSON mode is enough.
- Confirm whether Azure Storage is needed for exports/logs.
- Confirm Application Insights availability.
- Run `python scripts/preflight_check.py`.
- Run backend tests if present.
- Run frontend build if dependencies are installed.
- Confirm no secrets are committed.
- Review `docs/azure/final_azure_deployment_execution_plan.md`.
- Review `docs/azure/quota_unblock_warning.md`.

## App Startup

Recommended App Service startup command:

```text
python scripts/start_app_service.py
```

The helper reads `PORT`, starts FastAPI on `0.0.0.0`, and enables static
frontend serving when `SIMULATOR_SERVE_FRONTEND=true`.

For a same-origin App Service deployment, build the UI with no
`VITE_SIMULATOR_API_BASE_URL` value or set it to an empty string. For split
frontend/API hosting, set it to the public API base URL during the Vite build.
