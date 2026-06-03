"""Create a Linux-friendly Azure App Service deployment zip for HR.

The package includes tracked source files, the Vite production build, and an
optional dependency staging folder mapped to python_packages/lib/site-packages.
The startup helper prepends that package path before importing uvicorn.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

EXCLUDED_PARTS = {
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "node_modules",
    ".vite",
    "build",
    "logs",
    "backups",
}

EXCLUDED_SUFFIXES = {
    ".db",
    ".key",
    ".local",
    ".p12",
    ".p8",
    ".parquet",
    ".pem",
    ".pfx",
    ".sqlite",
    ".sqlite3",
    ".zip",
}

EXCLUDED_NAMES = {
    ".env",
    "local.settings.json",
}


def _run_git_ls_files(repo_root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=False,
    )
    return [Path(item.decode("utf-8")) for item in result.stdout.split(b"\0") if item]


def _is_secret_env_file(relative_path: Path) -> bool:
    name = relative_path.name
    return name.startswith(".env.") and name != ".env.example"


def should_include(relative_path: Path) -> bool:
    parts = set(relative_path.parts)
    if parts & EXCLUDED_PARTS:
        return False
    if relative_path.name in EXCLUDED_NAMES or _is_secret_env_file(relative_path):
        return False
    if relative_path.suffix.lower() in EXCLUDED_SUFFIXES:
        return False
    return True


def _iter_files_under(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    if not path.exists():
        return []
    return [candidate for candidate in path.rglob("*") if candidate.is_file()]


def _normalize_arcname(relative_path: Path) -> str:
    arcname = relative_path.as_posix()
    if arcname.startswith("../") or arcname == ".." or Path(arcname).is_absolute():
        raise ValueError(f"Unsafe archive path: {arcname}")
    return arcname


def collect_package_files(repo_root: Path, *, include_frontend_dist: bool = True) -> list[Path]:
    files: dict[str, Path] = {}
    for relative_path in _run_git_ls_files(repo_root):
        if should_include(relative_path):
            absolute_path = repo_root / relative_path
            if absolute_path.is_file():
                files[_normalize_arcname(relative_path)] = relative_path

    if include_frontend_dist:
        dist_root = repo_root / "app" / "frontend" / "dist"
        for absolute_path in _iter_files_under(dist_root):
            relative_path = absolute_path.relative_to(repo_root)
            if should_include(relative_path):
                files[_normalize_arcname(relative_path)] = relative_path

    return [files[name] for name in sorted(files)]


def create_package(
    repo_root: Path,
    output_path: Path,
    *,
    dependency_root: Path | None = None,
    include_frontend_dist: bool = True,
) -> tuple[int, int]:
    package_files = collect_package_files(repo_root, include_frontend_dist=include_frontend_dist)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_bytes = 0
    file_count = 0
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative_path in package_files:
            absolute_path = repo_root / relative_path
            total_bytes += absolute_path.stat().st_size
            file_count += 1
            archive.write(absolute_path, _normalize_arcname(relative_path))

        if dependency_root:
            dependency_root = dependency_root.resolve()
            if not dependency_root.exists():
                raise FileNotFoundError(f"Dependency root does not exist: {dependency_root}")
            for absolute_path in _iter_files_under(dependency_root):
                relative_dep = absolute_path.relative_to(dependency_root)
                arcname = Path("python_packages") / "lib" / "site-packages" / relative_dep
                total_bytes += absolute_path.stat().st_size
                file_count += 1
                archive.write(absolute_path, _normalize_arcname(arcname))

    return file_count, total_bytes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "build" / "hr-app-service.zip",
        help="Deployment zip path.",
    )
    parser.add_argument(
        "--dependency-root",
        type=Path,
        default=None,
        help="Folder containing installed dependencies to archive as python_packages/lib/site-packages.",
    )
    parser.add_argument(
        "--no-frontend-dist",
        action="store_true",
        help="Do not include the ignored app/frontend/dist build output.",
    )
    args = parser.parse_args()

    count, total_bytes = create_package(
        REPO_ROOT,
        args.output,
        dependency_root=args.dependency_root,
        include_frontend_dist=not args.no_frontend_dist,
    )
    print(f"created {args.output} with {count} files ({total_bytes} source bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
