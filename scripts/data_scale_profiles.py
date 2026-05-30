"""Data scale profile definitions for HR workforce simulator generation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DataScaleProfile:
    name: str
    scale: int
    start_date: date
    end_date: date
    expected_rows: str
    runtime_estimate: str
    storage_estimate: str
    export_estimate: str
    azure_suitability: str
    snowflake_suitability: str
    powerbi_suitability: str
    notes: str


DATA_SCALE_PROFILES: dict[str, DataScaleProfile] = {
    "demo": DataScaleProfile(
        "demo",
        1,
        date(2026, 1, 1),
        date(2026, 5, 29),
        "~3K-8K ADP/Adaptive rows",
        "<1 minute locally",
        "<25 MB CSV",
        "<25 MB per full export",
        "Safe for Azure App Service local CSV.",
        "Good connector and schema smoke profile.",
        "Good for layout and KPI demonstrations.",
        "Default hosted demo profile.",
    ),
    "small": DataScaleProfile(
        "small",
        3,
        date(2025, 7, 1),
        date(2026, 5, 29),
        "~10K-25K ADP/Adaptive rows after incremental enrichment",
        "1-3 minutes locally",
        "<100 MB CSV",
        "<100 MB per full export",
        "Feasible for App Service local CSV when monitored.",
        "Useful for freshness, incremental, and conformed-dimension tests.",
        "Useful for workforce trends and plan-vs-actual demos.",
        "Recommended first larger Azure seed after demo validation.",
    ),
    "medium": DataScaleProfile(
        "medium",
        20,
        date(2024, 1, 1),
        date(2026, 5, 29),
        "~100K-300K rows depending on incremental cycles",
        "Several minutes locally",
        "Hundreds of MB possible",
        "Hundreds of MB possible",
        "Use cautiously on App Service; prefer external export storage.",
        "Good for dbt/Snowflake rehearsal and freshness monitoring.",
        "Good after marts aggregate detailed time/payroll lines.",
        "Dry-run locally before Azure.",
    ),
    "large": DataScaleProfile(
        "large",
        100,
        date(2021, 1, 1),
        date(2026, 5, 29),
        "Target path toward 500K+ timecards and 1M+ payroll lines",
        "Long local batch",
        "GB-class generated/export data possible",
        "GB-class full exports possible",
        "Not recommended for App Service local CSV.",
        "Good for ingestion performance and EDW partitioning demos.",
        "Use via aggregated Snowflake marts.",
        "Requires external storage/database planning.",
    ),
    "enterprise": DataScaleProfile(
        "enterprise",
        500,
        date(2019, 1, 1),
        date(2026, 5, 29),
        "Target: 5K workers, 500K+ timecards, 1M+ payroll lines, 250K+ forecast lines",
        "Long-running controlled batch",
        "Multi-GB generated/export data",
        "Multi-GB full exports",
        "Requires PostgreSQL/object storage; do not run on App Service local disk.",
        "Enterprise-scale ingestion and workforce EDW rehearsal.",
        "Use only through modeled/aggregated marts.",
        "Planning profile until storage and cost controls are approved.",
    ),
}


def resolve_profile(
    profile: str,
    *,
    scale_override: int | None = None,
    start_date_override: str | None = None,
    end_date_override: str | None = None,
) -> DataScaleProfile:
    key = profile.lower().strip()
    if key not in DATA_SCALE_PROFILES:
        valid = ", ".join(sorted(DATA_SCALE_PROFILES))
        raise ValueError(f"Unknown data scale profile {profile!r}. Valid profiles: {valid}.")
    base = DATA_SCALE_PROFILES[key]
    return DataScaleProfile(
        base.name,
        scale_override or base.scale,
        date.fromisoformat(start_date_override) if start_date_override else base.start_date,
        date.fromisoformat(end_date_override) if end_date_override else base.end_date,
        base.expected_rows,
        base.runtime_estimate,
        base.storage_estimate,
        base.export_estimate,
        base.azure_suitability,
        base.snowflake_suitability,
        base.powerbi_suitability,
        base.notes,
    )


def profile_as_dict(profile: DataScaleProfile) -> dict[str, str | int]:
    return {
        "profile": profile.name,
        "scale": profile.scale,
        "start_date": profile.start_date.isoformat(),
        "end_date": profile.end_date.isoformat(),
        "expected_rows": profile.expected_rows,
        "runtime_estimate": profile.runtime_estimate,
        "storage_estimate": profile.storage_estimate,
        "export_estimate": profile.export_estimate,
        "azure_suitability": profile.azure_suitability,
        "snowflake_suitability": profile.snowflake_suitability,
        "powerbi_suitability": profile.powerbi_suitability,
        "notes": profile.notes,
    }
