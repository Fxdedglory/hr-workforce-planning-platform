"""Workflow service for Meridian Payroll foundation operations."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from .models import (
    AffectedEntityRef,
    PayrollAdjustmentPreview,
    PayrollAdjustmentRequest,
    PayrollAdjustmentResult,
    PayrollRunActionRequest,
    PayrollRunPreview,
    PayrollRunRequest,
    PayrollRunResult,
    WorkforceOperationAudit,
)
from .workforce_repository import WorkforceCsvRepository


class PayrollWorkflowService:
    """Workflow-specific Payroll operations backed by local CSV/JSON data."""

    RUN_STATUSES = {
        "draft": "Draft",
        "calculated": "Calculated",
        "pending approval": "Pending Approval",
        "pending_approval": "Pending Approval",
        "approved": "Approved",
        "processed": "Processed",
        "completed": "Processed",
        "rejected": "Rejected",
        "voided": "Voided",
    }
    ADJUSTMENT_STATUSES = {
        "draft": "Draft",
        "pending approval": "Pending Approval",
        "pending_approval": "Pending Approval",
        "approved": "Approved",
        "rejected": "Rejected",
        "voided": "Voided",
    }
    TAX_TREATMENTS = {
        "taxable": "Taxable",
        "pre-tax": "Pre-Tax",
        "pre tax": "Pre-Tax",
        "post-tax": "Post-Tax",
        "post tax": "Post-Tax",
        "non-taxable": "Non-Taxable",
        "non taxable": "Non-Taxable",
    }
    NEGATIVE_ADJUSTMENT_TYPES = {"correction", "deduction correction", "tax correction", "reversal"}

    def __init__(self, repository: WorkforceCsvRepository | None = None) -> None:
        self.repository = repository or WorkforceCsvRepository()

    def list_payroll_runs(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self._payroll_run_rows()
        return {
            "domain": "adp",
            "table_name": "payroll_runs",
            "status": "ok" if rows else "missing",
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def list_adjustments(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        rows = self.repository.read_rows("payroll_adjustments")
        path = self.repository.table_path("payroll_adjustments")
        if rows:
            status = "ok"
        elif path.exists():
            status = "no_data"
        else:
            status = "missing"
        return {
            "domain": "adp",
            "table_name": "payroll_adjustments",
            "status": status,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "rows": rows[offset : offset + limit],
        }

    def preview_payroll_run(self, request: PayrollRunRequest) -> PayrollRunPreview:
        payroll_run_id = self.repository.generate_next_payroll_run_id()
        event_id = self.repository.generate_next_payroll_run_event_id()
        errors, warnings = self._payroll_run_errors(request)
        proposed = self._proposed_payroll_run(request, payroll_run_id)
        run_ref = AffectedEntityRef("payroll_run", payroll_run_id, "payroll_run_workflow_events")
        event_ref = AffectedEntityRef("payroll_run_event", event_id, "payroll_run_workflow_events")
        return PayrollRunPreview(
            operation_id=f"payroll_run_preview_{payroll_run_id}",
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=(run_ref, event_ref),
            after_refs=(run_ref, event_ref),
            metadata={
                "operation_type": "payroll_run_created",
                "can_commit": not errors,
                "blocking_errors": errors,
                "payroll_run_id": payroll_run_id,
                "event_id": event_id,
                "proposed_run": proposed,
                "validation_status": "not_run",
            },
        )

    def commit_payroll_run(self, request: PayrollRunRequest) -> PayrollRunResult:
        preview = self.preview_payroll_run(request)
        payroll_run_id = preview.metadata["payroll_run_id"]
        event_id = preview.metadata["event_id"]
        operation_id = f"payroll_run_create_{payroll_run_id}"
        if preview.metadata.get("blocking_errors"):
            return PayrollRunResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "operation_type": "payroll_run_created", "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        run = dict(preview.metadata["proposed_run"])
        event = self._append_run_event(
            run,
            event_id=event_id,
            event_type="create",
            event_status="created",
            operation_id=operation_id,
            timestamp=timestamp,
            notes=request.notes,
        )
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="payroll_run_created",
            audit_event_type="PAYROLL_RUN_CREATED",
            request=request,
            effective_date=request.pay_date,
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={"payroll_run_id": payroll_run_id, "event_id": event_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, "payroll_run_created", ["payroll_run_workflow_events"])
        return PayrollRunResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "payroll_run_created",
                "can_commit": False,
                "blocking_errors": [],
                "payroll_run_id": payroll_run_id,
                "event_id": event_id,
                "created_run": event,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "PAYROLL_RUN_CREATED",
                "validation_status": "not_run",
            },
        )

    def calculate_payroll_run(self, payroll_run_id: str, request: PayrollRunActionRequest) -> PayrollRunResult:
        run = self.find_payroll_run(payroll_run_id)
        errors, warnings = self._transition_errors(run, allowed_from={"draft", "rejected"})
        totals = self._calculate_totals(run) if run else {}
        if totals:
            for field in ["estimated_gross_pay", "estimated_net_pay", "estimated_tax_amount", "estimated_deduction_amount"]:
                if self._float_value(totals.get(field)) < 0:
                    errors.append(f"{field} must not be negative.")
            if self.repository.read_rows("adp_workers") and self._int_value(totals.get("estimated_employee_count")) <= 0:
                errors.append("estimated employees must be greater than 0 when worker data is available.")
            if self._float_value(totals.get("estimated_gross_pay")) == 0 and self._int_value(totals.get("estimated_employee_count")) > 0:
                warnings.append("Estimated gross pay is 0 because matching generated pay statement history was not available.")
        return self._commit_run_action(
            payroll_run_id,
            request,
            target_status="Calculated",
            event_type="calculate",
            event_status="calculated",
            operation_type="payroll_run_calculated",
            audit_event_type="PAYROLL_RUN_CALCULATED",
            allowed_errors=errors,
            warnings=warnings,
            update_fields=totals,
            message="Payroll line recalculation is not implemented; workflow records estimated totals only.",
        )

    def submit_payroll_run(self, payroll_run_id: str, request: PayrollRunActionRequest) -> PayrollRunResult:
        run = self.find_payroll_run(payroll_run_id)
        errors, warnings = self._transition_errors(run, allowed_from={"calculated"})
        return self._commit_run_action(
            payroll_run_id,
            request,
            target_status="Pending Approval",
            event_type="submit",
            event_status="submitted",
            operation_type="payroll_submitted_for_approval",
            audit_event_type="PAYROLL_SUBMITTED_FOR_APPROVAL",
            allowed_errors=errors,
            warnings=warnings,
        )

    def approve_payroll_run(self, payroll_run_id: str, request: PayrollRunActionRequest) -> PayrollRunResult:
        run = self.find_payroll_run(payroll_run_id)
        errors, warnings = self._transition_errors(run, allowed_from={"pending approval"})
        return self._commit_run_action(
            payroll_run_id,
            request,
            target_status="Approved",
            event_type="approve",
            event_status="approved",
            operation_type="payroll_run_approved",
            audit_event_type="PAYROLL_RUN_APPROVED",
            allowed_errors=errors,
            warnings=warnings,
        )

    def reject_payroll_run(self, payroll_run_id: str, request: PayrollRunActionRequest) -> PayrollRunResult:
        run = self.find_payroll_run(payroll_run_id)
        errors, warnings = self._transition_errors(run, allowed_from={"pending approval"})
        if not request.rejection_reason.strip():
            errors.append("rejection_reason is required.")
        return self._commit_run_action(
            payroll_run_id,
            request,
            target_status="Rejected",
            event_type="reject",
            event_status="rejected",
            operation_type="payroll_run_rejected",
            audit_event_type="PAYROLL_RUN_REJECTED",
            allowed_errors=errors,
            warnings=warnings,
            notes=request.rejection_reason or request.notes,
        )

    def process_payroll_run(self, payroll_run_id: str, request: PayrollRunActionRequest) -> PayrollRunResult:
        run = self.find_payroll_run(payroll_run_id)
        errors, warnings = self._transition_errors(run, allowed_from={"approved"})
        warnings.append("ACH and bank file generation is not implemented; this records processing status only.")
        return self._commit_run_action(
            payroll_run_id,
            request,
            target_status="Processed",
            event_type="process",
            event_status="processed",
            operation_type="payroll_run_processed",
            audit_event_type="PAYROLL_RUN_PROCESSED",
            allowed_errors=errors,
            warnings=warnings,
            message="ACH file generation is unsupported in this source-system simulator; no bank file was created.",
        )

    def preview_adjustment(self, request: PayrollAdjustmentRequest) -> PayrollAdjustmentPreview:
        adjustment_id = self.repository.generate_next_payroll_adjustment_id()
        errors, warnings, context = self._adjustment_errors(request)
        proposed = self._proposed_adjustment(request, adjustment_id)
        adjustment_ref = AffectedEntityRef("payroll_adjustment", adjustment_id, "payroll_adjustments")
        affected = tuple(
            ref
            for ref in (
                adjustment_ref,
                self._optional_ref(context.get("worker"), "worker", "worker_id", "adp_workers"),
                self._optional_ref(context.get("payroll_run"), "payroll_run", "payroll_run_id", "payroll_run_workflow_events"),
            )
            if ref is not None
        )
        return PayrollAdjustmentPreview(
            operation_id=f"payroll_adjustment_preview_{adjustment_id}",
            status="ok" if not errors else "blocked",
            request=request,
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=tuple(ref for ref in affected if ref.entity_type != "payroll_adjustment"),
            after_refs=affected,
            metadata={
                "operation_type": "payroll_adjustment_created",
                "can_commit": not errors,
                "blocking_errors": errors,
                "adjustment_id": adjustment_id,
                "proposed_adjustment": proposed,
                "worker": context.get("worker"),
                "payroll_run": context.get("payroll_run"),
                "validation_status": "not_run",
            },
        )

    def commit_adjustment(self, request: PayrollAdjustmentRequest) -> PayrollAdjustmentResult:
        preview = self.preview_adjustment(request)
        adjustment_id = preview.metadata["adjustment_id"]
        operation_id = f"payroll_adjustment_create_{adjustment_id}"
        if preview.metadata.get("blocking_errors"):
            return PayrollAdjustmentResult(
                operation_id=operation_id,
                status="blocked",
                warnings=preview.warnings,
                affected_entities=preview.affected_entities,
                before_refs=preview.before_refs,
                after_refs=preview.after_refs,
                metadata={**preview.metadata, "operation_type": "payroll_adjustment_created", "can_commit": False},
            )
        timestamp = self._now_utc_iso()
        row = self._with_source_metadata(
            dict(preview.metadata["proposed_adjustment"]),
            source_record_id=adjustment_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("payroll_adjustments", [row])
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type="payroll_adjustment_created",
            audit_event_type="PAYROLL_ADJUSTMENT_CREATED",
            request=request,
            effective_date=timestamp[:10],
            timestamp=timestamp,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            metadata={
                "adjustment_id": adjustment_id,
                "worker_id": request.worker_id,
                "apply_to_run_id": request.apply_to_run_id,
                "validation_status": "not_run",
            },
        )
        self._mark_workflow_freshness(operation_id, timestamp, "payroll_adjustment_created", ["payroll_adjustments"])
        return PayrollAdjustmentResult(
            operation_id=operation_id,
            status="completed",
            warnings=preview.warnings,
            affected_entities=preview.affected_entities,
            before_refs=preview.before_refs,
            after_refs=preview.after_refs,
            audit_ref=audit_ref,
            metadata={
                "operation_type": "payroll_adjustment_created",
                "can_commit": False,
                "blocking_errors": [],
                "adjustment_id": adjustment_id,
                "created_adjustment": row,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": "PAYROLL_ADJUSTMENT_CREATED",
                "validation_status": "not_run",
            },
        )

    def find_payroll_run(self, payroll_run_id: str) -> dict[str, str] | None:
        for row in self._payroll_run_rows():
            if row.get("payroll_run_id") == payroll_run_id:
                return row
        return None

    def _payroll_run_rows(self) -> list[dict[str, str]]:
        statements = self.repository.read_rows("adp_pay_statements")
        statements_by_run: dict[str, list[dict[str, str]]] = {}
        for row in statements:
            statements_by_run.setdefault(row.get("payroll_run_id", ""), []).append(row)

        rows: list[dict[str, str]] = []
        for run in self.repository.read_rows("adp_payroll_runs"):
            run_id = run.get("payroll_run_id", "")
            run_statements = statements_by_run.get(run_id, [])
            rows.append(
                {
                    "payroll_run_id": run_id,
                    "payroll_group": run.get("pay_group", ""),
                    "pay_period_start": run.get("period_start_date", ""),
                    "pay_period_end": run.get("period_end_date", ""),
                    "pay_date": run.get("check_date", ""),
                    "include_salaried": "true",
                    "include_hourly": "true",
                    "off_cycle_run": "true" if self._status_key(run.get("run_type")) != "regular" else "false",
                    "notes": "",
                    "status": self._canonical_run_status(run.get("run_status")) or run.get("run_status", ""),
                    "run_status": self._canonical_run_status(run.get("run_status")) or run.get("run_status", ""),
                    "run_type": run.get("run_type", "regular"),
                    "estimated_employee_count": str(len({row.get("worker_id", "") for row in run_statements if row.get("worker_id")})),
                    "estimated_gross_pay": self._money(sum(self._float_value(row.get("gross_pay")) for row in run_statements)),
                    "estimated_deduction_amount": self._money(sum(self._float_value(row.get("deduction_amount")) for row in run_statements)),
                    "estimated_tax_amount": self._money(sum(self._float_value(row.get("tax_amount")) for row in run_statements)),
                    "estimated_net_pay": self._money(sum(self._float_value(row.get("net_pay")) for row in run_statements)),
                    "source_kind": "generated",
                    "record_status": run.get("record_status", "active"),
                    "updated_at": run.get("updated_at", ""),
                    "generated_at": run.get("generated_at", ""),
                }
            )

        latest_events: dict[str, dict[str, str]] = {}
        for event in self.repository.read_rows("payroll_run_workflow_events"):
            run_id = event.get("payroll_run_id", "")
            if run_id:
                latest_events[run_id] = event
        for event in latest_events.values():
            rows.append(self._event_to_run_state(event))
        rows.sort(
            key=lambda row: (
                row.get("pay_period_end", ""),
                row.get("pay_date", ""),
                row.get("updated_at", "") or row.get("event_timestamp", ""),
            ),
            reverse=True,
        )
        return rows

    def _commit_run_action(
        self,
        payroll_run_id: str,
        request: PayrollRunActionRequest,
        *,
        target_status: str,
        event_type: str,
        event_status: str,
        operation_type: str,
        audit_event_type: str,
        allowed_errors: list[str],
        warnings: list[str],
        update_fields: dict[str, str] | None = None,
        notes: str | None = None,
        message: str = "",
    ) -> PayrollRunResult:
        run = self.find_payroll_run(payroll_run_id)
        event_id = self.repository.generate_next_payroll_run_event_id()
        run_ref = AffectedEntityRef("payroll_run", payroll_run_id, "payroll_run_workflow_events")
        event_ref = AffectedEntityRef("payroll_run_event", event_id, "payroll_run_workflow_events")
        affected = (run_ref, event_ref)
        operation_id = f"{operation_type}_{payroll_run_id}_{self._compact_timestamp()}"
        if allowed_errors:
            return PayrollRunResult(
                operation_id=operation_id,
                status="blocked",
                warnings=tuple(warnings),
                affected_entities=affected,
                before_refs=(run_ref,),
                after_refs=affected,
                metadata={
                    "operation_type": operation_type,
                    "can_commit": False,
                    "blocking_errors": allowed_errors,
                    "payroll_run_id": payroll_run_id,
                    "event_id": event_id,
                    "current_run": run,
                    "validation_status": "not_run",
                },
            )
        timestamp = self._now_utc_iso()
        updated_run = {
            **(run or {}),
            **(update_fields or {}),
            "status": target_status,
            "run_status": target_status,
        }
        event = self._append_run_event(
            updated_run,
            event_id=event_id,
            event_type=event_type,
            event_status=event_status,
            operation_id=operation_id,
            timestamp=timestamp,
            notes=notes if notes is not None else request.notes,
        )
        audit_ref, audit_path = self._append_audit(
            operation_id=operation_id,
            operation_type=operation_type,
            audit_event_type=audit_event_type,
            request=request,
            effective_date=updated_run.get("pay_date"),
            timestamp=timestamp,
            affected_entities=affected,
            before_refs=(run_ref,),
            after_refs=affected,
            metadata={"payroll_run_id": payroll_run_id, "event_id": event_id, "validation_status": "not_run"},
        )
        self._mark_workflow_freshness(operation_id, timestamp, operation_type, ["payroll_run_workflow_events"])
        return PayrollRunResult(
            operation_id=operation_id,
            status="completed",
            warnings=tuple(warnings),
            affected_entities=affected,
            before_refs=(run_ref,),
            after_refs=affected,
            audit_ref=audit_ref,
            metadata={
                "operation_type": operation_type,
                "can_commit": False,
                "blocking_errors": [],
                "payroll_run_id": payroll_run_id,
                "event_id": event_id,
                "updated_run": self._event_to_run_state(event),
                "created_event": event,
                "audit_metadata_path": str(audit_path),
                "audit_event_type": audit_event_type,
                "validation_status": "not_run",
                "message": message,
            },
        )

    def _payroll_run_errors(self, request: PayrollRunRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        if not request.payroll_group.strip():
            errors.append("payroll_group is required.")
        start = self._parse_iso_date(request.pay_period_start)
        end = self._parse_iso_date(request.pay_period_end)
        pay_date = self._parse_iso_date(request.pay_date)
        if start is None:
            errors.append("pay_period_start must be an ISO date.")
        if end is None:
            errors.append("pay_period_end must be an ISO date.")
        if start and end and end <= start:
            errors.append("pay_period_end must be after pay_period_start.")
        if pay_date is None:
            errors.append("pay_date must be an ISO date.")
        if pay_date and end and pay_date < end:
            errors.append("pay_date must be on or after pay_period_end.")
        if not request.include_salaried and not request.include_hourly:
            errors.append("at least one of include_salaried or include_hourly must be true.")
        if self._canonical_run_status(request.status) is None:
            errors.append("status must be Draft, Calculated, Pending Approval, Approved, Processed, Rejected, or Voided.")
        duplicate = self.repository.find_duplicate_payroll_run(
            payroll_group=request.payroll_group,
            pay_period_start=request.pay_period_start,
            pay_period_end=request.pay_period_end,
        )
        if duplicate is not None:
            errors.append("duplicate non-voided payroll run exists for payroll_group and pay period.")
        if request.off_cycle_run:
            warnings.append("Off-cycle payroll run requested; no real bank or ACH processing will occur.")
        return errors, warnings

    def _transition_errors(self, run: dict[str, str] | None, *, allowed_from: set[str]) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        if not run:
            return ["payroll_run_id was not found."], warnings
        if run.get("source_kind") == "generated":
            errors.append("generated historical payroll runs are read-only; create a workflow payroll run before mutating status.")
        status = self._status_key(run.get("run_status") or run.get("status"))
        if status not in allowed_from:
            errors.append(f"payroll run status {run.get('run_status') or run.get('status') or 'blank'} is not eligible for this action.")
        return errors, warnings

    def _adjustment_errors(self, request: PayrollAdjustmentRequest) -> tuple[list[str], list[str], dict[str, Any]]:
        errors: list[str] = []
        warnings: list[str] = []
        worker = self.repository.find_worker(request.worker_id)
        run = self.find_payroll_run(request.apply_to_run_id) if request.apply_to_run_id.strip() else None
        if worker is None:
            errors.append(f"worker_id {request.worker_id} was not found.")
        elif self._status_key(worker.get("current_status")) != "active":
            errors.append("worker must be active.")
        if not request.adjustment_type.strip():
            errors.append("adjustment_type is required.")
        amount = self._parse_money(request.amount)
        if amount is None:
            errors.append("amount must be numeric.")
        elif amount == 0:
            errors.append("amount must not be 0.")
        elif amount < 0 and self._status_key(request.adjustment_type) not in self.NEGATIVE_ADJUSTMENT_TYPES:
            errors.append("negative amount is only allowed for Correction, Deduction Correction, Tax Correction, or Reversal adjustments.")
        if self._canonical_tax_treatment(request.tax_treatment) is None:
            errors.append("tax_treatment must be Taxable, Pre-Tax, Post-Tax, or Non-Taxable.")
        if request.apply_to_run_id.strip() and run is None:
            errors.append(f"apply_to_run_id {request.apply_to_run_id} was not found.")
        if not request.justification.strip():
            errors.append("justification is required.")
        if self._canonical_adjustment_status(request.status) is None:
            errors.append("status must be Draft, Pending Approval, Approved, Rejected, or Voided.")
        if amount is not None and abs(amount) > 5000:
            warnings.append("Adjustment amount exceeds 5000; approval should be recorded before payroll processing.")
        if amount is not None and abs(amount) > 25000:
            warnings.append("Adjustment amount exceeds 25000; finance approval should be recorded before payroll processing.")
        return errors, warnings, {"worker": worker, "payroll_run": run}

    def _calculate_totals(self, run: dict[str, str]) -> dict[str, str]:
        eligible_worker_ids = {
            row.get("worker_id", "")
            for row in self.repository.read_rows("adp_workers")
            if row.get("worker_id") and self._status_key(row.get("current_status")) == "active" and self._worker_included(row, run)
        }
        statements = self.repository.read_rows("adp_pay_statements")
        latest_by_worker: dict[str, dict[str, str]] = {}
        for row in statements:
            worker_id = row.get("worker_id", "")
            if worker_id not in eligible_worker_ids:
                continue
            existing = latest_by_worker.get(worker_id)
            if existing is None or (row.get("check_date", "") > existing.get("check_date", "")):
                latest_by_worker[worker_id] = row
        adjustments = [
            row
            for row in self.repository.read_rows("payroll_adjustments")
            if row.get("apply_to_run_id") == run.get("payroll_run_id")
            and self._status_key(row.get("status")) not in {"rejected", "voided"}
        ]
        adjustment_total = sum(self._float_value(row.get("amount")) for row in adjustments)
        gross = sum(self._float_value(row.get("gross_pay")) for row in latest_by_worker.values()) + adjustment_total
        deductions = sum(self._float_value(row.get("deduction_amount")) for row in latest_by_worker.values())
        taxes = sum(self._float_value(row.get("tax_amount")) for row in latest_by_worker.values())
        net = sum(self._float_value(row.get("net_pay")) for row in latest_by_worker.values()) + adjustment_total
        return {
            "estimated_employee_count": str(len(eligible_worker_ids or latest_by_worker.keys())),
            "estimated_gross_pay": self._money(gross),
            "estimated_deduction_amount": self._money(deductions),
            "estimated_tax_amount": self._money(taxes),
            "estimated_net_pay": self._money(net),
            "pending_adjustment_count": str(len(adjustments)),
            "payroll_calculation_basis": "latest_generated_pay_statement_per_active_worker",
        }

    def _worker_included(self, worker: dict[str, str], run: dict[str, str]) -> bool:
        employee_type = self._status_key(worker.get("employee_type"))
        worker_type = self._status_key(worker.get("worker_type"))
        hourly = "hourly" in employee_type or "hourly" in worker_type or worker_type == "contingent"
        if hourly:
            return self._bool_value(run.get("include_hourly"))
        return self._bool_value(run.get("include_salaried"))

    def _proposed_payroll_run(self, request: PayrollRunRequest, payroll_run_id: str) -> dict[str, str]:
        status = self._canonical_run_status(request.status) or request.status.strip()
        return {
            "payroll_run_id": payroll_run_id,
            "payroll_group": request.payroll_group.strip(),
            "pay_period_start": request.pay_period_start.strip(),
            "pay_period_end": request.pay_period_end.strip(),
            "pay_date": request.pay_date.strip(),
            "include_salaried": "true" if request.include_salaried else "false",
            "include_hourly": "true" if request.include_hourly else "false",
            "off_cycle_run": "true" if request.off_cycle_run else "false",
            "notes": request.notes.strip(),
            "status": status,
            "run_status": status,
            "estimated_employee_count": "0",
            "estimated_gross_pay": "0.00",
            "estimated_deduction_amount": "0.00",
            "estimated_tax_amount": "0.00",
            "estimated_net_pay": "0.00",
            "pending_adjustment_count": "0",
            "payroll_calculation_basis": "not_calculated",
            "source_kind": "workflow",
        }

    def _proposed_adjustment(self, request: PayrollAdjustmentRequest, adjustment_id: str) -> dict[str, str]:
        return {
            "adjustment_id": adjustment_id,
            "worker_id": request.worker_id.strip(),
            "adjustment_type": request.adjustment_type.strip(),
            "amount": self._money(self._parse_money(request.amount) or 0),
            "tax_treatment": self._canonical_tax_treatment(request.tax_treatment) or request.tax_treatment.strip(),
            "apply_to_run_id": request.apply_to_run_id.strip(),
            "justification": request.justification.strip(),
            "status": self._canonical_adjustment_status(request.status) or request.status.strip(),
        }

    def _append_run_event(
        self,
        run: dict[str, str],
        *,
        event_id: str,
        event_type: str,
        event_status: str,
        operation_id: str,
        timestamp: str,
        notes: str,
    ) -> dict[str, str]:
        row = {
            "event_id": event_id,
            "payroll_run_id": run.get("payroll_run_id", ""),
            "event_type": event_type,
            "event_status": event_status,
            "event_timestamp": timestamp,
            "payroll_group": run.get("payroll_group", ""),
            "pay_period_start": run.get("pay_period_start", ""),
            "pay_period_end": run.get("pay_period_end", ""),
            "pay_date": run.get("pay_date", ""),
            "include_salaried": "true" if self._bool_value(run.get("include_salaried")) else "false",
            "include_hourly": "true" if self._bool_value(run.get("include_hourly")) else "false",
            "off_cycle_run": "true" if self._bool_value(run.get("off_cycle_run")) else "false",
            "run_status": run.get("run_status") or run.get("status", ""),
            "status": run.get("run_status") or run.get("status", ""),
            "estimated_employee_count": str(run.get("estimated_employee_count", "0")),
            "estimated_gross_pay": self._money(self._float_value(run.get("estimated_gross_pay"))),
            "estimated_deduction_amount": self._money(self._float_value(run.get("estimated_deduction_amount"))),
            "estimated_tax_amount": self._money(self._float_value(run.get("estimated_tax_amount"))),
            "estimated_net_pay": self._money(self._float_value(run.get("estimated_net_pay"))),
            "pending_adjustment_count": str(run.get("pending_adjustment_count", "0")),
            "payroll_calculation_basis": run.get("payroll_calculation_basis", "not_calculated"),
            "notes": notes.strip(),
            "source_kind": "workflow",
        }
        row = self._with_source_metadata(
            row,
            source_record_id=event_id,
            operation_id=operation_id,
            timestamp=timestamp,
            record_status="active",
        )
        self.repository.append_rows("payroll_run_workflow_events", [row])
        return row

    @staticmethod
    def _event_to_run_state(event: dict[str, str]) -> dict[str, str]:
        return {
            "payroll_run_id": event.get("payroll_run_id", ""),
            "payroll_group": event.get("payroll_group", ""),
            "pay_period_start": event.get("pay_period_start", ""),
            "pay_period_end": event.get("pay_period_end", ""),
            "pay_date": event.get("pay_date", ""),
            "include_salaried": event.get("include_salaried", "false"),
            "include_hourly": event.get("include_hourly", "false"),
            "off_cycle_run": event.get("off_cycle_run", "false"),
            "notes": event.get("notes", ""),
            "status": event.get("run_status") or event.get("status", ""),
            "run_status": event.get("run_status") or event.get("status", ""),
            "estimated_employee_count": event.get("estimated_employee_count", "0"),
            "estimated_gross_pay": event.get("estimated_gross_pay", "0.00"),
            "estimated_deduction_amount": event.get("estimated_deduction_amount", "0.00"),
            "estimated_tax_amount": event.get("estimated_tax_amount", "0.00"),
            "estimated_net_pay": event.get("estimated_net_pay", "0.00"),
            "pending_adjustment_count": event.get("pending_adjustment_count", "0"),
            "payroll_calculation_basis": event.get("payroll_calculation_basis", ""),
            "latest_event_id": event.get("event_id", ""),
            "latest_event_type": event.get("event_type", ""),
            "latest_event_status": event.get("event_status", ""),
            "event_timestamp": event.get("event_timestamp", ""),
            "source_kind": "workflow",
            "record_status": event.get("record_status", "active"),
            "updated_at": event.get("updated_at", ""),
            "generated_at": event.get("generated_at", ""),
        }

    def _append_audit(
        self,
        *,
        operation_id: str,
        operation_type: str,
        audit_event_type: str,
        request: Any,
        effective_date: str | None,
        timestamp: str,
        metadata: dict[str, Any],
        affected_entities: tuple[AffectedEntityRef, ...] = (),
        before_refs: tuple[AffectedEntityRef, ...] = (),
        after_refs: tuple[AffectedEntityRef, ...] = (),
    ) -> tuple[AffectedEntityRef, Any]:
        audit_ref = AffectedEntityRef("workforce_operation", operation_id, "workforce_operations", domain="metadata")
        audit = WorkforceOperationAudit(
            operation_id=operation_id,
            operation_type=operation_type,
            status="completed",
            trigger=getattr(request, "trigger", "human_admin"),
            source=getattr(request, "source", "api"),
            occurred_at=timestamp,
            effective_date=effective_date,
            actor_label=getattr(request, "actor_label", None),
            request_id=getattr(request, "request_id", None),
            affected_entities=affected_entities,
            before_refs=before_refs,
            after_refs=after_refs,
            metadata={"audit_event_type": audit_event_type, **metadata},
        )
        return audit_ref, self.repository.append_workforce_operation_audit(audit)

    def _mark_workflow_freshness(self, operation_id: str, timestamp: str, operation_type: str, table_names: list[str]) -> None:
        inventory = [
            {
                "source_system": "adp_like",
                "domain": "adp",
                "table_name": table_name,
                "row_count": len(self.repository.read_rows(table_name)),
            }
            for table_name in table_names
        ]
        payload = {
            "generation_run_id": operation_id,
            "generation_mode": "workflow",
            "status": "completed",
            "generated_at": timestamp,
            "source_systems": ["adp_like"],
            "tables_written": inventory,
            "row_counts": {row["table_name"]: row["row_count"] for row in inventory},
            "data_root": str(self.repository.data_root),
            "workflow": {"operation_type": operation_type, "operation_id": operation_id, "validation_status": "not_run"},
        }
        for file_name in ["generation_status.json", "source_freshness.json"]:
            current = self.repository.read_metadata(file_name)
            current.update(payload)
            self.repository.write_metadata(file_name, current)

    @staticmethod
    def _with_source_metadata(
        row: dict[str, str],
        *,
        source_record_id: str,
        operation_id: str,
        timestamp: str,
        record_status: str,
    ) -> dict[str, str]:
        enriched = dict(row)
        enriched.setdefault("source_system", "adp_like")
        enriched.setdefault("source_record_id", source_record_id)
        enriched.setdefault("created_at", timestamp)
        enriched.setdefault("updated_at", timestamp)
        enriched.setdefault("source_created_at", timestamp)
        enriched.setdefault("source_updated_at", timestamp)
        enriched.setdefault("extracted_at", timestamp)
        enriched.setdefault("ingestion_batch_id", operation_id)
        enriched.setdefault("extraction_batch_id", operation_id)
        enriched.setdefault("generated_at", timestamp)
        enriched.setdefault("record_status", record_status)
        return enriched

    @staticmethod
    def _optional_ref(
        row: dict[str, Any] | None,
        entity_type: str,
        id_field: str,
        table_name: str,
    ) -> AffectedEntityRef | None:
        if not row or not row.get(id_field):
            return None
        return AffectedEntityRef(entity_type, str(row[id_field]), table_name)

    @staticmethod
    def _parse_iso_date(value: str | None) -> date | None:
        text = str(value or "").strip()
        if not text:
            return None
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None

    @staticmethod
    def _parse_money(value: Any) -> float | None:
        try:
            if value is None or value == "":
                return None
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _float_value(value: Any) -> float:
        try:
            if value is None or value == "":
                return 0.0
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _int_value(value: Any) -> int:
        try:
            if value is None or value == "":
                return 0
            return int(float(value))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _money(value: float) -> str:
        return f"{value:.2f}"

    @staticmethod
    def _bool_value(value: Any) -> bool:
        return str(value).strip().lower() in {"true", "1", "yes", "y"}

    @staticmethod
    def _status_key(value: str | None) -> str:
        return str(value or "").replace("_", " ").strip().lower()

    @classmethod
    def _canonical_run_status(cls, value: str | None) -> str | None:
        return cls.RUN_STATUSES.get(cls._status_key(value))

    @classmethod
    def _canonical_tax_treatment(cls, value: str | None) -> str | None:
        return cls.TAX_TREATMENTS.get(cls._status_key(value))

    @classmethod
    def _canonical_adjustment_status(cls, value: str | None) -> str | None:
        return cls.ADJUSTMENT_STATUSES.get(cls._status_key(value))

    @staticmethod
    def _now_utc_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    @classmethod
    def _compact_timestamp(cls, timestamp: str | None = None) -> str:
        value = timestamp or cls._now_utc_iso()
        return value.replace("-", "").replace(":", "").replace("T", "").replace("Z", "")
