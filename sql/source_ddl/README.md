# Source DDL

`hr_source_postgresql.sql` defines the optional PostgreSQL persistence shape for
the simulator.

CSV/JSON remains the default local storage mode. The PostgreSQL DDL creates:

- `adp_like` source tables.
- `workday_adaptive_like` source tables.
- `simulator_metadata` tables for metadata documents, run history, and export
  manifests.

Source rows are stored as JSONB payloads with source metadata columns so
controlled schema drift can be represented without frequent migrations.
