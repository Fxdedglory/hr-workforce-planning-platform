"""Export generated source tables into timestamped source batches."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from typing import Any

try:
    from .simulator_common import (
        ADAPTIVE_TABLES,
        ADP_TABLES,
        append_run_history,
        checksum_file,
        count_rows,
        csv_path,
        data_root,
        export_root,
        now_utc_iso,
        write_json,
    )
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import (
        ADAPTIVE_TABLES,
        ADP_TABLES,
        append_run_history,
        checksum_file,
        count_rows,
        csv_path,
        data_root,
        export_root,
        now_utc_iso,
        write_json,
    )


def create_export_batch(
    root: Path | None = None,
    export_root_override: Path | None = None,
    batch_id: str | None = None,
) -> dict[str, Any]:
    root = root or data_root()
    generated_at = now_utc_iso()
    extraction_batch_id = batch_id or "export_" + generated_at.replace("-", "").replace(":", "").replace("T", "_").replace("Z", "")
    exports_root = export_root_override or export_root(root)
    batch_root = exports_root / extraction_batch_id
    manifest_entries: list[dict[str, Any]] = []

    for domain, source_system, tables in [
        ("adp", "adp_like", ADP_TABLES),
        ("workday_adaptive", "workday_adaptive_like", ADAPTIVE_TABLES),
    ]:
        target_domain_root = batch_root / domain
        target_domain_root.mkdir(parents=True, exist_ok=True)
        for table_name in tables:
            source = csv_path(domain, table_name, root)
            if not source.exists():
                continue
            target = target_domain_root / source.name
            shutil.copy2(source, target)
            manifest_entries.append(
                {
                    "source_system": source_system,
                    "domain": domain,
                    "table_name": table_name,
                    "file_name": str(target.relative_to(batch_root)),
                    "row_count": count_rows(target),
                    "checksum_sha256": checksum_file(target),
                    "extraction_batch_id": extraction_batch_id,
                    "generated_at": generated_at,
                }
            )

    manifest = {
        "extraction_batch_id": extraction_batch_id,
        "generated_at": generated_at,
        "batch_path": str(batch_root),
        "source_systems": ["adp_like", "workday_adaptive_like"],
        "file_count": len(manifest_entries),
        "row_count": sum(row["row_count"] for row in manifest_entries),
        "files": manifest_entries,
    }
    write_json(batch_root / "manifest.json", manifest)
    write_json(exports_root / "latest_manifest.json", manifest)
    append_run_history(
        {
            "run_id": extraction_batch_id,
            "run_type": "export",
            "mode": "batch",
            "status": "completed",
            "generated_at": generated_at,
            "row_count": manifest["row_count"],
            "table_count": manifest["file_count"],
            "errors": 0,
            "warnings": 0,
            "extraction_batch_id": extraction_batch_id,
        },
        root,
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a source export batch from generated simulator CSVs.")
    parser.add_argument("--output-root", default=str(data_root()), help="Root folder containing generated synthetic data.")
    parser.add_argument("--export-root", default=None, help="Folder where export batches should be written.")
    parser.add_argument("--batch-id", default=None, help="Optional deterministic export batch identifier.")
    args = parser.parse_args()

    manifest = create_export_batch(
        root=Path(args.output_root),
        export_root_override=Path(args.export_root) if args.export_root else None,
        batch_id=args.batch_id,
    )
    print(
        f"Created export batch {manifest['extraction_batch_id']} with "
        f"{manifest['file_count']} files and {manifest['row_count']} rows."
    )


if __name__ == "__main__":
    main()
