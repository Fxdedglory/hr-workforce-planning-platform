"""Export service skeleton."""

from __future__ import annotations

from pathlib import Path

from .generator_gateway import GeneratorGateway
from .models import OperationContext, OperationResult


class ExportService:
    """Coordinate future export operations."""

    def __init__(
        self,
        generator_gateway: GeneratorGateway | None = None,
        *,
        data_root: Path | None = None,
        export_root: Path | None = None,
        storage_backend: str = "csv",
        database_url: str = "",
    ) -> None:
        self.generator_gateway = generator_gateway or GeneratorGateway()
        self.data_root = data_root
        self.export_root = export_root
        self.storage_backend = storage_backend
        self.database_url = database_url

    def create_export_batch(self, context: OperationContext, *, batch_id: str | None = None) -> OperationResult:
        if self.storage_backend == "postgresql":
            payload = self.generator_gateway.create_postgresql_export_batch(
                database_url=self.database_url,
                export_root_override=self.export_root,
                batch_id=batch_id,
            )
        else:
            payload = self.generator_gateway.create_export_batch(
                root=self.data_root,
                export_root_override=self.export_root,
                batch_id=batch_id,
            )
        return OperationResult(
            status=str(payload.get("status") or "completed"),
            action="export",
            payload=payload,
        )
