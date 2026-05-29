"""Load generated CSV/JSON simulator data into optional PostgreSQL storage."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

try:
    from .postgresql_common import (
        connect,
        load_psycopg,
        run_ddl,
        source_tables,
        truncate_source_tables,
        upsert_export_manifest,
        upsert_metadata_document,
        upsert_run_history,
    )
    from .simulator_common import data_root, export_root, metadata_root, read_csv, read_json, read_json_list, resolve_repo_path
except ImportError:  # pragma: no cover - supports direct script execution.
    from postgresql_common import (
        connect,
        load_psycopg,
        run_ddl,
        source_tables,
        truncate_source_tables,
        upsert_export_manifest,
        upsert_metadata_document,
        upsert_run_history,
    )
    from simulator_common import data_root, export_root, metadata_root, read_csv, read_json, read_json_list, resolve_repo_path


def _source_csv_path(root: Path, domain: str, table_name: str) -> Path:
    if domain == "adp":
        return root / "adp" / f"{table_name}.csv"
    return root / "workday_adaptive" / f"{table_name}.csv"


def load_csv_root_to_postgresql(
    database_url: str | None = None,
    root: Path | None = None,
    replace: bool = True,
    initialize: bool = True,
) -> dict[str, Any]:
    root = root or data_root()
    if initialize:
        run_ddl(database_url)

    _, sql, Jsonb = load_psycopg()
    summary = {
        "status": "completed",
        "storage_backend": "postgresql",
        "tables_loaded": [],
        "row_count": 0,
        "metadata_documents_loaded": 0,
        "run_history_loaded": 0,
        "export_manifests_loaded": 0,
    }

    with connect(database_url) as conn:
        if replace:
            truncate_source_tables(conn)

        with conn.cursor() as cursor:
            for domain, schema_name, table_name in source_tables():
                csv_path = _source_csv_path(root, domain, table_name)
                rows = read_csv(csv_path)
                if rows:
                    records = [
                        (
                            row.get("source_system"),
                            row.get("ingestion_batch_id"),
                            row.get("extracted_at"),
                            row.get("record_status"),
                            Jsonb(row),
                        )
                        for row in rows
                    ]
                    cursor.executemany(
                        sql.SQL(
                            """
                            insert into {}.{}
                                (source_system, ingestion_batch_id, extracted_at, record_status, payload)
                            values (%s, %s, %s, %s, %s)
                            """
                        ).format(sql.Identifier(schema_name), sql.Identifier(table_name)),
                        records,
                    )
                summary["tables_loaded"].append(
                    {
                        "domain": domain,
                        "schema": schema_name,
                        "table_name": table_name,
                        "row_count": len(rows),
                    }
                )
                summary["row_count"] += len(rows)

        metadata_path = metadata_root(root)
        for path in sorted(metadata_path.glob("*.json")):
            payload = read_json(path)
            if payload:
                upsert_metadata_document(conn, path.name, payload)
                summary["metadata_documents_loaded"] += 1
        runs = read_json_list(metadata_path / "run_history.json")
        upsert_run_history(conn, runs)
        summary["run_history_loaded"] = len(runs)

        latest_manifest = read_json(export_root(root) / "latest_manifest.json")
        if latest_manifest:
            upsert_export_manifest(conn, latest_manifest)
            summary["export_manifests_loaded"] += 1

    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None, help="PostgreSQL connection string. Defaults to SIMULATOR_DATABASE_URL.")
    parser.add_argument("--output-root", default=str(data_root()), help="CSV/JSON source root to load.")
    parser.add_argument("--append", action="store_true", help="Append to existing source tables instead of replacing them.")
    parser.add_argument("--skip-init", action="store_true", help="Skip DDL initialization.")
    parser.add_argument("--generate-first", action="store_true", help="Generate deterministic seed CSV data before loading.")
    parser.add_argument("--seed", type=int, default=20260529, help="Seed used when --generate-first is supplied.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = resolve_repo_path(args.output_root)
    if args.generate_first:
        try:
            from .simulator_generator import generate_all
        except ImportError:  # pragma: no cover
            from simulator_generator import generate_all

        generate_all(seed=args.seed, root=root)
    result = load_csv_root_to_postgresql(
        database_url=args.database_url,
        root=root,
        replace=not args.append,
        initialize=not args.skip_init,
    )
    print(
        "Loaded {row_count} rows across {table_count} source tables into PostgreSQL.".format(
            row_count=result["row_count"],
            table_count=len(result["tables_loaded"]),
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
