"""Facade for workforce simulator service operations."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .continuous_service import ContinuousService
from .export_service import ExportService
from .generator_gateway import GeneratorGateway
from .models import ContinuousOptions, OperationContext, OperationResult, ReadinessSnapshot
from .readiness_service import ReadinessService
from .validation_service import ValidationService


class WorkforceService:
    """Service facade shared by future human UI and automation workflows."""

    def __init__(
        self,
        *,
        generator_gateway: GeneratorGateway | None = None,
        continuous_service: ContinuousService | None = None,
        export_service: ExportService | None = None,
        readiness_service: ReadinessService | None = None,
        validation_service: ValidationService | None = None,
        data_root: Path | None = None,
        export_root: Path | None = None,
        default_seed: int = 20260529,
        storage_backend: str = "csv",
        database_url: str = "",
        sync_after_write: Callable[[], None] | None = None,
        on_mutation_complete: Callable[[], None] | None = None,
    ) -> None:
        self.generator_gateway = generator_gateway or GeneratorGateway()
        self.data_root = data_root
        self.export_root = export_root
        self.default_seed = default_seed
        self.storage_backend = storage_backend
        self.database_url = database_url
        self.sync_after_write = sync_after_write
        self.on_mutation_complete = on_mutation_complete
        self.continuous_service = continuous_service or ContinuousService(
            self.generator_gateway,
            data_root=data_root,
            export_root=export_root,
        )
        self.export_service = export_service or ExportService(
            self.generator_gateway,
            data_root=data_root,
            export_root=export_root,
            storage_backend=storage_backend,
            database_url=database_url,
        )
        self.readiness_service = readiness_service or ReadinessService(
            data_root=data_root,
            export_root=export_root,
            storage_backend=storage_backend,
        )
        self.validation_service = validation_service or ValidationService(self.generator_gateway, data_root=data_root)

    def generate_seed(self, context: OperationContext) -> OperationResult:
        payload = self.generator_gateway.generate_all(seed=self.default_seed, root=self.data_root)
        self._sync_after_write()
        self._mark_mutation_complete()
        status_payload = payload.get("status") if isinstance(payload.get("status"), dict) else {}
        return OperationResult(
            status=str(status_payload.get("status") or payload.get("status") or "completed"),
            action="seed_generation",
            payload=payload,
        )

    def run_incremental(self, context: OperationContext, *, scale: int = 1, cycle: int = 1) -> OperationResult:
        payload = self.generator_gateway.run_incremental(
            seed=self.default_seed,
            root=self.data_root,
            scale=scale,
            cycle=cycle,
        )
        self._sync_after_write()
        self._mark_mutation_complete()
        return OperationResult(
            status=str(payload.get("status") or "completed"),
            action="incremental_generation",
            payload=payload,
        )

    def validate_current_data(self, context: OperationContext) -> OperationResult:
        result = self.validation_service.validate_current_data(context)
        self._mark_mutation_complete()
        return result

    def create_export_batch(self, context: OperationContext, *, batch_id: str | None = None) -> OperationResult:
        result = self.export_service.create_export_batch(context, batch_id=batch_id)
        self._mark_mutation_complete()
        return result

    def start_continuous(self, context: OperationContext, options: ContinuousOptions) -> OperationResult:
        return self.continuous_service.start_continuous(context, options)

    def stop_continuous(self, context: OperationContext) -> OperationResult:
        return self.continuous_service.stop_continuous(context)

    def get_readiness(self) -> ReadinessSnapshot:
        return self.readiness_service.get_readiness()

    def _sync_after_write(self) -> None:
        if self.sync_after_write is not None:
            self.sync_after_write()

    def _mark_mutation_complete(self) -> None:
        if self.on_mutation_complete is not None:
            self.on_mutation_complete()
