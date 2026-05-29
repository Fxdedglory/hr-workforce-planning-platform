"""Azure App Service startup helper for the HR workforce simulator.

This script starts FastAPI directly with uvicorn and can serve the built React
admin UI when SIMULATOR_SERVE_FRONTEND=true and app/frontend/dist exists.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    try:
        import uvicorn
    except ImportError as exc:  # pragma: no cover - only reached in a broken deployment.
        raise RuntimeError("uvicorn is required. Install requirements.txt before startup.") from exc

    os.environ.setdefault("SIMULATOR_ENV", "azure_app_service")
    os.environ.setdefault("SIMULATOR_STORAGE_BACKEND", "csv")
    os.environ.setdefault("SIMULATOR_SERVE_FRONTEND", "true")
    os.environ.setdefault("SIMULATOR_FRONTEND_DIST", str(Path("app") / "frontend" / "dist"))

    host = os.getenv("SIMULATOR_API_HOST", "0.0.0.0")
    port = int(os.getenv("PORT") or os.getenv("SIMULATOR_API_PORT", "8000"))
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
