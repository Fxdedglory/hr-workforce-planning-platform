from __future__ import annotations

import json
from pathlib import Path


MANIFEST_PATH = Path("docs/hr-site-integration-manifest.json")


def test_hr_site_integration_manifest_exists_and_parses() -> None:
    assert MANIFEST_PATH.exists()

    payload = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    required_fields = {
        "app_name",
        "app_slug",
        "recommended_url",
        "local_frontend_url",
        "local_backend_url",
        "health_endpoint",
        "frontend_routes",
        "backend_api_namespaces",
        "primary_nav_items",
        "required_env_vars",
        "required_secrets",
        "production_dependencies",
        "deployment_status",
        "known_blockers",
        "screenshots_location",
        "release_baseline_commit",
        "repo_path",
        "site_wide_integration_status",
        "recommended_launcher_status",
        "launch_action_state",
    }
    assert required_fields.issubset(payload)


def test_hr_site_integration_manifest_launcher_contract() -> None:
    payload = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    assert payload["app_slug"] == "hr"
    assert payload["recommended_url"] == "https://hr.teemails.com"
    assert payload["site_wide_integration_status"] == "manifest_ready"
    assert payload["recommended_launcher_status"] == "Manifest ready"
    assert "disabled" in payload["launch_action_state"]
    assert "hosting_dns" in payload["launch_action_state"]
    assert "/dashboard" in payload["frontend_routes"]
    assert "/api/health" in payload["backend_api_namespaces"]
