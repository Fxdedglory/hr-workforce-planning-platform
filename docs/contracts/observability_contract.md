# Observability Contract

This HR Workforce Planning simulator exposes a standard read-only monitoring surface for the future teemails Monitoring App. The endpoints summarize simulator state without exposing secrets, raw connection strings, tokens, local `.env` values, or generated bulk data contents.

## Standard Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /api/monitoring/health` | App, environment, build, storage, database applicability, and uptime status. |
| `GET /api/monitoring/source-freshness` | Latest ADP-like and Workday Adaptive-like generation, validation, export, and table freshness. |
| `GET /api/monitoring/validation` | Latest validation status, error/warning counts, and summarized issues. |
| `GET /api/monitoring/export-manifest` | Latest export batch id, generated timestamp, file count, and row count. |
| `GET /api/monitoring/run-history` | Recent generation, validation, and export run summaries. |
| `GET /api/monitoring/security-events` | Schema-compatible placeholder for future app security events. |
| `GET /api/monitoring/user-access` | Schema-compatible placeholder for future login/session events. |

## Contract Notes

- `app_name` is `hr-workforce-platform`.
- `source_systems` are `adp_like` and `workday_adaptive_like`.
- `stale_threshold_minutes` defaults to 1440 minutes for portfolio monitoring.
- Existing dashboard fields on `/api/monitoring/source-freshness` remain present for compatibility.
- Security and user-access endpoints currently return empty `events` arrays with schema fields for future Entra ID or app audit integration.

## Monitoring App Expectations

The Monitoring App should poll these endpoints as read-only inputs. Generation, validation, export, and continuous producer write actions remain guarded by confirmation controls.
