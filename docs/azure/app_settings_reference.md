# Azure App Settings Reference

These settings are planned for future Azure App Service hosting. They are also valid local environment names.

| Setting | Required | Default | Description |
| --- | --- | --- | --- |
| `SIMULATOR_ENV` | Yes | `local` | Runtime environment label |
| `SIMULATOR_STORAGE_BACKEND` | Yes | `csv` | `csv` now, optional `postgres` later |
| `SIMULATOR_DATA_ROOT` | Yes | `data/synthetic` | Local or mounted source data root |
| `SIMULATOR_EXPORT_ROOT` | Yes | `data/synthetic/exports` | Export batch root |
| `SIMULATOR_DATABASE_URL` | No | empty | Future PostgreSQL connection string |
| `SIMULATOR_RANDOM_SEED` | Yes | `20260529` | Deterministic generation seed |
| `SIMULATOR_DEFAULT_COMPANY_CODE` | Yes | `EGN-CDMO` | Synthetic company code |
| `SIMULATOR_FISCAL_YEAR_START_MONTH` | Yes | `1` | Fiscal calendar start month |
| `SIMULATOR_REQUIRE_CONFIRMATION` | Yes | `true` | Requires confirmation gates for generation actions |
| `SIMULATOR_ALLOW_SCHEMA_DRIFT` | Yes | `false` | Enables controlled schema drift simulation |
| `SIMULATOR_ALLOW_LATE_ARRIVING_RECORDS` | Yes | `true` | Enables late-arriving record generation |
| `SIMULATOR_ALLOW_RETRO_PAYROLL_ADJUSTMENTS` | Yes | `true` | Enables retro pay adjustment generation |
| `SIMULATOR_CORS_ORIGINS` | Yes | `http://localhost:5173` | Comma-separated allowed origins |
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

