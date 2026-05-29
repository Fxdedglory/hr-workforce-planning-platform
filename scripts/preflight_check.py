"""Repository preflight checks for the HR workforce simulator."""

from __future__ import annotations

import re
import subprocess
import sys
import json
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
FORBIDDEN_CLUSTER_FILES = {
    "Chart.yaml",
    "he" + "lmfile.yaml",
    "kustomization.yaml",
    "kustomization.yml",
}
FORBIDDEN_CLUSTER_DIRS = {"he" + "lm", "k" + "8s"}
REQUIRED_PATHS = [
    "README.md",
    ".env.example",
    "docs/contracts/hr_workforce_simulator_contract.md",
    "docs/runbooks/local_development_runbook.md",
    "docs/architecture/implementation_backlog.md",
    "docs/architecture/persistence_strategy.md",
    "docs/azure/azure_hosting_plan.md",
    "docs/azure/app_settings_reference.md",
    "docs/azure/no_duplicate_resource_strategy.md",
    "docs/azure/final_azure_deployment_execution_plan.md",
    "docs/azure/quota_unblock_warning.md",
    "sql/source_ddl/hr_source_postgresql.sql",
    "scripts/start_app_service.py",
]
SECRET_PATTERNS = [
    re.compile(r"client_secret\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
    re.compile(r"private_key\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
    re.compile(r"password\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
    re.compile(r"BEGIN (RSA |OPENSSH |EC |DSA )?PRIVATE KEY"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"DefaultEndpointsProtocol=.*AccountKey=", re.IGNORECASE),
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
        if path.name in FORBIDDEN_CLUSTER_FILES:
            issues.append(f"Forbidden cluster deployment file present: {path.relative_to(ROOT)}")
        if any(part.lower() in FORBIDDEN_CLUSTER_DIRS for part in path.relative_to(ROOT).parts):
            issues.append(f"Forbidden cluster deployment path present: {path.relative_to(ROOT)}")
    return issues


def git_lines(args: list[str]) -> list[str]:
    if not (ROOT / ".git").exists():
        return []
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    return [line for line in result.stdout.splitlines() if line.strip()]


def check_generated_data() -> list[str]:
    issues = []
    for line in git_lines(["ls-files", "data/synthetic"]):
        path = Path(line)
        if path.name != ".gitkeep":
            issues.append(f"Generated data is tracked by Git: {line}")
    for line in git_lines(["diff", "--cached", "--name-only"]):
        path = Path(line)
        if path.parts[:2] == ("data", "synthetic") and path.name != ".gitkeep":
            issues.append(f"Generated data is staged by Git: {line}")
    return issues


def check_secret_patterns(files: list[Path]) -> list[str]:
    issues = []
    for path in files:
        if path == Path(__file__).resolve():
            continue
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


def check_staged_secrets() -> list[str]:
    issues = []
    for line in git_lines(["diff", "--cached", "--name-only", "--diff-filter=ACMR"]):
        path = ROOT / line
        if path == Path(__file__).resolve():
            continue
        if not path.exists() or path.suffix.lower() not in {".py", ".md", ".txt", ".example", ".json", ".jsx", ".css", ".sql"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                issues.append(f"Potential secret pattern staged in {line}")
    return issues


def check_required_paths() -> list[str]:
    return [f"Required project file is missing: {path}" for path in REQUIRED_PATHS if not (ROOT / path).exists()]


def check_frontend_build_readiness() -> list[str]:
    issues = []
    package_path = ROOT / "app" / "frontend" / "package.json"
    app_path = ROOT / "app" / "frontend" / "src" / "App.jsx"
    api_path = ROOT / "app" / "frontend" / "src" / "api.js"
    index_path = ROOT / "app" / "frontend" / "index.html"
    for path in [package_path, app_path, api_path, index_path]:
        if not path.exists():
            issues.append(f"Frontend build input is missing: {path.relative_to(ROOT)}")
    if package_path.exists():
        try:
            package = json.loads(package_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            issues.append("Frontend package.json is not valid JSON.")
        else:
            scripts = package.get("scripts", {})
            if "build" not in scripts:
                issues.append("Frontend package.json is missing a build script.")
    return issues


def main() -> int:
    files = iter_files()
    issues = []
    issues.extend(check_forbidden_files(files))
    issues.extend(check_generated_data())
    issues.extend(check_secret_patterns(files))
    issues.extend(check_staged_secrets())
    issues.extend(check_required_paths())
    issues.extend(check_frontend_build_readiness())

    if issues:
        print("Preflight failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print("Preflight passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
