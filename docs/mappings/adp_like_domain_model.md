# ADP-Like Domain Model

## Modeling Approach

The ADP-like side represents HR, payroll, time, labor, benefits, and worker lifecycle source data. It should behave like a secured enterprise workforce source without using real credentials or real employee data.

All tables should include source metadata fields defined in the simulator contract.

## Core Organization Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adp_companies` | Company/legal entity | `company_id` | Parent source entity for all worker and payroll records |
| `adp_sites` | Physical site | `site_id` | Includes country, region, timezone, currency, and manufacturing flags |
| `adp_departments` | Department | `department_id` | Tied to company/site and planning department mapping |
| `adp_job_families` | Job family | `job_family_id` | Manufacturing, Quality, Lab, Supply Chain, Finance, Regulatory, Clinical Ops |
| `adp_job_profiles` | Job profile | `job_profile_id` | Role title, job level, exempt/non-exempt, controlled role flag |
| `adp_positions` | Position | `position_id` | Planned and actual seat ownership, open/filled status |
| `adp_managers` | Manager relationship | `manager_relationship_id` | Effective-dated worker-to-manager relationships |

## Worker Lifecycle Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adp_workers` | Worker/person | `worker_id` | Synthetic employee/person record with stable worker number |
| `adp_worker_assignments` | Worker assignment period | `assignment_id` | Effective-dated company/site/department/position assignment |
| `adp_employment_status_history` | Worker status event | `employment_status_history_id` | Active, leave, terminated, retired, corrected |
| `adp_hiring_events` | Hire event | `hiring_event_id` | New hire, rehire, expected start date, recruiting source |
| `adp_termination_events` | Termination event | `termination_event_id` | Voluntary/involuntary reason, last day worked |
| `adp_transfer_events` | Transfer event | `transfer_event_id` | Site, department, manager, or position movement |
| `adp_promotion_events` | Promotion event | `promotion_event_id` | Job level, title, compensation impact |
| `adp_performance_reviews` | Review event | `performance_review_id` | Rating, review cycle, calibration flag |

Lifecycle requirements:

- Active workers should have one current assignment.
- Terminated workers should have closed assignments.
- Transfers should create assignment history.
- Promotions should create compensation and job profile changes when applicable.
- Manager changes should remain effective-dated.

## Compensation and Payroll Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adp_compensation` | Worker compensation period | `compensation_id` | Base rate, salary/hourly, currency, frequency, effective dates |
| `adp_payroll_runs` | Payroll run | `payroll_run_id` | Pay period, company, run status, check date |
| `adp_pay_statements` | Worker pay statement | `pay_statement_id` | Gross, deductions, taxes, net, retro flag |
| `adp_pay_statement_lines` | Pay line | `pay_statement_line_id` | Earning/deduction/tax line-level detail |
| `adp_earnings` | Earning code reference | `earning_code_id` | Regular, overtime, shift differential, bonus, retro |
| `adp_deductions` | Deduction code reference | `deduction_code_id` | Benefits, retirement, garnishment, other deductions |
| `adp_taxes` | Tax code reference | `tax_code_id` | Federal, state, local, country-specific tax categories |

Payroll requirements:

- Pay statement lines must reconcile to statement totals.
- Pay statements must belong to valid payroll runs.
- Retro adjustments must reference prior pay periods.
- Manufacturing hourly workers should have time-driven pay.
- Salaried workers should still appear in payroll runs.

## Benefits, Time, Labor, and Absence Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adp_benefit_enrollments` | Worker benefit enrollment | `benefit_enrollment_id` | Plan, tier, coverage dates, employee/employer cost |
| `adp_timecards` | Worker pay-period timecard | `timecard_id` | Worker, period, approval status, correction flag |
| `adp_timecard_lines` | Timecard day/pay code line | `timecard_line_id` | Work date, pay code, hours, shift, department allocation |
| `adp_attendance_events` | Attendance exception | `attendance_event_id` | Late arrival, missed punch, no-show, excused absence |
| `adp_absence_requests` | Absence request | `absence_request_id` | PTO, sick, leave, status, approval |
| `adp_pto_balances` | Worker balance period | `pto_balance_id` | Accrued, used, adjusted, ending balance |
| `adp_shift_schedules` | Worker shift assignment | `shift_schedule_id` | Shift, start/end, site, department |
| `adp_overtime_events` | Overtime event | `overtime_event_id` | Weekly excess, approved overtime, premium rate |

Time and labor requirements:

- Timecards must tie to active workers.
- Overtime should align with weekly hours and pay codes.
- Shift schedules should reflect site-level manufacturing patterns.
- Timecard corrections should update `updated_at` and preserve source correction behavior.
- PTO balances should not go negative unless explicitly flagged as an intentional anomaly.

## Training and Compliance Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adp_training_records` | Worker training completion | `training_record_id` | Course, completion date, expiration, status |
| `adp_compliance_certifications` | Worker certification | `compliance_certification_id` | GMP, safety, clean room, controlled manufacturing credentials |

Training requirements:

- Controlled manufacturing roles should require compliance records.
- Expired training should affect compliance rate metrics.
- Site-level training renewals should create realistic operational risk.

## Source Freshness and Batch Semantics

ADP-like generated tables should support:

- Daily refresh semantics.
- Historical sync and correction behavior.
- Late-arriving payroll or timecard changes.
- Batch-level extraction timestamps.
- Watermarks on `created_at`, `updated_at`, and `extracted_at`.

## Suggested Initial Row Volumes

These are planning targets, not first-pass implementation requirements:

| Domain | Seed target |
| --- | ---: |
| Workers | 1,800 to 2,500 |
| Positions | 2,200 to 3,000 |
| Departments | 70 to 110 |
| Payroll runs | 18 to 36 months |
| Pay statements | One per active worker per pay period |
| Timecards | Hourly workers per pay period |
| Timecard lines | Daily/pay-code detail |
| Training records | 3 to 12 per controlled worker |

