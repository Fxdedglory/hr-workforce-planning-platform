"""Configuration helpers for the simulator backend scaffold."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _optional_location(value: str | None) -> str | None:
    if not value or not value.strip():
        return None
    return value.strip()


@dataclass(frozen=True)
class Settings:
    simulator_env: str = os.getenv("SIMULATOR_ENV", "local")
    storage_backend: str = os.getenv("SIMULATOR_STORAGE_BACKEND", "csv")
    data_root: Path = Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic"))
    export_root: Path = Path(os.getenv("SIMULATOR_EXPORT_ROOT", "data/synthetic/exports"))
    accepted_output_pointer_path: str | None = _optional_location(
        os.getenv("HR_ACCEPTED_OUTPUT_POINTER_PATH")
    )
    database_url: str = os.getenv("SIMULATOR_DATABASE_URL", "")
    serve_frontend: bool = _as_bool(os.getenv("SIMULATOR_SERVE_FRONTEND"), False)
    frontend_dist: Path = Path(os.getenv("SIMULATOR_FRONTEND_DIST", "app/frontend/dist"))
    random_seed: int = int(os.getenv("SIMULATOR_RANDOM_SEED", "20260529"))
    default_company_code: str = os.getenv("SIMULATOR_DEFAULT_COMPANY_CODE", "EGN-CDMO")
    fiscal_year_start_month: int = int(os.getenv("SIMULATOR_FISCAL_YEAR_START_MONTH", "1"))
    require_confirmation: bool = _as_bool(os.getenv("SIMULATOR_REQUIRE_CONFIRMATION"), True)
    allow_schema_drift: bool = _as_bool(os.getenv("SIMULATOR_ALLOW_SCHEMA_DRIFT"), False)
    allow_late_arriving_records: bool = _as_bool(
        os.getenv("SIMULATOR_ALLOW_LATE_ARRIVING_RECORDS"), True
    )
    allow_retro_payroll_adjustments: bool = _as_bool(
        os.getenv("SIMULATOR_ALLOW_RETRO_PAYROLL_ADJUSTMENTS"), True
    )
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            "SIMULATOR_CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:5175,http://127.0.0.1:5175",
        ).split(",")
        if origin.strip()
    )


settings = Settings()
