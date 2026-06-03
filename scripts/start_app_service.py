"""Azure App Service startup helper for the HR workforce simulator.

This script starts FastAPI directly with uvicorn and can serve the built React
admin UI when SIMULATOR_SERVE_FRONTEND=true and app/frontend/dist exists.
"""

from __future__ import annotations

import os
import sys
import argparse
from pathlib import Path


def _candidate_site_package_paths(project_root: Path) -> list[Path]:
    python_version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    return [
        project_root / "python_packages" / "lib" / "site-packages",
        project_root / ".python_packages" / "lib" / "site-packages",
        project_root / "antenv" / "lib" / python_version / "site-packages",
        project_root / "antenv" / "lib" / "site-packages",
    ]


def _prepend_existing_site_packages(project_root: Path) -> list[Path]:
    added_paths: list[Path] = []
    for site_packages in _candidate_site_package_paths(project_root):
        if site_packages.exists() and str(site_packages) not in sys.path:
            sys.path.insert(0, str(site_packages))
            added_paths.append(site_packages)
    return added_paths


def main() -> int:
    parser = argparse.ArgumentParser(description="Azure App Service startup helper")
    parser.add_argument("--check", action="store_true", help="Validate startup configuration without launching uvicorn")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    added_site_packages = _prepend_existing_site_packages(project_root)
    try:
        import uvicorn
    except ImportError as exc:  # pragma: no cover - only reached in a broken deployment.
        expected_paths = ", ".join(str(path) for path in _candidate_site_package_paths(project_root))
        raise RuntimeError(
            "uvicorn is required. Install requirements.txt during build/package before startup. "
            f"Checked dependency paths: {expected_paths}"
        ) from exc

    os.environ.setdefault("SIMULATOR_ENV", "azure_app_service")
    os.environ.setdefault("SIMULATOR_STORAGE_BACKEND", "csv")
    os.environ.setdefault("SIMULATOR_SERVE_FRONTEND", "true")
    os.environ.setdefault("SIMULATOR_FRONTEND_DIST", str(Path("app") / "frontend" / "dist"))

    host = os.getenv("SIMULATOR_API_HOST", "0.0.0.0")
    port = int(os.getenv("PORT") or os.getenv("SIMULATOR_API_PORT", "8000"))
    if args.check:
        print("HR Workforce App Service startup check")
        print("startup target: app.backend.main:app")
        print(f"storage_backend={os.environ['SIMULATOR_STORAGE_BACKEND']}")
        print(f"serve_frontend={os.environ['SIMULATOR_SERVE_FRONTEND']}")
        print(f"frontend_dist={os.environ['SIMULATOR_FRONTEND_DIST']}")
        print(f"host={host}")
        print(f"port={port}")
        print(
            "dependency_paths="
            + (",".join(str(path) for path in added_site_packages) if added_site_packages else "none")
        )
        print("status=ok")
        return 0

    uvicorn.run(
        "app.backend.main:app",
        host=host,
        port=port,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
