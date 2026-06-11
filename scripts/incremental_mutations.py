"""Row-level incremental mutations for the HR workforce simulator."""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Mapping

try:
    from .simulator_common import (
        ADAPTIVE_TABLES,
        ADP_TABLES,
        add_source_metadata,
        append_run_history,
        csv_path,
        data_root,
        ensure_data_roots,
        metadata_root,
        now_utc_iso,
        read_json,
        read_table,
        table_inventory,
        write_csv,
        write_generation_status,
        write_json,
    )
    from .simulator_generator import FIRST_NAMES, LAST_NAMES, generate_all, hours, make_id, money, pct
except ImportError:  # pragma: no cover - supports direct script execution.
    from simulator_common import (
        ADAPTIVE_TABLES,
        ADP_TABLES,
        add_source_metadata,
        append_run_history,
        csv_path,
        data_root,
        ensure_data_roots,
        metadata_root,
        now_utc_iso,
        read_json,
        read_table,
        table_inventory,
        write_csv,
        write_generation_status,
        write_json,
    )
    from simulator_generator import FIRST_NAMES, LAST_NAMES, generate_all, hours, make_id, money, pct


def _load_tables(root: Path) -> dict[str, list[dict[str, Any]]]:
    return {
        **{table: read_table("adp", table, root) for table in ADP_TABLES},
        **{table: read_table("workday_adaptive", table, root) for table in ADAPTIVE_TABLES},
    }


def _write_tables(root: Path, tables: dict[str, list[dict[str, Any]]]) -> None:
    for table in ADP_TABLES:
        write_csv(csv_path("adp", table, root), tables[table])
    for table in ADAPTIVE_TABLES:
        write_csv(csv_path("workday_adaptive", table, root), tables[table])


def _number_suffix(value: str) -> int:
    digits = "".join(ch for ch in value if ch.isdigit())
    return int(digits or "0")


def _next_id(rows: list[dict[str, Any]], field: str, prefix: str, width: int) -> str:
    current = max((_number_suffix(str(row.get(field, ""))) for row in rows), default=0)
    return make_id(prefix, current + 1, width)


def _as_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def _as_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _latest_watermark_date(tables: dict[str, list[dict[str, Any]]]) -> date:
    values: list[date] = []
    for rows in tables.values():
        for row in rows:
            value = row.get("source_updated_at") or row.get("updated_at") or row.get("generated_at")
            if not value:
                continue
            try:
                values.append(date.fromisoformat(str(value)[:10]))
            except ValueError:
                continue
    return max(values, default=date.today() - timedelta(days=1))


def _meta(row: dict[str, Any], source: str, batch_id: str, timestamp: str, status: str = "active") -> dict[str, Any]:
    return add_source_metadata(
        row,
        source,
        batch_id=batch_id,
        created_at=timestamp,
        updated_at=timestamp,
        extracted_at=timestamp,
        record_status=status,
    )


def _touch(row: dict[str, Any], batch_id: str, timestamp: str, status: str | None = None) -> None:
    row["updated_at"] = timestamp
    row["extracted_at"] = timestamp
    row["ingestion_batch_id"] = batch_id
    if status is not None:
        row["record_status"] = status


def _current_assignments(tables: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    return [row for row in tables["adp_worker_assignments"] if row.get("is_current") == "true"]


def _active_workers(tables: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    return [row for row in tables["adp_workers"] if row.get("current_status") == "active"]


def _profile_level(profile: dict[str, Any]) -> int:
    return int(str(profile["job_level"]).replace("L", ""))


def _pick_manager_worker_id(
    tables: dict[str, list[dict[str, Any]]],
    profile_by_id: dict[str, dict[str, Any]],
    exclude_worker_id: str,
    site_id: str,
) -> str:
    assignment_by_worker = {row["worker_id"]: row for row in _current_assignments(tables)}
    site_candidates: list[tuple[int, str]] = []
    any_candidates: list[tuple[int, str]] = []
    for worker in _active_workers(tables):
        worker_id = worker["worker_id"]
        if worker_id == exclude_worker_id or worker_id not in assignment_by_worker:
            continue
        assignment = assignment_by_worker[worker_id]
        profile = profile_by_id[assignment["job_profile_id"]]
        level = _profile_level(profile)
        if level >= 4:
            any_candidates.append((level, worker_id))
            if assignment["site_id"] == site_id:
                site_candidates.append((level, worker_id))
    candidates = sorted(site_candidates or any_candidates, reverse=True)
    return candidates[0][1] if candidates else ""


def _new_worker_name(rng: random.Random) -> tuple[str, str]:
    return rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)


@dataclass(frozen=True)
class SimulatorHiringSideRowInput:
    """Context required to build simulator-only rows after a new hire is staffed."""

    worker_id: str
    assignment_id: str
    employee_number: str
    selected_position: Mapping[str, Any]
    selected_site: Mapping[str, Any]
    selected_department: Mapping[str, Any] | None
    selected_job_profile: Mapping[str, Any]
    batch_id: str
    cycle: int | None
    seed: int | None
    business_date: date
    timestamp: str


def build_new_hire_side_rows(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    context: SimulatorHiringSideRowInput,
) -> dict[str, list[dict[str, Any]]]:
    """Build simulator-only side rows for a workflow-created new hire.

    The helper is intentionally write-free. Callers are responsible for adding
    returned rows to the in-memory table set or repository in the same batch.
    """

    position = context.selected_position
    profile = context.selected_job_profile
    site = context.selected_site
    business_date = context.business_date
    batch_id = context.batch_id
    timestamp = context.timestamp
    worker_id = context.worker_id
    rows: dict[str, list[dict[str, Any]]] = {
        "adp_employment_status_history": [
            _meta(
                {
                    "employment_status_history_id": _next_id(
                        tables["adp_employment_status_history"],
                        "employment_status_history_id",
                        "ESH",
                        6,
                    ),
                    "worker_id": worker_id,
                    "employment_status": "active",
                    "status_reason": "hire",
                    "effective_start_date": business_date.isoformat(),
                    "effective_end_date": "",
                    "is_current": "true",
                },
                "adp_like",
                batch_id,
                timestamp,
            )
        ],
    }

    if profile["pay_type"] == "hourly":
        rate = rng.uniform(float(profile["rate_min"]), float(profile["rate_max"]))
        annual_salary = rate * 2080
    else:
        annual_salary = rng.uniform(float(profile["rate_min"]), float(profile["rate_max"]))
        rate = annual_salary / 2080
    rows["adp_compensation"] = [
        _meta(
            {
                "compensation_id": _next_id(tables["adp_compensation"], "compensation_id", "CMPN", 6),
                "worker_id": worker_id,
                "job_profile_id": profile["job_profile_id"],
                "pay_type": profile["pay_type"],
                "currency": site["currency"],
                "hourly_rate": money(rate),
                "annual_salary": money(annual_salary),
                "pay_frequency": "biweekly",
                "effective_start_date": business_date.isoformat(),
                "effective_end_date": "",
                "is_current": "true",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    ]
    rows["adp_hiring_events"] = [
        _meta(
            {
                "hiring_event_id": _next_id(tables["adp_hiring_events"], "hiring_event_id", "HIR", 6),
                "worker_id": worker_id,
                "position_id": position["position_id"],
                "site_id": position["site_id"],
                "department_id": position["department_id"],
                "event_date": business_date.isoformat(),
                "hire_type": "incremental_new_hire",
                "recruiting_source": rng.choice(["direct_apply", "employee_referral", "agency"]),
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    ]
    profile_by_id = {row["job_profile_id"]: row for row in tables["adp_job_profiles"]}
    manager_worker_id = _pick_manager_worker_id(tables, profile_by_id, worker_id, position["site_id"])
    rows["adp_managers"] = [
        _meta(
            {
                "manager_relationship_id": _next_id(tables["adp_managers"], "manager_relationship_id", "MGR", 6),
                "worker_id": worker_id,
                "manager_worker_id": manager_worker_id,
                "relationship_type": "primary",
                "effective_start_date": business_date.isoformat(),
                "effective_end_date": "",
                "is_current": "true",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    ]
    rows["adp_benefit_enrollments"] = [
        _meta(
            {
                "benefit_enrollment_id": _next_id(
                    tables["adp_benefit_enrollments"],
                    "benefit_enrollment_id",
                    "BEN",
                    6,
                ),
                "worker_id": worker_id,
                "benefit_plan_code": rng.choice(["PPO", "HDHP", "EPO"]),
                "benefit_plan_name": "Medical " + rng.choice(["PPO", "HDHP", "EPO"]),
                "coverage_tier": rng.choice(["employee_only", "employee_spouse", "family"]),
                "coverage_start_date": business_date.isoformat(),
                "coverage_end_date": "",
                "employee_cost_per_pay": money(rng.uniform(55, 195)),
                "employer_cost_per_pay": money(rng.uniform(250, 620)),
                "enrollment_status": "active",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    ]
    rows["adp_pto_balances"] = [
        _meta(
            {
                "pto_balance_id": _next_id(tables["adp_pto_balances"], "pto_balance_id", "PTO", 6),
                "worker_id": worker_id,
                "balance_as_of_date": business_date.isoformat(),
                "pto_plan": "standard_pto",
                "hours_accrued_ytd": "8.00",
                "hours_used_ytd": "0.00",
                "hours_adjusted_ytd": "0.00",
                "ending_balance_hours": "8.00",
                "allow_negative_flag": "false",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    ]
    rows["adp_training_records"] = []
    rows["adp_compliance_certifications"] = []
    if profile.get("controlled_role_flag") == "true":
        completion = business_date - timedelta(days=2)
        expiration = completion + timedelta(days=365)
        rows["adp_training_records"].append(
            _meta(
                {
                    "training_record_id": _next_id(
                        tables["adp_training_records"],
                        "training_record_id",
                        "TRNREC",
                        7,
                    ),
                    "worker_id": worker_id,
                    "course_code": "TR-GMP",
                    "course_name": "GMP Basics",
                    "completion_date": completion.isoformat(),
                    "expiration_date": expiration.isoformat(),
                    "training_status": "complete",
                    "required_for_controlled_role": "true",
                },
                "adp_like",
                batch_id,
                timestamp,
            )
        )
        rows["adp_compliance_certifications"].append(
            _meta(
                {
                    "compliance_certification_id": _next_id(
                        tables["adp_compliance_certifications"],
                        "compliance_certification_id",
                        "CRT",
                        7,
                    ),
                    "worker_id": worker_id,
                    "certification_code": "GMP",
                    "certification_name": "Controlled Manufacturing Certification",
                    "issued_date": completion.isoformat(),
                    "expiration_date": expiration.isoformat(),
                    "certification_status": "valid",
                    "site_id": position["site_id"],
                },
                "adp_like",
                batch_id,
                timestamp,
            )
        )
    return rows


@dataclass(frozen=True)
class WorkflowBackedHiringResult:
    """Result of a workflow-backed simulator hiring batch operation."""

    staffing_result: Any
    side_rows: dict[str, list[dict[str, Any]]]


@dataclass(frozen=True)
class WorkflowBackedTransferResult:
    """Result of a workflow-backed simulator transfer batch operation."""

    transfer_result: Any


@dataclass(frozen=True)
class SimulatorTerminationDecision:
    """Deterministic simulator decision values for a termination event."""

    termination_type: str
    termination_reason: str
    eligible_for_rehire: bool
    employment_status_reason: str


@dataclass(frozen=True)
class WorkflowBackedTerminationResult:
    """Result of a workflow-backed simulator termination batch operation."""

    termination_result: Any


def build_termination_decision(rng: random.Random) -> SimulatorTerminationDecision:
    """Build the simulator's termination decision without mutating tables."""

    return SimulatorTerminationDecision(
        employment_status_reason=rng.choice(["voluntary_resignation", "involuntary", "relocation", "retirement"]),
        termination_type=rng.choice(["voluntary", "voluntary", "involuntary"]),
        termination_reason=rng.choice(["career_growth", "attendance", "relocation", "performance", "retirement"]),
        eligible_for_rehire=rng.choice([True, True, False]),
    )


class WorkflowBackedIncrementalHiringBatch:
    """Safe batch adapter for workflow-backed incremental hiring."""

    def __init__(
        self,
        tables: dict[str, list[dict[str, Any]]],
        *,
        batch_id: str,
        cycle: int,
        seed: int,
        repository: Any | None = None,
        adapter: Any | None = None,
        workflow_service: Any | None = None,
        data_root: Path | str = "data/synthetic",
    ) -> None:
        from app.backend.services import (
            InMemoryWorkforceBatchRepository,
            SimulatorStaffingAdapter,
            WorkforceWorkflowService,
        )

        self.tables = tables
        self.batch_id = batch_id
        self.cycle = cycle
        self.seed = seed
        self.repository = repository or InMemoryWorkforceBatchRepository(tables, data_root=data_root)
        self.adapter = adapter or SimulatorStaffingAdapter()
        self.workflow_service = workflow_service or WorkforceWorkflowService(self.repository)

    def staff_selected_position(
        self,
        rng: random.Random,
        *,
        selected_position: Mapping[str, Any],
        generated_worker_name: str | tuple[str, str],
        business_date: date,
        timestamp: str,
        step: int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> WorkflowBackedHiringResult:
        from app.backend.services import SimulatorStaffingInput

        site_by_id = {row.get("site_id", ""): row for row in self.tables.get("adp_sites", []) if row.get("site_id")}
        request = self.adapter.to_position_staffing_request(
            SimulatorStaffingInput(
                selected_position=selected_position,
                generated_worker_name=generated_worker_name,
                effective_date=business_date,
                batch_id=self.batch_id,
                cycle=self.cycle,
                seed=self.seed,
                site_by_id=site_by_id,
                step=step,
                metadata=metadata or {},
            )
        )
        result = self.workflow_service.commit_position_staffing(request)
        if result.status != "completed":
            return WorkflowBackedHiringResult(staffing_result=result, side_rows={})

        worker_id = result.metadata["worker_id"]
        assignment_id = result.metadata["assignment_id"]
        position_id = result.metadata["position_id"]
        created_worker = result.metadata["created_worker"]
        position = self.repository.find_position(position_id) or dict(selected_position)
        site = self.repository.find_site(position.get("site_id", "")) or site_by_id.get(position.get("site_id", ""), {})
        department = self.repository.find_department(position.get("department_id", ""))
        job_profile = self.repository.find_job_profile(position.get("job_profile_id", ""))
        if job_profile is None:
            return WorkflowBackedHiringResult(staffing_result=result, side_rows={})

        side_rows = build_new_hire_side_rows(
            rng,
            self.tables,
            SimulatorHiringSideRowInput(
                worker_id=worker_id,
                assignment_id=assignment_id,
                employee_number=created_worker.get("employee_number", ""),
                selected_position=position,
                selected_site=site,
                selected_department=department,
                selected_job_profile=job_profile,
                batch_id=self.batch_id,
                cycle=self.cycle,
                seed=self.seed,
                business_date=business_date,
                timestamp=timestamp,
            ),
        )
        self.repository.append_many(side_rows)
        return WorkflowBackedHiringResult(staffing_result=result, side_rows=side_rows)


class WorkflowBackedIncrementalTransferBatch:
    """Safe batch adapter for workflow-backed incremental transfers."""

    def __init__(
        self,
        tables: dict[str, list[dict[str, Any]]],
        *,
        batch_id: str,
        cycle: int,
        seed: int,
        repository: Any | None = None,
        adapter: Any | None = None,
        workflow_service: Any | None = None,
        data_root: Path | str = "data/synthetic",
    ) -> None:
        from app.backend.services import (
            InMemoryWorkforceBatchRepository,
            SimulatorTransferAdapter,
            WorkforceWorkflowService,
        )

        self.tables = tables
        self.batch_id = batch_id
        self.cycle = cycle
        self.seed = seed
        self.repository = repository or InMemoryWorkforceBatchRepository(tables, data_root=data_root)
        self.adapter = adapter or SimulatorTransferAdapter()
        self.workflow_service = workflow_service or WorkforceWorkflowService(self.repository)

    def transfer_selected_assignment(
        self,
        *,
        selected_assignment: Mapping[str, Any],
        target_department: Mapping[str, Any],
        business_date: date,
        timestamp: str,
        step: int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> WorkflowBackedTransferResult:
        from app.backend.services import SimulatorTransferInput

        worker_id = str(selected_assignment.get("worker_id", "")).strip()
        position_id = str(selected_assignment.get("position_id", "")).strip()
        selected_worker = self.repository.find_worker(worker_id) or {"worker_id": worker_id}
        current_position = self.repository.find_position(position_id) or {"position_id": position_id}
        request_metadata = {"timestamp": timestamp}
        request_metadata.update(dict(metadata or {}))
        request = self.adapter.to_worker_transfer_request(
            SimulatorTransferInput(
                selected_worker=selected_worker,
                current_assignment=selected_assignment,
                current_position=current_position,
                target_department=target_department,
                business_date=business_date,
                batch_id=self.batch_id,
                cycle=self.cycle,
                seed=self.seed,
                step=step,
                metadata=request_metadata,
            )
        )
        result = self.workflow_service.commit_worker_transfer(request)
        return WorkflowBackedTransferResult(transfer_result=result)


class WorkflowBackedIncrementalTerminationBatch:
    """Safe batch adapter for workflow-backed incremental terminations."""

    def __init__(
        self,
        tables: dict[str, list[dict[str, Any]]],
        *,
        batch_id: str,
        cycle: int,
        seed: int,
        repository: Any | None = None,
        adapter: Any | None = None,
        workflow_service: Any | None = None,
        data_root: Path | str = "data/synthetic",
    ) -> None:
        from app.backend.services import (
            InMemoryWorkforceBatchRepository,
            SimulatorTerminationAdapter,
            WorkforceWorkflowService,
        )

        self.tables = tables
        self.batch_id = batch_id
        self.cycle = cycle
        self.seed = seed
        self.repository = repository or InMemoryWorkforceBatchRepository(tables, data_root=data_root)
        self.adapter = adapter or SimulatorTerminationAdapter()
        self.workflow_service = workflow_service or WorkforceWorkflowService(self.repository)

    def terminate_selected_assignment(
        self,
        rng: random.Random,
        *,
        selected_assignment: Mapping[str, Any],
        business_date: date,
        timestamp: str,
        step: int | None = None,
        decision: SimulatorTerminationDecision | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> WorkflowBackedTerminationResult:
        from app.backend.services import SimulatorTerminationInput

        worker_id = str(selected_assignment.get("worker_id", "")).strip()
        position_id = str(selected_assignment.get("position_id", "")).strip()
        selected_worker = self.repository.find_worker(worker_id) or {"worker_id": worker_id}
        current_position = self.repository.find_position(position_id) or {"position_id": position_id}
        manager_relationship = next(
            (
                row
                for row in self.repository.read_rows("adp_managers")
                if row.get("worker_id") == worker_id and row.get("is_current") == "true"
            ),
            None,
        )
        termination_decision = decision or build_termination_decision(rng)
        request_metadata = {
            "timestamp": timestamp,
            "employment_status_reason": termination_decision.employment_status_reason,
        }
        request_metadata.update(dict(metadata or {}))
        request = self.adapter.to_worker_termination_request(
            SimulatorTerminationInput(
                selected_worker=selected_worker,
                current_assignment=selected_assignment,
                current_position=current_position,
                manager_relationship=manager_relationship,
                business_date=business_date,
                batch_id=self.batch_id,
                cycle=self.cycle,
                seed=self.seed,
                step=step,
                termination_type=termination_decision.termination_type,
                termination_reason=termination_decision.termination_reason,
                eligible_for_rehire=termination_decision.eligible_for_rehire,
                metadata=request_metadata,
            )
        )
        result = self.workflow_service.commit_worker_termination(request)
        return WorkflowBackedTerminationResult(termination_result=result)


def _append_new_hire_workflow_backed(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    hiring_batch: WorkflowBackedIncrementalHiringBatch,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
    *,
    step: int | None = None,
) -> str | None:
    open_positions = [row for row in tables["adp_positions"] if row.get("position_status") == "open"]
    if not open_positions:
        return None
    position = rng.choice(open_positions)
    first, last = _new_worker_name(rng)
    result = hiring_batch.staff_selected_position(
        rng,
        selected_position=position,
        generated_worker_name=(first, last),
        business_date=business_date,
        timestamp=timestamp,
        step=step,
    )
    if result.staffing_result.status != "completed":
        return None

    worker_id = result.staffing_result.metadata["worker_id"]
    position_id = result.staffing_result.metadata["position_id"]
    actions.append({"action": "new_hire", "worker_id": worker_id, "position_id": position_id})
    return worker_id


def _transfer_worker_workflow_backed(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    transfer_batch: WorkflowBackedIncrementalTransferBatch,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
    *,
    step: int | None = None,
) -> str | None:
    current = _current_assignments(tables)
    if not current:
        return None
    assignment = rng.choice(current)
    departments = [row for row in tables["adp_departments"] if row["department_id"] != assignment["department_id"]]
    if not departments:
        return None
    target_department = rng.choice(departments)
    result = transfer_batch.transfer_selected_assignment(
        selected_assignment=assignment,
        target_department=target_department,
        business_date=business_date,
        timestamp=timestamp,
        step=step,
    )
    if result.transfer_result.status != "completed":
        return None

    worker_id = result.transfer_result.metadata["worker_id"]
    to_department_id = result.transfer_result.metadata["preview"]["proposed_transfer_event"]["to_department_id"]
    actions.append({"action": "transfer", "worker_id": worker_id, "to_department_id": to_department_id})
    return worker_id


def _terminate_worker_workflow_backed(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    termination_batch: WorkflowBackedIncrementalTerminationBatch,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
    *,
    step: int | None = None,
) -> str | None:
    current_by_worker = {row["worker_id"]: row for row in _current_assignments(tables)}
    candidates = [
        worker
        for worker in _active_workers(tables)
        if worker["worker_id"] in current_by_worker and worker["hire_date"] < (business_date - timedelta(days=120)).isoformat()
    ]
    if not candidates:
        return None
    worker = rng.choice(candidates)
    worker_id = worker["worker_id"]
    result = termination_batch.terminate_selected_assignment(
        rng,
        selected_assignment=current_by_worker[worker_id],
        business_date=business_date,
        timestamp=timestamp,
        step=step,
    )
    if result.termination_result.status != "completed":
        return None

    worker_id = result.termination_result.metadata["worker_id"]
    actions.append({"action": "termination", "worker_id": worker_id})
    return worker_id


def _persist_workflow_hiring_audits(
    root: Path,
    hiring_batch: WorkflowBackedIncrementalHiringBatch,
    *,
    batch_id: str,
    cycle: int,
    seed: int,
) -> int:
    audits = hiring_batch.repository.read_workforce_operation_audits()
    if not audits:
        return 0

    path = metadata_root(root) / "workforce_operations.json"
    existing = read_json(path)
    if isinstance(existing, list):
        operations = existing
    elif isinstance(existing, dict):
        operations = existing.get("operations", [])
    else:
        operations = []
    if not isinstance(operations, list):
        operations = []

    enriched: list[dict[str, Any]] = []
    for audit in audits:
        operation = dict(audit)
        metadata = dict(operation.get("metadata") or {})
        metadata.setdefault("batch_id", batch_id)
        metadata.setdefault("cycle", cycle)
        metadata.setdefault("seed", seed)
        metadata.setdefault("workflow_backed_hiring", True)
        operation["metadata"] = metadata
        operation.setdefault("request_id", batch_id)
        operation.setdefault("trigger", "automation")
        operation.setdefault("source", "incremental_mutations")
        enriched.append(operation)

    operations.extend(enriched)
    write_json(path, {"operations": operations[-250:]})
    return len(enriched)


def _persist_workflow_transfer_audits(
    root: Path,
    transfer_batch: WorkflowBackedIncrementalTransferBatch,
    *,
    batch_id: str,
    cycle: int,
    seed: int,
) -> int:
    audits = transfer_batch.repository.read_workforce_operation_audits()
    if not audits:
        return 0

    path = metadata_root(root) / "workforce_operations.json"
    existing = read_json(path)
    if isinstance(existing, list):
        operations = existing
    elif isinstance(existing, dict):
        operations = existing.get("operations", [])
    else:
        operations = []
    if not isinstance(operations, list):
        operations = []

    enriched: list[dict[str, Any]] = []
    for audit in audits:
        operation = dict(audit)
        metadata = dict(operation.get("metadata") or {})
        metadata.setdefault("batch_id", batch_id)
        metadata.setdefault("cycle", cycle)
        metadata.setdefault("seed", seed)
        metadata.setdefault("workflow_backed_transfer", True)
        operation["metadata"] = metadata
        operation.setdefault("request_id", batch_id)
        operation.setdefault("trigger", "automation")
        operation.setdefault("source", "incremental_mutations")
        enriched.append(operation)

    operations.extend(enriched)
    write_json(path, {"operations": operations[-250:]})
    return len(enriched)


def _persist_workflow_termination_audits(
    root: Path,
    termination_batch: WorkflowBackedIncrementalTerminationBatch,
    *,
    batch_id: str,
    cycle: int,
    seed: int,
) -> int:
    audits = termination_batch.repository.read_workforce_operation_audits()
    if not audits:
        return 0

    path = metadata_root(root) / "workforce_operations.json"
    existing = read_json(path)
    if isinstance(existing, list):
        operations = existing
    elif isinstance(existing, dict):
        operations = existing.get("operations", [])
    else:
        operations = []
    if not isinstance(operations, list):
        operations = []

    enriched: list[dict[str, Any]] = []
    for audit in audits:
        operation = dict(audit)
        metadata = dict(operation.get("metadata") or {})
        metadata.setdefault("batch_id", batch_id)
        metadata.setdefault("cycle", cycle)
        metadata.setdefault("seed", seed)
        metadata.setdefault("workflow_backed_termination", True)
        operation["metadata"] = metadata
        operation.setdefault("request_id", batch_id)
        operation.setdefault("trigger", "automation")
        operation.setdefault("source", "incremental_mutations")
        enriched.append(operation)

    operations.extend(enriched)
    write_json(path, {"operations": operations[-250:]})
    return len(enriched)


def _append_new_hire(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    batch_id: str,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
) -> str | None:
    open_positions = [row for row in tables["adp_positions"] if row.get("position_status") == "open"]
    if not open_positions:
        return None
    position = rng.choice(open_positions)
    profile_by_id = {row["job_profile_id"]: row for row in tables["adp_job_profiles"]}
    site_by_id = {row["site_id"]: row for row in tables["adp_sites"]}
    department_by_id = {row.get("department_id", ""): row for row in tables["adp_departments"] if row.get("department_id")}
    profile = profile_by_id[position["job_profile_id"]]
    worker_id = _next_id(tables["adp_workers"], "worker_id", "WKR", 5)
    employee_number = f"E{100000 + _number_suffix(worker_id)}"
    first, last = _new_worker_name(rng)
    position["position_status"] = "filled"
    position["opened_date"] = ""
    _touch(position, batch_id, timestamp)

    tables["adp_workers"].append(
        _meta(
            {
                "worker_id": worker_id,
                "employee_number": employee_number,
                "first_name": first,
                "last_name": last,
                "worker_display_name": f"{first} {last}",
                "work_email": f"{first.lower()}.{last.lower()}.{employee_number.lower()}@example.local",
                "worker_type": "employee",
                "employee_type": "regular_full_time",
                "hire_date": business_date.isoformat(),
                "termination_date": "",
                "current_status": "active",
                "home_country": site_by_id[position["site_id"]]["country"],
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    assignment_id = _next_id(tables["adp_worker_assignments"], "assignment_id", "ASN", 6)
    tables["adp_worker_assignments"].append(
        _meta(
            {
                "assignment_id": assignment_id,
                "worker_id": worker_id,
                "company_id": position["company_id"],
                "site_id": position["site_id"],
                "department_id": position["department_id"],
                "position_id": position["position_id"],
                "job_profile_id": position["job_profile_id"],
                "assignment_status": "active",
                "effective_start_date": business_date.isoformat(),
                "effective_end_date": "",
                "is_current": "true",
                "fte": "1.00",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    side_rows = build_new_hire_side_rows(
        rng,
        tables,
        SimulatorHiringSideRowInput(
            worker_id=worker_id,
            assignment_id=assignment_id,
            employee_number=employee_number,
            selected_position=position,
            selected_site=site_by_id[position["site_id"]],
            selected_department=department_by_id.get(position["department_id"]),
            selected_job_profile=profile,
            batch_id=batch_id,
            cycle=None,
            seed=None,
            business_date=business_date,
            timestamp=timestamp,
        ),
    )
    for table_name, rows in side_rows.items():
        tables[table_name].extend(rows)
    actions.append({"action": "new_hire", "worker_id": worker_id, "position_id": position["position_id"]})
    return worker_id


def _terminate_worker(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    batch_id: str,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
) -> str | None:
    current_by_worker = {row["worker_id"]: row for row in _current_assignments(tables)}
    candidates = [
        worker
        for worker in _active_workers(tables)
        if worker["worker_id"] in current_by_worker and worker["hire_date"] < (business_date - timedelta(days=120)).isoformat()
    ]
    if not candidates:
        return None
    worker = rng.choice(candidates)
    worker_id = worker["worker_id"]
    worker["current_status"] = "terminated"
    worker["termination_date"] = business_date.isoformat()
    _touch(worker, batch_id, timestamp, "inactive")
    assignment = current_by_worker[worker_id]
    assignment["assignment_status"] = "closed"
    assignment["effective_end_date"] = business_date.isoformat()
    assignment["is_current"] = "false"
    _touch(assignment, batch_id, timestamp, "inactive")
    for position in tables["adp_positions"]:
        if position["position_id"] == assignment["position_id"]:
            position["position_status"] = "open"
            position["opened_date"] = business_date.isoformat()
            _touch(position, batch_id, timestamp)
            break
    for manager in tables["adp_managers"]:
        if manager["worker_id"] == worker_id and manager.get("is_current") == "true":
            manager["effective_end_date"] = business_date.isoformat()
            manager["is_current"] = "false"
            _touch(manager, batch_id, timestamp, "inactive")
    tables["adp_employment_status_history"].append(
        _meta(
            {
                "employment_status_history_id": _next_id(tables["adp_employment_status_history"], "employment_status_history_id", "ESH", 6),
                "worker_id": worker_id,
                "employment_status": "terminated",
                "status_reason": rng.choice(["voluntary_resignation", "involuntary", "relocation", "retirement"]),
                "effective_start_date": business_date.isoformat(),
                "effective_end_date": "",
                "is_current": "true",
            },
            "adp_like",
            batch_id,
            timestamp,
            status="inactive",
        )
    )
    tables["adp_termination_events"].append(
        _meta(
            {
                "termination_event_id": _next_id(tables["adp_termination_events"], "termination_event_id", "TER", 5),
                "worker_id": worker_id,
                "event_date": business_date.isoformat(),
                "last_day_worked": business_date.isoformat(),
                "termination_type": rng.choice(["voluntary", "voluntary", "involuntary"]),
                "termination_reason": rng.choice(["career_growth", "attendance", "relocation", "performance", "retirement"]),
                "eligible_for_rehire": rng.choice(["true", "true", "false"]),
            },
            "adp_like",
            batch_id,
            timestamp,
            status="inactive",
        )
    )
    actions.append({"action": "termination", "worker_id": worker_id})
    return worker_id


def _transfer_worker(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    batch_id: str,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
) -> str | None:
    current = _current_assignments(tables)
    if not current:
        return None
    assignment = rng.choice(current)
    departments = [row for row in tables["adp_departments"] if row["department_id"] != assignment["department_id"]]
    if not departments:
        return None
    target_department = rng.choice(departments)
    old_assignment = assignment
    old_assignment["assignment_status"] = "closed"
    old_assignment["effective_end_date"] = (business_date - timedelta(days=1)).isoformat()
    old_assignment["is_current"] = "false"
    _touch(old_assignment, batch_id, timestamp, "inactive")
    for position in tables["adp_positions"]:
        if position["position_id"] == old_assignment["position_id"]:
            position["position_status"] = "open"
            position["opened_date"] = business_date.isoformat()
            _touch(position, batch_id, timestamp)
            break
    new_position_id = _next_id(tables["adp_positions"], "position_id", "POS", 5)
    tables["adp_positions"].append(
        _meta(
            {
                "position_id": new_position_id,
                "company_id": target_department["company_id"],
                "site_id": target_department["site_id"],
                "department_id": target_department["department_id"],
                "job_profile_id": old_assignment["job_profile_id"],
                "position_code": f"P-{new_position_id[-5:]}",
                "position_title": "Transfer Seat",
                "position_status": "filled",
                "planned_fte": "1.00",
                "standard_hours_per_week": "40.00",
                "opened_date": "",
                "closed_date": "",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    tables["adp_worker_assignments"].append(
        _meta(
            {
                "assignment_id": _next_id(tables["adp_worker_assignments"], "assignment_id", "ASN", 6),
                "worker_id": old_assignment["worker_id"],
                "company_id": target_department["company_id"],
                "site_id": target_department["site_id"],
                "department_id": target_department["department_id"],
                "position_id": new_position_id,
                "job_profile_id": old_assignment["job_profile_id"],
                "assignment_status": "active",
                "effective_start_date": business_date.isoformat(),
                "effective_end_date": "",
                "is_current": "true",
                "fte": "1.00",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    tables["adp_transfer_events"].append(
        _meta(
            {
                "transfer_event_id": _next_id(tables["adp_transfer_events"], "transfer_event_id", "TRN", 5),
                "worker_id": old_assignment["worker_id"],
                "event_date": business_date.isoformat(),
                "from_site_id": old_assignment["site_id"],
                "from_department_id": old_assignment["department_id"],
                "to_site_id": target_department["site_id"],
                "to_department_id": target_department["department_id"],
                "reason": "Incremental site staffing balance",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    actions.append({"action": "transfer", "worker_id": old_assignment["worker_id"], "to_department_id": target_department["department_id"]})
    return old_assignment["worker_id"]


def _promote_worker(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    batch_id: str,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
) -> str | None:
    profiles = tables["adp_job_profiles"]
    profile_by_id = {row["job_profile_id"]: row for row in profiles}
    current = [row for row in _current_assignments(tables) if _profile_level(profile_by_id[row["job_profile_id"]]) < 6]
    if not current:
        return None
    assignment = rng.choice(current)
    current_profile = profile_by_id[assignment["job_profile_id"]]
    same_family = [
        row
        for row in profiles
        if row["job_family_id"] == current_profile["job_family_id"] and _profile_level(row) >= _profile_level(current_profile)
    ]
    target_profile = sorted(same_family, key=_profile_level)[-1] if same_family else current_profile
    for comp in tables["adp_compensation"]:
        if comp["worker_id"] == assignment["worker_id"] and comp.get("is_current") == "true":
            comp["effective_end_date"] = (business_date - timedelta(days=1)).isoformat()
            comp["is_current"] = "false"
            _touch(comp, batch_id, timestamp, "inactive")
            old_rate = _as_float(comp["hourly_rate"])
            old_salary = _as_float(comp["annual_salary"])
            break
    else:
        old_rate = float(target_profile["rate_min"])
        old_salary = old_rate * 2080
    increase = rng.uniform(0.04, 0.11)
    if target_profile["pay_type"] == "hourly":
        new_rate = max(old_rate * (1 + increase), float(target_profile["rate_min"]))
        new_salary = new_rate * 2080
    else:
        new_salary = max(old_salary * (1 + increase), float(target_profile["rate_min"]))
        new_rate = new_salary / 2080
    tables["adp_compensation"].append(
        _meta(
            {
                "compensation_id": _next_id(tables["adp_compensation"], "compensation_id", "CMPN", 6),
                "worker_id": assignment["worker_id"],
                "job_profile_id": target_profile["job_profile_id"],
                "pay_type": target_profile["pay_type"],
                "currency": "USD",
                "hourly_rate": money(new_rate),
                "annual_salary": money(new_salary),
                "pay_frequency": "biweekly",
                "effective_start_date": business_date.isoformat(),
                "effective_end_date": "",
                "is_current": "true",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    tables["adp_promotion_events"].append(
        _meta(
            {
                "promotion_event_id": _next_id(tables["adp_promotion_events"], "promotion_event_id", "PRM", 5),
                "worker_id": assignment["worker_id"],
                "event_date": business_date.isoformat(),
                "from_job_profile_id": current_profile["job_profile_id"],
                "to_job_profile_id": target_profile["job_profile_id"],
                "compensation_change_pct": pct(increase),
                "reason": "Incremental skill progression",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    assignment["job_profile_id"] = target_profile["job_profile_id"]
    _touch(assignment, batch_id, timestamp)
    actions.append({"action": "promotion", "worker_id": assignment["worker_id"], "to_job_profile_id": target_profile["job_profile_id"]})
    return assignment["worker_id"]


def _compensation_change(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    batch_id: str,
    timestamp: str,
    actions: list[dict[str, Any]],
) -> str | None:
    current_comp = [row for row in tables["adp_compensation"] if row.get("is_current") == "true"]
    if not current_comp:
        return None
    comp = rng.choice(current_comp)
    increase = rng.uniform(0.01, 0.035)
    comp["hourly_rate"] = money(_as_float(comp["hourly_rate"]) * (1 + increase))
    comp["annual_salary"] = money(_as_float(comp["annual_salary"]) * (1 + increase))
    _touch(comp, batch_id, timestamp)
    actions.append({"action": "compensation_change", "worker_id": comp["worker_id"], "increase_pct": pct(increase)})
    return comp["worker_id"]


def _manager_change(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    batch_id: str,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
) -> str | None:
    profile_by_id = {row["job_profile_id"]: row for row in tables["adp_job_profiles"]}
    assignment_by_worker = {row["worker_id"]: row for row in _current_assignments(tables)}
    candidates = [row for row in tables["adp_managers"] if row.get("is_current") == "true" and row["worker_id"] in assignment_by_worker]
    if not candidates:
        return None
    manager_row = rng.choice(candidates)
    assignment = assignment_by_worker[manager_row["worker_id"]]
    new_manager = _pick_manager_worker_id(tables, profile_by_id, manager_row["worker_id"], assignment["site_id"])
    if not new_manager or new_manager == manager_row.get("manager_worker_id"):
        return None
    manager_row["manager_worker_id"] = new_manager
    manager_row["effective_start_date"] = business_date.isoformat()
    _touch(manager_row, batch_id, timestamp)
    actions.append({"action": "manager_change", "worker_id": manager_row["worker_id"], "manager_worker_id": new_manager})
    return manager_row["worker_id"]


def _timecard_correction(rng: random.Random, tables: dict[str, list[dict[str, Any]]], batch_id: str, timestamp: str, actions: list[dict[str, Any]]) -> str | None:
    if not tables["adp_timecards"]:
        return None
    timecard = rng.choice(tables["adp_timecards"])
    extra_hours = rng.choice([0.25, 0.5, 1.0, 1.5])
    timecard["total_hours"] = hours(_as_float(timecard["total_hours"]) + extra_hours)
    timecard["regular_hours"] = hours(_as_float(timecard["regular_hours"]) + extra_hours)
    timecard["correction_flag"] = "true"
    _touch(timecard, batch_id, timestamp)
    work_date = timecard["period_end_date"]
    tables["adp_timecard_lines"].append(
        _meta(
            {
                "timecard_line_id": _next_id(tables["adp_timecard_lines"], "timecard_line_id", "TCL", 9),
                "timecard_id": timecard["timecard_id"],
                "worker_id": timecard["worker_id"],
                "work_date": work_date,
                "pay_code": "REG",
                "hours": hours(extra_hours),
                "site_id": timecard["site_id"],
                "department_id": timecard["department_id"],
                "labor_allocation_pct": "1.0000",
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    actions.append({"action": "timecard_correction", "timecard_id": timecard["timecard_id"], "hours": hours(extra_hours)})
    return timecard["timecard_id"]


def _pto_change(rng: random.Random, tables: dict[str, list[dict[str, Any]]], batch_id: str, timestamp: str, business_date: date, actions: list[dict[str, Any]]) -> str | None:
    if not tables["adp_pto_balances"]:
        return None
    balance = rng.choice(tables["adp_pto_balances"])
    accrual = rng.choice([2.0, 3.08, 4.0])
    usage = rng.choice([0.0, 4.0, 8.0])
    available = _as_float(balance["ending_balance_hours"]) + accrual
    if usage > available:
        usage = 0.0
    balance["hours_accrued_ytd"] = hours(_as_float(balance["hours_accrued_ytd"]) + accrual)
    balance["hours_used_ytd"] = hours(_as_float(balance["hours_used_ytd"]) + usage)
    ending = _as_float(balance["hours_accrued_ytd"]) - _as_float(balance["hours_used_ytd"]) + _as_float(balance["hours_adjusted_ytd"])
    balance["ending_balance_hours"] = hours(ending)
    balance["balance_as_of_date"] = business_date.isoformat()
    _touch(balance, batch_id, timestamp)
    if usage:
        tables["adp_absence_requests"].append(
            _meta(
                {
                    "absence_request_id": _next_id(tables["adp_absence_requests"], "absence_request_id", "ABS", 6),
                    "worker_id": balance["worker_id"],
                    "absence_type": "pto",
                    "request_date": business_date.isoformat(),
                    "absence_start_date": business_date.isoformat(),
                    "absence_end_date": business_date.isoformat(),
                    "hours_requested": hours(usage),
                    "approval_status": "approved",
                },
                "adp_like",
                batch_id,
                timestamp,
            )
        )
    actions.append({"action": "pto_accrual_usage", "worker_id": balance["worker_id"], "accrued": hours(accrual), "used": hours(usage)})
    return balance["worker_id"]


def _payroll_adjustment(rng: random.Random, tables: dict[str, list[dict[str, Any]]], batch_id: str, timestamp: str, actions: list[dict[str, Any]]) -> str | None:
    if not tables["adp_pay_statements"]:
        return None
    statement = rng.choice(tables["adp_pay_statements"])
    amount = rng.uniform(25, 240)
    statement["gross_pay"] = money(_as_float(statement["gross_pay"]) + amount)
    statement["net_pay"] = money(_as_float(statement["net_pay"]) + amount)
    statement["retro_adjustment_flag"] = "true"
    _touch(statement, batch_id, timestamp)
    tables["adp_pay_statement_lines"].append(
        _meta(
            {
                "pay_statement_line_id": _next_id(tables["adp_pay_statement_lines"], "pay_statement_line_id", "PSL", 9),
                "pay_statement_id": statement["pay_statement_id"],
                "payroll_run_id": statement.get("payroll_run_id", ""),
                "worker_id": statement.get("worker_id", ""),
                "company_id": statement.get("company_id", ""),
                "site_id": statement.get("site_id", ""),
                "department_id": statement.get("department_id", ""),
                "pay_period_start_date": statement.get("period_start_date", ""),
                "pay_period_end_date": statement.get("period_end_date", ""),
                "pay_date": statement.get("check_date", ""),
                "period_start_date": statement.get("period_start_date", ""),
                "period_end_date": statement.get("period_end_date", ""),
                "check_date": statement.get("check_date", ""),
                "line_category": "earning",
                "code_id": "EARN-RETRO",
                "line_description": "Retro Adjustment",
                "hours": "0.00",
                "amount": money(amount),
            },
            "adp_like",
            batch_id,
            timestamp,
        )
    )
    actions.append({"action": "payroll_adjustment", "pay_statement_id": statement["pay_statement_id"], "amount": money(amount)})
    return statement["pay_statement_id"]


def _training_change(
    rng: random.Random,
    tables: dict[str, list[dict[str, Any]]],
    batch_id: str,
    timestamp: str,
    business_date: date,
    actions: list[dict[str, Any]],
) -> str | None:
    if not tables["adp_training_records"]:
        return None
    record = rng.choice(tables["adp_training_records"])
    if rng.random() < 0.5:
        record["training_status"] = "expired"
        record["expiration_date"] = business_date.isoformat()
        _touch(record, batch_id, timestamp, "inactive")
        action = "training_expiration"
    else:
        completion = business_date
        expiration = completion + timedelta(days=365)
        tables["adp_training_records"].append(
            _meta(
                {
                    "training_record_id": _next_id(tables["adp_training_records"], "training_record_id", "TRNREC", 7),
                    "worker_id": record["worker_id"],
                    "course_code": record["course_code"],
                    "course_name": record["course_name"],
                    "completion_date": completion.isoformat(),
                    "expiration_date": expiration.isoformat(),
                    "training_status": "complete",
                    "required_for_controlled_role": record.get("required_for_controlled_role", "false"),
                },
                "adp_like",
                batch_id,
                timestamp,
            )
        )
        action = "training_completion"
    actions.append({"action": action, "worker_id": record["worker_id"], "course_code": record["course_code"]})
    return record["worker_id"]


def _adaptive_changes(rng: random.Random, tables: dict[str, list[dict[str, Any]]], batch_id: str, timestamp: str, actions: list[dict[str, Any]]) -> None:
    if tables["adaptive_versions"]:
        working = next((row for row in tables["adaptive_versions"] if row["version_id"] == "VER-WORKING"), tables["adaptive_versions"][0])
        working["version_status"] = "active"
        working["version_name"] = "Working Forecast - Incremental Update"
        _touch(working, batch_id, timestamp)
        actions.append({"action": "adaptive_forecast_version_update", "version_id": working["version_id"]})
    plans = [row for row in tables["adaptive_headcount_plan"] if row.get("version_id") in {"VER-WORKING", "VER-Q2-FCST"}]
    if plans:
        plan = rng.choice(plans)
        delta = rng.choice([-1, 1, 1, 2])
        planned = max(1, int(plan["planned_headcount"]) + delta)
        open_positions = max(0, int(plan["planned_open_positions"]) + max(delta, 0))
        plan["planned_headcount"] = str(planned)
        plan["planned_open_positions"] = str(open_positions)
        plan["planned_filled_positions"] = str(max(planned - open_positions, 0))
        plan["vacancy_assumption_pct"] = pct(open_positions / max(planned, 1))
        _touch(plan, batch_id, timestamp)
        for line in tables["adaptive_workforce_plan_lines"]:
            if line.get("headcount_plan_id") == plan["headcount_plan_id"]:
                line["planned_fte"] = money(float(planned))
                line["planned_hours"] = hours(planned * 173.33)
                _touch(line, batch_id, timestamp)
                break
        for budget in tables["adaptive_labor_budget"]:
            if budget.get("headcount_plan_id") == plan["headcount_plan_id"]:
                budget["budget_hours"] = hours(planned * 173.33)
                budget["budget_amount"] = money(_as_float(budget["budget_amount"]) * (1 + (delta * 0.025)))
                _touch(budget, batch_id, timestamp)
                actions.append({"action": "labor_budget_change", "labor_budget_id": budget["labor_budget_id"], "headcount_plan_id": plan["headcount_plan_id"]})
                break
        actions.append({"action": "headcount_plan_change", "headcount_plan_id": plan["headcount_plan_id"], "delta": delta})
    if tables["adaptive_plan_actual_bridge"]:
        bridge = rng.choice(tables["adaptive_plan_actual_bridge"])
        tables["adaptive_variance_explanations"].append(
            _meta(
                {
                    "variance_explanation_id": _next_id(tables["adaptive_variance_explanations"], "variance_explanation_id", "VAR", 8),
                    "plan_actual_bridge_id": bridge["plan_actual_bridge_id"],
                    "version_id": bridge["version_id"],
                    "scenario_id": bridge["scenario_id"],
                    "planning_period_id": bridge["planning_period_id"],
                    "site_id": bridge["site_id"],
                    "adaptive_department_id": bridge["adaptive_department_id"],
                    "variance_driver": rng.choice(["rate", "headcount", "overtime", "vacancy", "timing"]),
                    "owner": rng.choice(["Finance", "HR", "Operations"]),
                    "explanation_text": "Incremental refresh updated workforce planning assumptions.",
                    "mitigation_action": rng.choice(["review hiring slate", "adjust forecast", "monitor overtime", "confirm backfill timing"]),
                },
                "workday_adaptive_like",
                batch_id,
                timestamp,
            )
        )
        actions.append({"action": "variance_explanation_update", "plan_actual_bridge_id": bridge["plan_actual_bridge_id"]})


def run_incremental(
    seed: int = 20260529,
    root: Path | None = None,
    scale: int = 1,
    cycle: int = 1,
    workflow_backed_hiring: bool = True,
    workflow_backed_transfer: bool = True,
    workflow_backed_termination: bool = True,
) -> dict[str, Any]:
    root = root or data_root()
    scale = max(1, min(scale, 25))
    ensure_data_roots(root)
    if not csv_path("adp", "adp_workers", root).exists() or not csv_path("workday_adaptive", "adaptive_headcount_plan", root).exists():
        generate_all(seed=seed, root=root, scale=scale)

    tables = _load_tables(root)
    timestamp = now_utc_iso()
    compact_timestamp = timestamp.replace("-", "").replace(":", "").replace("T", "_").replace("Z", "")
    batch_id = f"incr_{compact_timestamp}_c{cycle:03d}"
    business_date = max(date.today(), _latest_watermark_date(tables) + timedelta(days=1))
    rng = random.Random(seed + (cycle * 9973) + len(tables["adp_workers"]))
    actions: list[dict[str, Any]] = []
    hiring_batch = (
        WorkflowBackedIncrementalHiringBatch(
            tables,
            batch_id=batch_id,
            cycle=cycle,
            seed=seed,
            data_root=root,
        )
        if workflow_backed_hiring
        else None
    )
    transfer_batch = (
        WorkflowBackedIncrementalTransferBatch(
            tables,
            batch_id=batch_id,
            cycle=cycle,
            seed=seed,
            data_root=root,
        )
        if workflow_backed_transfer
        else None
    )
    termination_batch = (
        WorkflowBackedIncrementalTerminationBatch(
            tables,
            batch_id=batch_id,
            cycle=cycle,
            seed=seed,
            data_root=root,
        )
        if workflow_backed_termination
        else None
    )

    for step in range(scale):
        step_date = business_date + timedelta(days=step)
        if hiring_batch is not None:
            _append_new_hire_workflow_backed(rng, tables, hiring_batch, timestamp, step_date, actions, step=step)
        else:
            _append_new_hire(rng, tables, batch_id, timestamp, step_date, actions)
        if termination_batch is not None:
            _terminate_worker_workflow_backed(rng, tables, termination_batch, timestamp, step_date, actions, step=step)
        else:
            _terminate_worker(rng, tables, batch_id, timestamp, step_date, actions)
        if transfer_batch is not None:
            _transfer_worker_workflow_backed(rng, tables, transfer_batch, timestamp, step_date, actions, step=step)
        else:
            _transfer_worker(rng, tables, batch_id, timestamp, step_date, actions)
        _promote_worker(rng, tables, batch_id, timestamp, step_date, actions)
        _compensation_change(rng, tables, batch_id, timestamp, actions)
        _manager_change(rng, tables, batch_id, timestamp, step_date, actions)
        _timecard_correction(rng, tables, batch_id, timestamp, actions)
        _pto_change(rng, tables, batch_id, timestamp, step_date, actions)
        _payroll_adjustment(rng, tables, batch_id, timestamp, actions)
        _training_change(rng, tables, batch_id, timestamp, step_date, actions)
        _adaptive_changes(rng, tables, batch_id, timestamp, actions)

    _write_tables(root, tables)
    workflow_hiring_audit_count = (
        _persist_workflow_hiring_audits(root, hiring_batch, batch_id=batch_id, cycle=cycle, seed=seed)
        if hiring_batch is not None
        else 0
    )
    workflow_transfer_audit_count = (
        _persist_workflow_transfer_audits(root, transfer_batch, batch_id=batch_id, cycle=cycle, seed=seed)
        if transfer_batch is not None
        else 0
    )
    workflow_termination_audit_count = (
        _persist_workflow_termination_audits(root, termination_batch, batch_id=batch_id, cycle=cycle, seed=seed)
        if termination_batch is not None
        else 0
    )
    inventory = table_inventory(root)
    status = {
        "generation_run_id": batch_id,
        "generation_mode": "incremental",
        "random_seed": seed,
        "generated_at": timestamp,
        "status": "completed",
        "cycle": cycle,
        "scale": scale,
        "business_date": business_date.isoformat(),
        "latest_existing_watermark": _latest_watermark_date(tables).isoformat(),
        "source_systems": ["adp_like", "workday_adaptive_like"],
        "tables_written": inventory,
        "row_counts": {row["table_name"]: row["row_count"] for row in inventory},
        "actions": actions,
        "action_count": len(actions),
        "data_root": str(root),
    }
    if hiring_batch is not None:
        status["workflow_backed_hiring"] = True
        status["workflow_hiring_audit_count"] = workflow_hiring_audit_count
        status["workforce_operations_path"] = str(metadata_root(root) / "workforce_operations.json")
    if transfer_batch is not None:
        status["workflow_backed_transfer"] = True
        status["workflow_transfer_audit_count"] = workflow_transfer_audit_count
        status["workforce_operations_path"] = str(metadata_root(root) / "workforce_operations.json")
    if termination_batch is not None:
        status["workflow_backed_termination"] = True
        status["workflow_termination_audit_count"] = workflow_termination_audit_count
        status["workforce_operations_path"] = str(metadata_root(root) / "workforce_operations.json")
    write_generation_status(status, root)
    write_json(metadata_root(root) / "incremental_latest.json", status)
    write_json(metadata_root(root) / "source_freshness.json", status)
    append_run_history(
        {
            "run_id": batch_id,
            "run_type": "generation",
            "mode": "incremental",
            "status": "completed",
            "generated_at": timestamp,
            "row_count": sum(row["row_count"] for row in inventory),
            "table_count": len(inventory),
            "errors": 0,
            "warnings": 0,
            "extraction_batch_id": "",
            "action_count": len(actions),
            "scale": scale,
        },
        root,
    )
    return status


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply row-level incremental HR simulator mutations.")
    parser.add_argument("--output-root", default=str(data_root()), help="Root folder for generated synthetic data.")
    parser.add_argument("--seed", type=int, default=20260529, help="Deterministic random seed.")
    parser.add_argument("--scale", type=int, default=1, help="Incremental intensity, clamped between 1 and 25.")
    parser.add_argument("--cycle", type=int, default=1, help="Cycle number used to vary deterministic mutations.")
    parser.add_argument(
        "--direct-hiring",
        action="store_true",
        help="Use the legacy direct new-hire mutation path instead of the shared staffing workflow.",
    )
    parser.add_argument(
        "--direct-transfer",
        action="store_true",
        help="Use the legacy direct transfer mutation path instead of the shared worker transfer workflow.",
    )
    parser.add_argument(
        "--direct-termination",
        action="store_true",
        help="Use the legacy direct termination mutation path instead of the shared worker termination workflow.",
    )
    args = parser.parse_args()
    result = run_incremental(
        seed=args.seed,
        root=Path(args.output_root),
        scale=args.scale,
        cycle=args.cycle,
        workflow_backed_hiring=not args.direct_hiring,
        workflow_backed_transfer=not args.direct_transfer,
        workflow_backed_termination=not args.direct_termination,
    )
    print(
        f"Incremental generation {result['generation_run_id']} completed with "
        f"{result['action_count']} actions across {len(result['tables_written'])} tables."
    )


if __name__ == "__main__":
    main()
