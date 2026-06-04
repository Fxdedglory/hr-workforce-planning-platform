"""Run the HR scheduled generation/export job outside App Service startup."""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.backend.monitor_publisher import MonitorPublisher  # noqa: E402
from scripts.export_source_batches import create_export_batch  # noqa: E402
from scripts.export_to_parquet_lake import export_to_parquet_lake  # noqa: E402
from scripts.incremental_mutations import run_incremental  # noqa: E402
from scripts.upload_parquet_lake_to_adls import upload_parquet_lake_to_adls  # noqa: E402
from scripts.validate_hr_data import validate_all  # noqa: E402
from scripts.validate_parquet_lake import validate_parquet_lake  # noqa: E402


ACCEPTED_CONTRACT_VERSION = "1.0"


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _job_batch_id() -> str:
    return os.getenv("HR_JOB_BATCH_ID") or f"hr_scheduled_{datetime.now(UTC):%Y%m%dT%H%M%SZ}"


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _write_result(path: Path, payload: dict[str, Any]) -> None:
    _write_json(path, payload)


def _accepted_root(lake_root: Path) -> Path:
    return lake_root / "accepted-output" / "source_system=hr"


def _azblob_uri(account_name: str, container: str, blob_name: str) -> str:
    return f"azblob://{account_name}/{container}/{blob_name}"


def _upload_file_to_adls(
    *,
    source_path: Path,
    blob_name: str,
    account_name: str,
    container: str,
    auth_mode: str,
    dry_run: bool,
) -> dict[str, Any]:
    if dry_run:
        return {"source_path": str(source_path), "blob_name": blob_name, "status": "dry_run"}
    if auth_mode != "managed_identity":
        raise ValueError("Only DATA_LAKE_AUTH_MODE=managed_identity is supported for HR scheduled jobs.")
    if not account_name:
        raise ValueError("DATA_LAKE_ACCOUNT_NAME is required for HR scheduled jobs.")

    from azure.identity import DefaultAzureCredential
    from azure.storage.blob import BlobServiceClient, ContentSettings

    service = BlobServiceClient(
        account_url=f"https://{account_name}.blob.core.windows.net",
        credential=DefaultAzureCredential(),
    )
    content_type = "application/json" if source_path.suffix.lower() == ".json" else "application/octet-stream"
    with source_path.open("rb") as handle:
        service.get_container_client(container).upload_blob(
            name=blob_name,
            data=handle,
            overwrite=True,
            content_settings=ContentSettings(content_type=content_type),
        )
    return {"source_path": str(source_path), "blob_name": blob_name, "status": "uploaded"}


def _build_accepted_manifest(
    *,
    batch_id: str,
    generation_started_at: str,
    generation_completed_at: str,
    accepted_by: str,
    parquet_manifest: dict[str, Any],
    validation_path: str,
    account_name: str,
    container: str,
    uploaded: bool,
) -> dict[str, Any]:
    source_tables = [
        {
            "source_table": row.get("source_table"),
            "row_count": row.get("row_count", 0),
            "file_count": 1,
            "data_path": row.get("parquet_path"),
            "schema_path": row.get("schema_path"),
        }
        for row in parquet_manifest.get("files", [])
    ]
    if uploaded and account_name:
        data_root = _azblob_uri(account_name, container, "bronze/source_system=hr")
        schema_root = _azblob_uri(account_name, container, "_schemas/source_system=hr")
    else:
        data_root = str(Path(parquet_manifest.get("lake_root", "")) / "bronze" / "source_system=hr")
        schema_root = str(Path(parquet_manifest.get("lake_root", "")) / "_schemas" / "source_system=hr")
    return {
        "source_system": "hr",
        "output_contract_version": ACCEPTED_CONTRACT_VERSION,
        "extraction_batch_id": batch_id,
        "generation_started_at": generation_started_at,
        "generation_completed_at": generation_completed_at,
        "accepted_at": _now(),
        "accepted_by": accepted_by,
        "quality_status": "passed",
        "row_count_total": int(parquet_manifest.get("row_count") or 0),
        "file_count_total": int(parquet_manifest.get("file_count") or 0),
        "source_tables": source_tables,
        "data_root": data_root,
        "schema_root": schema_root,
        "validation_artifact_path": validation_path,
        "notes": "Synthetic HR operational output accepted by external scheduler validation.",
    }


def _write_and_upload_accepted_output(
    *,
    lake_root: Path,
    batch_id: str,
    accepted_manifest: dict[str, Any],
    validation: dict[str, Any],
    account_name: str,
    container: str,
    auth_mode: str,
    dry_run: bool,
    upload_enabled: bool,
) -> dict[str, Any]:
    root = _accepted_root(lake_root)
    manifest_path = root / "manifests" / f"{batch_id}.json"
    pointer_path = root / "current.json"
    validation_path = root / "validation" / f"{batch_id}.json"
    pointer_payload = {
        "source_system": "hr",
        "extraction_batch_id": batch_id,
        "manifest_path": f"manifests/{batch_id}.json",
        "updated_at": _now(),
        "updated_by": "hr-container-apps-job",
    }
    _write_json(validation_path, validation)
    _write_json(manifest_path, accepted_manifest)
    _write_json(pointer_path, pointer_payload)

    uploaded_files: list[dict[str, Any]] = []
    if upload_enabled:
        for source_path, blob_name in [
            (validation_path, f"accepted-output/source_system=hr/validation/{batch_id}.json"),
            (manifest_path, f"accepted-output/source_system=hr/manifests/{batch_id}.json"),
            (pointer_path, "accepted-output/source_system=hr/current.json"),
        ]:
            uploaded_files.append(
                _upload_file_to_adls(
                    source_path=source_path,
                    blob_name=blob_name,
                    account_name=account_name,
                    container=container,
                    auth_mode=auth_mode,
                    dry_run=dry_run,
                )
            )
    return {
        "local_manifest_path": str(manifest_path),
        "local_pointer_path": str(pointer_path),
        "local_validation_path": str(validation_path),
        "pointer_uri": _azblob_uri(account_name, container, "accepted-output/source_system=hr/current.json") if account_name else str(pointer_path),
        "manifest_uri": _azblob_uri(account_name, container, f"accepted-output/source_system=hr/manifests/{batch_id}.json") if account_name else str(manifest_path),
        "file_count": len(uploaded_files),
        "files": uploaded_files,
    }


def run_job() -> dict[str, Any]:
    started_monotonic = time.monotonic()
    started_at = _now()
    batch_id = _job_batch_id()
    output_root = Path(os.getenv("SIMULATOR_DATA_ROOT", "/tmp/hr/data/synthetic"))
    export_root = Path(os.getenv("SIMULATOR_EXPORT_ROOT", str(output_root / "exports")))
    lake_root = Path(os.getenv("HR_JOB_LAKE_ROOT", "/tmp/hr/lake"))
    seed = int(os.getenv("HR_JOB_SEED", "42"))
    scale = int(os.getenv("HR_JOB_INCREMENTAL_SCALE", "2"))
    cycle = int(os.getenv("HR_JOB_CYCLE", "1"))
    upload_adls = _bool_env("HR_JOB_UPLOAD_ADLS", True)
    dry_run_upload = _bool_env("HR_JOB_ADLS_DRY_RUN", False)
    account_name = os.getenv("DATA_LAKE_ACCOUNT_NAME", "")
    container = os.getenv("DATA_LAKE_CONTAINER", "datalake")
    auth_mode = os.getenv("DATA_LAKE_AUTH_MODE", "managed_identity")
    publisher = MonitorPublisher()
    run: dict[str, Any] = {
        "generation_run_id": batch_id,
        "generation_type": "scheduled_generation_export",
        "status": "running",
        "seed": seed,
        "scale": scale,
        "cycle": cycle,
        "started_at": started_at,
        "finished_at": "",
        "duration_seconds": "",
        "row_count": 0,
        "validation_status": "not_run",
        "output_root": str(output_root),
        "export_root": str(export_root),
        "message": "HR external scheduled generation/export started.",
    }
    manifest: dict[str, Any] | None = None
    try:
        incremental = run_incremental(seed=seed, root=output_root, scale=scale, cycle=cycle)
        source_validation = validate_all(root=output_root)
        if source_validation["validation_status"] != "passed":
            raise RuntimeError(f"HR source validation failed: {source_validation.get('issues', [])}")
        create_export_batch(root=output_root, export_root_override=export_root, batch_id=batch_id)
        manifest = export_to_parquet_lake(
            output_root=output_root,
            export_root=export_root,
            lake_root=lake_root,
            batch_id=batch_id,
            source_system="hr",
            input_mode="batch",
        )
        parquet_validation = validate_parquet_lake(lake_root, source_system="hr", batch_id=batch_id)
        if parquet_validation["status"] != "passed":
            raise RuntimeError(f"HR Parquet validation failed: {parquet_validation['issues']}")

        upload_result: dict[str, Any] = {"status": "skipped", "file_count": 0}
        if upload_adls:
            upload_result = upload_parquet_lake_to_adls(
                lake_root=lake_root,
                source_system="hr",
                batch_id=batch_id,
                account_name=account_name,
                container=container,
                auth_mode=auth_mode,
                dry_run=dry_run_upload,
            )

        finished_at = _now()
        validation_artifact_path = (
            _azblob_uri(account_name, container, f"accepted-output/source_system=hr/validation/{batch_id}.json")
            if upload_adls and account_name
            else str(_accepted_root(lake_root) / "validation" / f"{batch_id}.json")
        )
        accepted_manifest = _build_accepted_manifest(
            batch_id=batch_id,
            generation_started_at=started_at,
            generation_completed_at=finished_at,
            accepted_by="hr-container-apps-job",
            parquet_manifest=manifest,
            validation_path=validation_artifact_path,
            account_name=account_name,
            container=container,
            uploaded=upload_adls,
        )
        accepted_result = _write_and_upload_accepted_output(
            lake_root=lake_root,
            batch_id=batch_id,
            accepted_manifest=accepted_manifest,
            validation={
                "source_validation": source_validation,
                "parquet_validation": parquet_validation,
                "accepted_at": accepted_manifest["accepted_at"],
            },
            account_name=account_name,
            container=container,
            auth_mode=auth_mode,
            dry_run=dry_run_upload,
            upload_enabled=upload_adls,
        )
        duration = time.monotonic() - started_monotonic
        run.update(
            {
                "status": "succeeded",
                "finished_at": finished_at,
                "duration_seconds": f"{duration:.3f}",
                "row_count": int(manifest.get("row_count") or incremental.get("row_count") or 0),
                "validation_status": "passed",
                "message": "HR external scheduled generation/export completed.",
            }
        )
        manifest["upload"] = {
            "status": "uploaded" if upload_adls and not dry_run_upload else "dry_run" if upload_adls else "skipped",
            "file_count": upload_result.get("file_count", 0),
            "container": upload_result.get("container"),
            "account_name": upload_result.get("account_name"),
        }
        manifest["accepted_output"] = accepted_result
        publisher.publish_cycle(run=run, manifest=manifest, status="completed")
        result = {
            "status": "succeeded",
            "source_system": "hr",
            "job_type": "scheduled_generation_export",
            "batch_id": batch_id,
            "row_count": run["row_count"],
            "file_count": manifest.get("file_count", 0),
            "duration_seconds": run["duration_seconds"],
            "validation_status": run["validation_status"],
            "adls_upload": manifest["upload"],
            "accepted_output": accepted_result,
            "monitor_publish_enabled": publisher.configured,
        }
        _write_result(Path(os.getenv("HR_JOB_RESULT_PATH", "/tmp/hr/job_result.json")), result)
        return result
    except Exception as exc:
        finished_at = _now()
        run.update(
            {
                "status": "failed",
                "finished_at": finished_at,
                "duration_seconds": f"{time.monotonic() - started_monotonic:.3f}",
                "message": str(exc),
            }
        )
        publisher.publish_cycle(run=run, manifest=manifest, status="failed", error=str(exc))
        result = {
            "status": "failed",
            "source_system": "hr",
            "job_type": "scheduled_generation_export",
            "batch_id": batch_id,
            "duration_seconds": run["duration_seconds"],
            "validation_status": run.get("validation_status", "failed"),
            "error": str(exc),
            "monitor_publish_enabled": publisher.configured,
        }
        _write_result(Path(os.getenv("HR_JOB_RESULT_PATH", "/tmp/hr/job_result.json")), result)
        raise


def main() -> int:
    result = run_job()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

