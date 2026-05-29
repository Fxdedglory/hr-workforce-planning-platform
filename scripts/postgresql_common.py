"""Shared helpers for optional PostgreSQL persistence scripts."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

try:
    from .simulator_common import ADAPTIVE_TABLES, ADP_TABLES, PROJECT_ROOT
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import ADAPTIVE_TABLES, ADP_TABLES, PROJECT_ROOT


DDL_PATH = PROJECT_ROOT / "sql" / "source_ddl" / "hr_source_postgresql.sql"


def resolve_database_url(database_url: str | None = None) -> str:
    resolved = database_url or os.getenv("SIMULATOR_DATABASE_URL", "")
    if not resolved:
        raise RuntimeError("SIMULATOR_DATABASE_URL or --database-url is required for PostgreSQL mode.")
    return resolved


def load_psycopg():
    try:
        import psycopg
        from psycopg import sql
        from psycopg.types.json import Jsonb
    except ImportError as exc:  # pragma: no cover - exercised only without optional dependency.
        raise RuntimeError(
            "PostgreSQL scripts require psycopg. Run: python -m pip install -r requirements.txt"
        ) from exc
    return psycopg, sql, Jsonb


def connect(database_url: str | None = None):
    psycopg, _, _ = load_psycopg()
    return psycopg.connect(resolve_database_url(database_url))


def source_tables() -> list[tuple[str, str, str]]:
    tables: list[tuple[str, str, str]] = []
    tables.extend(("adp", "adp_like", table_name) for table_name in ADP_TABLES)
    tables.extend(("workday_adaptive", "workday_adaptive_like", table_name) for table_name in ADAPTIVE_TABLES)
    return tables


def run_ddl(database_url: str | None = None, ddl_path: Path = DDL_PATH) -> None:
    sql_text = ddl_path.read_text(encoding="utf-8")
    with connect(database_url) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql_text)


def truncate_source_tables(conn: Any) -> None:
    _, sql, _ = load_psycopg()
    with conn.cursor() as cursor:
        for _, schema_name, table_name in source_tables():
            cursor.execute(
                sql.SQL("truncate table {}.{} restart identity").format(
                    sql.Identifier(schema_name),
                    sql.Identifier(table_name),
                )
            )


def upsert_metadata_document(conn: Any, document_name: str, payload: dict[str, Any]) -> None:
    _, _, Jsonb = load_psycopg()
    with conn.cursor() as cursor:
        cursor.execute(
            """
            insert into simulator_metadata.metadata_documents (document_name, payload, updated_at)
            values (%s, %s, now())
            on conflict (document_name)
            do update set payload = excluded.payload, updated_at = now()
            """,
            (document_name, Jsonb(payload)),
        )


def upsert_run_history(conn: Any, runs: list[dict[str, Any]]) -> None:
    _, _, Jsonb = load_psycopg()
    with conn.cursor() as cursor:
        for run in runs:
            run_id = str(run.get("run_id") or "")
            if not run_id:
                continue
            cursor.execute(
                """
                insert into simulator_metadata.run_history
                    (run_id, run_type, status, generated_at, payload, loaded_at)
                values (%s, %s, %s, %s, %s, now())
                on conflict (run_id)
                do update set
                    run_type = excluded.run_type,
                    status = excluded.status,
                    generated_at = excluded.generated_at,
                    payload = excluded.payload,
                    loaded_at = now()
                """,
                (
                    run_id,
                    run.get("run_type"),
                    run.get("status"),
                    run.get("generated_at"),
                    Jsonb(run),
                ),
            )


def upsert_export_manifest(conn: Any, manifest: dict[str, Any]) -> None:
    _, _, Jsonb = load_psycopg()
    batch_id = str(manifest.get("extraction_batch_id") or manifest.get("batch_id") or "")
    if not batch_id:
        return
    with conn.cursor() as cursor:
        cursor.execute(
            """
            insert into simulator_metadata.export_manifests
                (extraction_batch_id, generated_at, file_count, row_count, payload, loaded_at)
            values (%s, %s, %s, %s, %s, now())
            on conflict (extraction_batch_id)
            do update set
                generated_at = excluded.generated_at,
                file_count = excluded.file_count,
                row_count = excluded.row_count,
                payload = excluded.payload,
                loaded_at = now()
            """,
            (
                batch_id,
                manifest.get("generated_at"),
                int(manifest.get("file_count", 0) or 0),
                int(manifest.get("row_count", 0) or 0),
                Jsonb(manifest),
            ),
        )
