# Persistence Strategy

## Default Mode: CSV/JSON

The simulator defaults to local CSV/JSON storage:

```text
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
```

This mode is required to stay fast, portable, and independent of a database for
local tests. Generated CSV, JSON metadata, export batches, logs, virtual
environments, and frontend build output remain ignored by Git.

## Optional Mode: PostgreSQL

PostgreSQL mode is available for source-system persistence tests:

```text
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<database>
```

Use this only when a local or Azure Database for PostgreSQL instance already
exists. The repo does not provision database resources.

The DDL lives at:

```text
sql/source_ddl/hr_source_postgresql.sql
```

It creates:

- `adp_like` source tables.
- `workday_adaptive_like` source tables.
- `simulator_metadata` tables for metadata documents, run history, and export
  manifests.

Each source table stores source metadata columns plus a JSONB `payload`. That
keeps the database mode compatible with controlled schema drift and avoids
duplicating every CSV column definition in application code.

## PostgreSQL Scripts

Initialize schemas and source tables:

```powershell
.\.venv\Scripts\python.exe scripts\init_postgresql_database.py `
  --database-url $env:SIMULATOR_DATABASE_URL
```

Generate seed CSV data and load it into PostgreSQL:

```powershell
.\.venv\Scripts\python.exe scripts\load_seed_data_to_postgresql.py `
  --database-url $env:SIMULATOR_DATABASE_URL `
  --output-root data\synthetic `
  --generate-first
```

Export database-backed source batches:

```powershell
.\.venv\Scripts\python.exe scripts\export_postgresql_batches.py `
  --database-url $env:SIMULATOR_DATABASE_URL `
  --export-root data\synthetic\exports `
  --batch-id pg_smoke_batch
```

## API Behavior

`/api/health` exposes the active storage backend. When PostgreSQL mode is
enabled, the health payload also includes:

- Whether `SIMULATOR_DATABASE_URL` is configured.
- Database connection status.
- A database error string if the connection check fails.

Entity and dashboard endpoints read through the same storage abstraction. CSV
mode remains the default and is the only mode required for automated local
tests.

## Azure Fit

For App Service hosting, keep CSV mode for lightweight demos or switch to Azure
Database for PostgreSQL when data should survive app restarts and instance
movement. Export folders still need durable storage later if long-lived batch
files are required.
