"""Publish sanitized HR operational job status into Monitor."""

from __future__ import annotations

import hashlib
import os
from datetime import UTC, datetime
from typing import Any

import httpx


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _safe_metadata(payload: dict[str, Any]) -> dict[str, Any]:
    blocked = ("password", "secret", "token", "key", "credential", "connection")
    safe: dict[str, Any] = {}
    for key, value in payload.items():
        if any(part in str(key).lower() for part in blocked):
            continue
        if any(part in str(value).lower() for part in ("begin rsa", "private key", "password=")):
            continue
        safe[str(key)] = value
    return safe


class MonitorPublisher:
    def __init__(self) -> None:
        self.base_url = os.getenv("MONITOR_BASE_URL", "https://teemails.com/Monitor").rstrip("/")
        self.token = os.getenv("MONITOR_API_TOKEN", "")
        self.timeout_seconds = float(os.getenv("MONITOR_TIMEOUT_SECONDS", "20"))
        self.enabled = os.getenv("MONITOR_PUBLISH_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}

    @property
    def configured(self) -> bool:
        return self.enabled and bool(self.token)

    def post(self, path: str, payload: dict[str, Any]) -> None:
        if not self.configured:
            return
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}{path}",
                json=payload,
                headers={"Authorization": f"Bearer {self.token}"},
            )
            response.raise_for_status()

    def publish_cycle(self, *, run: dict[str, Any], manifest: dict[str, Any] | None, status: str, error: str | None = None) -> None:
        started_at = str(run.get("started_at") or run.get("generated_at") or _now())
        ended_at = str(run.get("finished_at") or run.get("generated_at") or _now())
        job_run_id = f"hr-scheduled-{run.get('generation_run_id') or run.get('run_id') or hashlib.sha256(ended_at.encode()).hexdigest()[:16]}"
        rows = int(run.get("row_count") or (manifest or {}).get("row_count") or 0)
        files = int((manifest or {}).get("file_count") or 0)
        metadata = _safe_metadata(
            {
                "generation_run_id": run.get("generation_run_id") or run.get("run_id"),
                "validation_status": run.get("validation_status"),
                "export_batch_id": (manifest or {}).get("extraction_batch_id"),
                "scheduler": "azure_container_apps_job",
                "accepted_output_pointer": ((manifest or {}).get("accepted_output") or {}).get("pointer_uri"),
            }
        )
        self.post(
            "/api/platform/job-runs",
            {
                "job_run_id": job_run_id,
                "source_system": "hr",
                "job_type": "scheduled_generation_export",
                "external_run_id": str(run.get("generation_run_id") or run.get("run_id") or ""),
                "status": status,
                "started_at": started_at,
                "ended_at": ended_at,
                "duration_seconds": float(run.get("duration_seconds") or 0),
                "rows_processed": rows,
                "files_processed": files,
                "error_count": 1 if error else 0,
                "error_message": error,
                "metadata_json": metadata,
            },
        )
        self.post(
            "/api/platform/status-events",
            {
                "event_id": f"{job_run_id}-event",
                "event_type": "scheduled_generation_export",
                "source_system": "hr",
                "status": "healthy" if not error else "failed",
                "severity": "info" if not error else "error",
                "message": "HR scheduled generation/export completed." if not error else "HR scheduled generation/export failed.",
                "related_resource_id": "azure://subscription/27369a6a-a680-44e3-b04f-244b3e920d6c/resourceGroups/rg-teemails-portfolio-dev-wcus/providers/Microsoft.App/jobs/job-teemails-hr-gen-dev",
                "related_job_run_id": job_run_id,
                "event_time": ended_at,
                "metadata_json": metadata,
            },
        )
        self.post(
            "/api/infrastructure/active-edges",
            {
                "active_edge_id": f"{job_run_id}-edge",
                "edge_id": "job-teemails-hr-gen-dev|publishes_to|app-teemails-monitor-dev",
                "source_node_id": "azure://subscription/27369a6a-a680-44e3-b04f-244b3e920d6c/resourceGroups/rg-teemails-portfolio-dev-wcus/providers/Microsoft.App/jobs/job-teemails-hr-gen-dev",
                "target_node_id": "azure://subscription/27369a6a-a680-44e3-b04f-244b3e920d6c/resourceGroups/rg-teemails-portfolio-dev-wcus/providers/Microsoft.Web/sites/app-teemails-monitor-dev",
                "job_run_id": job_run_id,
                "state": "completed" if not error else "failed",
                "started_at": started_at,
                "ended_at": ended_at,
                "rows_processed": rows,
                "files_processed": files,
                "error_count": 1 if error else 0,
                "metadata_json": metadata,
            },
        )
