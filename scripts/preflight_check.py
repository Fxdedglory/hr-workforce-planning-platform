"""Repository preflight checks for the HR workforce simulator."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORED_DIRS = {".git", ".venv", "__pycache__", "node_modules", "dist", ".vite"}
FORBIDDEN_FILES = {
    "Dockerfile",
    "docker-compose.yml",
    "compose.yaml",
    ".dockerignore",
    "uv.lock",
}
SECRET_PATTERNS = [
    re.compile(r"client_secret\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
    re.compile(r"private_key\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
    re.compile(r"password\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
]


def iter_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def check_forbidden_files(files: list[Path]) -> list[str]:
    issues = []
    for path in files:
        if path.name in FORBIDDEN_FILES:
            issues.append(f"Forbidden file present: {path.relative_to(ROOT)}")
    return issues


def check_generated_data() -> list[str]:
    issues = []
    git_dir = ROOT / ".git"
    if not git_dir.exists():
        return issues
    tracked = subprocess.run(
        ["git", "ls-files", "data/synthetic"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    for line in tracked.stdout.splitlines():
        path = Path(line)
        if path.name != ".gitkeep":
            issues.append(f"Generated data is tracked by Git: {line}")
    return issues


def check_secret_patterns(files: list[Path]) -> list[str]:
    issues = []
    for path in files:
        if path.suffix.lower() not in {".py", ".md", ".txt", ".example", ".json", ".jsx", ".css"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                issues.append(f"Potential secret pattern in {path.relative_to(ROOT)}")
    return issues


def main() -> int:
    files = iter_files()
    issues = []
    issues.extend(check_forbidden_files(files))
    issues.extend(check_generated_data())
    issues.extend(check_secret_patterns(files))

    if issues:
        print("Preflight failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print("Preflight passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
