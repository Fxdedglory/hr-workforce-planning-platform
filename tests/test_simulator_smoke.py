from __future__ import annotations

from scripts.export_source_batches import create_export_batch
from scripts.incremental_mutations import run_incremental
from scripts.run_continuous_generation import run_continuous_generation
from scripts.simulator_common import ADAPTIVE_TABLES, ADP_TABLES
from scripts.simulator_generator import generate_all
from scripts.validate_hr_data import validate_all


def test_generate_validate_export_smoke(tmp_path):
    result = generate_all(root=tmp_path)

    assert result["status"]["status"] == "completed"
    assert result["status"]["row_counts"]["adp_workers"] > 0
    assert result["status"]["row_counts"]["adaptive_headcount_plan"] > 0

    validation = validate_all(root=tmp_path)
    assert validation["validation_status"] == "passed"
    assert validation["error_count"] == 0

    incremental = run_incremental(root=tmp_path, seed=42)
    assert incremental["action_count"] >= 10
    validation_after_incremental = validate_all(root=tmp_path)
    assert validation_after_incremental["validation_status"] == "passed"

    manifest = create_export_batch(root=tmp_path)
    assert manifest["file_count"] == len(ADP_TABLES) + len(ADAPTIVE_TABLES)
    assert manifest["row_count"] > 0
    assert all(file_info["checksum_sha256"] for file_info in manifest["files"])

    continuous = run_continuous_generation(interval_seconds=1, cycles=1, seed=42, root=tmp_path)
    assert continuous["status"] == "completed"
    assert continuous["cycles_completed"] == 1


def test_enterprise_site_and_metadata_contract(tmp_path):
    generate_all(root=tmp_path, profile="demo", start_date="2026-01-01", end_date="2026-05-29")

    validation = validate_all(root=tmp_path)
    assert validation["validation_status"] == "passed"

    checks = {issue["check"] for issue in validation["issues"]}
    assert "enterprise_site_alignment" not in checks
    assert "source_metadata" not in checks
    assert "fiscal_period_format" not in checks


def test_profile_metadata_and_scaled_incremental(tmp_path):
    result = generate_all(root=tmp_path, seed=42, profile="demo", start_date="2026-01-01", end_date="2026-05-29")

    assert result["status"]["generation_mode"] == "historical_baseline"
    assert result["status"]["profile"]["profile"] == "demo"

    incremental = run_incremental(root=tmp_path, seed=43, scale=2)
    assert incremental["scale"] == 2
    assert incremental["action_count"] >= 20

    validation = validate_all(root=tmp_path)
    assert validation["validation_status"] == "passed"
