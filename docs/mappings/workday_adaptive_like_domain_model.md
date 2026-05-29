# Workday Adaptive-Like Domain Model

## Modeling Approach

The Adaptive-like side represents workforce planning, headcount planning, labor planning, compensation planning, scenario planning, budgets, forecasts, and plan/actual bridge data.

All tables should include source metadata fields defined in the simulator contract.

## Planning Structure Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adaptive_versions` | Planning version | `version_id` | Budget, forecast, working forecast, board case, downside/upside |
| `adaptive_scenarios` | Scenario | `scenario_id` | Base, growth, hiring freeze, turnover spike, overtime mitigation |
| `adaptive_accounts` | Planning account | `account_id` | Salary, wages, overtime, taxes, benefits, contractors, training |
| `adaptive_levels` | Planning level | `level_id` | Company, region, site, department, cost center |
| `adaptive_departments` | Planning department | `adaptive_department_id` | Planning view of departments, mapped to ADP-like departments |
| `adaptive_planning_periods` | Fiscal period | `planning_period_id` | Month, quarter, fiscal year, period start/end |

Planning structure requirements:

- Versions and scenarios must be distinguishable.
- Planning periods must follow the configured fiscal calendar.
- Departments and levels should be mappable to ADP-like company/site/department entities.
- Accounts should support finance and HR views of workforce cost.

## Workforce Planning Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adaptive_headcount_plan` | Version/scenario/period/site/department/job family | `headcount_plan_id` | Planned headcount, open roles, filled roles, vacancy assumptions |
| `adaptive_workforce_plan_lines` | Detailed planning line | `workforce_plan_line_id` | Position/job profile-level planning line |
| `adaptive_hiring_plan` | Planned hires | `hiring_plan_id` | Planned start date, role, site, department, replacement/growth |
| `adaptive_attrition_plan` | Planned attrition | `attrition_plan_id` | Expected exits, turnover assumptions, risk category |
| `adaptive_site_workforce_forecast` | Site-period forecast | `site_workforce_forecast_id` | Site-level staffing and cost outlook |

Workforce planning requirements:

- Headcount plans should tie to department, site, job family, and period.
- Hiring and attrition plans should explain planned net headcount movement.
- Site forecasts should surface vacancy, overtime, and critical-role pressure.

## Labor and Compensation Planning Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adaptive_labor_budget` | Version/scenario/period/account/level | `labor_budget_id` | Labor budget amount and hours |
| `adaptive_compensation_plan` | Compensation assumption | `compensation_plan_id` | Merit, hourly rate, salary, shift differential assumptions |
| `adaptive_overtime_forecast` | Overtime forecast line | `overtime_forecast_id` | Hours, premium rate, operational driver |
| `adaptive_benefits_forecast` | Benefits forecast line | `benefits_forecast_id` | Employer benefit cost assumptions |
| `adaptive_payroll_tax_forecast` | Tax forecast line | `payroll_tax_forecast_id` | Employer payroll tax assumptions |
| `adaptive_department_budget` | Department budget line | `department_budget_id` | Department-level workforce budget rollup |

Labor planning requirements:

- Labor budget should be connected to headcount, compensation, and overtime assumptions.
- Benefits and payroll tax forecasts should be separable from direct wages.
- Department budgets should roll up by level, account, period, version, and scenario.

## Plan/Actual and Variance Tables

| Table | Grain | Primary key | Notes |
| --- | --- | --- | --- |
| `adaptive_plan_actual_bridge` | Version/scenario/period/site/department/account | `plan_actual_bridge_id` | Planned amount, actual amount, variance, source references |
| `adaptive_variance_explanations` | Variance explanation | `variance_explanation_id` | Driver, owner, narrative, mitigation |

Bridge requirements:

- Actual values should be sourced from ADP-like payroll, headcount, timecard, absence, and training outputs.
- Bridge rows should preserve planning version and scenario context.
- Variances should be explainable by headcount, rate, overtime, vacancy, benefit, tax, or timing drivers.

## Scenario Examples

| Scenario | Business behavior |
| --- | --- |
| Base forecast | Current operating plan and expected hiring pace |
| Hiring acceleration | Increased manufacturing operators and quality technicians |
| Hiring freeze | Delayed backfills and rising overtime |
| Turnover spike | Higher voluntary exits in controlled manufacturing roles |
| Overtime mitigation | Adds hires or shift coverage to reduce overtime premiums |
| New site ramp | Increased headcount and training demand for a site expansion |

## Version Examples

| Version | Usage |
| --- | --- |
| FY Budget | Board-approved annual budget |
| Q1 Forecast | Updated forecast after first quarter actuals |
| Q2 Forecast | Updated forecast with revised staffing and labor cost |
| Working Forecast | Finance and HR working copy |
| Downside Case | Slower hiring or demand softness |
| Upside Case | Higher production volume and overtime pressure |

## Source Freshness and Batch Semantics

Adaptive-like generated tables should support:

- Version-level refresh events.
- Scenario revisions.
- Forecast updates.
- Source report extraction timestamps.
- Batch-level row counts and validation status.
- Late changes to planning assumptions.

