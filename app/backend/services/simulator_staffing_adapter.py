"""Adapter for mapping simulator hiring events into staffing workflow requests."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Mapping, Sequence

from .models import OperationContext, PositionStaffingRequest


@dataclass(frozen=True)
class SimulatorStaffingInput:
    """Source data selected by the incremental simulator for a new-hire event."""

    selected_position: Mapping[str, Any]
    generated_worker_name: str | Sequence[str]
    effective_date: date | datetime | str
    batch_id: str
    cycle: int
    seed: int
    site_by_id: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    step: int | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


class SimulatorStaffingAdapter:
    """Build shared staffing workflow requests from simulator hiring selections."""

    source = "incremental_mutations"
    trigger = "automation"
    actor_label = "incremental_simulator"
    employee_type = "regular_full_time"
    worker_type = "employee"

    def to_position_staffing_request(self, staffing_input: SimulatorStaffingInput) -> PositionStaffingRequest:
        position = staffing_input.selected_position
        position_id = str(position.get("position_id", "")).strip()
        if not position_id:
            raise ValueError("selected_position.position_id is required")

        site_id = str(position.get("site_id", "")).strip()
        site = staffing_input.site_by_id.get(site_id, {})
        home_country = str(position.get("home_country") or site.get("country") or "").strip()
        metadata = self._metadata(staffing_input, position_id=position_id, site_id=site_id, home_country=home_country)

        return PositionStaffingRequest(
            position_id=position_id,
            worker_display_name=self._worker_display_name(staffing_input.generated_worker_name),
            employee_type=self.employee_type,
            worker_type=self.worker_type,
            home_country=home_country,
            effective_date=self._iso_date(staffing_input.effective_date),
            trigger=self.trigger,
            source=self.source,
            request_id=staffing_input.batch_id,
            actor_label=self.actor_label,
            metadata=metadata,
        )

    def to_operation_context(self, staffing_input: SimulatorStaffingInput) -> OperationContext:
        """Return the operation context implied by the mapped staffing request."""

        return self.to_position_staffing_request(staffing_input).operation_context()

    def _metadata(
        self,
        staffing_input: SimulatorStaffingInput,
        *,
        position_id: str,
        site_id: str,
        home_country: str,
    ) -> dict[str, Any]:
        position = staffing_input.selected_position
        metadata = {
            "batch_id": staffing_input.batch_id,
            "cycle": staffing_input.cycle,
            "seed": staffing_input.seed,
            "step": staffing_input.step,
            "position_id": position_id,
            "site_id": site_id,
            "department_id": str(position.get("department_id", "")).strip(),
            "job_profile_id": str(position.get("job_profile_id", "")).strip(),
            "home_country_source": "position" if str(position.get("home_country", "")).strip() else "site_lookup",
            "home_country": home_country,
        }
        metadata.update(dict(staffing_input.metadata))
        return metadata

    @staticmethod
    def _worker_display_name(value: str | Sequence[str]) -> str:
        if isinstance(value, str):
            return value.strip()
        parts = [str(part).strip() for part in value if str(part).strip()]
        return " ".join(parts)

    @staticmethod
    def _iso_date(value: date | datetime | str) -> str:
        if isinstance(value, datetime):
            return value.date().isoformat()
        if isinstance(value, date):
            return value.isoformat()
        return str(value).strip()
