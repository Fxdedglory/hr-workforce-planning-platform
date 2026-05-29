# Azure App Settings Reference

These settings are planned for future Azure App Service hosting. They are also valid local environment names.

| Setting | Required | Default | Description |
| --- | --- | --- | --- |
| `SIMULATOR_ENV` | Yes | `local` | Runtime environment label |
| `SIMULATOR_STORAGE_BACKEND` | Yes | `csv` | `csv` or optional `postgresql` |
| `SIMULATOR_DATA_ROOT` | Yes | `data/synthetic` | Local or mounted source data root |
| `SIMULATOR_EXPORT_ROOT` | Yes | `data/synthetic/exports` | Export batch root |
| `SIMULATOR_DATABASE_URL` | Required for PostgreSQL mode | empty | PostgreSQL connection string |
| `SIMULATOR_SERVE_FRONTEND` | No | `false` locally, `true` in App Service helper | Serves built React files from FastAPI |
| `SIMULATOR_FRONTEND_DIST` | No | `app/frontend/dist` | Built React asset directory |
| `SIMULATOR_APP_VERSION` | No | `0.4.0` | Version exposed by `/api/health` |
| `SIMULATOR_BUILD_SHA` | No | local Git SHA fallback | Build SHA exposed by `/api/health` |
| `SIMULATOR_BUILD_BRANCH` | No | local Git branch fallback | Build branch exposed by `/api/health` |
| `SIMULATOR_BUILD_TIME` | No | `local` | Build timestamp or release label |
| `SIMULATOR_RANDOM_SEED` | Yes | `20260529` | Deterministic generation seed |
| `SIMULATOR_DEFAULT_COMPANY_CODE` | Yes | `EGN-CDMO` | Synthetic company code |
| `SIMULATOR_FISCAL_YEAR_START_MONTH` | Yes | `1` | Fiscal calendar start month |
| `SIMULATOR_REQUIRE_CONFIRMATION` | Yes | `true` | Requires confirmation gates for generation actions |
| `SIMULATOR_ALLOW_SCHEMA_DRIFT` | Yes | `false` | Enables controlled schema drift simulation |
| `SIMULATOR_ALLOW_LATE_ARRIVING_RECORDS` | Yes | `true` | Enables late-arriving record generation |
| `SIMULATOR_ALLOW_RETRO_PAYROLL_ADJUSTMENTS` | Yes | `true` | Enables retro pay adjustment generation |
| `SIMULATOR_CORS_ORIGINS` | Yes | `http://localhost:5173` | Comma-separated allowed origins |
| `SIMULATOR_API_HOST` | No | `127.0.0.1` locally, `0.0.0.0` in App Service helper | Backend bind host |
| `SIMULATOR_API_PORT` | No | `8000` | Local backend port when `PORT` is not supplied |
| `PORT` | App Service supplies it | empty | Port used by Azure App Service |
| `VITE_SIMULATOR_API_BASE_URL` | Build-time only | empty for same-origin | Public API base URL for React build |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | No | empty | Optional telemetry connection string |

## Secret Handling

Do not commit real values for:

- Database passwords.
- API credentials.
- Certificates.
- Private keys.
- Payroll provider credentials.
- Real employee data extracts.

Use Azure app settings or a secret management approach selected in a later deployment pass.

## Storage Mode Examples

CSV default:

```text
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
```

PostgreSQL optional:

```text
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=<set as an App Service secret setting>
```

Do not commit real connection strings.
