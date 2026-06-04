from __future__ import annotations

import json
from pathlib import Path

from scripts.run_hr_scheduled_job import _build_accepted_manifest, _write_and_upload_accepted_output


def test_write_accepted_output_manifest_and_pointer(tmp_path: Path) -> None:
    lake_root = tmp_path / "lake"
    batch_id = "hr_scheduled_test"
    parquet_manifest = {
        "lake_root": str(lake_root),
        "row_count": 10,
        "file_count": 2,
        "files": [
            {
                "source_table": "adp_workers",
                "row_count": 4,
                "parquet_path": str(lake_root / "bronze/source_system=hr/source_table=adp_workers/part-00000.parquet"),
                "schema_path": str(lake_root / "_schemas/source_system=hr/source_table=adp_workers.json"),
            },
            {
                "source_table": "adaptive_headcount_plan",
                "row_count": 6,
                "parquet_path": str(lake_root / "bronze/source_system=hr/source_table=adaptive_headcount_plan/part-00000.parquet"),
                "schema_path": str(lake_root / "_schemas/source_system=hr/source_table=adaptive_headcount_plan.json"),
            },
        ],
    }
    accepted = _build_accepted_manifest(
        batch_id=batch_id,
        generation_started_at="2026-06-04T16:00:00Z",
        generation_completed_at="2026-06-04T16:01:00Z",
        accepted_by="test",
        parquet_manifest=parquet_manifest,
        validation_path="validation.json",
        account_name="stteemailslakewcus",
        container="datalake",
        uploaded=True,
    )

    result = _write_and_upload_accepted_output(
        lake_root=lake_root,
        batch_id=batch_id,
        accepted_manifest=accepted,
        validation={"status": "passed"},
        account_name="stteemailslakewcus",
        container="datalake",
        auth_mode="managed_identity",
        dry_run=True,
        upload_enabled=True,
    )

    manifest = json.loads(Path(result["local_manifest_path"]).read_text(encoding="utf-8"))
    pointer = json.loads(Path(result["local_pointer_path"]).read_text(encoding="utf-8"))

    assert manifest["source_system"] == "hr"
    assert manifest["output_contract_version"] == "1.0"
    assert manifest["row_count_total"] == 10
    assert pointer["manifest_path"] == f"manifests/{batch_id}.json"
    assert result["pointer_uri"] == "azblob://stteemailslakewcus/datalake/accepted-output/source_system=hr/current.json"
    assert {item["status"] for item in result["files"]} == {"dry_run"}
