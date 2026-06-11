"""Readiness service composition for simulator operations."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import ReadinessSnapshot


class ReadinessService:
    """Build readiness snapshots without changing existing API routes."""

    def __init__(
        self,
        *,
        data_root: Path | str | None = None,
        export_root: Path | str | None = None,
        storage_backend: str = "csv",
        service_name: str = "hr-workforce-simulator",
    ) -> None:
        self.data_root = Path(data_root) if data_root is not None else Path("data/synthetic")
        self.export_root = Path(export_root) if export_root is not None else self.data_root / "exports"
        self.storage_backend = storage_backend
        self.service_name = service_name

    def get_readiness(self) -> ReadinessSnapshot:
        read_errors: list[str] = []
        generation = self._read_json(self.metadata_root / "generation_status.json", read_errors)
        validation = self._read_json(self.metadata_root / "validation_latest.json", read_errors)
        export = self._read_json(self.export_root / "latest_manifest.json", read_errors)

        generation_at = self._string_or_none(generation.get("generated_at"))
        validation_at = self._string_or_none(validation.get("validated_at"))
        export_at = self._string_or_none(export.get("generated_at"))
        validation_freshness = self._freshness_status(reference_at=generation_at, candidate_at=validation_at)
        export_freshness = self._freshness_status(reference_at=generation_at, candidate_at=export_at)

        validation_status = str(validation.get("validation_status") or ("missing" if not validation else "unknown"))
        export_batch = self._string_or_none(export.get("extraction_batch_id"))
        export_status = export_freshness if export else "missing"

        warnings = self._build_warnings(
            generation=generation,
            validation=validation,
            export=export,
            validation_status=validation_status,
            validation_freshness=validation_freshness,
            export_freshness=export_freshness,
            read_errors=read_errors,
        )
        service_status = "ok" if not warnings else "warning"

        return ReadinessSnapshot(
            api_connected=True,
            storage_backend=self.storage_backend,
            service_status=service_status,
            data_root=str(self.data_root),
            export_root=str(self.export_root),
            generation_status=str(generation.get("status") or ("missing" if not generation else "unknown")),
            latest_generation_at=generation_at,
            validation_status=validation_status,
            latest_validation_at=validation_at,
            validation_freshness=validation_freshness,
            export_status=export_status,
            latest_export_batch=export_batch,
            latest_export_at=export_at,
            latest_export_file_count=self._int_or_zero(export.get("file_count")),
            latest_export_row_count=self._int_or_zero(export.get("row_count")),
            export_freshness=export_freshness,
            warning_count=len(warnings),
            warnings=tuple(warnings),
            details={
                "service_name": self.service_name,
                "metadata_root": str(self.metadata_root),
                "data_root_exists": self.data_root.exists(),
                "export_root_exists": self.export_root.exists(),
                "generation_run_id": generation.get("generation_run_id"),
                "validation_run_id": validation.get("validation_run_id"),
                "validation_error_count": self._int_or_zero(validation.get("error_count")),
                "validation_warning_count": self._int_or_zero(validation.get("warning_count")),
                "validation_issue_count": self._int_or_zero(validation.get("issue_count")),
                "export_batch_path": export.get("batch_path"),
                "read_errors": read_errors,
            },
        )

    @property
    def metadata_root(self) -> Path:
        return self.data_root / "metadata"

    @staticmethod
    def _read_json(path: Path, read_errors: list[str]) -> dict[str, Any]:
        if not path.exists():
            return {}
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            read_errors.append(f"{path}: {exc}")
            return {}
        return payload if isinstance(payload, dict) else {}

    @staticmethod
    def _string_or_none(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _int_or_zero(value: Any) -> int:
        try:
            return int(value or 0)
        except (TypeError, ValueError):
            return 0

    @classmethod
    def _parse_timestamp(cls, value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed

    @classmethod
    def _freshness_status(cls, *, reference_at: str | None, candidate_at: str | None) -> str:
        if not reference_at:
            return "unknown"
        if not candidate_at:
            return "missing"
        reference = cls._parse_timestamp(reference_at)
        candidate = cls._parse_timestamp(candidate_at)
        if reference is None or candidate is None:
            return "unknown"
        return "current" if candidate >= reference else "stale"

    def _build_warnings(
        self,
        *,
        generation: dict[str, Any],
        validation: dict[str, Any],
        export: dict[str, Any],
        validation_status: str,
        validation_freshness: str,
        export_freshness: str,
        read_errors: list[str],
    ) -> list[str]:
        warnings: list[str] = []
        if not self.data_root.exists():
            warnings.append("Data root is missing.")
        if not self.export_root.exists():
            warnings.append("Export root is missing.")
        if read_errors:
            warnings.append("One or more readiness metadata files could not be read.")
        if not generation:
            warnings.append("Generation metadata is missing.")
        if not validation:
            warnings.append("Validation metadata is missing.")
        elif validation_status not in {"passed", "warning"}:
            warnings.append(f"Validation status is {validation_status}.")
        elif validation_freshness == "stale":
            warnings.append("Validation is older than latest generation.")
        validation_warning_count = self._int_or_zero(validation.get("warning_count"))
        if validation_warning_count:
            warnings.append(f"Validation reported {validation_warning_count} warning(s).")
        if not export:
            warnings.append("Export manifest is missing.")
        elif export_freshness == "stale":
            warnings.append("Export is older than latest generation.")
        return warnings
