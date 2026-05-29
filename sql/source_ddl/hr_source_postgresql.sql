-- Optional PostgreSQL persistence for the HR Workforce Planning source simulator.
-- CSV/JSON remains the default runtime mode. These tables store one JSONB payload
-- per source row so schema drift can be preserved without frequent migrations.

create schema if not exists adp_like;
create schema if not exists workday_adaptive_like;
create schema if not exists simulator_metadata;

create table if not exists simulator_metadata.metadata_documents (
    document_name text primary key,
    payload jsonb not null,
    updated_at timestamptz not null default now()
);

create table if not exists simulator_metadata.run_history (
    run_id text primary key,
    run_type text,
    status text,
    generated_at text,
    payload jsonb not null,
    loaded_at timestamptz not null default now()
);

create table if not exists simulator_metadata.export_manifests (
    extraction_batch_id text primary key,
    generated_at text,
    file_count integer not null default 0,
    row_count integer not null default 0,
    payload jsonb not null,
    loaded_at timestamptz not null default now()
);

do $$
declare
    source_table text;
begin
    foreach source_table in array array[
        'adp_companies',
        'adp_sites',
        'adp_departments',
        'adp_job_families',
        'adp_job_profiles',
        'adp_positions',
        'adp_workers',
        'adp_worker_assignments',
        'adp_managers',
        'adp_employment_status_history',
        'adp_compensation',
        'adp_payroll_runs',
        'adp_pay_statements',
        'adp_pay_statement_lines',
        'adp_earnings',
        'adp_deductions',
        'adp_taxes',
        'adp_benefit_enrollments',
        'adp_timecards',
        'adp_timecard_lines',
        'adp_attendance_events',
        'adp_absence_requests',
        'adp_pto_balances',
        'adp_shift_schedules',
        'adp_overtime_events',
        'adp_hiring_events',
        'adp_termination_events',
        'adp_transfer_events',
        'adp_promotion_events',
        'adp_performance_reviews',
        'adp_training_records',
        'adp_compliance_certifications'
    ] loop
        execute format(
            'create table if not exists adp_like.%I (
                source_row_id bigserial primary key,
                source_system text,
                ingestion_batch_id text,
                extracted_at text,
                record_status text,
                payload jsonb not null,
                loaded_at timestamptz not null default now()
            )',
            source_table
        );
        execute format(
            'create index if not exists %I on adp_like.%I (ingestion_batch_id)',
            source_table || '_ingestion_batch_id_idx',
            source_table
        );
        execute format(
            'create index if not exists %I on adp_like.%I using gin (payload)',
            source_table || '_payload_gin_idx',
            source_table
        );
    end loop;
end $$;

do $$
declare
    source_table text;
begin
    foreach source_table in array array[
        'adaptive_versions',
        'adaptive_scenarios',
        'adaptive_accounts',
        'adaptive_levels',
        'adaptive_departments',
        'adaptive_planning_periods',
        'adaptive_headcount_plan',
        'adaptive_workforce_plan_lines',
        'adaptive_labor_budget',
        'adaptive_compensation_plan',
        'adaptive_hiring_plan',
        'adaptive_attrition_plan',
        'adaptive_overtime_forecast',
        'adaptive_benefits_forecast',
        'adaptive_payroll_tax_forecast',
        'adaptive_department_budget',
        'adaptive_site_workforce_forecast',
        'adaptive_plan_actual_bridge',
        'adaptive_variance_explanations'
    ] loop
        execute format(
            'create table if not exists workday_adaptive_like.%I (
                source_row_id bigserial primary key,
                source_system text,
                ingestion_batch_id text,
                extracted_at text,
                record_status text,
                payload jsonb not null,
                loaded_at timestamptz not null default now()
            )',
            source_table
        );
        execute format(
            'create index if not exists %I on workday_adaptive_like.%I (ingestion_batch_id)',
            source_table || '_ingestion_batch_id_idx',
            source_table
        );
        execute format(
            'create index if not exists %I on workday_adaptive_like.%I using gin (payload)',
            source_table || '_payload_gin_idx',
            source_table
        );
    end loop;
end $$;
