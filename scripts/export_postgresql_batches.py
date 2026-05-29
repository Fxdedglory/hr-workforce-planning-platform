"""Export optional PostgreSQL-backed source tables into source batch CSV files."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .postgresql_common import connect, load_psycopg, source_tables, upsert_export_manifest
    from .simulator_common import checksum_file, export_root, now_utc_iso, resolve_repo_path, write_csv, write_json
except ImportError:  # pragma: no cover - supports direct script execution.
    from postgresql_common import connect, load_psycopg, source_tables, upsert_export_manifest
    from simulator_common import checksum_file, export_root, now_utc_iso, resolve_repo_path, write_csv, write_json


def _batch_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"postgresql_batch_{stamp}"


def _coerce_payload(payload: Any) -> dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    if isinstance(payload, str):
        return json.loads(payload)
    return {}


def create_postgresql_export_batch(
    database_url: str | None = None,
    export_root_override: Path | str | None = None,
    batch_id: str | None = None,
) -> dict[str, Any]:
    batch_id = batch_id or _batch_id()
    root = resolve_repo_path(export_root_override) if export_root_override else export_root()
    batch_path = root / batch_id
    batch_path.mkdir(parents=True, exist_ok=True)
    generated_at = now_utc_iso()
    _, sql, _ = load_psycopg()

    manifest: dict[str, Any] = {
        "extraction_batch_id": batch_id,
        "generated_at": generated_at,
        "batch_path": str(batch_path),
        "source_systems": ["adp_like", "workday_adaptive_like"],
        "file_count": 0,
        "row_count": 0,
        "storage_backend": "postgresql",
        "files": [],
    }

    with connect(database_url) as conn:
        with conn.cursor() as cursor:
            for domain, schema_name, table_name in source_tables():
                cursor.execute(
                    sql.SQL("select payload from {}.{} order by source_row_id").format(
                        sql.Identifier(schema_name),
                        sql.Identifier(table_name),
                    )
                )
                rows = [_coerce_payload(row[0]) for row in cursor.fetchall()]
                domain_dir = "adp" if domain == "adp" else "workday_adaptive"
                relative_file = Path(domain_dir) / f"{table_name}.csv"
                output_path = batch_path / relative_file
                write_csv(output_path, rows)
                source_system = "adp_like" if domain == "adp" else "workday_adaptive_like"
                file_info = {
                    "source_system": source_system,
                    "domain": domain,
                    "table_name": table_name,
                    "file_name": str(relative_file),
                    "row_count": len(rows),
                    "checksum_sha256": checksum_file(output_path),
                    "generated_at": generated_at,
                    "extraction_batch_id": batch_id,
                    "storage_backend": "postgresql",
                }
                manifest["files"].append(file_info)
                manifest["file_count"] += 1
                manifest["row_count"] += len(rows)

        manifest_path = batch_path / "manifest.json"
        write_json(manifest_path, manifest)
        write_json(root / "latest_manifest.json", manifest)
        upsert_export_manifest(conn, manifest)

    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None, help="PostgreSQL connection string. Defaults to SIMULATOR_DATABASE_URL.")
    parser.add_argument("--export-root", default=str(export_root()), help="Local export root for database-backed batch files.")
    parser.add_argument("--batch-id", default=None, help="Optional explicit extraction batch id.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = create_postgresql_export_batch(
        database_url=args.database_url,
        export_root_override=Path(args.export_root),
        batch_id=args.batch_id,
    )
    print(
        "Created PostgreSQL export batch {batch_id} with {file_count} files and {row_count} rows.".format(
            batch_id=manifest["extraction_batch_id"],
            file_count=manifest["file_count"],
            row_count=manifest["row_count"],
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
