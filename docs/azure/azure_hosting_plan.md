# Azure Hosting Plan

## Intent

This document records simple Azure hosting readiness for a later pass. It does not provision resources and does not require cloud deployment for local development.

## Preferred Future Shape

| Component | Preferred Azure option | Notes |
| --- | --- | --- |
| Backend API | Azure App Service | Host FastAPI with a startup command such as `uvicorn app.backend.main:app --host 0.0.0.0 --port $PORT` |
| Frontend | Same App Service or static hosting option | Decide later based on deployment simplicity |
| Persistence | Azure Database for PostgreSQL | Optional future mode; CSV/JSON remains default locally |
| Exports/logs | Azure Storage | Optional for batch exports and durable logs |
| Observability | Application Insights | Optional simple telemetry |

## First-Pass Boundaries

This repository currently contains:

- App settings plan.
- Runtime configuration variables.
- Local-first storage abstraction.
- API and frontend scaffolds.
- Preflight guardrails.

This repository does not currently contain:

- Azure resource provisioning.
- Cloud deployment scripts.
- Production auth.
- Managed database migrations.
- Cloud storage upload implementation.

## App Service Notes

Future App Service setup should:

- Use a Python runtime compatible with the local version.
- Set app settings from `docs/azure/app_settings_reference.md`.
- Keep generated data out of source control.
- Use external storage or PostgreSQL if generated data must persist beyond App Service instance lifecycle.
- Configure CORS only for the selected frontend origin.
- Enable Application Insights if available and simple.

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

## App Startup Concept

Future backend startup command:

```text
uvicorn app.backend.main:app --host 0.0.0.0 --port $PORT
```

Future frontend strategy should be selected after the admin UI is connected to the API. For the first pass, Vite is local development only.

