from __future__ import annotations

from dataclasses import replace
import inspect
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend.accepted_output import load_accepted_output_state, validate_manifest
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


def _accepted_manifest(**overrides: Any) -> dict[str, Any]:
    payload = {
        "source_system": "hr",
        "output_contract_version": "1.0",
        "extraction_batch_id": "hr_test_batch",
        "generation_started_at": "2026-06-04T12:00:00Z",
        "generation_completed_at": "2026-06-04T12:05:00Z",
        "accepted_at": "2026-06-04T12:06:00Z",
        "accepted_by": "local_test",
        "quality_status": "passed",
        "row_count_total": 123,
        "file_count_total": 2,
        "source_tables": [
            {"source_table": "adp_workers", "row_count": 3, "file_count": 1},
            {"source_table": "adaptive_headcount_plan", "row_count": 120, "file_count": 1},
        ],
        "data_root": "bronze/source_system=hr",
        "schema_root": "_schemas/source_system=hr",
        "validation_artifact_path": "validation/hr_test_batch.json",
        "notes": "Synthetic accepted-output test manifest.",
    }
    payload.update(overrides)
    return payload


def test_valid_accepted_output_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.json"
    pointer_path = tmp_path / "accepted-current.json"
    manifest_path.write_text(json.dumps(_accepted_manifest()), encoding="utf-8")
    pointer_path.write_text(json.dumps({"manifest_path": "manifest.json"}), encoding="utf-8")

    state = load_accepted_output_state(pointer_path)

    assert state.enabled is True
    assert state.status == "available"
    assert state.data_source == "accepted_output_contract"
    assert state.summary_fields()["extraction_batch_id"] == "hr_test_batch"


def test_accepted_output_pointer_supports_azblob_uri(monkeypatch: pytest.MonkeyPatch) -> None:
    pointer_uri = "azblob://stteemailslakewcus/datalake/accepted-output/source_system=hr/current.json"
    manifest_uri = "azblob://stteemailslakewcus/datalake/accepted-output/source_system=hr/manifests/hr_test_batch.json"

    def fake_read(location: str) -> str:
        if location == pointer_uri:
            return json.dumps({"manifest_path": "manifests/hr_test_batch.json"})
        if location == manifest_uri:
            return json.dumps(_accepted_manifest())
        raise AssertionError(location)

    monkeypatch.setattr("app.backend.accepted_output._read_azblob_text", fake_read)

    state = load_accepted_output_state(pointer_uri)

    assert state.status == "available"
    assert state.manifest_path == manifest_uri
    assert state.summary_fields()["data_source"] == "accepted_output_contract"


def test_missing_accepted_output_pointer_is_unavailable(tmp_path: Path) -> None:
    state = load_accepted_output_state(tmp_path / "missing-pointer.json")

    assert state.enabled is True
    assert state.status == "unavailable"
    assert state.data_source == "accepted_output_contract"
    assert "does not exist" in (state.error or "")


def test_invalid_accepted_output_manifest_rejected() -> None:
    with pytest.raises(ValueError):
        validate_manifest(_accepted_manifest(row_count_total=0))


class _SummaryStorage:
    backend = "csv"

    def read_all(self, domain: str, table_name: str) -> list[dict[str, str]]:
        rows = {
            "adp_workers": [
                {"worker_id": "W1", "current_status": "active"},
                {"worker_id": "W2", "current_status": "terminated"},
            ],
            "adp_positions": [{"position_status": "open"}, {"position_status": "filled"}],
            "adp_payroll_runs": [{"payroll_run_id": "P1", "period_end_date": "2026-06-01"}],
            "adp_pay_statements": [{"payroll_run_id": "P1", "gross_pay": "1000.00"}],
            "adp_timecards": [{"period_end_date": "2026-06-01", "overtime_hours": "2"}],
            "adp_pto_balances": [{"worker_id": "W1", "ending_balance_hours": "10"}],
            "adp_compensation": [{"worker_id": "W1", "hourly_rate": "50", "is_current": "true"}],
            "adp_compliance_certifications": [{"certification_status": "valid"}],
            "adaptive_plan_actual_bridge": [{"planned_headcount": "10", "actual_headcount": "11"}],
        }
        return rows.get(table_name, [])

    def read_metadata(self, file_name: str) -> dict[str, Any]:
        if file_name == "generation_status.json":
            return {
                "generation_run_id": "legacy_run",
                "generated_at": "2026-06-04T11:00:00Z",
                "tables_written": [
                    {"source_system": "adp_like", "row_count": 2},
                    {"source_system": "workday_adaptive_like", "row_count": 1},
                ],
            }
        if file_name == "validation_latest.json":
            return {"validation_status": "passed", "error_count": 0}
        return {}

    def latest_export_manifest(self) -> dict[str, Any]:
        return {"extraction_batch_id": "legacy_export", "generated_at": "2026-06-04T11:02:00Z"}


def test_dashboard_summary_uses_accepted_output_contract(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    manifest_path = tmp_path / "manifest.json"
    pointer_path = tmp_path / "accepted-current.json"
    manifest_path.write_text(json.dumps(_accepted_manifest()), encoding="utf-8")
    pointer_path.write_text(json.dumps({"manifest_path": str(manifest_path)}), encoding="utf-8")
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, accepted_output_pointer_path=pointer_path))
    monkeypatch.setattr(backend_main, "storage", _SummaryStorage())
    backend_main._invalidate_dashboard_summary_cache()

    response = TestClient(app).get("/api/dashboard/summary")

    assert response.status_code == 200
    payload = response.json()
    assert payload["data_source"] == "accepted_output_contract"
    assert payload["accepted_output_status"] == "available"
    assert payload["extraction_batch_id"] == "hr_test_batch"
    assert payload["quality_status"] == "passed"
    assert payload["row_count_total"] == 123
    assert payload["last_generation_completed_at"] == "2026-06-04T12:05:00Z"


def test_dashboard_summary_legacy_fallback_when_pointer_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(backend_main, "settings", replace(backend_main.settings, accepted_output_pointer_path=None))
    monkeypatch.setattr(backend_main, "storage", _SummaryStorage())
    backend_main._invalidate_dashboard_summary_cache()

    response = TestClient(app).get("/api/dashboard/summary")

    assert response.status_code == 200
    payload = response.json()
    assert payload["data_source"] == "legacy_live_storage"
    assert payload["accepted_output_status"] == "not_configured"


def test_dashboard_summary_does_not_generate_on_request() -> None:
    source = inspect.getsource(backend_main._dashboard_metrics)

    assert "generate_all" not in source
    assert "run_continuous_generation" not in source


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
