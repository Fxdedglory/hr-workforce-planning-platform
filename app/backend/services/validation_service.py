"""Validation service skeleton."""

from __future__ import annotations

from pathlib import Path

from .generator_gateway import GeneratorGateway
from .models import OperationContext, OperationResult


class ValidationService:
    """Coordinate future validation operations."""

    def __init__(self, generator_gateway: GeneratorGateway | None = None, *, data_root: Path | None = None) -> None:
        self.generator_gateway = generator_gateway or GeneratorGateway()
        self.data_root = data_root

    def validate_current_data(self, context: OperationContext) -> OperationResult:
        payload = self.generator_gateway.validate_all(root=self.data_root)
        return OperationResult(
            status=str(payload.get("validation_status") or "completed"),
            action="validation",
            payload=payload,
        )
