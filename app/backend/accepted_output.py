"""Accepted generated-output contract reader for HR dashboard freshness."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from posixpath import dirname, join
from typing import Any
from urllib.parse import urlparse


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


def load_accepted_output_state(pointer_path: str | Path | None) -> AcceptedOutputState:
    if pointer_path is None:
        return AcceptedOutputState(
            enabled=False,
            status="not_configured",
            data_source="legacy_live_storage",
            manifest={},
        )
    try:
        pointer_location = _normalize_location(pointer_path)
        manifest_path = _resolve_manifest_path(pointer_location)
        manifest = _read_json_location(manifest_path)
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
        manifest_path=manifest_path,
    )


def _normalize_location(value: str | Path) -> str:
    return str(value)


def _resolve_manifest_path(pointer_path: str) -> str:
    pointer = _read_json_location(pointer_path)
    raw_manifest_path = (
        pointer.get("manifest_path")
        or pointer.get("accepted_manifest_path")
        or pointer.get("current_manifest_path")
    )
    if not raw_manifest_path:
        raise AcceptedOutputError("Accepted-output pointer must include manifest_path.")
    return _resolve_related_location(pointer_path, str(raw_manifest_path))


def _resolve_related_location(base_location: str, related_location: str) -> str:
    if _is_azblob_location(related_location):
        return related_location
    if _is_azblob_location(base_location):
        parsed = urlparse(base_location)
        parent = dirname(parsed.path.lstrip("/"))
        path = join(parent, related_location).lstrip("/")
        return f"azblob://{parsed.netloc}/{path}"
    manifest_path = Path(related_location)
    if manifest_path.is_absolute():
        return str(manifest_path)
    return str(Path(base_location).parent / manifest_path)


def _read_json_location(location: str) -> dict[str, Any]:
    if _is_azblob_location(location):
        text = _read_azblob_text(location)
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise AcceptedOutputError(f"Invalid JSON in {location}: {exc.msg}") from exc
        if not isinstance(payload, dict):
            raise AcceptedOutputError(f"Expected JSON object in {location}.")
        return payload
    return _read_json_file(Path(location))


def _read_json_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise AcceptedOutputError(f"Accepted-output file does not exist: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AcceptedOutputError(f"Invalid JSON in {path}: {exc.msg}") from exc
    if not isinstance(payload, dict):
        raise AcceptedOutputError(f"Expected JSON object in {path}.")
    return payload


def _is_azblob_location(location: str) -> bool:
    return location.lower().startswith("azblob://")


def _read_azblob_text(location: str) -> str:
    parsed = urlparse(location)
    if parsed.scheme.lower() != "azblob" or not parsed.netloc:
        raise AcceptedOutputError(f"Invalid azblob location: {location}")
    path_parts = parsed.path.lstrip("/").split("/", 1)
    if len(path_parts) != 2 or not path_parts[0] or not path_parts[1]:
        raise AcceptedOutputError(f"azblob location must include container and blob path: {location}")
    container, blob_name = path_parts
    try:
        from azure.identity import DefaultAzureCredential
        from azure.storage.blob import BlobServiceClient
    except ImportError as exc:  # pragma: no cover - dependency guard.
        raise AcceptedOutputError("Azure Blob pointer support requires azure-identity and azure-storage-blob.") from exc
    service = BlobServiceClient(
        account_url=f"https://{parsed.netloc}.blob.core.windows.net",
        credential=DefaultAzureCredential(),
    )
    try:
        return service.get_blob_client(container=container, blob=blob_name).download_blob().readall().decode("utf-8")
    except Exception as exc:  # pragma: no cover - depends on Azure runtime.
        raise AcceptedOutputError(f"Unable to read accepted-output blob {location}: {exc}") from exc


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
