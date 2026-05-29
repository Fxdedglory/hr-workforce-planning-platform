"""Storage abstraction for CSV/JSON and optional PostgreSQL source-system data."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import Settings


@dataclass(frozen=True)
class StorageHealth:
    backend: str
    data_root: str
    export_root: str
    data_root_exists: bool
    export_root_exists: bool
    database_url_configured: bool = False
    database_status: str | None = None
    database_error: str | None = None


class SourceStorage:
    """Small abstraction around source-system storage roots.

    CSV/JSON is the default implementation. PostgreSQL mode is optional and uses
    table-per-source JSONB payload tables created by sql/source_ddl.
    """

    def __init__(self, config: Settings) -> None:
        self.config = config
        self.backend = self._normalize_backend(config.storage_backend)

    @staticmethod
    def _normalize_backend(value: str) -> str:
        normalized = (value or "csv").strip().lower()
        if normalized in {"postgres", "postgresql", "pg"}:
            return "postgresql"
        return "csv"

    @staticmethod
    def _domain_schema(domain: str) -> tuple[str, str]:
        if domain == "adp":
            return "adp_like", "adp"
        if domain == "workday_adaptive":
            return "workday_adaptive_like", "workday_adaptive"
        raise ValueError(f"Unknown domain: {domain}")

    def _load_psycopg(self):
        try:
            import psycopg
            from psycopg import sql
        except ImportError as exc:  # pragma: no cover - exercised only without optional package.
            raise RuntimeError(
                "PostgreSQL mode requires psycopg. Install requirements.txt before enabling it."
            ) from exc
        return psycopg, sql

    def _postgres_connect(self):
        if not self.config.database_url:
            raise RuntimeError("SIMULATOR_DATABASE_URL is required when SIMULATOR_STORAGE_BACKEND=postgresql.")
        psycopg, _ = self._load_psycopg()
        return psycopg.connect(self.config.database_url)

    def _postgres_table_exists(self, conn: Any, schema_name: str, table_name: str) -> bool:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                select exists (
                    select 1
                    from information_schema.tables
                    where table_schema = %s and table_name = %s
                )
                """,
                (schema_name, table_name),
            )
            row = cursor.fetchone()
        return bool(row and row[0])

    def _postgres_health(self) -> tuple[str, str | None]:
        if not self.config.database_url:
            return "missing_database_url", None
        try:
            with self._postgres_connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("select 1")
                    cursor.fetchone()
            return "ok", None
        except Exception as exc:  # pragma: no cover - depends on local PostgreSQL availability.
            return "error", str(exc)

    def health(self) -> StorageHealth:
        database_status = None
        database_error = None
        if self.backend == "postgresql":
            database_status, database_error = self._postgres_health()
        return StorageHealth(
            backend=self.backend,
            data_root=str(self.config.data_root),
            export_root=str(self.config.export_root),
            data_root_exists=self.config.data_root.exists(),
            export_root_exists=self.config.export_root.exists(),
            database_url_configured=bool(self.config.database_url),
            database_status=database_status,
            database_error=database_error,
        )

    def list_domain_files(self, domain: str) -> list[str]:
        if self.backend == "postgresql":
            schema_name, domain_path_name = self._domain_schema(domain)
            if not self.config.database_url:
                return []
            try:
                with self._postgres_connect() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(
                            """
                            select table_name
                            from information_schema.tables
                            where table_schema = %s and table_type = 'BASE TABLE'
                            order by table_name
                            """,
                            (schema_name,),
                        )
                        return [f"{domain_path_name}/{row[0]}.csv" for row in cursor.fetchall()]
            except Exception:
                return []
        domain_path = self.config.data_root / domain
        if not domain_path.exists():
            return []
        return sorted(
            str(path.relative_to(self.config.data_root))
            for path in domain_path.glob("*")
            if path.is_file() and path.name != ".gitkeep"
        )

    def count_domain_files(self, domain: str) -> int:
        return len(self.list_domain_files(domain))

    def table_path(self, domain: str, table_name: str) -> Path:
        if domain == "adp":
            return self.config.data_root / "adp" / f"{table_name}.csv"
        if domain == "workday_adaptive":
            return self.config.data_root / "workday_adaptive" / f"{table_name}.csv"
        raise ValueError(f"Unknown domain: {domain}")

    def read_table(self, domain: str, table_name: str, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        if self.backend == "postgresql":
            return self._read_postgres_table(domain, table_name, limit, offset)
        path = self.table_path(domain, table_name)
        if not path.exists():
            return {
                "domain": domain,
                "table_name": table_name,
                "status": "missing",
                "count": 0,
                "limit": limit,
                "offset": offset,
                "rows": [],
            }
        with path.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        return {
            "domain": domain,
            "table_name": table_name,
            "status": "ok",
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def read_all(self, domain: str, table_name: str) -> list[dict[str, str]]:
        return self.read_table(domain, table_name, limit=1_000_000, offset=0)["rows"]

    def read_metadata(self, file_name: str) -> dict[str, Any]:
        if self.backend == "postgresql":
            return self._read_postgres_metadata(file_name)
        path = self.config.data_root / "metadata" / file_name
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def latest_export_manifest(self) -> dict[str, Any]:
        if self.backend == "postgresql":
            return self._latest_postgres_export_manifest()
        path = self.config.export_root / "latest_manifest.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def read_run_history(self) -> list[dict[str, Any]]:
        if self.backend == "postgresql":
            return self._read_postgres_run_history()
        payload = self.read_metadata("run_history.json")
        runs = payload.get("runs", [])
        return runs if isinstance(runs, list) else []

    def list_export_batches(self) -> list[dict[str, Any]]:
        if self.backend == "postgresql":
            return self._list_postgres_export_batches()
        if not self.config.export_root.exists():
            return []
        batches: list[dict[str, Any]] = []
        for path in sorted((item for item in self.config.export_root.iterdir() if item.is_dir()), reverse=True):
            manifest_path = path / "manifest.json"
            if not manifest_path.exists():
                continue
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            batches.append(
                {
                    "extraction_batch_id": manifest.get("extraction_batch_id", path.name),
                    "generated_at": manifest.get("generated_at"),
                    "file_count": manifest.get("file_count", 0),
                    "row_count": manifest.get("row_count", 0),
                    "batch_path": str(path),
                }
            )
        return batches

    def ensure_roots(self) -> None:
        for path in (
            self.config.data_root,
            self.config.data_root / "adp",
            self.config.data_root / "workday_adaptive",
            self.config.export_root,
            self.config.data_root / "metadata",
        ):
            Path(path).mkdir(parents=True, exist_ok=True)

    def _read_postgres_table(self, domain: str, table_name: str, limit: int, offset: int) -> dict[str, Any]:
        schema_name, _ = self._domain_schema(domain)
        if not self.config.database_url:
            return {
                "domain": domain,
                "table_name": table_name,
                "status": "missing_database_url",
                "count": 0,
                "limit": limit,
                "offset": offset,
                "rows": [],
            }
        _, sql = self._load_psycopg()
        with self._postgres_connect() as conn:
            if not self._postgres_table_exists(conn, schema_name, table_name):
                return {
                    "domain": domain,
                    "table_name": table_name,
                    "status": "missing",
                    "count": 0,
                    "limit": limit,
                    "offset": offset,
                    "rows": [],
                }
            with conn.cursor() as cursor:
                cursor.execute(
                    sql.SQL("select count(*) from {}.{}").format(
                        sql.Identifier(schema_name),
                        sql.Identifier(table_name),
                    )
                )
                count = int(cursor.fetchone()[0])
                cursor.execute(
                    sql.SQL("select payload from {}.{} order by source_row_id limit %s offset %s").format(
                        sql.Identifier(schema_name),
                        sql.Identifier(table_name),
                    ),
                    (limit, offset),
                )
                rows = [self._coerce_payload(row[0]) for row in cursor.fetchall()]
        return {
            "domain": domain,
            "table_name": table_name,
            "status": "ok",
            "count": count,
            "limit": limit,
            "offset": offset,
            "rows": rows,
        }

    @staticmethod
    def _coerce_payload(payload: Any) -> dict[str, Any]:
        if isinstance(payload, dict):
            return payload
        if isinstance(payload, str):
            return json.loads(payload)
        return {}

    def _read_postgres_metadata(self, file_name: str) -> dict[str, Any]:
        if not self.config.database_url:
            return {}
        try:
            with self._postgres_connect() as conn:
                if not self._postgres_table_exists(conn, "simulator_metadata", "metadata_documents"):
                    return {}
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        select payload
                        from simulator_metadata.metadata_documents
                        where document_name = %s
                        """,
                        (file_name,),
                    )
                    row = cursor.fetchone()
        except Exception:
            return {}
        return self._coerce_payload(row[0]) if row else {}

    def _latest_postgres_export_manifest(self) -> dict[str, Any]:
        if not self.config.database_url:
            return {}
        try:
            with self._postgres_connect() as conn:
                if not self._postgres_table_exists(conn, "simulator_metadata", "export_manifests"):
                    return {}
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        select payload
                        from simulator_metadata.export_manifests
                        order by loaded_at desc
                        limit 1
                        """
                    )
                    row = cursor.fetchone()
        except Exception:
            return {}
        return self._coerce_payload(row[0]) if row else {}

    def _read_postgres_run_history(self) -> list[dict[str, Any]]:
        if not self.config.database_url:
            return []
        try:
            with self._postgres_connect() as conn:
                if not self._postgres_table_exists(conn, "simulator_metadata", "run_history"):
                    return []
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        select payload
                        from simulator_metadata.run_history
                        order by loaded_at asc
                        """
                    )
                    rows = cursor.fetchall()
        except Exception:
            return []
        return [self._coerce_payload(row[0]) for row in rows]

    def _list_postgres_export_batches(self) -> list[dict[str, Any]]:
        if not self.config.database_url:
            return []
        try:
            with self._postgres_connect() as conn:
                if not self._postgres_table_exists(conn, "simulator_metadata", "export_manifests"):
                    return []
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        select extraction_batch_id, generated_at, file_count, row_count, payload
                        from simulator_metadata.export_manifests
                        order by loaded_at desc
                        limit 100
                        """
                    )
                    rows = cursor.fetchall()
        except Exception:
            return []
        return [
            {
                "extraction_batch_id": row[0],
                "generated_at": row[1],
                "file_count": row[2],
                "row_count": row[3],
                "batch_path": self._coerce_payload(row[4]).get("batch_path"),
            }
            for row in rows
        ]
