"""Application version and build metadata helpers."""

from __future__ import annotations

import os
import subprocess
from functools import lru_cache
from pathlib import Path

APP_VERSION = os.getenv("SIMULATOR_APP_VERSION", "0.4.0")


def _git_value(args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=Path(__file__).resolve().parents[2],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except Exception:
        return "unknown"
    value = result.stdout.strip()
    return value or "unknown"


@lru_cache(maxsize=1)
def build_metadata() -> dict[str, str]:
    return {
        "app_version": APP_VERSION,
        "build_sha": os.getenv("SIMULATOR_BUILD_SHA") or _git_value(["rev-parse", "--short", "HEAD"]),
        "build_branch": os.getenv("SIMULATOR_BUILD_BRANCH") or _git_value(["branch", "--show-current"]),
        "build_time": os.getenv("SIMULATOR_BUILD_TIME", "local"),
    }
