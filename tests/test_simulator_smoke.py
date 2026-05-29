from __future__ import annotations

from scripts.export_source_batches import create_export_batch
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

    manifest = create_export_batch(root=tmp_path)
    assert manifest["file_count"] == len(ADP_TABLES) + len(ADAPTIVE_TABLES)
    assert manifest["row_count"] > 0
    assert all(file_info["checksum_sha256"] for file_info in manifest["files"])

