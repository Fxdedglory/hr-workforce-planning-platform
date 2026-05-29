"""Storage abstraction for local CSV/JSON source-system files."""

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


class SourceStorage:
    """Small abstraction around local source-system file roots."""

    def __init__(self, config: Settings) -> None:
        self.config = config

    def health(self) -> StorageHealth:
        return StorageHealth(
            backend=self.config.storage_backend,
            data_root=str(self.config.data_root),
            export_root=str(self.config.export_root),
            data_root_exists=self.config.data_root.exists(),
            export_root_exists=self.config.export_root.exists(),
        )

    def list_domain_files(self, domain: str) -> list[str]:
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
        path = self.config.data_root / "metadata" / file_name
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def latest_export_manifest(self) -> dict[str, Any]:
        path = self.config.export_root / "latest_manifest.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def list_export_batches(self) -> list[dict[str, Any]]:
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
