"""Deterministic ADP-like and Adaptive-like data generation."""

from __future__ import annotations

import argparse
import random
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

try:
    from .data_scale_profiles import profile_as_dict, resolve_profile
    from .historical_date_semantics import apply_historical_date_semantics
    from .simulator_common import (
        ADAPTIVE_TABLES,
        ADP_TABLES,
        BASE_EXTRACTED_AT,
        DEFAULT_BATCH_ID,
        add_source_metadata,
        append_run_history,
        adaptive_root,
        csv_path,
        data_root,
        ensure_data_roots,
        metadata_root,
        now_utc_iso,
        read_table,
        table_inventory,
        write_csv,
        write_generation_status,
        write_json,
    )
except ImportError:  # pragma: no cover - supports direct script execution.
    from data_scale_profiles import profile_as_dict, resolve_profile
    from historical_date_semantics import apply_historical_date_semantics
    from simulator_common import (
        ADAPTIVE_TABLES,
        ADP_TABLES,
        BASE_EXTRACTED_AT,
        DEFAULT_BATCH_ID,
        add_source_metadata,
        append_run_history,
        adaptive_root,
        csv_path,
        data_root,
        ensure_data_roots,
        metadata_root,
        now_utc_iso,
        read_table,
        table_inventory,
        write_csv,
        write_generation_status,
        write_json,
    )


FIRST_NAMES = [
    "Avery",
    "Jordan",
    "Morgan",
    "Taylor",
    "Casey",
    "Riley",
    "Cameron",
    "Quinn",
    "Reese",
    "Parker",
    "Alex",
    "Jamie",
    "Sam",
    "Drew",
    "Robin",
    "Kendall",
    "Maya",
    "Noah",
    "Priya",
    "Elena",
    "Marcus",
    "Lena",
    "Owen",
    "Nina",
    "Theo",
    "Iris",
    "Mateo",
    "Amara",
    "Felix",
    "Mila",
]

LAST_NAMES = [
    "Morgan",
    "Patel",
    "Chen",
    "Rivera",
    "Nguyen",
    "Johnson",
    "Schmidt",
    "Wilson",
    "Garcia",
    "Khan",
    "Bennett",
    "Turner",
    "Walker",
    "Foster",
    "Meyer",
    "Clarke",
    "Robinson",
    "Hughes",
    "Singh",
    "Morris",
    "Taylor",
    "Cooper",
    "Bailey",
    "Reed",
    "Murphy",
    "Gray",
]


def iso(value: date) -> str:
    return value.isoformat()


def money(value: float) -> str:
    return f"{value:.2f}"


def hours(value: float) -> str:
    return f"{value:.2f}"


def pct(value: float) -> str:
    return f"{value:.4f}"


def make_id(prefix: str, number: int, width: int = 5) -> str:
    return f"{prefix}{number:0{width}d}"


def choose_date(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randint(0, (end - start).days))


def with_meta(row: dict[str, Any], source: str, status: str = "active") -> dict[str, Any]:
    return add_source_metadata(
        row,
        source,
        batch_id=DEFAULT_BATCH_ID,
        created_at=BASE_EXTRACTED_AT,
        updated_at=BASE_EXTRACTED_AT,
        extracted_at=BASE_EXTRACTED_AT,
        record_status=status,
    )


def _range_timestamp(value: date, hour: int = 9) -> str:
    return datetime.combine(value, datetime.min.time(), tzinfo=UTC).replace(hour=hour).isoformat().replace("+00:00", "Z")


def _apply_historical_metadata(root: Path, start_date: date, end_date: date, seed: int, batch_id: str) -> None:
    if end_date < start_date:
        raise ValueError("--end-date must be on or after --start-date.")
    total_days = max((end_date - start_date).days, 1)
    for domain, tables in [("adp", ADP_TABLES), ("workday_adaptive", ADAPTIVE_TABLES)]:
        for table_name in tables:
            rows = read_table(domain, table_name, root)
            if not rows:
                continue
            table_bias = seed + sum(ord(ch) for ch in table_name)
            for idx, row in enumerate(rows):
                created_offset = min(total_days, int(((idx + table_bias) % len(rows)) / max(len(rows) - 1, 1) * total_days))
                created_date = start_date + timedelta(days=created_offset)
                updated_lag = min(total_days - created_offset, (idx + table_bias) % 60)
                updated_date = min(end_date, created_date + timedelta(days=updated_lag))
                created_at = _range_timestamp(created_date, hour=7 + (idx % 5))
                updated_at = _range_timestamp(updated_date, hour=12 + (idx % 6))
                row["created_at"] = created_at
                row["updated_at"] = updated_at
                row["source_created_at"] = created_at
                row["source_updated_at"] = updated_at
                row["extracted_at"] = _range_timestamp(end_date, hour=18)
                row["generated_at"] = row["extracted_at"]
                row["ingestion_batch_id"] = batch_id
                row["extraction_batch_id"] = batch_id
            write_csv(csv_path(domain, table_name, root), rows)


def _base_companies() -> list[dict[str, Any]]:
    companies = [
        ("CMP-US", "Evergen Regenerative Medicine US", "United States", "USD"),
        ("CMP-DE", "Evergen Regenerative Medicine Germany", "Germany", "EUR"),
        ("CMP-UK", "Evergen Regenerative Medicine UK", "United Kingdom", "GBP"),
        ("CMP-NZ", "Evergen Regenerative Medicine NZ", "New Zealand", "NZD"),
    ]
    return [
        with_meta(
            {
                "company_id": company_id,
                "company_code": company_id.replace("CMP-", "EGN-"),
                "company_name": name,
                "country": country,
                "currency": currency,
                "is_active": "true",
            },
            "adp_like",
        )
        for company_id, name, country, currency in companies
    ]


def _base_sites() -> list[dict[str, Any]]:
    site_rows = [
        ("SITE-ALACHUA", "CMP-US", "Alachua", "Florida", "United States", "America/New_York", "USD", "manufacturing"),
        ("SITE-WLAF", "CMP-US", "West Lafayette", "Indiana", "United States", "America/Indiana/Indianapolis", "USD", "manufacturing_quality"),
        ("SITE-EP", "CMP-US", "Eden Prairie", "Minnesota", "United States", "America/Chicago", "USD", "shared_services"),
        ("SITE-GLENCOE", "CMP-US", "Glencoe", "Minnesota", "United States", "America/Chicago", "USD", "operations_support"),
        ("SITE-NEUNK", "CMP-DE", "Neunkirchen", "Saarland", "Germany", "Europe/Berlin", "EUR", "manufacturing"),
        ("SITE-GLASGOW", "CMP-UK", "Glasgow", "Scotland", "United Kingdom", "Europe/London", "GBP", "clinical_regulatory"),
        ("SITE-MARTON", "CMP-NZ", "Marton", "Manawatu-Wanganui", "New Zealand", "Pacific/Auckland", "NZD", "production_support"),
    ]
    return [
        with_meta(
            {
                "site_id": site_id,
                "company_id": company_id,
                "site_name": site_name,
                "city": city,
                "region": region,
                "country": country,
                "timezone": timezone,
                "currency": currency,
                "site_type": site_type,
                "manufacturing_flag": "true" if "manufacturing" in site_type or "production" in site_type else "false",
                "is_active": "true",
            },
            "adp_like",
        )
        for site_id, company_id, city, region, country, timezone, currency, site_type in site_rows
        for site_name in [city]
    ]


def _job_families() -> list[dict[str, Any]]:
    families = [
        ("JF-MFG", "Manufacturing", "Controlled production and clean-room manufacturing"),
        ("JF-QUAL", "Quality", "Quality assurance and quality systems"),
        ("JF-LAB", "Laboratory", "QC lab analysis and scientific support"),
        ("JF-SUPPLY", "Supply Chain", "Warehouse, planning, procurement, and logistics"),
        ("JF-FIN", "Finance", "Finance, accounting, and FP&A"),
        ("JF-OPS", "Operations Leadership", "Site and operations management"),
        ("JF-REG", "Regulatory Compliance", "Regulatory, compliance, and audit readiness"),
        ("JF-CLIN", "Clinical Operations Support", "Donor and clinical operations support"),
        ("JF-HR", "Human Resources", "People operations and HR support"),
    ]
    return [
        with_meta(
            {
                "job_family_id": family_id,
                "job_family_name": name,
                "description": description,
                "is_controlled_role_family": "true" if family_id in {"JF-MFG", "JF-QUAL", "JF-LAB", "JF-REG"} else "false",
            },
            "adp_like",
        )
        for family_id, name, description in families
    ]


def _job_profiles() -> list[dict[str, Any]]:
    profiles = [
        ("JP-MFG-OP1", "Manufacturing Operator I", "JF-MFG", "L1", "hourly", 23, 31, "true"),
        ("JP-MFG-OP2", "Manufacturing Operator II", "JF-MFG", "L2", "hourly", 28, 38, "true"),
        ("JP-MFG-TECH", "Manufacturing Technician", "JF-MFG", "L2", "hourly", 30, 42, "true"),
        ("JP-MFG-SUP", "Manufacturing Supervisor", "JF-MFG", "L4", "salary", 78000, 104000, "true"),
        ("JP-QUAL-TECH", "Quality Technician", "JF-QUAL", "L2", "hourly", 27, 39, "true"),
        ("JP-QA-SPEC", "QA Specialist", "JF-QUAL", "L3", "salary", 72000, 98000, "true"),
        ("JP-QUAL-MGR", "Quality Manager", "JF-QUAL", "L5", "salary", 108000, 142000, "true"),
        ("JP-LAB-ANL", "QC Lab Analyst", "JF-LAB", "L3", "hourly", 32, 46, "true"),
        ("JP-LAB-MGR", "Lab Manager", "JF-LAB", "L5", "salary", 105000, 138000, "true"),
        ("JP-SUP-WH", "Warehouse Associate", "JF-SUPPLY", "L1", "hourly", 22, 30, "false"),
        ("JP-SUP-COORD", "Supply Chain Coordinator", "JF-SUPPLY", "L3", "salary", 64000, 86000, "false"),
        ("JP-SUP-MGR", "Supply Chain Manager", "JF-SUPPLY", "L5", "salary", 101000, 132000, "false"),
        ("JP-FIN-ANL", "Finance Analyst", "JF-FIN", "L3", "salary", 70000, 93000, "false"),
        ("JP-FIN-MGR", "Finance Manager", "JF-FIN", "L5", "salary", 108000, 145000, "false"),
        ("JP-OPS-MGR", "Operations Manager", "JF-OPS", "L5", "salary", 116000, 156000, "true"),
        ("JP-OPS-DIR", "Site Director", "JF-OPS", "L6", "salary", 150000, 205000, "true"),
        ("JP-REG-SPEC", "Regulatory Affairs Specialist", "JF-REG", "L3", "salary", 76000, 104000, "true"),
        ("JP-REG-MGR", "Regulatory Manager", "JF-REG", "L5", "salary", 112000, 150000, "true"),
        ("JP-CLIN-COORD", "Clinical Operations Coordinator", "JF-CLIN", "L3", "salary", 65000, 89000, "false"),
        ("JP-HRBP", "HR Business Partner", "JF-HR", "L4", "salary", 88000, 118000, "false"),
        ("JP-HR-MGR", "HR Manager", "JF-HR", "L5", "salary", 105000, 136000, "false"),
        ("JP-MAINT", "Maintenance Technician", "JF-MFG", "L3", "hourly", 34, 48, "true"),
    ]
    return [
        with_meta(
            {
                "job_profile_id": profile_id,
                "job_title": title,
                "job_family_id": family_id,
                "job_level": level,
                "pay_type": pay_type,
                "rate_min": money(float(rate_min)),
                "rate_max": money(float(rate_max)),
                "exempt_status": "exempt" if pay_type == "salary" else "non_exempt",
                "controlled_role_flag": controlled,
            },
            "adp_like",
        )
        for profile_id, title, family_id, level, pay_type, rate_min, rate_max, controlled in profiles
    ]


def _departments(sites: list[dict[str, Any]]) -> list[dict[str, Any]]:
    templates = [
        ("Manufacturing Operations", "JF-MFG", "MFG"),
        ("Quality Assurance", "JF-QUAL", "QA"),
        ("QC Laboratory", "JF-LAB", "LAB"),
        ("Supply Chain", "JF-SUPPLY", "SUP"),
        ("Regulatory Compliance", "JF-REG", "REG"),
        ("Finance Planning", "JF-FIN", "FIN"),
        ("Clinical Operations Support", "JF-CLIN", "CLIN"),
        ("HR Operations", "JF-HR", "HR"),
        ("Site Operations Leadership", "JF-OPS", "OPS"),
    ]
    rows: list[dict[str, Any]] = []
    number = 1
    for site in sites:
        for name, family_id, code in templates:
            if site["site_type"] == "shared_services" and code in {"MFG", "LAB"}:
                continue
            if site["site_type"] == "clinical_regulatory" and code == "MFG":
                continue
            if site["site_type"] == "operations_support" and code in {"CLIN", "REG"}:
                continue
            department_id = make_id("DPT", number, 4)
            number += 1
            rows.append(
                with_meta(
                    {
                        "department_id": department_id,
                        "company_id": site["company_id"],
                        "site_id": site["site_id"],
                        "department_code": f"{site['site_id'].replace('SITE-', '')}-{code}",
                        "department_name": name,
                        "primary_job_family_id": family_id,
                        "cost_center": f"CC-{department_id[-4:]}",
                        "is_active": "true",
                    },
                    "adp_like",
                )
            )
    return rows


def _reference_pay_codes() -> dict[str, list[dict[str, Any]]]:
    earnings = [
        ("EARN-REG", "REG", "Regular Earnings", "hourly_or_salary", "true"),
        ("EARN-OT", "OT", "Overtime Premium", "hourly", "true"),
        ("EARN-SHIFT", "SHIFT", "Shift Differential", "hourly", "true"),
        ("EARN-BONUS", "BONUS", "Bonus", "salary", "false"),
        ("EARN-RETRO", "RETRO", "Retro Adjustment", "hourly_or_salary", "false"),
    ]
    deductions = [
        ("DED-MED", "MEDICAL", "Medical Benefit Premium"),
        ("DED-DENT", "DENTAL", "Dental Benefit Premium"),
        ("DED-RET", "RETIRE", "Retirement Contribution"),
        ("DED-VIS", "VISION", "Vision Benefit Premium"),
    ]
    taxes = [
        ("TAX-FIT", "FEDERAL", "Federal or national income tax"),
        ("TAX-SIT", "STATE", "State or regional income tax"),
        ("TAX-FICA", "FICA", "Social insurance tax"),
        ("TAX-LOCAL", "LOCAL", "Local payroll tax"),
    ]
    return {
        "adp_earnings": [
            with_meta(
                {
                    "earning_code_id": row[0],
                    "earning_code": row[1],
                    "earning_name": row[2],
                    "applies_to": row[3],
                    "is_taxable": row[4],
                },
                "adp_like",
            )
            for row in earnings
        ],
        "adp_deductions": [
            with_meta(
                {
                    "deduction_code_id": row[0],
                    "deduction_code": row[1],
                    "deduction_name": row[2],
                    "pre_tax_flag": "true" if row[1] in {"MEDICAL", "DENTAL", "VISION"} else "false",
                },
                "adp_like",
            )
            for row in deductions
        ],
        "adp_taxes": [
            with_meta(
                {
                    "tax_code_id": row[0],
                    "tax_code": row[1],
                    "tax_name": row[2],
                    "employer_tax_flag": "false",
                },
                "adp_like",
            )
            for row in taxes
        ],
    }


def _level_number(level: str) -> int:
    return int(level.replace("L", ""))


def _build_positions(
    rng: random.Random,
    departments: list[dict[str, Any]],
    profiles: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    profiles_by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    managers_by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for profile in profiles:
        profiles_by_family[profile["job_family_id"]].append(profile)
        if _level_number(profile["job_level"]) >= 4:
            managers_by_family[profile["job_family_id"]].append(profile)

    family_counts = {
        "JF-MFG": (10, 16),
        "JF-QUAL": (6, 11),
        "JF-LAB": (5, 9),
        "JF-SUPPLY": (4, 8),
        "JF-REG": (2, 5),
        "JF-FIN": (2, 5),
        "JF-CLIN": (2, 5),
        "JF-HR": (2, 4),
        "JF-OPS": (2, 4),
    }

    rows: list[dict[str, Any]] = []
    number = 1
    for department in departments:
        family_id = department["primary_job_family_id"]
        low, high = family_counts.get(family_id, (3, 6))
        position_count = rng.randint(low, high)
        manager_profiles = managers_by_family.get(family_id) or managers_by_family["JF-OPS"]
        staff_profiles = profiles_by_family[family_id]
        ordered_profiles = [rng.choice(manager_profiles)] + [rng.choice(staff_profiles) for _ in range(position_count - 1)]
        for profile in ordered_profiles:
            position_id = make_id("POS", number, 5)
            number += 1
            open_probability = 0.17 if family_id in {"JF-MFG", "JF-QUAL", "JF-LAB"} else 0.10
            status = "open" if rng.random() < open_probability and _level_number(profile["job_level"]) < 5 else "filled"
            rows.append(
                with_meta(
                    {
                        "position_id": position_id,
                        "company_id": department["company_id"],
                        "site_id": department["site_id"],
                        "department_id": department["department_id"],
                        "job_profile_id": profile["job_profile_id"],
                        "position_code": f"P-{position_id[-5:]}",
                        "position_title": profile["job_title"],
                        "position_status": status,
                        "planned_fte": "1.00",
                        "standard_hours_per_week": "40.00",
                        "opened_date": "2025-01-01" if status == "open" else "",
                        "closed_date": "",
                    },
                    "adp_like",
                )
            )
    return rows


def generate_adp(seed: int = 20260529, root: Path | None = None) -> dict[str, list[dict[str, Any]]]:
    rng = random.Random(seed)
    root = root or data_root()
    ensure_data_roots(root)

    companies = _base_companies()
    sites = _base_sites()
    departments = _departments(sites)
    job_families = _job_families()
    job_profiles = _job_profiles()
    positions = _build_positions(rng, departments, job_profiles)
    references = _reference_pay_codes()

    company_by_id = {row["company_id"]: row for row in companies}
    site_by_id = {row["site_id"]: row for row in sites}
    department_by_id = {row["department_id"]: row for row in departments}
    profile_by_id = {row["job_profile_id"]: row for row in job_profiles}

    workers: list[dict[str, Any]] = []
    assignments: list[dict[str, Any]] = []
    status_history: list[dict[str, Any]] = []
    compensation: list[dict[str, Any]] = []
    hiring_events: list[dict[str, Any]] = []
    termination_events: list[dict[str, Any]] = []
    transfer_events: list[dict[str, Any]] = []
    promotion_events: list[dict[str, Any]] = []
    performance_reviews: list[dict[str, Any]] = []

    worker_position: dict[str, dict[str, Any]] = {}
    active_worker_ids: list[str] = []
    worker_number = 1
    assignment_number = 1
    compensation_number = 1
    event_number = 1
    current_date = date(2026, 5, 29)

    for position in positions:
        if position["position_status"] != "filled":
            continue
        profile = profile_by_id[position["job_profile_id"]]
        hire_date = choose_date(rng, date(2021, 1, 1), date(2026, 3, 15))
        worker_id = make_id("WKR", worker_number, 5)
        employee_number = f"E{100000 + worker_number}"
        worker_number += 1
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        worker = with_meta(
            {
                "worker_id": worker_id,
                "employee_number": employee_number,
                "first_name": first,
                "last_name": last,
                "worker_display_name": f"{first} {last}",
                "work_email": f"{first.lower()}.{last.lower()}.{employee_number.lower()}@example.local",
                "worker_type": "employee",
                "employee_type": "regular_full_time",
                "hire_date": iso(hire_date),
                "termination_date": "",
                "current_status": "active",
                "home_country": site_by_id[position["site_id"]]["country"],
            },
            "adp_like",
        )
        workers.append(worker)
        worker_position[worker_id] = position
        active_worker_ids.append(worker_id)

        transfer_flag = rng.random() < 0.12 and hire_date < date(2025, 1, 1)
        if transfer_flag:
            previous_department = rng.choice(departments)
            transfer_date = choose_date(rng, date(2025, 1, 1), date(2026, 2, 1))
            assignments.append(
                with_meta(
                    {
                        "assignment_id": make_id("ASN", assignment_number, 6),
                        "worker_id": worker_id,
                        "company_id": previous_department["company_id"],
                        "site_id": previous_department["site_id"],
                        "department_id": previous_department["department_id"],
                        "position_id": position["position_id"],
                        "job_profile_id": position["job_profile_id"],
                        "assignment_status": "closed",
                        "effective_start_date": iso(hire_date),
                        "effective_end_date": iso(transfer_date - timedelta(days=1)),
                        "is_current": "false",
                        "fte": "1.00",
                    },
                    "adp_like",
                    status="inactive",
                )
            )
            assignment_number += 1
            transfer_events.append(
                with_meta(
                    {
                        "transfer_event_id": make_id("TRN", event_number, 5),
                        "worker_id": worker_id,
                        "event_date": iso(transfer_date),
                        "from_site_id": previous_department["site_id"],
                        "from_department_id": previous_department["department_id"],
                        "to_site_id": position["site_id"],
                        "to_department_id": position["department_id"],
                        "reason": "Business need / site staffing balance",
                    },
                    "adp_like",
                )
            )
            event_number += 1
            assignment_start = transfer_date
        else:
            assignment_start = hire_date

        assignments.append(
            with_meta(
                {
                    "assignment_id": make_id("ASN", assignment_number, 6),
                    "worker_id": worker_id,
                    "company_id": position["company_id"],
                    "site_id": position["site_id"],
                    "department_id": position["department_id"],
                    "position_id": position["position_id"],
                    "job_profile_id": position["job_profile_id"],
                    "assignment_status": "active",
                    "effective_start_date": iso(assignment_start),
                    "effective_end_date": "",
                    "is_current": "true",
                    "fte": "1.00",
                },
                "adp_like",
            )
        )
        assignment_number += 1

        status_history.append(
            with_meta(
                {
                    "employment_status_history_id": make_id("ESH", len(status_history) + 1, 6),
                    "worker_id": worker_id,
                    "employment_status": "active",
                    "status_reason": "hire",
                    "effective_start_date": iso(hire_date),
                    "effective_end_date": "",
                    "is_current": "true",
                },
                "adp_like",
            )
        )

        if profile["pay_type"] == "hourly":
            rate = rng.uniform(float(profile["rate_min"]), float(profile["rate_max"]))
            annual_salary = rate * 2080
        else:
            annual_salary = rng.uniform(float(profile["rate_min"]), float(profile["rate_max"]))
            rate = annual_salary / 2080
        compensation.append(
            with_meta(
                {
                    "compensation_id": make_id("CMPN", compensation_number, 6),
                    "worker_id": worker_id,
                    "job_profile_id": profile["job_profile_id"],
                    "pay_type": profile["pay_type"],
                    "currency": site_by_id[position["site_id"]]["currency"],
                    "hourly_rate": money(rate),
                    "annual_salary": money(annual_salary),
                    "pay_frequency": "biweekly",
                    "effective_start_date": iso(assignment_start),
                    "effective_end_date": "",
                    "is_current": "true",
                },
                "adp_like",
            )
        )
        compensation_number += 1

        hiring_events.append(
            with_meta(
                {
                    "hiring_event_id": make_id("HIR", len(hiring_events) + 1, 6),
                    "worker_id": worker_id,
                    "position_id": position["position_id"],
                    "site_id": position["site_id"],
                    "department_id": position["department_id"],
                    "event_date": iso(hire_date),
                    "hire_type": "new_hire",
                    "recruiting_source": rng.choice(["employee_referral", "agency", "direct_apply", "internal_pipeline"]),
                },
                "adp_like",
            )
        )

        promotion_start = max(hire_date + timedelta(days=240), date(2024, 1, 1))
        if rng.random() < 0.09 and _level_number(profile["job_level"]) < 5 and promotion_start <= current_date:
            promotion_date = choose_date(rng, promotion_start, current_date)
            promotion_events.append(
                with_meta(
                    {
                        "promotion_event_id": make_id("PRM", len(promotion_events) + 1, 5),
                        "worker_id": worker_id,
                        "event_date": iso(promotion_date),
                        "from_job_profile_id": profile["job_profile_id"],
                        "to_job_profile_id": profile["job_profile_id"],
                        "compensation_change_pct": pct(rng.uniform(0.035, 0.095)),
                        "reason": "annual calibration / skill progression",
                    },
                    "adp_like",
                )
            )

        performance_reviews.append(
            with_meta(
                {
                    "performance_review_id": make_id("REV", len(performance_reviews) + 1, 6),
                    "worker_id": worker_id,
                    "review_cycle": "FY2025",
                    "review_date": "2026-02-15",
                    "rating": rng.choice(["meets", "meets", "meets", "exceeds", "developing"]),
                    "calibration_group": department_by_id[position["department_id"]]["department_name"],
                },
                "adp_like",
            )
        )

    # Historical terminated workers exercise lifecycle and downstream incremental behavior.
    for _ in range(24):
        position = rng.choice(positions)
        profile = profile_by_id[position["job_profile_id"]]
        hire_date = choose_date(rng, date(2020, 1, 1), date(2024, 11, 1))
        term_date = choose_date(rng, date(2025, 1, 1), date(2026, 4, 15))
        if term_date <= hire_date:
            term_date = hire_date + timedelta(days=420)
        worker_id = make_id("WKR", worker_number, 5)
        employee_number = f"E{100000 + worker_number}"
        worker_number += 1
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        workers.append(
            with_meta(
                {
                    "worker_id": worker_id,
                    "employee_number": employee_number,
                    "first_name": first,
                    "last_name": last,
                    "worker_display_name": f"{first} {last}",
                    "work_email": f"{first.lower()}.{last.lower()}.{employee_number.lower()}@example.local",
                    "worker_type": "employee",
                    "employee_type": "regular_full_time",
                    "hire_date": iso(hire_date),
                    "termination_date": iso(term_date),
                    "current_status": "terminated",
                    "home_country": site_by_id[position["site_id"]]["country"],
                },
                "adp_like",
                status="inactive",
            )
        )
        assignments.append(
            with_meta(
                {
                    "assignment_id": make_id("ASN", assignment_number, 6),
                    "worker_id": worker_id,
                    "company_id": position["company_id"],
                    "site_id": position["site_id"],
                    "department_id": position["department_id"],
                    "position_id": position["position_id"],
                    "job_profile_id": position["job_profile_id"],
                    "assignment_status": "closed",
                    "effective_start_date": iso(hire_date),
                    "effective_end_date": iso(term_date),
                    "is_current": "false",
                    "fte": "1.00",
                },
                "adp_like",
                status="inactive",
            )
        )
        assignment_number += 1
        status_history.append(
            with_meta(
                {
                    "employment_status_history_id": make_id("ESH", len(status_history) + 1, 6),
                    "worker_id": worker_id,
                    "employment_status": "terminated",
                    "status_reason": rng.choice(["voluntary_resignation", "involuntary", "relocation", "retirement"]),
                    "effective_start_date": iso(term_date),
                    "effective_end_date": "",
                    "is_current": "true",
                },
                "adp_like",
                status="inactive",
            )
        )
        termination_events.append(
            with_meta(
                {
                    "termination_event_id": make_id("TER", len(termination_events) + 1, 5),
                    "worker_id": worker_id,
                    "event_date": iso(term_date),
                    "last_day_worked": iso(term_date),
                    "termination_type": rng.choice(["voluntary", "voluntary", "involuntary"]),
                    "termination_reason": rng.choice(["career_growth", "attendance", "relocation", "performance", "retirement"]),
                    "eligible_for_rehire": rng.choice(["true", "true", "false"]),
                },
                "adp_like",
                status="inactive",
            )
        )
        hiring_events.append(
            with_meta(
                {
                    "hiring_event_id": make_id("HIR", len(hiring_events) + 1, 6),
                    "worker_id": worker_id,
                    "position_id": position["position_id"],
                    "site_id": position["site_id"],
                    "department_id": position["department_id"],
                    "event_date": iso(hire_date),
                    "hire_type": "new_hire",
                    "recruiting_source": rng.choice(["agency", "direct_apply", "employee_referral"]),
                },
                "adp_like",
                status="inactive",
            )
        )

    # Manager relationships are level-based to avoid hierarchy cycles.
    current_assignments = [row for row in assignments if row["is_current"] == "true"]
    current_assignment_by_worker = {row["worker_id"]: row for row in current_assignments}
    active_worker_profiles = {
        worker_id: profile_by_id[current_assignment_by_worker[worker_id]["job_profile_id"]]
        for worker_id in active_worker_ids
        if worker_id in current_assignment_by_worker
    }
    candidates_by_site: dict[str, list[str]] = defaultdict(list)
    candidates_by_department: dict[str, list[str]] = defaultdict(list)
    for worker_id, assignment in current_assignment_by_worker.items():
        if worker_id not in active_worker_profiles:
            continue
        profile = active_worker_profiles[worker_id]
        if _level_number(profile["job_level"]) >= 4:
            candidates_by_site[assignment["site_id"]].append(worker_id)
            candidates_by_department[assignment["department_id"]].append(worker_id)

    managers: list[dict[str, Any]] = []
    for worker_id in active_worker_ids:
        assignment = current_assignment_by_worker[worker_id]
        profile = active_worker_profiles[worker_id]
        worker_level = _level_number(profile["job_level"])
        manager_id = ""
        department_candidates = candidates_by_department.get(assignment["department_id"], [])
        site_candidates = candidates_by_site.get(assignment["site_id"], [])
        for candidate_id in department_candidates + site_candidates:
            if candidate_id == worker_id:
                continue
            candidate_level = _level_number(active_worker_profiles[candidate_id]["job_level"])
            if candidate_level > worker_level:
                manager_id = candidate_id
                break
        if not manager_id and worker_level < 6:
            directors = [
                candidate_id
                for candidate_id in site_candidates
                if _level_number(active_worker_profiles[candidate_id]["job_level"]) >= 6 and candidate_id != worker_id
            ]
            manager_id = directors[0] if directors else ""
        managers.append(
            with_meta(
                {
                    "manager_relationship_id": make_id("MGR", len(managers) + 1, 6),
                    "worker_id": worker_id,
                    "manager_worker_id": manager_id,
                    "relationship_type": "primary",
                    "effective_start_date": current_assignment_by_worker[worker_id]["effective_start_date"],
                    "effective_end_date": "",
                    "is_current": "true",
                },
                "adp_like",
            )
        )

    payroll_runs: list[dict[str, Any]] = []
    pay_statements: list[dict[str, Any]] = []
    pay_statement_lines: list[dict[str, Any]] = []
    pay_statement_by_worker_run: dict[tuple[str, str], dict[str, Any]] = {}

    run_end = date(2026, 5, 23)
    run_number = 1
    for idx in range(8):
        period_end = run_end - timedelta(days=14 * idx)
        period_start = period_end - timedelta(days=13)
        for company in companies:
            run_id = make_id("PAYRUN", run_number, 5)
            run_number += 1
            payroll_runs.append(
                with_meta(
                    {
                        "payroll_run_id": run_id,
                        "company_id": company["company_id"],
                        "pay_group": "biweekly",
                        "period_start_date": iso(period_start),
                        "period_end_date": iso(period_end),
                        "check_date": iso(period_end + timedelta(days=5)),
                        "run_status": "completed",
                        "run_type": "regular",
                    },
                    "adp_like",
                )
            )

    compensation_by_worker = {row["worker_id"]: row for row in compensation if row["is_current"] == "true"}
    for run in payroll_runs:
        for worker_id in active_worker_ids:
            worker = next(row for row in workers if row["worker_id"] == worker_id)
            if worker["hire_date"] > run["period_end_date"]:
                continue
            assignment = current_assignment_by_worker[worker_id]
            if assignment["company_id"] != run["company_id"]:
                continue
            profile = profile_by_id[assignment["job_profile_id"]]
            comp = compensation_by_worker[worker_id]
            hourly_rate = float(comp["hourly_rate"])
            if profile["pay_type"] == "hourly":
                regular_hours = 80.0
                ot_bias = 0.52 if profile["job_family_id"] in {"JF-MFG", "JF-QUAL", "JF-LAB"} else 0.18
                overtime_hours = round(rng.uniform(2, 18), 2) if rng.random() < ot_bias else 0.0
                shift_hours = round(rng.uniform(8, 40), 2) if rng.random() < 0.35 else 0.0
                regular_amount = regular_hours * hourly_rate
                overtime_amount = overtime_hours * hourly_rate * 1.5
                shift_amount = shift_hours * rng.uniform(1.25, 2.25)
                bonus_amount = 0.0
            else:
                regular_hours = 80.0
                overtime_hours = 0.0
                shift_hours = 0.0
                regular_amount = float(comp["annual_salary"]) / 26
                overtime_amount = 0.0
                shift_amount = 0.0
                bonus_amount = round(rng.uniform(500, 1800), 2) if rng.random() < 0.025 else 0.0
            gross_pay = regular_amount + overtime_amount + shift_amount + bonus_amount
            medical = gross_pay * 0.032
            dental = gross_pay * 0.006
            retirement = gross_pay * 0.04
            federal_tax = gross_pay * 0.14
            state_tax = gross_pay * 0.045
            fica_tax = gross_pay * 0.0765
            deductions_total = medical + dental + retirement
            taxes_total = federal_tax + state_tax + fica_tax
            net_pay = gross_pay - deductions_total - taxes_total
            statement_id = make_id("PST", len(pay_statements) + 1, 8)
            statement = with_meta(
                {
                    "pay_statement_id": statement_id,
                    "payroll_run_id": run["payroll_run_id"],
                    "worker_id": worker_id,
                    "company_id": assignment["company_id"],
                    "site_id": assignment["site_id"],
                    "department_id": assignment["department_id"],
                    "period_start_date": run["period_start_date"],
                    "period_end_date": run["period_end_date"],
                    "check_date": run["check_date"],
                    "gross_pay": money(gross_pay),
                    "deduction_amount": money(deductions_total),
                    "tax_amount": money(taxes_total),
                    "net_pay": money(net_pay),
                    "regular_hours": hours(regular_hours),
                    "overtime_hours": hours(overtime_hours),
                    "retro_adjustment_flag": "true" if rng.random() < 0.015 else "false",
                },
                "adp_like",
            )
            pay_statements.append(statement)
            pay_statement_by_worker_run[(worker_id, run["payroll_run_id"])] = statement

            line_items = [
                ("earning", "EARN-REG", regular_amount, regular_hours),
                ("deduction", "DED-MED", -medical, 0.0),
                ("deduction", "DED-DENT", -dental, 0.0),
                ("deduction", "DED-RET", -retirement, 0.0),
                ("tax", "TAX-FIT", -federal_tax, 0.0),
                ("tax", "TAX-SIT", -state_tax, 0.0),
                ("tax", "TAX-FICA", -fica_tax, 0.0),
            ]
            if overtime_amount:
                line_items.append(("earning", "EARN-OT", overtime_amount, overtime_hours))
            if shift_amount:
                line_items.append(("earning", "EARN-SHIFT", shift_amount, shift_hours))
            if bonus_amount:
                line_items.append(("earning", "EARN-BONUS", bonus_amount, 0.0))
            for category, code_id, amount, line_hours in line_items:
                pay_statement_lines.append(
                    with_meta(
                        {
                            "pay_statement_line_id": make_id("PSL", len(pay_statement_lines) + 1, 9),
                            "pay_statement_id": statement_id,
                            "payroll_run_id": run["payroll_run_id"],
                            "worker_id": worker_id,
                            "company_id": assignment["company_id"],
                            "site_id": assignment["site_id"],
                            "department_id": assignment["department_id"],
                            "pay_period_start_date": run["period_start_date"],
                            "pay_period_end_date": run["period_end_date"],
                            "pay_date": run["check_date"],
                            "period_start_date": run["period_start_date"],
                            "period_end_date": run["period_end_date"],
                            "check_date": run["check_date"],
                            "line_category": category,
                            "code_id": code_id,
                            "line_description": category.replace("_", " ").title(),
                            "hours": hours(line_hours),
                            "amount": money(amount),
                        },
                        "adp_like",
                    )
                )

    benefit_enrollments: list[dict[str, Any]] = []
    pto_balances: list[dict[str, Any]] = []
    absence_requests: list[dict[str, Any]] = []
    timecards: list[dict[str, Any]] = []
    timecard_lines: list[dict[str, Any]] = []
    attendance_events: list[dict[str, Any]] = []
    shift_schedules: list[dict[str, Any]] = []
    overtime_events: list[dict[str, Any]] = []

    recent_runs_by_company: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for company in companies:
        company_runs = [run for run in payroll_runs if run["company_id"] == company["company_id"]]
        recent_runs_by_company[company["company_id"]] = list(reversed(company_runs[:4]))
    for worker_id in active_worker_ids:
        assignment = current_assignment_by_worker[worker_id]
        profile = profile_by_id[assignment["job_profile_id"]]
        comp = compensation_by_worker[worker_id]
        benefit_enrollments.append(
            with_meta(
                {
                    "benefit_enrollment_id": make_id("BEN", len(benefit_enrollments) + 1, 6),
                    "worker_id": worker_id,
                    "benefit_plan_code": rng.choice(["PPO", "HDHP", "EPO"]),
                    "benefit_plan_name": "Medical " + rng.choice(["PPO", "HDHP", "EPO"]),
                    "coverage_tier": rng.choice(["employee_only", "employee_spouse", "family"]),
                    "coverage_start_date": assignment["effective_start_date"],
                    "coverage_end_date": "",
                    "employee_cost_per_pay": money(rng.uniform(55, 195)),
                    "employer_cost_per_pay": money(rng.uniform(250, 620)),
                    "enrollment_status": "active",
                },
                "adp_like",
            )
        )
        accrued = rng.uniform(84, 178)
        used = rng.uniform(8, min(80, accrued - 4))
        adjusted = rng.uniform(-4, 8)
        ending = accrued - used + adjusted
        pto_balances.append(
            with_meta(
                {
                    "pto_balance_id": make_id("PTO", len(pto_balances) + 1, 6),
                    "worker_id": worker_id,
                    "balance_as_of_date": iso(current_date),
                    "pto_plan": "standard_pto",
                    "hours_accrued_ytd": hours(accrued),
                    "hours_used_ytd": hours(used),
                    "hours_adjusted_ytd": hours(adjusted),
                    "ending_balance_hours": hours(ending),
                    "allow_negative_flag": "false",
                },
                "adp_like",
            )
        )
        if rng.random() < 0.22:
            absence_hours = rng.choice([4, 8, 16, 24])
            absence_requests.append(
                with_meta(
                    {
                        "absence_request_id": make_id("ABS", len(absence_requests) + 1, 6),
                        "worker_id": worker_id,
                        "absence_type": rng.choice(["pto", "sick", "personal"]),
                        "request_date": iso(choose_date(rng, date(2026, 1, 1), current_date)),
                        "absence_start_date": iso(choose_date(rng, date(2026, 1, 1), current_date)),
                        "absence_end_date": iso(current_date),
                        "hours_requested": hours(absence_hours),
                        "approval_status": rng.choice(["approved", "approved", "pending"]),
                    },
                    "adp_like",
                )
            )

        if profile["pay_type"] == "hourly":
            shift_schedules.append(
                with_meta(
                    {
                        "shift_schedule_id": make_id("SHF", len(shift_schedules) + 1, 6),
                        "worker_id": worker_id,
                        "site_id": assignment["site_id"],
                        "department_id": assignment["department_id"],
                        "shift_code": rng.choice(["DAY-A", "DAY-B", "NIGHT-A", "WEEKEND"]),
                        "schedule_start_date": "2026-05-25",
                        "schedule_end_date": "2026-06-07",
                        "standard_hours_per_week": "40.00",
                    },
                    "adp_like",
                )
            )
            for run in recent_runs_by_company[assignment["company_id"]]:
                statement = pay_statement_by_worker_run.get((worker_id, run["payroll_run_id"]))
                if not statement:
                    continue
                overtime_hours = float(statement["overtime_hours"])
                total_hours = 80.0 + overtime_hours
                timecard_id = make_id("TCD", len(timecards) + 1, 8)
                timecards.append(
                    with_meta(
                        {
                            "timecard_id": timecard_id,
                            "worker_id": worker_id,
                            "payroll_run_id": run["payroll_run_id"],
                            "site_id": assignment["site_id"],
                            "department_id": assignment["department_id"],
                            "period_start_date": run["period_start_date"],
                            "period_end_date": run["period_end_date"],
                            "total_hours": hours(total_hours),
                            "regular_hours": "80.00",
                            "overtime_hours": hours(overtime_hours),
                            "approval_status": "approved",
                            "correction_flag": "true" if rng.random() < 0.025 else "false",
                        },
                        "adp_like",
                    )
                )
                start_day = datetime.strptime(run["period_start_date"], "%Y-%m-%d").date()
                work_days = [start_day + timedelta(days=offset) for offset in range(14) if (start_day + timedelta(days=offset)).weekday() < 5]
                for work_day in work_days:
                    timecard_lines.append(
                        with_meta(
                            {
                                "timecard_line_id": make_id("TCL", len(timecard_lines) + 1, 9),
                                "timecard_id": timecard_id,
                                "worker_id": worker_id,
                                "work_date": iso(work_day),
                                "pay_code": "REG",
                                "hours": "8.00",
                                "site_id": assignment["site_id"],
                                "department_id": assignment["department_id"],
                                "labor_allocation_pct": "1.0000",
                            },
                            "adp_like",
                        )
                    )
                if overtime_hours:
                    overtime_days = rng.sample(work_days, k=min(2, len(work_days)))
                    remaining = overtime_hours
                    for day_index, work_day in enumerate(overtime_days):
                        line_hours = remaining if day_index == len(overtime_days) - 1 else round(overtime_hours / len(overtime_days), 2)
                        remaining -= line_hours
                        timecard_lines.append(
                            with_meta(
                                {
                                    "timecard_line_id": make_id("TCL", len(timecard_lines) + 1, 9),
                                    "timecard_id": timecard_id,
                                    "worker_id": worker_id,
                                    "work_date": iso(work_day),
                                    "pay_code": "OT",
                                    "hours": hours(line_hours),
                                    "site_id": assignment["site_id"],
                                    "department_id": assignment["department_id"],
                                    "labor_allocation_pct": "1.0000",
                                },
                                "adp_like",
                            )
                        )
                    overtime_events.append(
                        with_meta(
                            {
                                "overtime_event_id": make_id("OTE", len(overtime_events) + 1, 7),
                                "worker_id": worker_id,
                                "timecard_id": timecard_id,
                                "payroll_run_id": run["payroll_run_id"],
                                "site_id": assignment["site_id"],
                                "department_id": assignment["department_id"],
                                "week_start_date": run["period_start_date"],
                                "overtime_hours": hours(overtime_hours),
                                "approval_status": "approved",
                                "driver": rng.choice(["vacancy_coverage", "production_ramp", "quality_batch_release", "training_backfill"]),
                            },
                            "adp_like",
                        )
                    )
                if rng.random() < 0.08:
                    attendance_events.append(
                        with_meta(
                            {
                                "attendance_event_id": make_id("ATT", len(attendance_events) + 1, 7),
                                "worker_id": worker_id,
                                "timecard_id": timecard_id,
                                "event_date": iso(rng.choice(work_days)),
                                "event_type": rng.choice(["missed_punch", "late_arrival", "early_departure"]),
                                "resolved_flag": rng.choice(["true", "true", "false"]),
                                "resolution_note": "Supervisor reviewed timecard exception",
                            },
                            "adp_like",
                        )
                    )

    training_records: list[dict[str, Any]] = []
    compliance_certifications: list[dict[str, Any]] = []
    training_courses = [
        ("TR-GMP", "GMP Basics"),
        ("TR-CLEAN", "Clean Room Behavior"),
        ("TR-SAFE", "Manufacturing Safety"),
        ("TR-DATA", "Data Integrity"),
        ("TR-BIO", "Biological Material Handling"),
    ]
    for worker_id in active_worker_ids:
        assignment = current_assignment_by_worker[worker_id]
        profile = profile_by_id[assignment["job_profile_id"]]
        if profile["controlled_role_flag"] != "true":
            if rng.random() > 0.25:
                continue
        for course_code, course_name in training_courses[: rng.randint(2, len(training_courses))]:
            completion = choose_date(rng, date(2025, 1, 1), date(2026, 5, 1))
            expiration = completion + timedelta(days=365)
            status = "expired" if expiration < current_date and rng.random() < 0.45 else "complete"
            training_records.append(
                with_meta(
                    {
                        "training_record_id": make_id("TRNREC", len(training_records) + 1, 7),
                        "worker_id": worker_id,
                        "course_code": course_code,
                        "course_name": course_name,
                        "completion_date": iso(completion),
                        "expiration_date": iso(expiration),
                        "training_status": status,
                        "required_for_controlled_role": profile["controlled_role_flag"],
                    },
                    "adp_like",
                    status="inactive" if status == "expired" else "active",
                )
            )
        if profile["controlled_role_flag"] == "true":
            cert_date = choose_date(rng, date(2025, 1, 1), date(2026, 4, 1))
            expiration = cert_date + timedelta(days=365)
            cert_status = "valid" if expiration >= current_date else "expired"
            compliance_certifications.append(
                with_meta(
                    {
                        "compliance_certification_id": make_id("CRT", len(compliance_certifications) + 1, 7),
                        "worker_id": worker_id,
                        "certification_code": rng.choice(["GMP", "CLEANROOM", "ASEPTIC", "QUALITY_SYSTEMS"]),
                        "certification_name": "Controlled Manufacturing Certification",
                        "issued_date": iso(cert_date),
                        "expiration_date": iso(expiration),
                        "certification_status": cert_status,
                        "site_id": assignment["site_id"],
                    },
                    "adp_like",
                    status="active" if cert_status == "valid" else "inactive",
                )
            )

    tables = {
        "adp_companies": companies,
        "adp_sites": sites,
        "adp_departments": departments,
        "adp_job_families": job_families,
        "adp_job_profiles": job_profiles,
        "adp_positions": positions,
        "adp_workers": workers,
        "adp_worker_assignments": assignments,
        "adp_managers": managers,
        "adp_employment_status_history": status_history,
        "adp_compensation": compensation,
        "adp_payroll_runs": payroll_runs,
        "adp_pay_statements": pay_statements,
        "adp_pay_statement_lines": pay_statement_lines,
        "adp_benefit_enrollments": benefit_enrollments,
        "adp_timecards": timecards,
        "adp_timecard_lines": timecard_lines,
        "adp_attendance_events": attendance_events,
        "adp_absence_requests": absence_requests,
        "adp_pto_balances": pto_balances,
        "adp_shift_schedules": shift_schedules,
        "adp_overtime_events": overtime_events,
        "adp_hiring_events": hiring_events,
        "adp_termination_events": termination_events,
        "adp_transfer_events": transfer_events,
        "adp_promotion_events": promotion_events,
        "adp_performance_reviews": performance_reviews,
        "adp_training_records": training_records,
        "adp_compliance_certifications": compliance_certifications,
        **references,
    }
    for table_name in ADP_TABLES:
        write_csv(csv_path("adp", table_name, root), tables[table_name])
    return tables


def _load_adp_tables(root: Path) -> dict[str, list[dict[str, str]]]:
    return {table: read_table("adp", table, root) for table in ADP_TABLES}


def generate_adaptive(
    seed: int = 20260529,
    root: Path | None = None,
    adp_tables: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    rng = random.Random(seed + 101)
    root = root or data_root()
    ensure_data_roots(root)
    adp_tables = adp_tables or _load_adp_tables(root)

    sites = adp_tables["adp_sites"]
    departments = adp_tables["adp_departments"]
    job_families = adp_tables["adp_job_families"]
    positions = adp_tables["adp_positions"]
    assignments = adp_tables["adp_worker_assignments"]
    pay_statements = adp_tables["adp_pay_statements"]

    versions = [
        ("VER-FY26-BUD", "FY2026 Budget", "budget", "approved", "2026-01-01"),
        ("VER-Q2-FCST", "Q2 Forecast", "forecast", "active", "2026-04-01"),
        ("VER-WORKING", "Working Forecast", "working", "active", "2026-05-01"),
        ("VER-DOWNSIDE", "Downside Case", "scenario", "active", "2026-05-01"),
    ]
    adaptive_versions = [
        with_meta(
            {
                "version_id": version_id,
                "version_name": name,
                "version_type": version_type,
                "version_status": status,
                "opened_date": opened_date,
                "closed_date": "",
            },
            "workday_adaptive_like",
        )
        for version_id, name, version_type, status, opened_date in versions
    ]

    scenarios = [
        ("SCN-BASE", "Base forecast", "Current operating plan"),
        ("SCN-HIRE-ACCEL", "Hiring acceleration", "Adds manufacturing and quality hiring"),
        ("SCN-FREEZE", "Hiring freeze", "Backfills delayed and overtime rises"),
        ("SCN-TURNOVER", "Turnover spike", "Higher exits in controlled roles"),
        ("SCN-OT-MIT", "Overtime mitigation", "Adds coverage to reduce premium labor"),
    ]
    adaptive_scenarios = [
        with_meta(
            {
                "scenario_id": scenario_id,
                "scenario_name": name,
                "scenario_description": description,
                "scenario_status": "active",
            },
            "workday_adaptive_like",
        )
        for scenario_id, name, description in scenarios
    ]

    account_seed = [
        ("ACCT-WAGES", "Direct Labor Wages", "labor_cost", "expense"),
        ("ACCT-SALARY", "Salary Labor", "labor_cost", "expense"),
        ("ACCT-OT", "Overtime Premium", "labor_cost", "expense"),
        ("ACCT-BEN", "Benefits Expense", "benefits", "expense"),
        ("ACCT-TAX", "Payroll Tax", "tax", "expense"),
        ("ACCT-TRAIN", "Training Expense", "training", "expense"),
        ("ACCT-CONTRACT", "Contract Labor", "contract_labor", "expense"),
    ]
    adaptive_accounts = [
        with_meta(
            {
                "account_id": account_id,
                "account_code": account_id.replace("ACCT-", ""),
                "account_name": name,
                "account_category": category,
                "account_type": account_type,
            },
            "workday_adaptive_like",
        )
        for account_id, name, category, account_type in account_seed
    ]

    adaptive_levels: list[dict[str, Any]] = [
        with_meta(
            {
                "level_id": "LVL-COMPANY",
                "level_code": "COMPANY",
                "level_name": "Evergen CDMO",
                "level_type": "company",
                "parent_level_id": "",
                "source_site_id": "",
                "source_department_id": "",
            },
            "workday_adaptive_like",
        )
    ]
    for site in sites:
        adaptive_levels.append(
            with_meta(
                {
                    "level_id": f"LVL-{site['site_id']}",
                    "level_code": site["site_id"].replace("SITE-", ""),
                    "level_name": site["site_name"],
                    "level_type": "site",
                    "parent_level_id": "LVL-COMPANY",
                    "source_site_id": site["site_id"],
                    "source_department_id": "",
                },
                "workday_adaptive_like",
            )
        )
    for department in departments:
        adaptive_levels.append(
            with_meta(
                {
                    "level_id": f"LVL-{department['department_id']}",
                    "level_code": department["department_code"],
                    "level_name": department["department_name"],
                    "level_type": "department",
                    "parent_level_id": f"LVL-{department['site_id']}",
                    "source_site_id": department["site_id"],
                    "source_department_id": department["department_id"],
                },
                "workday_adaptive_like",
            )
        )

    adaptive_departments = [
        with_meta(
            {
                "adaptive_department_id": f"ADPT-{department['department_id']}",
                "source_department_id": department["department_id"],
                "source_site_id": department["site_id"],
                "department_code": department["department_code"],
                "department_name": department["department_name"],
                "planning_owner": rng.choice(["Finance", "HR", "Operations"]),
                "primary_job_family_id": department["primary_job_family_id"],
            },
            "workday_adaptive_like",
        )
        for department in departments
    ]

    planning_periods: list[dict[str, Any]] = []
    for month in range(1, 13):
        start_date = date(2026, month, 1)
        if month == 12:
            end_date = date(2026, 12, 31)
        else:
            end_date = date(2026, month + 1, 1) - timedelta(days=1)
        planning_periods.append(
            with_meta(
                {
                    "planning_period_id": f"PER-2026-{month:02d}",
                    "period_name": f"2026-{month:02d}",
                    "fiscal_year": "2026",
                    "fiscal_quarter": f"Q{((month - 1) // 3) + 1}",
                    "fiscal_month": f"{month:02d}",
                    "period_start_date": iso(start_date),
                    "period_end_date": iso(end_date),
                    "period_status": "actualized" if month <= 5 else "forecast",
                },
                "workday_adaptive_like",
            )
        )

    position_by_id = {row["position_id"]: row for row in positions}
    current_assignments = [row for row in assignments if row["is_current"] == "true"]
    actual_headcount: dict[tuple[str, str, str], int] = defaultdict(int)
    worker_department: dict[str, str] = {}
    for assignment in current_assignments:
        position = position_by_id[assignment["position_id"]]
        job_family_id = next(
            department["primary_job_family_id"]
            for department in departments
            if department["department_id"] == assignment["department_id"]
        )
        actual_headcount[(assignment["site_id"], assignment["department_id"], job_family_id)] += 1
        worker_department[assignment["worker_id"]] = assignment["department_id"]

    payroll_by_department: dict[str, float] = defaultdict(float)
    for statement in pay_statements:
        payroll_by_department[statement["department_id"]] += float(statement["gross_pay"])
    # Eight biweekly runs approximate four months; convert to a monthly run rate.
    monthly_labor_by_department = {
        department_id: amount / 8 * 2.1667
        for department_id, amount in payroll_by_department.items()
    }

    headcount_plan: list[dict[str, Any]] = []
    workforce_plan_lines: list[dict[str, Any]] = []
    labor_budget: list[dict[str, Any]] = []
    compensation_plan: list[dict[str, Any]] = []
    hiring_plan: list[dict[str, Any]] = []
    attrition_plan: list[dict[str, Any]] = []
    overtime_forecast: list[dict[str, Any]] = []
    benefits_forecast: list[dict[str, Any]] = []
    payroll_tax_forecast: list[dict[str, Any]] = []
    department_budget: list[dict[str, Any]] = []
    site_workforce_forecast_seed: dict[tuple[str, str, str, str], dict[str, float]] = defaultdict(lambda: {"headcount": 0.0, "labor": 0.0, "overtime": 0.0})
    plan_lookup: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    budget_lookup: dict[str, str] = {}

    family_by_id = {row["job_family_id"]: row for row in job_families}
    for version in adaptive_versions:
        for scenario in adaptive_scenarios:
            for period in planning_periods:
                month = int(period["fiscal_month"])
                for department in departments:
                    family_id = department["primary_job_family_id"]
                    actual = actual_headcount.get((department["site_id"], department["department_id"], family_id), 0)
                    scenario_delta = {
                        "SCN-BASE": 0,
                        "SCN-HIRE-ACCEL": 2,
                        "SCN-FREEZE": -1,
                        "SCN-TURNOVER": -2,
                        "SCN-OT-MIT": 1,
                    }[scenario["scenario_id"]]
                    version_delta = 1 if version["version_id"] == "VER-Q2-FCST" else 0
                    planned_headcount = max(1, actual + scenario_delta + version_delta + (1 if month >= 9 and scenario["scenario_id"] == "SCN-HIRE-ACCEL" else 0))
                    open_positions = max(0, planned_headcount - actual)
                    hcp_id = make_id("HCP", len(headcount_plan) + 1, 8)
                    avg_monthly_labor = monthly_labor_by_department.get(department["department_id"], planned_headcount * 7600)
                    labor_multiplier = 1.0 + (0.0075 * (month - 1))
                    if scenario["scenario_id"] == "SCN-FREEZE":
                        labor_multiplier += 0.035
                    if scenario["scenario_id"] == "SCN-OT-MIT":
                        labor_multiplier -= 0.018
                    planned_labor = avg_monthly_labor * (planned_headcount / max(actual, 1)) * labor_multiplier
                    planned_overtime = planned_labor * (0.105 if family_id in {"JF-MFG", "JF-QUAL", "JF-LAB"} else 0.035)
                    headcount_row = with_meta(
                        {
                            "headcount_plan_id": hcp_id,
                            "version_id": version["version_id"],
                            "scenario_id": scenario["scenario_id"],
                            "planning_period_id": period["planning_period_id"],
                            "site_id": department["site_id"],
                            "adaptive_department_id": f"ADPT-{department['department_id']}",
                            "source_department_id": department["department_id"],
                            "job_family_id": family_id,
                            "planned_headcount": str(planned_headcount),
                            "planned_open_positions": str(open_positions),
                            "planned_filled_positions": str(max(planned_headcount - open_positions, 0)),
                            "vacancy_assumption_pct": pct(open_positions / max(planned_headcount, 1)),
                        },
                        "workday_adaptive_like",
                    )
                    headcount_plan.append(headcount_row)
                    plan_lookup[(version["version_id"], scenario["scenario_id"], period["planning_period_id"], department["department_id"])] = headcount_row

                    workforce_plan_lines.append(
                        with_meta(
                            {
                                "workforce_plan_line_id": make_id("WPL", len(workforce_plan_lines) + 1, 8),
                                "headcount_plan_id": hcp_id,
                                "version_id": version["version_id"],
                                "scenario_id": scenario["scenario_id"],
                                "planning_period_id": period["planning_period_id"],
                                "site_id": department["site_id"],
                                "adaptive_department_id": f"ADPT-{department['department_id']}",
                                "job_family_id": family_id,
                                "line_type": "department_job_family",
                                "planned_fte": money(float(planned_headcount)),
                                "planned_hours": hours(planned_headcount * 173.33),
                                "planning_note": family_by_id[family_id]["job_family_name"],
                            },
                            "workday_adaptive_like",
                        )
                    )

                    labor_budget_id = make_id("LABB", len(labor_budget) + 1, 8)
                    labor_budget.append(
                        with_meta(
                            {
                                "labor_budget_id": labor_budget_id,
                                "headcount_plan_id": hcp_id,
                                "version_id": version["version_id"],
                                "scenario_id": scenario["scenario_id"],
                                "planning_period_id": period["planning_period_id"],
                                "account_id": "ACCT-WAGES",
                                "level_id": f"LVL-{department['department_id']}",
                                "site_id": department["site_id"],
                                "adaptive_department_id": f"ADPT-{department['department_id']}",
                                "budget_hours": hours(planned_headcount * 173.33),
                                "budget_amount": money(planned_labor),
                                "currency": "USD",
                            },
                            "workday_adaptive_like",
                        )
                    )
                    budget_lookup[hcp_id] = labor_budget_id
                    compensation_plan.append(
                        with_meta(
                            {
                                "compensation_plan_id": make_id("COMPPLAN", len(compensation_plan) + 1, 8),
                                "version_id": version["version_id"],
                                "scenario_id": scenario["scenario_id"],
                                "planning_period_id": period["planning_period_id"],
                                "site_id": department["site_id"],
                                "adaptive_department_id": f"ADPT-{department['department_id']}",
                                "job_family_id": family_id,
                                "merit_assumption_pct": pct(0.035 if month >= 4 else 0.0),
                                "average_monthly_compensation": money(planned_labor / max(planned_headcount, 1)),
                                "shift_differential_assumption": money(175 if family_id in {"JF-MFG", "JF-LAB"} else 40),
                            },
                            "workday_adaptive_like",
                        )
                    )
                    if open_positions > 0 and month >= 6:
                        hiring_plan.append(
                            with_meta(
                                {
                                    "hiring_plan_id": make_id("HPL", len(hiring_plan) + 1, 7),
                                    "version_id": version["version_id"],
                                    "scenario_id": scenario["scenario_id"],
                                    "planning_period_id": period["planning_period_id"],
                                    "site_id": department["site_id"],
                                    "adaptive_department_id": f"ADPT-{department['department_id']}",
                                    "job_family_id": family_id,
                                    "planned_hires": str(min(open_positions, 3)),
                                    "hire_type": "replacement" if actual else "growth",
                                    "expected_start_date": period["period_start_date"],
                                },
                                "workday_adaptive_like",
                            )
                        )
                    attrition_count = 1 if rng.random() < (0.08 if family_id in {"JF-MFG", "JF-QUAL"} else 0.035) else 0
                    attrition_plan.append(
                        with_meta(
                            {
                                "attrition_plan_id": make_id("APL", len(attrition_plan) + 1, 7),
                                "version_id": version["version_id"],
                                "scenario_id": scenario["scenario_id"],
                                "planning_period_id": period["planning_period_id"],
                                "site_id": department["site_id"],
                                "adaptive_department_id": f"ADPT-{department['department_id']}",
                                "job_family_id": family_id,
                                "planned_attrition": str(attrition_count),
                                "attrition_assumption_pct": pct(attrition_count / max(planned_headcount, 1)),
                                "risk_category": "controlled_role" if family_id in {"JF-MFG", "JF-QUAL", "JF-LAB"} else "standard",
                            },
                            "workday_adaptive_like",
                        )
                    )
                    overtime_forecast.append(
                        with_meta(
                            {
                                "overtime_forecast_id": make_id("OTF", len(overtime_forecast) + 1, 8),
                                "version_id": version["version_id"],
                                "scenario_id": scenario["scenario_id"],
                                "planning_period_id": period["planning_period_id"],
                                "site_id": department["site_id"],
                                "adaptive_department_id": f"ADPT-{department['department_id']}",
                                "forecast_overtime_hours": hours(planned_overtime / 58),
                                "forecast_overtime_cost": money(planned_overtime),
                                "driver": "vacancy" if open_positions else "production_volume",
                            },
                            "workday_adaptive_like",
                        )
                    )
                    benefits_amount = planned_labor * 0.18
                    taxes_amount = planned_labor * 0.082
                    benefits_forecast.append(
                        with_meta(
                            {
                                "benefits_forecast_id": make_id("BFC", len(benefits_forecast) + 1, 8),
                                "version_id": version["version_id"],
                                "scenario_id": scenario["scenario_id"],
                                "planning_period_id": period["planning_period_id"],
                                "site_id": department["site_id"],
                                "adaptive_department_id": f"ADPT-{department['department_id']}",
                                "benefits_rate_pct": pct(0.18),
                                "forecast_benefits_cost": money(benefits_amount),
                            },
                            "workday_adaptive_like",
                        )
                    )
                    payroll_tax_forecast.append(
                        with_meta(
                            {
                                "payroll_tax_forecast_id": make_id("PTF", len(payroll_tax_forecast) + 1, 8),
                                "version_id": version["version_id"],
                                "scenario_id": scenario["scenario_id"],
                                "planning_period_id": period["planning_period_id"],
                                "site_id": department["site_id"],
                                "adaptive_department_id": f"ADPT-{department['department_id']}",
                                "payroll_tax_rate_pct": pct(0.082),
                                "forecast_payroll_tax_cost": money(taxes_amount),
                            },
                            "workday_adaptive_like",
                        )
                    )
                    total_budget = planned_labor + planned_overtime + benefits_amount + taxes_amount
                    department_budget.append(
                        with_meta(
                            {
                                "department_budget_id": make_id("DBUD", len(department_budget) + 1, 8),
                                "version_id": version["version_id"],
                                "scenario_id": scenario["scenario_id"],
                                "planning_period_id": period["planning_period_id"],
                                "site_id": department["site_id"],
                                "adaptive_department_id": f"ADPT-{department['department_id']}",
                                "labor_budget_amount": money(planned_labor),
                                "overtime_budget_amount": money(planned_overtime),
                                "benefits_budget_amount": money(benefits_amount),
                                "payroll_tax_budget_amount": money(taxes_amount),
                                "total_department_budget": money(total_budget),
                            },
                            "workday_adaptive_like",
                        )
                    )
                    seed_key = (version["version_id"], scenario["scenario_id"], period["planning_period_id"], department["site_id"])
                    site_workforce_forecast_seed[seed_key]["headcount"] += planned_headcount
                    site_workforce_forecast_seed[seed_key]["labor"] += total_budget
                    site_workforce_forecast_seed[seed_key]["overtime"] += planned_overtime

    site_workforce_forecast = [
        with_meta(
            {
                "site_workforce_forecast_id": make_id("SWF", index + 1, 8),
                "version_id": version_id,
                "scenario_id": scenario_id,
                "planning_period_id": period_id,
                "site_id": site_id,
                "forecast_headcount": str(int(values["headcount"])),
                "forecast_labor_cost": money(values["labor"]),
                "forecast_overtime_cost": money(values["overtime"]),
                "vacancy_risk_score": money(min(100, 25 + values["overtime"] / max(values["labor"], 1) * 320)),
            },
            "workday_adaptive_like",
        )
        for index, ((version_id, scenario_id, period_id, site_id), values) in enumerate(site_workforce_forecast_seed.items())
    ]

    plan_actual_bridge: list[dict[str, Any]] = []
    variance_explanations: list[dict[str, Any]] = []
    for period in planning_periods[:5]:
        for department in departments:
            hcp = plan_lookup[("VER-FY26-BUD", "SCN-BASE", period["planning_period_id"], department["department_id"])]
            actual = actual_headcount.get((department["site_id"], department["department_id"], department["primary_job_family_id"]), 0)
            actual_labor = monthly_labor_by_department.get(department["department_id"], actual * 7600)
            planned_labor = next(row for row in labor_budget if row["headcount_plan_id"] == hcp["headcount_plan_id"])
            variance_amount = actual_labor - float(planned_labor["budget_amount"])
            variance_pct = variance_amount / max(float(planned_labor["budget_amount"]), 1)
            bridge_id = make_id("PAB", len(plan_actual_bridge) + 1, 8)
            plan_actual_bridge.append(
                with_meta(
                    {
                        "plan_actual_bridge_id": bridge_id,
                        "headcount_plan_id": hcp["headcount_plan_id"],
                        "labor_budget_id": planned_labor["labor_budget_id"],
                        "version_id": hcp["version_id"],
                        "scenario_id": hcp["scenario_id"],
                        "planning_period_id": period["planning_period_id"],
                        "site_id": department["site_id"],
                        "adaptive_department_id": f"ADPT-{department['department_id']}",
                        "source_department_id": department["department_id"],
                        "account_id": "ACCT-WAGES",
                        "planned_headcount": hcp["planned_headcount"],
                        "actual_headcount": str(actual),
                        "planned_labor_cost": planned_labor["budget_amount"],
                        "actual_labor_cost": money(actual_labor),
                        "variance_amount": money(variance_amount),
                        "variance_pct": pct(variance_pct),
                        "actual_source_system": "adp_like",
                    },
                    "workday_adaptive_like",
                )
            )
            if abs(variance_pct) > 0.04:
                variance_explanations.append(
                    with_meta(
                        {
                            "variance_explanation_id": make_id("VAR", len(variance_explanations) + 1, 8),
                            "plan_actual_bridge_id": bridge_id,
                            "version_id": hcp["version_id"],
                            "scenario_id": hcp["scenario_id"],
                            "planning_period_id": period["planning_period_id"],
                            "site_id": department["site_id"],
                            "adaptive_department_id": f"ADPT-{department['department_id']}",
                            "variance_driver": rng.choice(["rate", "headcount", "overtime", "vacancy", "timing"]),
                            "owner": rng.choice(["Finance", "HR", "Operations"]),
                            "explanation_text": "Variance driven by staffing mix, overtime coverage, or hiring timing.",
                            "mitigation_action": rng.choice(["review hiring slate", "adjust forecast", "monitor overtime", "confirm backfill timing"]),
                        },
                        "workday_adaptive_like",
                    )
                )

    tables = {
        "adaptive_versions": adaptive_versions,
        "adaptive_scenarios": adaptive_scenarios,
        "adaptive_accounts": adaptive_accounts,
        "adaptive_levels": adaptive_levels,
        "adaptive_departments": adaptive_departments,
        "adaptive_planning_periods": planning_periods,
        "adaptive_headcount_plan": headcount_plan,
        "adaptive_workforce_plan_lines": workforce_plan_lines,
        "adaptive_labor_budget": labor_budget,
        "adaptive_compensation_plan": compensation_plan,
        "adaptive_hiring_plan": hiring_plan,
        "adaptive_attrition_plan": attrition_plan,
        "adaptive_overtime_forecast": overtime_forecast,
        "adaptive_benefits_forecast": benefits_forecast,
        "adaptive_payroll_tax_forecast": payroll_tax_forecast,
        "adaptive_department_budget": department_budget,
        "adaptive_site_workforce_forecast": site_workforce_forecast,
        "adaptive_plan_actual_bridge": plan_actual_bridge,
        "adaptive_variance_explanations": variance_explanations,
    }
    for table_name in ADAPTIVE_TABLES:
        write_csv(csv_path("workday_adaptive", table_name, root), tables[table_name])
    return tables


def generate_all(
    seed: int = 20260529,
    root: Path | None = None,
    scale: int | None = 1,
    profile: str = "demo",
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    root = root or data_root()
    resolved = resolve_profile(profile, scale_override=scale, start_date_override=start_date, end_date_override=end_date)
    ensure_data_roots(root)
    adp_tables = generate_adp(seed=seed, root=root)
    adaptive_tables = generate_adaptive(seed=seed, root=root, adp_tables=adp_tables)
    run_id = f"historical_{resolved.name}_{seed}_{resolved.scale}"
    _apply_historical_metadata(root, resolved.start_date, resolved.end_date, seed, run_id)
    semantics_manifest = apply_historical_date_semantics(root, resolved.start_date, resolved.end_date, run_id)
    inventory = table_inventory(root)
    status = {
        "generation_run_id": run_id,
        "generation_mode": "historical_baseline",
        "random_seed": seed,
        "generated_at": now_utc_iso(),
        "status": "completed",
        "profile": profile_as_dict(resolved),
        "start_date": resolved.start_date.isoformat(),
        "end_date": resolved.end_date.isoformat(),
        "scale": resolved.scale,
        "source_systems": ["adp_like", "workday_adaptive_like"],
        "tables_written": inventory,
        "row_counts": {row["table_name"]: row["row_count"] for row in inventory},
        "data_root": str(root),
        "historical_semantics": {
            "manifest_path": str(metadata_root(root) / "historical_semantics_manifest.json"),
            "table_count": len(semantics_manifest["tables"]),
        },
    }
    write_generation_status(status, root)
    write_json(metadata_root(root) / "source_freshness.json", status)
    append_run_history(
        {
            "run_id": status["generation_run_id"],
            "run_type": "generation",
            "mode": "historical_baseline",
            "status": "completed",
            "generated_at": status["generated_at"],
            "row_count": sum(row["row_count"] for row in inventory),
            "table_count": len(inventory),
            "errors": 0,
            "warnings": 0,
            "extraction_batch_id": "",
        },
        root,
    )
    return {
        "adp": adp_tables,
        "workday_adaptive": adaptive_tables,
        "status": status,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate deterministic HR workforce simulator seed data.")
    parser.add_argument("--output-root", default=str(data_root()), help="Root folder for generated synthetic data.")
    parser.add_argument("--seed", type=int, default=20260529, help="Deterministic random seed.")
    parser.add_argument("--scale", type=int, default=None, help="Override the named profile scale.")
    parser.add_argument("--profile", choices=["demo", "small", "medium", "large", "enterprise"], default="demo")
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--end-date", default=None)
    args = parser.parse_args()

    result = generate_all(
        seed=args.seed,
        root=Path(args.output_root),
        scale=args.scale,
        profile=args.profile,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    table_count = len(result["status"]["tables_written"])
    row_count = sum(row["row_count"] for row in result["status"]["tables_written"])
    print(f"Generated {row_count} rows across {table_count} source tables in {Path(args.output_root)}.")


if __name__ == "__main__":
    main()
