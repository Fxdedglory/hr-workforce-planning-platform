"""Continuous generation service skeleton."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from .generator_gateway import GeneratorGateway
from .models import ContinuousOptions, OperationContext, OperationResult

ReadContinuousStatusFn = Callable[[Path | None], dict[str, Any]]


class ContinuousStartError(Exception):
    """Raised when a continuous run cannot be started with route-compatible status."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class ContinuousService:
    """Coordinate future continuous simulator operations."""

    def __init__(
        self,
        generator_gateway: GeneratorGateway | None = None,
        *,
        data_root: Path | None = None,
        export_root: Path | None = None,
        read_continuous_status_fn: ReadContinuousStatusFn | None = None,
        min_interval_seconds: int | None = None,
        max_cycles: int | None = None,
    ) -> None:
        self.generator_gateway = generator_gateway or GeneratorGateway()
        self.data_root = data_root
        self.export_root = export_root
        self._read_continuous_status_fn = read_continuous_status_fn
        self._min_interval_seconds = min_interval_seconds
        self._max_cycles = max_cycles

    def start_continuous(self, context: OperationContext, options: ContinuousOptions) -> OperationResult:
        min_interval_seconds, max_cycles = self._continuous_limits()
        if options.infinite and options.interval_seconds < min_interval_seconds:
            raise ContinuousStartError(400, f"Infinite mode requires interval_seconds >= {min_interval_seconds}.")
        if not options.infinite and options.cycles > max_cycles:
            raise ContinuousStartError(400, f"Cycles must be <= {max_cycles}.")
        if not options.infinite and options.cycles > 1 and options.interval_seconds < min_interval_seconds:
            raise ContinuousStartError(400, f"More than one cycle requires interval_seconds >= {min_interval_seconds}.")
        current = self._read_continuous_status()(self.data_root)
        if current.get("status") == "running":
            raise ContinuousStartError(409, "Continuous generation is already running.")

        payload = self.generator_gateway.start_continuous_process(
            interval_seconds=options.interval_seconds,
            cycles=options.cycles,
            seed=options.seed,
            scale=options.scale,
            infinite=options.infinite,
            root=self.data_root,
            export_root=self.export_root,
        )
        return OperationResult(
            status=str(payload.get("status") or "started"),
            action="continuous_start",
            payload=payload,
        )

    def stop_continuous(self, context: OperationContext) -> OperationResult:
        payload = self.generator_gateway.request_continuous_stop(root=self.data_root)
        return OperationResult(
            status=str(payload.get("status") or "stop_requested"),
            action="continuous_stop",
            payload=payload,
        )

    def _continuous_limits(self) -> tuple[int, int]:
        if self._min_interval_seconds is None or self._max_cycles is None:
            from scripts.run_continuous_generation import MAX_CYCLES, MIN_INTERVAL_SECONDS

            if self._min_interval_seconds is None:
                self._min_interval_seconds = MIN_INTERVAL_SECONDS
            if self._max_cycles is None:
                self._max_cycles = MAX_CYCLES
        return self._min_interval_seconds, self._max_cycles

    def _read_continuous_status(self) -> ReadContinuousStatusFn:
        if self._read_continuous_status_fn is None:
            from scripts.run_continuous_generation import read_continuous_status

            self._read_continuous_status_fn = read_continuous_status
        return self._read_continuous_status_fn
