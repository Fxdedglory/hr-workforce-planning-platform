from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.adls_smoke import CONFIRMATION_PHRASE, create_tiny_adls_smoke_batch, run_adls_smoke_upload
from app.backend.main import app


def test_app_service_startup_uses_packaged_dependencies_without_runtime_install() -> None:
    startup_script = Path("scripts/start_app_service.py").read_text(encoding="utf-8")

    assert "python_packages" in startup_script
    assert "pip install" not in startup_script
    assert "--check" in startup_script


def test_health_endpoint_includes_timing_headers() -> None:
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    assert response.headers["x-request-id"]
    assert float(response.headers["x-response-time-ms"]) >= 0
    assert response.headers["server-timing"].startswith("app;dur=")


def test_dashboard_summary_uses_short_lived_cache() -> None:
    backend_main._invalidate_dashboard_summary_cache()
    client = TestClient(app)

    first_response = client.get("/api/dashboard/summary")
    second_response = client.get("/api/dashboard/summary")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert first_response.json()["performance"]["cache_status"] == "miss"
    assert second_response.json()["performance"]["cache_status"] == "hit"


def test_standard_monitoring_endpoints_return_required_fields() -> None:
    client = TestClient(app)
    required_fields = {
        "/api/monitoring/health": {"app_name", "environment", "status", "version", "build_sha", "timestamp_utc", "storage_backend"},
        "/api/monitoring/source-freshness": {
            "app_name",
            "source_systems",
            "latest_generated_at",
            "latest_extraction_batch_id",
            "latest_validation_at",
            "latest_export_at",
            "freshness_status",
            "stale_threshold_minutes",
        },
        "/api/monitoring/validation": {
            "app_name",
            "latest_validation_status",
            "latest_validation_at",
            "errors_count",
            "warnings_count",
            "validation_summary",
        },
        "/api/monitoring/export-manifest": {
            "app_name",
            "latest_export_batch_id",
            "latest_export_at",
            "export_file_count",
            "export_row_count",
            "export_status",
        },
        "/api/monitoring/run-history": {"recent_generation_runs", "recent_validation_runs", "recent_export_runs"},
        "/api/monitoring/security-events": {"app_name", "events", "schema_fields"},
        "/api/monitoring/user-access": {"app_name", "events", "schema_fields"},
    }

    for path, fields in required_fields.items():
        response = client.get(path)
        assert response.status_code == 200, path
        payload = response.json()
        assert fields.issubset(payload), path


def test_monitoring_endpoints_do_not_expose_secret_values() -> None:
    client = TestClient(app)
    secret_markers = ["password", "secret_key", "connection_string", "database_url", "smtp_password"]

    for path in [
        "/api/monitoring/health",
        "/api/monitoring/source-freshness",
        "/api/monitoring/validation",
        "/api/monitoring/export-manifest",
        "/api/monitoring/run-history",
        "/api/monitoring/security-events",
        "/api/monitoring/user-access",
    ]:
        response = client.get(path)
        assert response.status_code == 200, path
        body = response.text.lower()
        assert not any(marker in body for marker in secret_markers), path


def test_adls_smoke_upload_requires_confirmation() -> None:
    response = TestClient(app).post("/api/operations/adls-smoke-upload", json={})

    assert response.status_code == 409
    assert response.json()["detail"]["status"] == "confirmation_required"


def test_adls_smoke_batch_uses_expected_layout(tmp_path: Path) -> None:
    batch = create_tiny_adls_smoke_batch(tmp_path, source_system="hr", batch_id="hr_smoke_test")

    assert batch["row_count"] == 1
    assert set(batch["uploaded_paths"]) == {
        "bronze/source_system=hr/source_table=adls_smoke/"
        "extraction_date=" + batch["extraction_date"] + "/extraction_batch_id=hr_smoke_test/part-00000.parquet",
        "manifests/source_system=hr/extraction_date=" + batch["extraction_date"] + "/hr_smoke_test.json",
        "_schemas/source_system=hr/adls_smoke.json",
    }


def test_adls_smoke_endpoint_returns_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(*, source_system: str) -> dict[str, object]:
        return {
            "source_system": source_system,
            "status": "uploaded",
            "file_count": 3,
            "row_count": 1,
            "uploaded_paths": ["bronze/source_system=hr/source_table=adls_smoke/x.parquet"],
            "batch_id": "hr_smoke_test",
            "auth_mode": "managed_identity",
            "account_name": "stteemailslakewcus",
            "container": "datalake",
            "error": None,
        }

    monkeypatch.setattr(backend_main, "run_adls_smoke_upload", fake_run)
    response = TestClient(app).post(
        "/api/operations/adls-smoke-upload",
        json={"confirm": CONFIRMATION_PHRASE},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["source_system"] == "hr"
    assert payload["auth_mode"] == "managed_identity"
    assert payload["file_count"] == 3
    assert payload["row_count"] == 1


def test_adls_smoke_runner_accepts_fake_uploader(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_LAKE_ACCOUNT_NAME", "stteemailslakewcus")

    def fake_upload(plan, account_name, container, auth_mode):
        assert account_name == "stteemailslakewcus"
        assert container == "datalake"
        assert auth_mode == "managed_identity"
        return [{"path": item["blob_name"], "status": "uploaded"} for item in plan]

    result = run_adls_smoke_upload(source_system="hr", uploader=fake_upload)

    assert result["status"] == "uploaded"
    assert result["file_count"] == 3
    assert result["row_count"] == 1
