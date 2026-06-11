"""CSV repository helpers for worker and position workflow tables."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from .models import WorkforceOperationAudit

WORKFORCE_TABLES = frozenset(
    {
        "adp_workers",
        "adp_positions",
        "adp_worker_assignments",
        "adp_departments",
        "adp_employment_status_history",
        "adp_job_profiles",
        "adp_managers",
        "adp_sites",
        "adp_absence_requests",
        "adp_pto_balances",
        "adp_termination_events",
        "adp_transfer_events",
    }
)


class WorkforceCsvRepository:
    """Small CSV/JSON repository for the first workforce workflow layer."""

    def __init__(self, data_root: Path | str = "data/synthetic") -> None:
        self.data_root = Path(data_root)

    def table_path(self, table_name: str) -> Path:
        self._require_table(table_name)
        return self.data_root / "adp" / f"{table_name}.csv"

    @property
    def audit_path(self) -> Path:
        return self.data_root / "metadata" / "workforce_operations.json"

    def read_rows(self, table_name: str) -> list[dict[str, str]]:
        path = self.table_path(table_name)
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def write_rows(
        self,
        table_name: str,
        rows: list[dict[str, Any]],
        *,
        fieldnames: list[str] | None = None,
    ) -> Path:
        path = self.table_path(table_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        columns = fieldnames or self._fieldnames_for_write(path, rows)
        if not columns:
            raise ValueError("fieldnames are required when writing an empty new table")

        temp_path = path.with_name(f".{path.name}.tmp")
        with temp_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        temp_path.replace(path)
        return path

    def append_rows(self, table_name: str, rows: list[dict[str, Any]]) -> Path:
        existing = self.read_rows(table_name)
        existing.extend(dict(row) for row in rows)
        return self.write_rows(table_name, existing)

    def append_many(self, rows_by_table: dict[str, list[dict[str, Any]]]) -> None:
        for table_name, rows in rows_by_table.items():
            self.append_rows(table_name, rows)

    def find_position(self, position_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_positions", "position_id", position_id)

    def find_worker(self, worker_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_workers", "worker_id", worker_id)

    def find_current_assignment_by_position(self, position_id: str) -> dict[str, str] | None:
        return self._find_current_assignment("position_id", position_id)

    def find_current_assignment_by_worker(self, worker_id: str) -> dict[str, str] | None:
        return self._find_current_assignment("worker_id", worker_id)

    def find_department(self, department_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_departments", "department_id", department_id)

    def find_site(self, site_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_sites", "site_id", site_id)

    def find_job_profile(self, job_profile_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_job_profiles", "job_profile_id", job_profile_id)

    def find_absence_request(self, absence_request_id: str) -> dict[str, str] | None:
        return self._find_by_id("adp_absence_requests", "absence_request_id", absence_request_id)

    def find_pto_balance_by_worker(self, worker_id: str) -> dict[str, str] | None:
        for row in self.read_rows("adp_pto_balances"):
            if row.get("worker_id") == worker_id and row.get("record_status", "active") == "active":
                return row
        return None

    def generate_next_worker_id(self) -> str:
        return self._next_prefixed_id("adp_workers", "worker_id", "WKR", 5)

    def generate_next_employee_number(self) -> str:
        max_number = 100000
        for row in self.read_rows("adp_workers"):
            suffix = self._numeric_suffix(row.get("employee_number", ""), "E")
            if suffix is not None:
                max_number = max(max_number, suffix)
        return f"E{max_number + 1:06d}"

    def generate_next_assignment_id(self) -> str:
        return self._next_prefixed_id("adp_worker_assignments", "assignment_id", "ASN", 6)

    def generate_next_position_id(self) -> str:
        return self._next_prefixed_id("adp_positions", "position_id", "POS", 5)

    def generate_next_transfer_event_id(self) -> str:
        return self._next_prefixed_id("adp_transfer_events", "transfer_event_id", "TRN", 5)

    def generate_next_termination_event_id(self) -> str:
        return self._next_prefixed_id("adp_termination_events", "termination_event_id", "TER", 5)

    def generate_next_employment_status_history_id(self) -> str:
        return self._next_prefixed_id(
            "adp_employment_status_history",
            "employment_status_history_id",
            "ESH",
            6,
        )

    def generate_next_absence_request_id(self) -> str:
        return self._next_prefixed_id("adp_absence_requests", "absence_request_id", "ABS", 6)

    def read_workforce_operation_audits(self) -> list[dict[str, Any]]:
        if not self.audit_path.exists():
            return []
        payload = json.loads(self.audit_path.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            return [row for row in payload if isinstance(row, dict)]
        if isinstance(payload, dict) and isinstance(payload.get("operations"), list):
            return [row for row in payload["operations"] if isinstance(row, dict)]
        return []

    def read_metadata(self, file_name: str) -> dict[str, Any]:
        path = self.data_root / "metadata" / file_name
        if not path.exists():
            return {}
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}

    def write_metadata(self, file_name: str, payload: dict[str, Any]) -> Path:
        path = self.data_root / "metadata" / file_name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    def append_workforce_operation_audit(self, audit: WorkforceOperationAudit | dict[str, Any]) -> Path:
        operations = self.read_workforce_operation_audits()
        operations.append(self._audit_payload(audit))
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        self.audit_path.write_text(
            json.dumps({"operations": operations[-250:]}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return self.audit_path

    def _find_by_id(self, table_name: str, field_name: str, value: str) -> dict[str, str] | None:
        for row in self.read_rows(table_name):
            if row.get(field_name) == value:
                return row
        return None

    def _find_current_assignment(self, field_name: str, value: str) -> dict[str, str] | None:
        for row in self.read_rows("adp_worker_assignments"):
            if row.get(field_name) == value and row.get("is_current") == "true":
                return row
        return None

    def _next_prefixed_id(self, table_name: str, id_field: str, prefix: str, width: int) -> str:
        max_number = 0
        for row in self.read_rows(table_name):
            suffix = self._numeric_suffix(row.get(id_field, ""), prefix)
            if suffix is not None:
                max_number = max(max_number, suffix)
        return f"{prefix}{max_number + 1:0{width}d}"

    @staticmethod
    def _numeric_suffix(value: str, prefix: str) -> int | None:
        text = str(value or "")
        if not text.startswith(prefix):
            return None
        suffix = text[len(prefix) :]
        return int(suffix) if suffix.isdigit() else None

    @staticmethod
    def _fieldnames_for_write(path: Path, rows: list[dict[str, Any]]) -> list[str]:
        fieldnames: list[str] = []
        seen: set[str] = set()
        if path.exists():
            with path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.reader(handle)
                existing = next(reader, [])
            for field in existing:
                if field and field not in seen:
                    seen.add(field)
                    fieldnames.append(field)
        for row in rows:
            for field in row:
                if field not in seen:
                    seen.add(field)
                    fieldnames.append(field)
        return fieldnames

    @staticmethod
    def _audit_payload(audit: WorkforceOperationAudit | dict[str, Any]) -> dict[str, Any]:
        if is_dataclass(audit):
            return asdict(audit)
        return dict(audit)

    @staticmethod
    def _require_table(table_name: str) -> None:
        if table_name not in WORKFORCE_TABLES:
            allowed = ", ".join(sorted(WORKFORCE_TABLES))
            raise ValueError(f"Unsupported workforce table '{table_name}'. Allowed tables: {allowed}")


class InMemoryWorkforceBatchRepository(WorkforceCsvRepository):
    """Workflow repository adapter over an existing in-memory simulator batch."""

    def __init__(
        self,
        tables: dict[str, list[dict[str, Any]]],
        *,
        data_root: Path | str = "data/synthetic",
        metadata: dict[str, dict[str, Any]] | None = None,
        audits: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(data_root)
        self.tables = tables
        self.metadata = metadata if metadata is not None else {}
        self.audits = audits if audits is not None else []

    def read_rows(self, table_name: str) -> list[dict[str, str]]:
        self._require_table(table_name)
        return [dict(row) for row in self.tables.get(table_name, [])]

    def write_rows(
        self,
        table_name: str,
        rows: list[dict[str, Any]],
        *,
        fieldnames: list[str] | None = None,
    ) -> Path:
        self._require_table(table_name)
        if table_name not in self.tables:
            self.tables[table_name] = []
        self.tables[table_name][:] = [dict(row) for row in rows]
        return self.table_path(table_name)

    def append_rows(self, table_name: str, rows: list[dict[str, Any]]) -> None:
        if table_name not in self.tables:
            self.tables[table_name] = []
        self.tables[table_name].extend(dict(row) for row in rows)

    def append_many(self, rows_by_table: dict[str, list[dict[str, Any]]]) -> None:
        for table_name, rows in rows_by_table.items():
            self.append_rows(table_name, rows)

    def read_workforce_operation_audits(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.audits]

    def read_metadata(self, file_name: str) -> dict[str, Any]:
        return dict(self.metadata.get(file_name, {}))

    def write_metadata(self, file_name: str, payload: dict[str, Any]) -> Path:
        self.metadata[file_name] = dict(payload)
        return self.data_root / "metadata" / file_name

    def append_workforce_operation_audit(self, audit: WorkforceOperationAudit | dict[str, Any]) -> Path:
        self.audits.append(self._audit_payload(audit))
        return self.audit_path
