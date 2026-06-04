"""Accepted generated-output contract reader for HR dashboard freshness."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


CONTRACT_VERSION = "1.0"

REQUIRED_MANIFEST_FIELDS = {
    "source_system",
    "output_contract_version",
    "extraction_batch_id",
    "generation_started_at",
    "generation_completed_at",
    "accepted_at",
    "accepted_by",
    "quality_status",
    "row_count_total",
    "file_count_total",
    "source_tables",
    "data_root",
    "schema_root",
    "validation_artifact_path",
    "notes",
}


class AcceptedOutputError(ValueError):
    """Raised when an accepted-output pointer or manifest cannot be used."""


@dataclass(frozen=True)
class AcceptedOutputState:
    enabled: bool
    status: str
    data_source: str
    manifest: dict[str, Any]
    pointer_path: str | None = None
    manifest_path: str | None = None
    error: str | None = None

    def summary_fields(self) -> dict[str, Any]:
        manifest = self.manifest
        return {
            "data_source": self.data_source,
            "accepted_output_status": self.status,
            "accepted_output_pointer_path": self.pointer_path,
            "accepted_output_manifest_path": self.manifest_path,
            "accepted_output_error": self.error,
            "extraction_batch_id": manifest.get("extraction_batch_id"),
            "quality_status": manifest.get("quality_status"),
            "row_count_total": manifest.get("row_count_total", 0),
            "file_count_total": manifest.get("file_count_total", 0),
            "last_generation_completed_at": manifest.get("generation_completed_at"),
            "accepted_at": manifest.get("accepted_at"),
            "accepted_by": manifest.get("accepted_by"),
            "output_contract_version": manifest.get("output_contract_version"),
        }


def load_accepted_output_state(pointer_path: Path | None) -> AcceptedOutputState:
    if pointer_path is None:
        return AcceptedOutputState(
            enabled=False,
            status="not_configured",
            data_source="legacy_live_storage",
            manifest={},
        )
    try:
        manifest_path = _resolve_manifest_path(pointer_path)
        manifest = _read_json(manifest_path)
        validate_manifest(manifest)
    except Exception as exc:
        return AcceptedOutputState(
            enabled=True,
            status="unavailable",
            data_source="accepted_output_contract",
            manifest={},
            pointer_path=str(pointer_path),
            manifest_path=None,
            error=str(exc),
        )
    return AcceptedOutputState(
        enabled=True,
        status="available",
        data_source="accepted_output_contract",
        manifest=manifest,
        pointer_path=str(pointer_path),
        manifest_path=str(manifest_path),
    )


def _resolve_manifest_path(pointer_path: Path) -> Path:
    if not pointer_path.exists():
        raise AcceptedOutputError(f"Accepted-output pointer does not exist: {pointer_path}")
    pointer = _read_json(pointer_path)
    raw_manifest_path = (
        pointer.get("manifest_path")
        or pointer.get("accepted_manifest_path")
        or pointer.get("current_manifest_path")
    )
    if not raw_manifest_path:
        raise AcceptedOutputError("Accepted-output pointer must include manifest_path.")
    manifest_path = Path(str(raw_manifest_path))
    if not manifest_path.is_absolute():
        manifest_path = pointer_path.parent / manifest_path
    if not manifest_path.exists():
        raise AcceptedOutputError(f"Accepted-output manifest does not exist: {manifest_path}")
    return manifest_path


def _read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AcceptedOutputError(f"Invalid JSON in {path}: {exc.msg}") from exc
    if not isinstance(payload, dict):
        raise AcceptedOutputError(f"Expected JSON object in {path}.")
    return payload


def validate_manifest(manifest: dict[str, Any]) -> None:
    missing = REQUIRED_MANIFEST_FIELDS - set(manifest)
    if missing:
        raise AcceptedOutputError(f"Accepted-output manifest missing fields: {sorted(missing)}")
    if manifest.get("source_system") != "hr":
        raise AcceptedOutputError("Accepted-output manifest source_system must be hr.")
    if manifest.get("output_contract_version") != CONTRACT_VERSION:
        raise AcceptedOutputError(
            f"Accepted-output manifest version must be {CONTRACT_VERSION}."
        )
    if str(manifest.get("quality_status") or "").lower() not in {"passed", "warning"}:
        raise AcceptedOutputError("Accepted-output manifest quality_status must be passed or warning.")
    if int(manifest.get("row_count_total") or 0) <= 0:
        raise AcceptedOutputError("Accepted-output manifest row_count_total must be greater than zero.")
    if int(manifest.get("file_count_total") or 0) <= 0:
        raise AcceptedOutputError("Accepted-output manifest file_count_total must be greater than zero.")
    source_tables = manifest.get("source_tables")
    if not isinstance(source_tables, list) or not source_tables:
        raise AcceptedOutputError("Accepted-output manifest source_tables must be a non-empty list.")
    for field in ["data_root", "schema_root", "validation_artifact_path"]:
        if not str(manifest.get(field) or "").strip():
            raise AcceptedOutputError(f"Accepted-output manifest {field} is required.")

