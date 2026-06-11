"""Gateway wrappers for existing simulator generator scripts."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

GeneratorFn = Callable[..., dict[str, Any]]
PopenFn = Callable[..., Any]


class GeneratorGateway:
    """Thin boundary for calling existing script-level simulator functions."""

    def __init__(
        self,
        *,
        generate_all_fn: GeneratorFn | None = None,
        run_incremental_fn: GeneratorFn | None = None,
        validate_all_fn: GeneratorFn | None = None,
        create_export_batch_fn: GeneratorFn | None = None,
        create_postgresql_export_batch_fn: GeneratorFn | None = None,
        request_continuous_stop_fn: GeneratorFn | None = None,
        popen_fn: PopenFn | None = None,
        executable: str | None = None,
        cwd: Path | None = None,
    ) -> None:
        self._generate_all_fn = generate_all_fn
        self._run_incremental_fn = run_incremental_fn
        self._validate_all_fn = validate_all_fn
        self._create_export_batch_fn = create_export_batch_fn
        self._create_postgresql_export_batch_fn = create_postgresql_export_batch_fn
        self._request_continuous_stop_fn = request_continuous_stop_fn
        self._popen_fn = popen_fn or subprocess.Popen
        self._executable = executable or sys.executable
        self._cwd = cwd

    def _generate_all(self) -> GeneratorFn:
        if self._generate_all_fn is None:
            from scripts.simulator_generator import generate_all

            self._generate_all_fn = generate_all
        return self._generate_all_fn

    def _run_incremental(self) -> GeneratorFn:
        if self._run_incremental_fn is None:
            from scripts.incremental_mutations import run_incremental

            self._run_incremental_fn = run_incremental
        return self._run_incremental_fn

    def _validate_all(self) -> GeneratorFn:
        if self._validate_all_fn is None:
            from scripts.validate_hr_data import validate_all

            self._validate_all_fn = validate_all
        return self._validate_all_fn

    def _create_export_batch(self) -> GeneratorFn:
        if self._create_export_batch_fn is None:
            from scripts.export_source_batches import create_export_batch

            self._create_export_batch_fn = create_export_batch
        return self._create_export_batch_fn

    def _create_postgresql_export_batch(self) -> GeneratorFn:
        if self._create_postgresql_export_batch_fn is None:
            from scripts.export_postgresql_batches import create_postgresql_export_batch

            self._create_postgresql_export_batch_fn = create_postgresql_export_batch
        return self._create_postgresql_export_batch_fn

    def _request_continuous_stop(self) -> GeneratorFn:
        if self._request_continuous_stop_fn is None:
            from scripts.run_continuous_generation import request_continuous_stop

            self._request_continuous_stop_fn = request_continuous_stop
        return self._request_continuous_stop_fn

    def generate_all(
        self,
        *,
        seed: int = 20260529,
        root: Path | None = None,
        scale: int | None = 1,
        profile: str = "demo",
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        return self._generate_all()(
            seed=seed,
            root=root,
            scale=scale,
            profile=profile,
            start_date=start_date,
            end_date=end_date,
        )

    def run_incremental(
        self,
        *,
        seed: int = 20260529,
        root: Path | None = None,
        scale: int = 1,
        cycle: int = 1,
    ) -> dict[str, Any]:
        return self._run_incremental()(seed=seed, root=root, scale=scale, cycle=cycle)

    def validate_all(
        self,
        *,
        root: Path | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        return self._validate_all()(root=root, start_date=start_date, end_date=end_date)

    def create_export_batch(
        self,
        *,
        root: Path | None = None,
        export_root_override: Path | None = None,
        batch_id: str | None = None,
    ) -> dict[str, Any]:
        return self._create_export_batch()(
            root=root,
            export_root_override=export_root_override,
            batch_id=batch_id,
        )

    def create_postgresql_export_batch(
        self,
        *,
        database_url: str,
        export_root_override: Path | None = None,
        batch_id: str | None = None,
    ) -> dict[str, Any]:
        return self._create_postgresql_export_batch()(
            database_url=database_url,
            export_root_override=export_root_override,
            batch_id=batch_id,
        )

    def start_continuous_process(
        self,
        *,
        interval_seconds: int,
        cycles: int,
        seed: int,
        scale: int,
        infinite: bool = False,
        root: Path | None = None,
        export_root: Path | None = None,
    ) -> dict[str, Any]:
        args = [
            self._executable,
            "-m",
            "scripts.run_continuous_generation",
            "--interval-seconds",
            str(interval_seconds),
            "--cycles",
            str(cycles),
            "--seed",
            str(seed),
            "--scale",
            str(scale),
        ]
        if root is not None:
            args.extend(["--output-root", str(root)])
        if export_root is not None:
            args.extend(["--export-root", str(export_root)])
        if infinite:
            args.append("--infinite")

        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform.startswith("win") else 0
        process = self._popen_fn(args, cwd=self._cwd or Path.cwd(), creationflags=creationflags)
        return {
            "status": "started",
            "pid": process.pid,
            "interval_seconds": interval_seconds,
            "cycles": "infinite" if infinite else cycles,
            "seed": seed,
            "scale": scale,
        }

    def request_continuous_stop(self, *, root: Path | None = None) -> dict[str, Any]:
        return self._request_continuous_stop()(root=root)
