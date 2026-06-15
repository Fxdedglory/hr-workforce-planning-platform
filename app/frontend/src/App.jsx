import { useEffect, useMemo, useRef, useState } from 'react';
import {
  API_BASE_URL,
  getPositionContext,
  getWorkerAssignmentContext,
  loadCriticalSimulatorData,
  loadDashboardDetailData,
  loadSectionData,
  deleteControlPlaneRolePermission,
  deleteControlPlaneUserRole,
  getControlPlaneAuditEvents,
  postApprovalApprove,
  postApprovalReject,
  postBenefitPlanCommit,
  postBenefitPlanPreview,
  postCompensationChangeSubmit,
  postControlPlaneRole,
  postControlPlaneRoleDeactivate,
  postControlPlaneRolePermission,
  postControlPlaneUser,
  postControlPlaneUserRole,
  postIntegrationConnection,
  postIntegrationEventMapping,
  postIntegrationEventMappingStatus,
  postIntegrationSyncJob,
  postIntegrationSyncRun,
  postIntegrationSyncRunCancel,
  postIntegrationStatus,
  postReportExport,
  postReportQuery,
  postSavedReport,
  postSavedReportDeactivate,
  postSavedReportExport,
  postSavedReportRun,
  postEmployeeEnrollmentCommit,
  postEmployeeEnrollmentPreview,
  postEnrollmentPeriodCommit,
  postEnrollmentPeriodPreview,
  postGenerationAction,
  getWorkflowTimeline,
  postForecastScenarioCommit,
  postForecastScenarioCompare,
  postForecastScenarioPreview,
  postForecastScenarioPromote,
  postHeadcountPlanApprove,
  postHeadcountPlanCommit,
  postHeadcountPlanLineUpdate,
  postHeadcountPlanPreview,
  postHeadcountPlanReject,
  postHeadcountPlanSubmit,
  postLifeEventApprove,
  postLifeEventCommit,
  postLifeEventDeny,
  postLifeEventPreview,
  postLeaveOfAbsenceSubmit,
  postLeaveReturn,
  postManagerChangeSubmit,
  postOnboardingTaskCommit,
  postOnboardingTaskComplete,
  postOnboardingTaskPreview,
  postOnboardingTaskReminder,
  postPositionStaffingCommit,
  postPositionStaffingPreview,
  postPtoAbsenceDecision,
  postPtoAbsenceRequest,
  postOvertimeRequestApprove,
  postOvertimeRequestCommit,
  postOvertimeRequestDeny,
  postOvertimeRequestPreview,
  postPayrollAdjustmentCommit,
  postPayrollAdjustmentPreview,
  postPayrollRunApprove,
  postPayrollRunCalculate,
  postPayrollRunCommit,
  postPayrollRunPreview,
  postPayrollRunProcess,
  postPayrollRunReject,
  postPayrollRunSubmit,
  postLaborBudgetApprove,
  postLaborBudgetCommit,
  postLaborBudgetLineUpdate,
  postLaborBudgetPreview,
  postLaborBudgetReject,
  postLaborBudgetSubmit,
  postPlanVsActualExport,
  postPlanVsActualReport,
  postPromotionSubmit,
  postRehireSubmit,
  postScheduleBlockCancel,
  postScheduleBlockCreate,
  postScheduleBlockUpdate,
  postScheduleAssignmentCommit,
  postTalentCandidateAdvance,
  postTalentCandidateCommit,
  postTalentCandidatePreview,
  postTalentCandidateReject,
  postTalentOfferAccept,
  postTalentOfferCommit,
  postTalentOfferDecline,
  postTalentOfferPreview,
  postTalentRequisitionCommit,
  postTalentRequisitionPreview,
  postTimecardApprove,
  postTimecardOverride,
  postTimecardReject,
  postTimecardSubmit,
  postTrainingAssignmentCommit,
  postTrainingAssignmentComplete,
  postTrainingAssignmentPreview,
  postTrainingCertificationCommit,
  postTrainingCertificationPreview,
  postTrainingCertificationRenew,
  postTrainingCourseCommit,
  postTrainingCoursePreview,
  postTrainingReminder,
  postWorkerTerminationCommit,
  postWorkerTerminationPreview,
  postWorkerTransferCommit,
  postWorkerTransferPreview,
  postWorkScheduleCommit,
  postWorkSchedulePreview,
  putControlPlaneRole,
  putControlPlaneUserEmployeeLink,
  putControlPlaneUserStatus,
  putIntegrationConnection,
  putIntegrationEventMapping,
  putSecuritySettings,
  postSimulatorAction,
} from './api.js';
import { fallbackData } from './mockData.js';

const navGroups = [
  {
    label: 'Workforce',
    items: [
      { label: 'Dashboard', icon: 'dashboard' },
      { label: 'Workers', icon: 'workers' },
      { label: 'Departments', icon: 'departments' },
      { label: 'Positions', icon: 'positions' },
    ],
  },
  {
    label: 'Compensation & Time',
    items: [
      { label: 'Payroll', icon: 'payroll' },
      { label: 'Time & Attendance', icon: 'time' },
      { label: 'Benefits', icon: 'benefits' },
      { label: 'PTO / Absence', icon: 'calendar' },
    ],
  },
  {
    label: 'Talent',
    items: [
      { label: 'Hiring & Terminations', icon: 'hiring' },
      { label: 'Training / Compliance', icon: 'training' },
    ],
  },
  {
    label: 'Planning & Analytics',
    items: [
      { label: 'Headcount Planning', icon: 'headcount' },
      { label: 'Labor Budget', icon: 'budget' },
      { label: 'Forecast Scenarios', icon: 'forecast' },
      { label: 'Plan vs Actual', icon: 'variance' },
    ],
  },
  {
    label: 'System',
    items: [
      { label: 'Reports / Exports', icon: 'exports' },
      { label: 'Administration', icon: 'administration' },
    ],
  },
];

const sectionRoutes = {
  Dashboard: '/dashboard',
  Workers: '/workers',
  Departments: '/departments',
  Positions: '/positions',
  Payroll: '/payroll',
  'Time & Attendance': '/time-attendance',
  Benefits: '/benefits',
  'PTO / Absence': '/pto-absence',
  'Hiring & Terminations': '/hiring-terminations',
  'Training / Compliance': '/training-compliance',
  'Headcount Planning': '/headcount-planning',
  'Labor Budget': '/labor-budget',
  'Forecast Scenarios': '/forecast-scenarios',
  'Plan vs Actual': '/plan-vs-actual',
  'Reports / Exports': '/exports',
  Administration: '/administration',
};

const routeToSection = Object.entries(sectionRoutes).reduce((acc, [section, route]) => {
  acc[route] = section;
  return acc;
}, {});

const routeAliases = {
  '/health': 'Administration',
};

const sectionDescriptions = {
  Dashboard: 'Enterprise workforce operating view for Evergen HR and planning teams.',
  Workers: 'Employee master records from the connected workforce source data.',
  Departments: 'Department, site, and cost-center structure for workforce planning.',
  Positions: 'Position inventory with guarded staffing preview and commit workflow.',
  Payroll: 'Payroll run and pay statement activity from source-system data.',
  'Time & Attendance': 'Approved time, overtime, and attendance activity.',
  Benefits: 'Benefit enrollment and coverage cost records.',
  'PTO / Absence': 'PTO balances and absence requests for workforce operations.',
  'Hiring & Terminations': 'Talent movement events across hires, exits, transfers, and promotions.',
  'Training / Compliance': 'Training completions and controlled-role compliance status.',
  'Headcount Planning': 'Planning headcount lines from the Adaptive-like planning model.',
  'Labor Budget': 'Labor budget details for planning and finance review.',
  'Forecast Scenarios': 'Planning versions and scenario assumptions.',
  'Plan vs Actual': 'Variance bridge between workforce source actuals and plan lines.',
  'Reports / Exports': 'Export center for source data batches and reporting files.',
  Administration: 'Readiness, API/storage status, guarded controls, and runtime details.',
};

const sectionGroupByLabel = navGroups.reduce((acc, group) => {
  group.items.forEach((item) => {
    acc[item.label] = group.label;
  });
  return acc;
}, {});

const routeContextByGroup = {
  Workforce: 'Core workforce records with guarded staffing and lifecycle workflows.',
  'Compensation & Time': 'Pay, time, absence, and benefit activity with workflow-specific saves.',
  Talent: 'Talent movement and compliance views backed by workflow rows.',
  'Planning & Analytics': 'Planning, forecast, and variance views for operational review.',
  System: 'Readiness, exports, audit, integration, and administration foundations.',
};

const actionFormSpecs = {
  'dashboard.exportReport': {
    page: 'Dashboard',
    buttonLabel: 'Export Report',
    modalTitle: 'Export Dashboard Report',
    missingReason: 'No scoped dashboard-report export workflow exists. The supported guarded export writes the full source batch from Reports / Exports.',
    fields: [
      ['report_type', 'Report type', 'select', true, ['Dashboard summary', 'Readiness snapshot', 'Workforce KPI pack'], 'export request.report_type', 'Requires scoped report template support.'],
      ['reporting_period', 'Reporting period', 'month', true, [], 'export request.period', 'Required once scoped reports exist.'],
      ['format', 'Format', 'select', true, ['PDF', 'CSV', 'XLSX'], 'export request.format', 'Requires approved template format.'],
      ['notes', 'Notes', 'textarea', false, [], 'export request.notes', 'Requires export request metadata.'],
    ],
  },
  'employee.add': {
    page: 'Dashboard / Workers',
    buttonLabel: 'Add Employee',
    modalTitle: 'Add Employee',
    missingReason: 'Generic employee creation is not implemented. Persisted hiring must use Positions > Staff position so worker, assignment, position, and audit rows stay consistent.',
    fields: [
      ['position_id', 'Open position', 'text', true, [], 'adp_positions.position_id', 'Must reference an open position and use the staffing workflow.'],
      ['worker_display_name', 'Employee name', 'text', true, [], 'adp_workers.worker_display_name', 'Required by staffing workflow.'],
      ['employee_type', 'Employee type', 'select', true, ['regular_full_time', 'regular_part_time', 'temporary'], 'adp_workers.employee_type', 'Must be supported source value.'],
      ['worker_type', 'Worker type', 'select', true, ['employee', 'contractor'], 'adp_workers.worker_type', 'Required by worker source row.'],
      ['home_country', 'Home country', 'text', true, [], 'adp_workers.home_country', 'Required by worker source row.'],
      ['effective_date', 'Effective date', 'date', true, [], 'adp_worker_assignments.effective_start_date', 'Must be ISO date.'],
    ],
  },
  'departments.add': {
    page: 'Departments',
    buttonLabel: 'Add Department',
    modalTitle: 'Add Department',
    missingReason: 'No department creation workflow exists for adp_departments, and adding departments requires approved company/site/budget validation.',
    fields: [
      ['department_name', 'Department name', 'text', true, [], 'adp_departments.department_name', 'Requires unique department validation.'],
      ['company_id', 'Company', 'text', true, [], 'adp_departments.company_id', 'Must match adp_companies.company_id.'],
      ['site_id', 'Primary site', 'text', true, [], 'adp_sites.site_id', 'Must match adp_sites.site_id.'],
      ['manager_worker_id', 'Manager worker', 'text', false, [], 'adp_departments.manager_worker_id', 'Must match active adp_workers row if supplied.'],
      ['notes', 'Notes', 'textarea', false, [], 'workforce_operations.metadata.notes', 'Requires department audit workflow.'],
    ],
  },
  'positions.add': {
    page: 'Positions',
    buttonLabel: 'Add Position',
    modalTitle: 'Add Position',
    missingReason: 'No standalone position/requisition creation workflow exists. Existing safe hiring starts from an already-open adp_positions row.',
    fields: [
      ['position_title', 'Position title', 'text', true, [], 'adp_positions.position_title', 'Requires position creation workflow.'],
      ['department_id', 'Department', 'text', true, [], 'adp_positions.department_id', 'Must match adp_departments.'],
      ['site_id', 'Site', 'text', true, [], 'adp_positions.site_id', 'Must match adp_sites.'],
      ['job_profile_id', 'Job profile', 'text', true, [], 'adp_positions.job_profile_id', 'Must match adp_job_profiles.'],
      ['planned_start_date', 'Target start date', 'date', true, [], 'adp_positions.effective_start_date', 'Must be ISO date.'],
      ['planned_fte', 'Planned FTE', 'number', true, [], 'adp_positions.fte', 'Must be greater than 0.'],
    ],
  },
  'positions.rowAction': {
    page: 'Positions',
    buttonLabel: 'View',
    modalTitle: 'Position Detail Action',
    missingReason: 'Filled and inactive position row actions are read-only. The only supported mutation on this page is guarded staffing for open positions.',
    fields: [
      ['position_id', 'Position ID', 'text', true, [], 'adp_positions.position_id', 'Read-only position context.'],
      ['position_status', 'Position status', 'text', true, [], 'adp_positions.position_status', 'Read-only source status.'],
      ['department_id', 'Department', 'text', false, [], 'adp_positions.department_id', 'Read-only source context.'],
      ['notes', 'Action notes', 'textarea', false, [], 'missing position_actions.notes', 'Requires approved position action workflow.'],
    ],
  },
  'payroll.run': {
    page: 'Payroll',
    buttonLabel: 'Run Payroll',
    modalTitle: 'Run Payroll',
    missingReason: 'No safe payroll-run workflow exists for adp_payroll_runs, adp_pay_statements, earnings, deductions, taxes, and lines. Existing payroll data is generated by simulator runs.',
    fields: [
      ['payroll_period', 'Payroll period', 'month', true, [], 'adp_payroll_runs.period_start_date / period_end_date', 'Requires approved pay calendar logic.'],
      ['pay_date', 'Pay date', 'date', true, [], 'adp_payroll_runs.check_date', 'Must align to pay calendar.'],
      ['employee_scope', 'Employee scope', 'select', true, ['All active employees', 'Department', 'Selected employees'], 'adp_pay_statements.worker_id', 'Requires approved scope selection.'],
      ['notes', 'Notes', 'textarea', false, [], 'workforce_operations.metadata.notes', 'Requires payroll run audit workflow.'],
    ],
  },
  'payroll.export': {
    page: 'Payroll',
    buttonLabel: 'Export Payroll',
    modalTitle: 'Export Payroll',
    missingReason: 'Scoped payroll export requests are not implemented yet. Use Reports / Exports > Create fresh export for the supported guarded full source-data batch.',
    fields: [
      ['report_type', 'Report type', 'text', true, [], 'payroll_report_requests.report_type', 'Scoped payroll report request table is not implemented.'],
      ['pay_period', 'Pay period', 'month', true, [], 'adp_payroll_runs.period_end_date', 'Requires scoped payroll export.'],
      ['format', 'Format', 'select', true, ['CSV', 'XLSX'], 'export template.format', 'Requires scoped payroll template support.'],
      ['include_lines', 'Include pay lines', 'checkbox', false, [], 'adp_pay_statement_lines', 'Requires scoped export file selection.'],
    ],
  },
  'payroll.rowAction': {
    page: 'Payroll',
    buttonLabel: 'View',
    modalTitle: 'Payroll Run Detail Action',
    missingReason: 'Payroll run row actions are read-only. No payroll reversal, approval, or pay-run mutation workflow exists.',
    fields: [
      ['payroll_run_id', 'Payroll run ID', 'text', true, [], 'adp_payroll_runs.payroll_run_id', 'Read-only pay-run context.'],
      ['pay_period', 'Pay period', 'text', true, [], 'adp_payroll_runs.period_start_date / period_end_date', 'Read-only source period.'],
      ['run_status', 'Run status', 'text', false, [], 'adp_payroll_runs.run_status', 'Read-only source status.'],
      ['notes', 'Action notes', 'textarea', false, [], 'missing payroll_actions.notes', 'Requires approved payroll action workflow.'],
    ],
  },
  'payroll.statementView': {
    page: 'Payroll',
    buttonLabel: 'View Pay Statement',
    modalTitle: 'View Pay Statement',
    missingReason: 'Pay statement detail is read-only from generated source data. No mutation is performed.',
    fields: [
      ['pay_statement_id', 'Pay statement ID', 'text', true, [], 'adp_pay_statements.pay_statement_id', 'Read-only statement ID.'],
      ['worker_id', 'Worker ID', 'text', true, [], 'adp_pay_statements.worker_id', 'Read-only worker reference.'],
      ['payroll_run_id', 'Payroll run ID', 'text', true, [], 'adp_pay_statements.payroll_run_id', 'Read-only run reference.'],
      ['gross_pay', 'Gross pay', 'number', false, [], 'adp_pay_statements.gross_pay', 'Read-only source amount.'],
      ['net_pay', 'Net pay', 'number', false, [], 'adp_pay_statements.net_pay', 'Read-only source amount.'],
    ],
  },
  'payroll.statementDownload': {
    page: 'Payroll',
    buttonLabel: 'Download Pay Statement',
    modalTitle: 'Download Pay Statement',
    missingReason: 'PDF pay statement generation is not implemented. This simulator can show source pay statement rows but does not materialize employee PDF documents.',
    fields: [
      ['pay_statement_id', 'Pay statement ID', 'text', true, [], 'adp_pay_statements.pay_statement_id', 'Required once PDF generation exists.'],
      ['format', 'Format', 'select', true, ['PDF'], 'pay_statement_exports.format', 'Requires PDF rendering workflow.'],
      ['notes', 'Notes', 'textarea', false, [], 'pay_statement_exports.notes', 'Requires pay statement export request metadata.'],
    ],
  },
  'payroll.statementEmail': {
    page: 'Payroll',
    buttonLabel: 'Email Pay Statement',
    modalTitle: 'Email Pay Statement',
    missingReason: 'Email delivery is not implemented. No notification provider or pay statement email workflow exists in the approved scope.',
    fields: [
      ['pay_statement_id', 'Pay statement ID', 'text', true, [], 'adp_pay_statements.pay_statement_id', 'Required once email delivery exists.'],
      ['worker_id', 'Worker ID', 'text', true, [], 'adp_workers.worker_id', 'Required for worker email lookup.'],
      ['message', 'Message', 'textarea', false, [], 'pay_statement_email_requests.message', 'Requires notification request table.'],
    ],
  },
  'time.calendar': {
    page: 'Time & Attendance',
    buttonLabel: 'View Calendar',
    modalTitle: 'View Attendance Calendar',
    missingReason: 'Calendar persistence is not required; this is a read-only planning view. No calendar-write endpoint exists for adp_timecards or adp_shift_schedules.',
    fields: [
      ['calendar_period', 'Calendar period', 'month', true, [], 'adp_timecards.period_start_date / period_end_date', 'Read-only filter only.'],
      ['employee_scope', 'Employee scope', 'select', true, ['All employees', 'Department', 'Selected employee'], 'adp_timecards.worker_id', 'Read-only filter only.'],
      ['detail_level', 'Detail level', 'select', true, ['Summary', 'Timecards', 'Attendance events'], 'adp_timecards / adp_attendance_events', 'Read-only filter only.'],
    ],
  },
  'time.approve': {
    page: 'Time & Attendance',
    buttonLabel: 'Approve Timesheets',
    modalTitle: 'Approve Timesheets',
    missingReason: 'No safe timecard approval workflow exists for adp_timecards approval_status updates and audit metadata.',
    fields: [
      ['pay_period', 'Pay period', 'month', true, [], 'adp_timecards.period_end_date', 'Requires pay-period validation.'],
      ['employee_scope', 'Employee scope', 'select', true, ['Pending only', 'Department', 'Selected employees'], 'adp_timecards.worker_id', 'Requires approved employee scope.'],
      ['approval_date', 'Approval date', 'date', true, [], 'adp_timecards.approval_status metadata', 'Must be ISO date.'],
      ['notes', 'Notes', 'textarea', false, [], 'workforce_operations.metadata.notes', 'Requires time approval audit workflow.'],
    ],
  },
  'benefits.openEnrollment': {
    page: 'Benefits',
    buttonLabel: 'Open Enrollment',
    modalTitle: 'Open Enrollment',
    missingReason: 'This action is implemented through the dedicated Open Enrollment Period preview and save workflow modal.',
    fields: [
      ['enrollment_period_name', 'Enrollment period name', 'text', true, [], 'enrollment_periods.enrollment_period_name', 'Required.'],
      ['plan_year', 'Plan year', 'text', true, [], 'enrollment_periods.plan_year', 'Required.'],
      ['enrollment_start_date', 'Start date', 'date', true, [], 'enrollment_periods.enrollment_start_date', 'Must be ISO date.'],
      ['enrollment_end_date', 'End date', 'date', true, [], 'enrollment_periods.enrollment_end_date', 'Must be after start date.'],
      ['coverage_effective_date', 'Coverage effective date', 'date', true, [], 'enrollment_periods.coverage_effective_date', 'Must be on or after end date.'],
      ['eligible_plan_ids', 'Eligible plans', 'text', true, [], 'enrollment_periods.eligible_plan_ids', 'Must reference Active or Pending benefit plans.'],
    ],
  },
  'benefits.addPlan': {
    page: 'Benefits',
    buttonLabel: 'Add Plan',
    modalTitle: 'Add Benefit Plan',
    missingReason: 'This action is implemented through the dedicated Benefit Plan Master preview and save workflow modal.',
    fields: [
      ['plan_name', 'Plan name', 'text', true, [], 'benefit_plans.plan_name', 'Required.'],
      ['plan_type', 'Plan type', 'select', true, ['Medical', 'Dental', 'Vision', 'Retirement', 'Life', 'FSA'], 'benefit_plans.plan_type', 'Required.'],
      ['carrier_name', 'Carrier / provider', 'text', true, [], 'benefit_plans.carrier_name', 'Required.'],
      ['plan_year_start', 'Plan year start', 'date', true, [], 'benefit_plans.plan_year_start', 'Must be ISO date.'],
      ['plan_year_end', 'Plan year end', 'date', true, [], 'benefit_plans.plan_year_end', 'Must be after plan year start.'],
      ['status', 'Status', 'select', true, ['Pending', 'Active', 'Inactive'], 'benefit_plans.status', 'Must be Active, Inactive, or Pending.'],
    ],
  },
  'hiring.openRequisition': {
    page: 'Hiring & Terminations',
    buttonLabel: 'Open Requisition',
    modalTitle: 'Open Requisition',
    missingReason: 'No requisition/position creation workflow exists. Existing hiring workflow safely staffs an already-open adp_positions row.',
    fields: [
      ['position_title', 'Position title', 'text', true, [], 'adp_positions.position_title', 'Requires approved position creation workflow.'],
      ['department', 'Department', 'text', true, [], 'adp_positions.department_id', 'Must match adp_departments.'],
      ['site', 'Site', 'text', true, [], 'adp_positions.site_id', 'Must match adp_sites.'],
      ['job_profile', 'Job profile', 'text', true, [], 'adp_positions.job_profile_id', 'Must match adp_job_profiles.'],
      ['target_start_date', 'Target start date', 'date', true, [], 'adp_positions.effective_start_date', 'Must be ISO date.'],
      ['planned_fte', 'Planned FTE', 'number', true, [], 'adp_positions.fte', 'Must be greater than 0.'],
      ['salary_range', 'Salary range', 'text', false, [], 'adp_job_profiles.rate_min/rate_max', 'Job profile owns compensation range.'],
      ['notes', 'Notes', 'textarea', false, [], 'workforce_operations.metadata.notes', 'Requires requisition audit workflow.'],
    ],
  },
  'hiring.viewRequisition': {
    page: 'Hiring & Terminations',
    buttonLabel: 'View',
    modalTitle: 'Requisition Detail',
    missingReason: 'Requisition detail is derived from open positions. There is no requisition-detail mutation table.',
    fields: [
      ['position_id', 'Position ID', 'text', true, [], 'adp_positions.position_id', 'Read-only source context.'],
      ['stage', 'Pipeline stage', 'text', false, [], 'derived pipeline stage', 'Derived from open-position status.'],
      ['notes', 'Review notes', 'textarea', false, [], 'missing requisition notes table', 'No requisition notes workflow exists.'],
    ],
  },
  'training.addCourse': {
    page: 'Training / Compliance',
    buttonLabel: 'Add Course',
    modalTitle: 'Add Training Course',
    missingReason: 'No training course master table exists. adp_training_records stores worker completion rows and must not be used as a course catalog.',
    fields: [
      ['course_name', 'Course name', 'text', true, [], 'missing training_courses.course_name', 'Requires course catalog table.'],
      ['course_type', 'Course type', 'select', true, ['Compliance', 'Development', 'Safety', 'Policy'], 'missing training_courses.course_type', 'Requires course taxonomy.'],
      ['required_for_role', 'Required for role', 'text', false, [], 'missing training_courses.required_for_role', 'Requires role/course mapping.'],
      ['expiration_period', 'Expiration period', 'select', true, ['None', 'Annual', 'Two years', 'Three years'], 'missing training_courses.expiration_period', 'Requires course lifecycle rules.'],
      ['notes', 'Notes', 'textarea', false, [], 'missing training_courses.notes', 'Requires course audit workflow.'],
    ],
  },
  'training.sendReminder': {
    page: 'Training / Compliance',
    buttonLabel: 'Send Reminder',
    modalTitle: 'Send Training Reminder',
    missingReason: 'No notification/reminder delivery workflow exists. Training records are source facts, not outbound message requests.',
    fields: [
      ['course', 'Course', 'text', true, [], 'adp_training_records.course_name', 'Read-only course context.'],
      ['employee_scope', 'Employee scope', 'select', true, ['Overdue employees', 'Upcoming deadline', 'Selected department'], 'adp_training_records.worker_id', 'Requires notification recipient workflow.'],
      ['reminder_message', 'Reminder message', 'textarea', true, [], 'missing notifications.message', 'Requires notification delivery backend.'],
    ],
  },
  'headcount.submit': {
    page: 'Headcount Planning',
    buttonLabel: 'Submit for Approval',
    modalTitle: 'Submit Headcount Plan',
    missingReason: 'No Adaptive write/approval workflow exists. adaptive_headcount_plan rows are generated/read-only in this simulator.',
    fields: [
      ['plan_version', 'Plan version', 'text', true, [], 'adaptive_versions.version_id', 'Requires Adaptive write workflow.'],
      ['approval_group', 'Approval group', 'select', true, ['Finance', 'Executive team', 'HR leadership'], 'missing approvals.approval_group', 'Requires approval model.'],
      ['submission_notes', 'Submission notes', 'textarea', false, [], 'missing approvals.notes', 'Requires approval audit workflow.'],
    ],
  },
  'headcount.export': {
    page: 'Headcount Planning',
    buttonLabel: 'Export Plan',
    modalTitle: 'Export Headcount Plan',
    missingReason: 'No headcount-only export endpoint exists. Reports / Exports can create a guarded full source export batch.',
    fields: [
      ['scenario', 'Scenario', 'text', true, [], 'adaptive_headcount_plan.scenario_id', 'Requires scoped export template.'],
      ['format', 'Format', 'select', true, ['CSV', 'XLSX'], 'export template.format', 'Requires scoped planning export template.'],
    ],
  },
  'labor.updateBudget': {
    page: 'Labor Budget',
    buttonLabel: 'Update Budget',
    modalTitle: 'Update Labor Budget',
    missingReason: 'No Adaptive budget write workflow exists. adaptive_labor_budget rows are generated/read-only in this simulator.',
    fields: [
      ['department', 'Department', 'text', true, [], 'adaptive_labor_budget.adaptive_department_id', 'Must match Adaptive department.'],
      ['planning_period', 'Planning period', 'month', true, [], 'adaptive_labor_budget.planning_period_id', 'Requires Adaptive period validation.'],
      ['budget_amount', 'Budget amount', 'number', true, [], 'adaptive_labor_budget.labor_budget_amount', 'Must be non-negative currency.'],
      ['notes', 'Notes', 'textarea', false, [], 'missing budget adjustment notes', 'Requires budget audit workflow.'],
    ],
  },
  'labor.downloadReport': {
    page: 'Labor Budget',
    buttonLabel: 'Download Report',
    modalTitle: 'Download Labor Budget Report',
    missingReason: 'No labor-budget-only download endpoint exists. Use Reports / Exports for the guarded full source export batch.',
    fields: [
      ['report_period', 'Report period', 'month', true, [], 'adaptive_labor_budget.planning_period_id', 'Requires scoped report export.'],
      ['format', 'Format', 'select', true, ['PDF', 'CSV', 'XLSX'], 'export template.format', 'Requires scoped report template.'],
    ],
  },
  'forecast.newScenario': {
    page: 'Forecast Scenarios',
    buttonLabel: 'New Scenario',
    modalTitle: 'New Forecast Scenario',
    missingReason: 'No Adaptive scenario creation workflow exists. adaptive_scenarios rows are generated/read-only in this simulator.',
    fields: [
      ['scenario_name', 'Scenario name', 'text', true, [], 'adaptive_scenarios.scenario_name', 'Requires unique scenario validation.'],
      ['baseline_scenario', 'Baseline scenario', 'text', true, [], 'adaptive_scenarios.baseline_scenario_id', 'Must match existing scenario.'],
      ['growth_assumption', 'Growth assumption', 'number', true, [], 'adaptive_workforce_plan_lines.assumption', 'Requires Adaptive planning write workflow.'],
      ['notes', 'Notes', 'textarea', false, [], 'adaptive_scenarios.description', 'Requires scenario audit workflow.'],
    ],
  },
  'planActual.export': {
    page: 'Plan vs Actual',
    buttonLabel: 'Export',
    modalTitle: 'Export Plan vs Actual',
    missingReason: 'No plan-vs-actual-only export endpoint exists. Reports / Exports can create a guarded full source export batch.',
    fields: [
      ['period_range', 'Period range', 'text', true, [], 'adaptive_plan_actual_bridge.planning_period_id', 'Requires scoped report template.'],
      ['department_scope', 'Department scope', 'text', false, [], 'adaptive_plan_actual_bridge.source_department_id', 'Requires scoped report filters.'],
      ['format', 'Format', 'select', true, ['CSV', 'XLSX'], 'export template.format', 'Requires scoped export template.'],
    ],
  },
  'exports.custom': {
    page: 'Reports / Exports',
    buttonLabel: 'Custom Export',
    modalTitle: 'Custom Export',
    missingReason: 'No generic export builder exists. The supported export action creates a guarded full source-data batch from current CSV/JSON data.',
    fields: [
      ['dataset_scope', 'Dataset scope', 'select', true, ['All source tables', 'Workforce', 'Payroll', 'Planning'], 'export manifest.files', 'Requires scoped export builder.'],
      ['format', 'Format', 'select', true, ['CSV', 'JSON', 'Parquet'], 'export manifest.format', 'Requires format-specific export builder.'],
      ['notes', 'Notes', 'textarea', false, [], 'export request notes', 'Requires export request metadata.'],
    ],
  },
  'exports.templateDownload': {
    page: 'Reports / Exports',
    buttonLabel: 'Download',
    modalTitle: 'Download Export Template',
    missingReason: 'Template downloads are not individually materialized. Use Create fresh export for the supported guarded source-data batch.',
    fields: [
      ['template_name', 'Template name', 'text', true, [], 'export templates.title', 'Read-only template context.'],
      ['source_table', 'Source table', 'text', true, [], 'export templates.source', 'Read-only template context.'],
      ['format', 'Format', 'text', true, [], 'export templates.format', 'Requires physical template download workflow.'],
    ],
  },
  'admin.addUser': {
    page: 'Administration',
    buttonLabel: 'Add User',
    modalTitle: 'Add User',
    missingReason: 'HRIS auth/RBAC is out of scope. No local user table or invite workflow exists; portfolio sign-in remains the boundary.',
    fields: [
      ['display_name', 'Display name', 'text', true, [], 'missing users.display_name', 'Requires approved auth/RBAC plan.'],
      ['email', 'Email', 'email', true, [], 'missing users.email', 'Requires identity provider integration.'],
      ['role', 'Role', 'select', true, ['HR Administrator', 'Workforce Planner', 'Payroll Reviewer'], 'missing user_roles.role_id', 'Requires RBAC model.'],
    ],
  },
  'admin.editRole': {
    page: 'Administration',
    buttonLabel: 'Edit Role',
    modalTitle: 'Edit Role',
    missingReason: 'No RBAC role table or permission enforcement exists. Role cards are visual/read-only until a security plan is approved.',
    fields: [
      ['role_name', 'Role name', 'text', true, [], 'missing roles.role_name', 'Requires RBAC table.'],
      ['permissions', 'Permissions', 'textarea', true, [], 'missing role_permissions.permissions', 'Requires permission model.'],
    ],
  },
  'admin.saveSettings': {
    page: 'Administration',
    buttonLabel: 'Save Settings',
    modalTitle: 'Save Settings',
    missingReason: 'No settings persistence table exists. General settings are read from readiness, health, config, and metadata endpoints.',
    fields: [
      ['company_name', 'Company name', 'text', true, [], 'missing settings.company_name', 'Requires settings table/workflow.'],
      ['environment_label', 'Environment label', 'text', true, [], 'missing settings.environment_label', 'Requires settings table/workflow.'],
      ['notes', 'Change notes', 'textarea', false, [], 'missing settings_audit.notes', 'Requires settings audit workflow.'],
    ],
  },
  'admin.saveNotifications': {
    page: 'Administration',
    buttonLabel: 'Save Settings',
    modalTitle: 'Save Notification Settings',
    missingReason: 'No notification preference table or delivery backend exists. Current notification preferences are visual-only.',
    fields: [
      ['readiness_warnings', 'Readiness warnings', 'checkbox', false, [], 'missing notification_preferences.readiness_warnings', 'Requires notification settings table.'],
      ['export_completion', 'Export completion', 'checkbox', false, [], 'missing notification_preferences.export_completion', 'Requires notification settings table.'],
      ['validation_failures', 'Validation failures', 'checkbox', false, [], 'missing notification_preferences.validation_failures', 'Requires notification settings table.'],
    ],
  },
  'profile.myProfile': {
    page: 'Profile menu',
    buttonLabel: 'My Profile',
    modalTitle: 'My Profile',
    missingReason: 'Profile data is visual-only because HRIS auth/RBAC and local user profiles are out of scope.',
    fields: [
      ['display_name', 'Display name', 'text', true, [], 'missing user_profiles.display_name', 'Requires user profile table.'],
      ['email', 'Email', 'email', true, [], 'missing user_profiles.email', 'Requires auth identity.'],
      ['title', 'Title', 'text', false, [], 'missing user_profiles.title', 'Requires user profile table.'],
    ],
  },
  'profile.accountSettings': {
    page: 'Profile menu',
    buttonLabel: 'Account Settings',
    modalTitle: 'Account Settings',
    missingReason: 'Account settings require auth/RBAC and identity-provider integration, which are explicitly out of scope.',
    fields: [
      ['timezone', 'Timezone', 'text', true, [], 'missing account_settings.timezone', 'Requires account settings table.'],
      ['email_notifications', 'Email notifications', 'checkbox', false, [], 'missing account_settings.email_notifications', 'Requires notification preferences table.'],
    ],
  },
  'profile.signOut': {
    page: 'Profile menu',
    buttonLabel: 'Sign Out',
    modalTitle: 'Sign Out',
    missingReason: 'Sign out is unavailable because standalone HRIS auth is not implemented. Portfolio-level sign-in remains outside this app boundary.',
    fields: [
      ['session', 'Session', 'text', false, [], 'missing auth_sessions.session_id', 'Requires auth session backend.'],
    ],
  },
  'notifications.manage': {
    page: 'Notification popover',
    buttonLabel: 'Manage Notifications',
    modalTitle: 'Manage Notifications',
    missingReason: 'Notification preferences have no persistence table or delivery workflow. Current notifications are derived from readiness and run metadata.',
    fields: [
      ['readiness_alerts', 'Readiness alerts', 'checkbox', false, [], 'missing notification_preferences.readiness_alerts', 'Requires notification settings table.'],
      ['export_alerts', 'Export alerts', 'checkbox', false, [], 'missing notification_preferences.export_alerts', 'Requires notification settings table.'],
      ['lifecycle_alerts', 'Lifecycle alerts', 'checkbox', false, [], 'missing notification_preferences.lifecycle_alerts', 'Requires notification settings table.'],
    ],
  },
};

const tableColumns = {
  workers: ['worker_id', 'worker_display_name', 'current_status', 'hire_date', 'home_country'],
  departments: ['department_id', 'department_name', 'site_id', 'cost_center', 'primary_job_family_id'],
  positions: ['position_id', 'position_title', 'position_status', 'site_id', 'department_id'],
  payroll: ['pay_statement_id', 'worker_id', 'payroll_run_id', 'gross_pay', 'net_pay', 'overtime_hours'],
  timecards: ['timecard_id', 'worker_id', 'period_end_date', 'total_hours', 'overtime_hours', 'approval_status'],
  benefits: ['benefit_enrollment_id', 'worker_id', 'benefit_plan_name', 'coverage_tier', 'enrollment_status'],
  pto: ['pto_balance_id', 'worker_id', 'ending_balance_hours', 'hours_accrued_ytd', 'hours_used_ytd'],
  absence: ['absence_request_id', 'worker_id', 'absence_type', 'hours_requested', 'approval_status'],
  training: ['training_record_id', 'worker_id', 'course_name', 'expiration_date', 'training_status'],
  versions: ['version_id', 'version_name', 'version_type', 'version_status', 'opened_date'],
  headcount: ['headcount_plan_id', 'version_id', 'scenario_id', 'planning_period_id', 'planned_headcount'],
  laborBudget: ['labor_budget_id', 'version_id', 'scenario_id', 'planning_period_id', 'budget_amount'],
  scenarios: ['scenario_id', 'scenario_name', 'scenario_status', 'scenario_description'],
  planActual: ['plan_actual_bridge_id', 'planning_period_id', 'planned_headcount', 'actual_headcount', 'variance_pct'],
};

const sectionConfig = {
  Workers: { key: 'workers', title: 'Workers', description: 'ADP-like worker source records.' },
  Departments: { key: 'departments', title: 'Departments', description: 'Site and department source hierarchy.' },
  Positions: { key: 'positions', title: 'Positions', description: 'Position inventory with open and filled seats.' },
  Payroll: { key: 'payroll', title: 'Payroll', description: 'Pay statements and recent payroll runs.' },
  'Time & Attendance': { key: 'timecards', title: 'Time & Attendance', description: 'Approved timecards, regular hours, and overtime.' },
  Benefits: { key: 'benefits', title: 'Benefits', description: 'Benefit enrollments and coverage costs.' },
  'Training / Compliance': { key: 'training', title: 'Training / Compliance', description: 'Training completions and controlled-role readiness.' },
  'Headcount Planning': { key: 'headcount', title: 'Headcount Planning', description: 'Adaptive-like headcount plan lines.' },
  'Labor Budget': { key: 'laborBudget', title: 'Labor Budget', description: 'Adaptive-like labor budget lines.' },
  'Forecast Scenarios': { key: 'scenarios', title: 'Forecast Scenarios', description: 'Adaptive-like versions and scenarios.' },
  'Plan vs Actual': { key: 'planActual', title: 'Plan vs Actual', description: 'Bridge from source actuals to planning data.' },
};

function mergeData(data) {
  const fallbackKeys = [];
  const merged = { ...(data || {}) };
  Object.keys(fallbackData).forEach((key) => {
    if (data?.[key] == null) {
      fallbackKeys.push(key);
      merged[key] = fallbackData[key];
    }
  });
  merged.__fallbackKeys = fallbackKeys;
  merged.__errors = data?.__errors || {};
  merged.__hasApiData = hasEndpointData(data);
  return merged;
}

function hasEndpointData(payload) {
  return Object.entries(payload || {}).some(([key, value]) => (
    !key.startsWith('__') && value !== null && value !== undefined
  ));
}

function formatNumber(value) {
  const number = Number(value);
  if (Number.isNaN(number)) return value ?? '0';
  return new Intl.NumberFormat('en-US').format(number);
}

function formatMoney(value) {
  const number = Number(value);
  if (Number.isNaN(number)) return '$0';
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(number);
}

function formatPercent(value) {
  const number = Number(value);
  if (Number.isNaN(number)) return '0.0%';
  return `${(number * 100).toFixed(1)}%`;
}

function timestampMs(value) {
  const parsed = Date.parse(value || '');
  return Number.isNaN(parsed) ? null : parsed;
}

function formatTimestamp(value) {
  const parsed = timestampMs(value);
  if (!parsed) return 'not available';
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZoneName: 'short',
  }).format(new Date(parsed));
}

function freshnessState(candidateAt, generationAt) {
  if (!candidateAt) return 'missing';
  if (!generationAt) return 'unknown';
  const candidateMs = timestampMs(candidateAt);
  const generationMs = timestampMs(generationAt);
  if (!candidateMs || !generationMs) return 'unknown';
  return candidateMs < generationMs ? 'stale' : 'current';
}

function freshnessLabel(value) {
  const labels = {
    current: 'Current',
    stale: 'Stale',
    missing: 'Missing',
    unknown: 'Unknown',
    loading: 'Loading',
  };
  return labels[value] || 'Unknown';
}

function actionLabel(action) {
  const labels = {
    seed: 'Seed generation',
    incremental: 'Incremental generation',
    validate: 'Validation',
    export: 'Export',
  };
  return labels[action] || action;
}

function actionSuccessMessage(action, result) {
  if (action === 'export') {
    const batchId = result?.extraction_batch_id || 'new batch';
    return `Export completed: ${batchId} · ${formatNumber(result?.file_count || 0)} files · ${formatNumber(result?.row_count || 0)} rows`;
  }
  if (action === 'validate') {
    return `Validation ${result?.validation_status || 'completed'} · ${formatNumber(result?.error_count || 0)} errors · ${formatNumber(result?.warning_count || 0)} warnings`;
  }
  if (action === 'incremental') {
    return `Incremental generation completed · ${formatNumber(result?.action_count || 0)} actions`;
  }
  if (action === 'seed') {
    return 'Seed generation completed';
  }
  return `${actionLabel(action)} completed`;
}

function actionFailureMessage(action, error) {
  const detail = error?.message ? `: ${error.message}` : '';
  return `${actionLabel(action)} failed${detail}`;
}

function fallbackFor(data, key) {
  return Boolean(data.__fallbackKeys?.includes(key));
}

function readinessWarningFromText(detail, index) {
  const text = String(detail || 'Readiness warning');
  const lower = text.toLowerCase();
  const level = lower.includes('error') || lower.includes('failed') ? 'danger' : 'warning';
  let label = 'Readiness warning';
  if (lower.includes('generation')) label = 'Generation warning';
  if (lower.includes('validation')) label = 'Validation warning';
  if (lower.includes('export')) label = 'Export warning';
  if (lower.includes('root')) label = 'Storage warning';
  return { level, label, detail: text, key: `readiness-${index}-${text}` };
}

function buildReadiness(data, loadState) {
  const snapshot = !fallbackFor(data, 'readiness') && data.readiness ? data.readiness : null;
  const generationAt = snapshot?.latest_generation_at
    || data.generation?.generated_at
    || data.freshness?.latest_generated_at
    || data.freshness?.last_generated_at
    || data.dashboard?.last_generation_completed_at;
  const validationAt = snapshot?.latest_validation_at || data.validationLatest?.validated_at || data.freshness?.latest_validation_at;
  const latestManifest = data.exportLatest?.extraction_batch_id
    ? data.exportLatest
    : data.exports?.latest_manifest || {};
  const exportAt = snapshot?.latest_export_at || latestManifest?.generated_at || data.freshness?.latest_export_at;
  const exportBatch = snapshot?.latest_export_batch || latestManifest?.extraction_batch_id || data.freshness?.latest_extraction_batch_id || 'none';
  const exportFileCount = Number(snapshot?.latest_export_file_count ?? latestManifest?.file_count ?? 0);
  const exportRowCount = Number(snapshot?.latest_export_row_count ?? latestManifest?.row_count ?? 0);
  const storageBackend = snapshot?.storage_backend || data.health?.active_storage_backend || data.config?.storage_backend || 'csv';
  const dataRoot = snapshot?.data_root || data.config?.data_root || 'data/synthetic';
  const exportRoot = snapshot?.export_root || data.config?.export_root || 'data/synthetic/exports';
  const validationStatus = snapshot?.validation_status || data.validationLatest?.validation_status || data.dashboard?.latest_validation_status || 'not_run';
  const validationWarnings = Number(snapshot?.details?.validation_warning_count ?? data.validationLatest?.warning_count ?? 0);
  const validationErrors = Number(snapshot?.details?.validation_error_count ?? data.validationLatest?.error_count ?? data.dashboard?.validation_error_count ?? 0);
  const validationFreshness = loadState === 'loading'
    ? 'loading'
    : snapshot?.validation_freshness || freshnessState(validationAt, generationAt);
  const exportFreshness = loadState === 'loading'
    ? 'loading'
    : snapshot?.export_freshness || freshnessState(exportAt, generationAt);
  const readinessFallback = fallbackFor(data, 'readiness');
  const legacyCriticalFallbacks = ['health', 'dashboard', 'freshness', 'generation'].filter((key) => fallbackFor(data, key));
  const errors = Object.entries(data.__errors || {});
  const nonReadinessErrors = errors.filter(([key]) => !(key === 'readiness' && readinessFallback));
  const warnings = [];

  if (loadState === 'offline') {
    warnings.push({ level: 'warning', label: 'Offline preview', detail: 'FastAPI is unavailable; showing labeled fallback data.' });
  } else if (loadState === 'connected' && readinessFallback) {
    warnings.push({ level: 'warning', label: 'Readiness endpoint unavailable', detail: 'Using legacy endpoint data for a degraded readiness view.' });
  } else if (loadState === 'connected' && !snapshot && legacyCriticalFallbacks.length) {
    warnings.push({ level: 'warning', label: 'Partial API data', detail: `Missing ${legacyCriticalFallbacks.join(', ')}.` });
  }

  if (loadState === 'connected' && snapshot?.warnings?.length) {
    warnings.push(...snapshot.warnings.map(readinessWarningFromText));
  }

  if (loadState === 'connected' && snapshot?.api_connected === false) {
    warnings.push({ level: 'warning', label: 'API degraded', detail: 'Readiness reports the API connection is not healthy.' });
  }

  if (loadState === 'connected' && snapshot?.service_status && !['ok', 'healthy'].includes(snapshot.service_status) && !snapshot?.warnings?.length) {
    warnings.push({ level: 'warning', label: 'Readiness degraded', detail: `Readiness endpoint reports ${snapshot.service_status}.` });
  }

  if (loadState === 'connected' && nonReadinessErrors.length) {
    warnings.push({ level: 'warning', label: 'Endpoint errors', detail: `${nonReadinessErrors.length} request(s) failed.` });
  }

  if (loadState === 'connected' && !snapshot && !generationAt) {
    warnings.push({ level: 'warning', label: 'Generation unknown', detail: 'Latest generation timestamp is missing.' });
  }

  if (loadState === 'connected' && !snapshot && validationStatus !== 'passed') {
    warnings.push({ level: validationErrors ? 'danger' : 'warning', label: 'Validation not passed', detail: `Status is ${validationStatus}.` });
  }

  if (loadState === 'connected' && !snapshot && validationFreshness === 'stale') {
    warnings.push({ level: 'warning', label: 'Validation stale', detail: 'Validation is older than latest generation.' });
  } else if (loadState === 'connected' && !snapshot && validationFreshness === 'missing') {
    warnings.push({ level: 'warning', label: 'Validation missing', detail: 'No validation timestamp is available.' });
  }

  if (loadState === 'connected' && !snapshot && exportFreshness === 'stale') {
    warnings.push({ level: 'warning', label: 'Export stale', detail: 'Latest export is older than latest generation.' });
  } else if (loadState === 'connected' && !snapshot && exportFreshness === 'missing') {
    warnings.push({ level: 'warning', label: 'Export missing', detail: 'No export batch timestamp is available.' });
  }

  if (loadState === 'connected' && !snapshot && validationWarnings > 0) {
    warnings.push({ level: 'warning', label: 'Validation warnings', detail: `${validationWarnings} warning(s) reported.` });
  }

  if (loadState === 'connected' && !snapshot && validationErrors > 0) {
    warnings.push({ level: 'danger', label: 'Validation errors', detail: `${validationErrors} error(s) reported.` });
  }

  if (loadState === 'connected' && data.health?.status && !['ok', 'healthy'].includes(data.health.status)) {
    warnings.push({ level: 'warning', label: 'Health degraded', detail: `Health endpoint reports ${data.health.status}.` });
  }

  const level = loadState === 'loading'
    ? 'loading'
    : loadState === 'offline'
      ? 'offline'
      : warnings.length
        ? 'warning'
        : 'ready';

  const summaryByLevel = {
    loading: 'Loading HRIS readiness from FastAPI.',
    offline: 'Offline preview data is showing. It is not operational state.',
    warning: `${warnings.length} readiness warning${warnings.length === 1 ? '' : 's'} need review.`,
    ready: 'Operational readiness is current.',
  };

  return {
    level,
    summary: summaryByLevel[level],
    detail: loadState === 'connected'
      ? `API ${displayApiBaseUrl()} · ${storageBackend} storage · ${formatNumber(data.freshness?.table_count || 0)} tables`
      : `API ${displayApiBaseUrl()}`,
    isOffline: loadState === 'offline',
    isLoading: loadState === 'loading',
    connectionLabel: loadState === 'connected' ? 'Connected' : loadState === 'loading' ? 'Loading' : 'Offline preview',
    storageBackend,
    dataRoot,
    exportRoot,
    generationAt,
    validationAt,
    validationStatus,
    validationFreshness,
    exportAt,
    exportBatch,
    exportFileCount,
    exportRowCount,
    exportFreshness,
    validationWarnings,
    validationErrors,
    warnings,
    warningCount: warnings.length,
    apiBaseUrl: displayApiBaseUrl(),
  };
}

function rowsOf(payload) {
  return payload?.rows ?? [];
}

function displayApiBaseUrl() {
  return API_BASE_URL || 'same-origin';
}

function appBasePath() {
  if (typeof window === 'undefined') return '';
  return window.location.pathname === '/HR' || window.location.pathname.startsWith('/HR/')
    ? '/HR'
    : '';
}

function routePathFromLocation() {
  if (typeof window === 'undefined') return '/dashboard';
  const basePath = appBasePath();
  const { pathname } = window.location;
  if (basePath && (pathname === basePath || pathname.startsWith(`${basePath}/`))) {
    return pathname.slice(basePath.length) || '/';
  }
  return pathname || '/';
}

function sectionFromLocation() {
  const routePath = routePathFromLocation();
  if (routePath === '/') return 'Dashboard';
  return routeAliases[routePath] ?? routeToSection[routePath] ?? 'Dashboard';
}

function urlForSection(section) {
  return `${appBasePath()}${sectionRoutes[section] ?? sectionRoutes.Dashboard}`;
}

function statusText(loadState, data) {
  if (loadState === 'loading') return 'Loading HRIS state from FastAPI.';
  if (loadState === 'offline') return 'Offline preview data is showing because the API is unavailable.';
  const storageBackend = data.health?.active_storage_backend || data.config?.storage_backend || 'csv';
  const tableCount = data.freshness?.table_count || 0;
  return `Connected to ${storageBackend} storage with ${formatNumber(tableCount)} source tables.`;
}

function deferHydration(callback) {
  if (typeof window === 'undefined') {
    callback();
    return;
  }
  window.setTimeout(callback, 0);
}

function todayIsoDate() {
  const date = new Date();
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 10);
}

function addDaysIsoDate(value, days) {
  const date = value ? new Date(`${value}T00:00:00`) : new Date();
  if (Number.isNaN(date.getTime())) return todayIsoDate();
  date.setDate(date.getDate() + days);
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 10);
}

function createDefaultStaffingForm() {
  return {
    worker_display_name: '',
    employee_type: 'regular_full_time',
    worker_type: 'employee',
    home_country: 'United States',
    effective_date: todayIsoDate(),
  };
}

function createDefaultStaffingState() {
  return {
    selectedPosition: null,
    form: createDefaultStaffingForm(),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function createDefaultLifecycleForm(mode = 'transfer') {
  if (mode === 'termination') {
    return {
      effective_date: todayIsoDate(),
      last_day_worked: todayIsoDate(),
      termination_type: 'voluntary',
      termination_reason: 'career_growth',
      eligible_for_rehire: true,
    };
  }
  return {
    target_department_id: '',
    target_position_id: '',
    create_position: true,
    effective_date: todayIsoDate(),
    transfer_reason: 'Business need / site staffing balance',
  };
}

function createDefaultLifecycleState(mode = 'transfer') {
  return {
    mode,
    selectedWorker: null,
    context: null,
    form: createDefaultLifecycleForm(mode),
    preview: null,
    result: null,
    message: '',
    error: '',
    isLoadingContext: false,
    isPreviewing: false,
    isCommitting: false,
  };
}

function createDefaultPtoRequestForm(workers) {
  return {
    worker_id: workers[0]?.worker_id || '',
    absence_type: 'pto',
    absence_start_date: todayIsoDate(),
    absence_end_date: todayIsoDate(),
    hours_requested: '8',
    reason_notes: '',
  };
}

function createDefaultPtoDecisionForm() {
  return {
    decision_date: todayIsoDate(),
    decision_notes: '',
  };
}

function createDefaultBenefitPlanForm() {
  const planYear = new Date().getFullYear() + 1;
  return {
    plan_name: '',
    plan_type: 'Medical',
    carrier_name: '',
    plan_year_start: `${planYear}-01-01`,
    plan_year_end: `${planYear}-12-31`,
    enrollment_type: 'open_enrollment',
    employee_monthly_premium_employee_only: '0',
    employee_monthly_premium_family: '0',
    employer_monthly_contribution_employee_only: '0',
    employer_monthly_contribution_family: '0',
    deduction_frequency: 'biweekly',
    pre_tax_eligible: true,
    waiting_period: '30 days',
    eligibility_groups: 'All active employees',
    status: 'Pending',
  };
}

function createDefaultBenefitPlanState() {
  return {
    isOpen: false,
    form: createDefaultBenefitPlanForm(),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function activeOrPendingBenefitPlans(planRows) {
  return planRows.filter((plan) => ['active', 'pending'].includes(normalizeText(plan.status)));
}

function createDefaultEnrollmentPeriodForm(planRows = []) {
  const planYear = new Date().getFullYear() + 1;
  const selectablePlans = activeOrPendingBenefitPlans(planRows);
  return {
    enrollment_period_name: `${planYear} Open Enrollment`,
    plan_year: String(planYear),
    enrollment_start_date: `${planYear - 1}-11-01`,
    enrollment_end_date: `${planYear - 1}-11-15`,
    coverage_effective_date: `${planYear}-01-01`,
    eligible_plan_ids: selectablePlans.slice(0, 3).map((plan) => plan.plan_id).filter(Boolean),
    eligible_employee_scope: 'All active employees',
    allow_waiver: true,
    require_re_enrollment: true,
    communication_date: todayIsoDate(),
    status: 'Draft',
  };
}

function createDefaultEnrollmentPeriodState(planRows = []) {
  return {
    isOpen: false,
    form: createDefaultEnrollmentPeriodForm(planRows),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function selectableEnrollmentPeriods(periodRows) {
  return periodRows.filter((period) => ['draft', 'open'].includes(normalizeText(period.status)));
}

function planIdsFromPeriod(period) {
  return String(period?.eligible_plan_ids || '').split('|').filter(Boolean);
}

function employeeEnrollmentCostForPlan(plan, coverageTier, waiverSelected) {
  if (!plan || waiverSelected) return '0';
  const normalizedTier = normalizeText(coverageTier);
  if (normalizedTier.includes('family') || normalizedTier.includes('spouse') || normalizedTier.includes('child')) {
    return plan.employee_monthly_premium_family || plan.employee_monthly_premium_employee_only || '0';
  }
  return plan.employee_monthly_premium_employee_only || '0';
}

function createDefaultEmployeeEnrollmentForm(workers = [], periodRows = [], planRows = []) {
  const activeWorkers = workers.filter((worker) => normalizeText(worker.current_status) === 'active');
  const periods = selectableEnrollmentPeriods(periodRows);
  const period = periods.find((row) => normalizeText(row.status) === 'open') || periods[0] || {};
  const periodPlanIds = new Set(planIdsFromPeriod(period));
  const plans = activeOrPendingBenefitPlans(planRows);
  const plan = plans.find((row) => periodPlanIds.has(row.plan_id)) || plans[0] || {};
  return {
    worker_id: activeWorkers[0]?.worker_id || '',
    enrollment_period_id: period.enrollment_period_id || '',
    plan_id: plan.plan_id || '',
    coverage_tier: 'Employee Only',
    waiver_selected: false,
    dependent_count: '0',
    per_paycheck_cost: plan.employee_monthly_premium_employee_only || '0',
    effective_date: period.coverage_effective_date || todayIsoDate(),
    election_status: normalizeText(period.status) === 'open' ? 'Submitted' : 'Draft',
    notes: '',
  };
}

function createDefaultEmployeeEnrollmentState(workers = [], periodRows = [], planRows = []) {
  return {
    isOpen: false,
    form: createDefaultEmployeeEnrollmentForm(workers, periodRows, planRows),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function createDefaultLifeEventForm(workers = [], planRows = []) {
  const activeWorkers = workers.filter((worker) => normalizeText(worker.current_status) === 'active');
  const eventDate = todayIsoDate();
  return {
    worker_id: activeWorkers[0]?.worker_id || '',
    life_event_type: 'Marriage',
    event_date: eventDate,
    affected_plan_ids: activeOrPendingBenefitPlans(planRows).slice(0, 3).map((plan) => plan.plan_id).filter(Boolean),
    supporting_document_ref: '',
    notes: '',
    verification_status: 'Submitted',
    special_enrollment_deadline: addDaysIsoDate(eventDate, 30),
  };
}

function createDefaultLifeEventState(workers = [], planRows = []) {
  return {
    isOpen: false,
    form: createDefaultLifeEventForm(workers, planRows),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function createDefaultLifeEventDecisionState() {
  return {
    isOpen: false,
    decision: '',
    event: null,
    form: {
      decision_notes: '',
      supporting_document_ref: '',
    },
    result: null,
    message: '',
    error: '',
    isSaving: false,
  };
}

function activeWorkersFromData(data) {
  return rowsOf(data.workers).filter((worker) => normalizeText(worker.current_status) === 'active');
}

function activeTalentRequisitions(data) {
  return rowsOf(data.talentRequisitions).filter((row) => ['open', 'approved'].includes(normalizeText(row.status)));
}

function activeTalentCandidates(data) {
  return rowsOf(data.talentCandidates).filter((row) => normalizeText(row.status) === 'active');
}

function offerReadyCandidates(data) {
  return activeTalentCandidates(data).filter((row) => ['interviewing', 'offer'].includes(normalizeText(row.candidate_stage)));
}

function createDefaultTalentRequisitionForm(data = {}, context = {}) {
  const departments = rowsOf(data.departments);
  const workers = activeWorkersFromData(data);
  const positions = rowsOf(data.positions).filter(isOpenPosition);
  const position = context.position || positions[0] || {};
  const departmentId = context.department_id || position.department_id || departments[0]?.department_id || '';
  return {
    job_title: context.job_title || position.position_title || '',
    position_id: context.position_id || position.position_id || '',
    department_id: departmentId,
    hiring_manager_worker_id: context.hiring_manager_worker_id || workers[0]?.worker_id || '',
    recruiter_name: 'Jordan Ellis',
    employment_type: 'Full-Time',
    target_start_date: addDaysIsoDate(todayIsoDate(), 30),
    number_of_openings: '1',
    salary_min: '0',
    salary_max: '0',
    work_arrangement: 'Hybrid',
    site_id: context.site_id || position.site_id || departments.find((department) => department.department_id === departmentId)?.site_id || '',
    job_description: '',
    required_qualifications: '',
    preferred_qualifications: '',
    sourcing_channels: 'LinkedIn|Internal',
    priority: 'Medium',
    headcount_plan_reference: '',
    justification: '',
    status: 'Open',
  };
}

function createDefaultTalentCandidateForm(data = {}, context = {}) {
  const requisitions = activeTalentRequisitions(data);
  const requisition = context.requisition || requisitions[0] || {};
  return {
    requisition_id: context.requisition_id || requisition.requisition_id || '',
    first_name: '',
    last_name: '',
    email: '',
    phone: '',
    source: 'LinkedIn',
    resume_ref: '',
    linkedin_url: '',
    current_employer: '',
    current_title: '',
    expected_salary: '',
    candidate_stage: 'Applied',
    status: 'Active',
    notes: '',
  };
}

function createDefaultTalentOfferForm(data = {}, context = {}) {
  const candidates = offerReadyCandidates(data);
  const candidate = context.candidate || candidates[0] || {};
  const requisition = rowsOf(data.talentRequisitions).find((row) => row.requisition_id === candidate.requisition_id) || context.requisition || {};
  const startDate = addDaysIsoDate(todayIsoDate(), 21);
  return {
    candidate_id: context.candidate_id || candidate.candidate_id || '',
    requisition_id: context.requisition_id || candidate.requisition_id || requisition.requisition_id || '',
    offer_salary: requisition.salary_max || requisition.salary_min || '0',
    compensation_type: 'Salary',
    signing_bonus: '0',
    start_date: startDate,
    offer_expiration_date: addDaysIsoDate(startDate, -7),
    benefits_start_date: startDate,
    offer_letter_template: 'standard-exempt',
    custom_offer_message: '',
    offer_status: 'Extended',
  };
}

function createDefaultOnboardingTaskForm(data = {}, context = {}) {
  const acceptedOffer = rowsOf(data.talentOffers).find((row) => normalizeText(row.offer_status) === 'accepted') || rowsOf(data.talentOffers)[0] || {};
  const candidate = context.candidate || rowsOf(data.talentCandidates).find((row) => row.candidate_id === acceptedOffer.candidate_id) || {};
  return {
    worker_id: context.worker_id || '',
    candidate_id: context.candidate_id || candidate.candidate_id || acceptedOffer.candidate_id || '',
    offer_id: context.offer_id || acceptedOffer.offer_id || '',
    task_category: 'IT Setup',
    task_name: '',
    assignee_label: 'HR Operations',
    due_date: addDaysIsoDate(todayIsoDate(), 7),
    task_status: 'Open',
    notes: '',
  };
}

function createDefaultTalentDecisionForm(mode = '') {
  if (mode === 'candidateAdvance') {
    return {
      candidate_stage: 'Screening',
      notes: '',
    };
  }
  if (mode === 'candidateReject') {
    return {
      rejection_reason: '',
      notify_candidate: true,
      notes: '',
    };
  }
  if (mode === 'offerAccept' || mode === 'offerDecline') {
    return {
      decision_notes: '',
      close_candidate: false,
    };
  }
  if (mode === 'onboardingComplete') {
    return {
      completion_notes: '',
    };
  }
  if (mode === 'onboardingReminder') {
    return {
      reminder_notes: '',
    };
  }
  return {};
}

function createDefaultTalentState(mode = 'requisition', data = {}, context = {}) {
  const formByMode = {
    requisition: createDefaultTalentRequisitionForm(data, context),
    candidate: createDefaultTalentCandidateForm(data, context),
    offer: createDefaultTalentOfferForm(data, context),
    onboarding: createDefaultOnboardingTaskForm(data, context),
    candidateAdvance: createDefaultTalentDecisionForm('candidateAdvance'),
    candidateReject: createDefaultTalentDecisionForm('candidateReject'),
    offerAccept: createDefaultTalentDecisionForm('offerAccept'),
    offerDecline: createDefaultTalentDecisionForm('offerDecline'),
    onboardingComplete: createDefaultTalentDecisionForm('onboardingComplete'),
    onboardingReminder: createDefaultTalentDecisionForm('onboardingReminder'),
  };
  return {
    isOpen: false,
    mode,
    row: context.row || context.candidate || context.offer || context.task || null,
    form: formByMode[mode] || {},
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function canSubmitTimecard(row) {
  const status = normalizeText(row?.approval_status).replace(/_/g, ' ');
  return ['', 'draft', 'open', 'rejected'].includes(status);
}

function canDecideTimecard(row) {
  const status = normalizeText(row?.approval_status).replace(/_/g, ' ');
  return ['submitted', 'pending approval'].includes(status);
}

function pendingOvertimeRequests(data) {
  return rowsOf(data.overtimeRequests).filter((row) => normalizeText(row.status) === 'submitted');
}

function activeWorkSchedules(data) {
  return rowsOf(data.workSchedules).filter((row) => normalizeText(row.status) === 'active');
}

function createDefaultTimeForm(mode = 'overtime', data = {}, context = {}) {
  const timecard = context.timecard || rowsOf(data.timecards).find(canSubmitTimecard) || rowsOf(data.timecards).find(canDecideTimecard) || rowsOf(data.timecards)[0] || {};
  const workers = activeWorkersFromData(data);
  const overtime = context.overtimeRequest || pendingOvertimeRequests(data)[0] || {};
  const schedule = context.schedule || activeWorkSchedules(data)[0] || {};
  if (mode === 'submitTimecard') {
    return {
      timecard_id: context.timecard_id || timecard.timecard_id || '',
      submitted_date: todayIsoDate(),
      submission_notes: '',
    };
  }
  if (mode === 'approveTimecard') {
    return {
      timecard_id: context.timecard_id || timecard.timecard_id || '',
      decision_date: todayIsoDate(),
      approval_notes: '',
      rejection_reason: '',
    };
  }
  if (mode === 'rejectTimecard') {
    return {
      timecard_id: context.timecard_id || timecard.timecard_id || '',
      decision_date: todayIsoDate(),
      approval_notes: '',
      rejection_reason: '',
    };
  }
  if (mode === 'overrideTimecard') {
    return {
      timecard_id: context.timecard_id || timecard.timecard_id || '',
      override_date: timecard.period_end_date || todayIsoDate(),
      override_hours: '',
      override_reason: '',
      cost_center: '',
      project_code: '',
    };
  }
  if (mode === 'overtime') {
    return {
      worker_id: context.worker_id || workers[0]?.worker_id || '',
      request_date: todayIsoDate(),
      estimated_overtime_hours: '2',
      business_justification: '',
      project_code: '',
      status: 'Submitted',
    };
  }
  if (mode === 'overtimeApprove' || mode === 'overtimeDeny') {
    return {
      request_id: context.request_id || overtime.request_id || '',
      decision_date: todayIsoDate(),
      decision_notes: '',
    };
  }
  if (mode === 'schedule') {
    return {
      schedule_name: '',
      schedule_type: 'Fixed',
      days_per_week: '5',
      hours_per_day: '8',
      break_rule: '30 minute meal break',
      eligibility_group: 'All active employees',
      status: 'Active',
    };
  }
  if (mode === 'scheduleAssign') {
    return {
      schedule_id: context.schedule_id || schedule.schedule_id || '',
      worker_id: context.worker_id || workers[0]?.worker_id || '',
      effective_date: todayIsoDate(),
    };
  }
  return {};
}

function createDefaultTimeState(mode = 'overtime', data = {}, context = {}) {
  return {
    isOpen: false,
    mode,
    row: context.row || context.timecard || context.overtimeRequest || context.schedule || null,
    form: createDefaultTimeForm(mode, data, context),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function createDefaultPayrollForm(mode = 'run', data = {}, context = {}) {
  const payrollRuns = rowsOf(data.payrollRuns);
  const workers = activeWorkersFromData(data);
  const latestRun = payrollRuns[0] || data.payroll?.payroll_runs?.[0] || {};
  const latestEnd = latestRun.pay_period_end || latestRun.period_end_date || todayIsoDate();
  const periodStart = addDaysIsoDate(latestEnd, 1);
  const periodEnd = addDaysIsoDate(periodStart, 13);
  const payDate = addDaysIsoDate(periodEnd, 5);
  const row = context.row || context.payrollRun || context.adjustment || {};
  if (mode === 'run') {
    return {
      payroll_group: row.payroll_group || latestRun.payroll_group || latestRun.pay_group || 'biweekly',
      pay_period_start: row.pay_period_start || periodStart,
      pay_period_end: row.pay_period_end || periodEnd,
      pay_date: row.pay_date || payDate,
      include_salaried: row.include_salaried !== 'false',
      include_hourly: row.include_hourly !== 'false',
      off_cycle_run: row.off_cycle_run === 'true' || false,
      notes: row.notes || '',
      status: row.status || 'Draft',
    };
  }
  if (mode === 'adjustment') {
    const targetRun = payrollRuns.find((run) => ['Draft', 'Calculated', 'Pending Approval', 'Rejected'].includes(run.run_status || run.status)) || payrollRuns[0] || {};
    return {
      worker_id: row.worker_id || context.worker_id || workers[0]?.worker_id || '',
      adjustment_type: row.adjustment_type || 'Bonus',
      amount: row.amount || '',
      tax_treatment: row.tax_treatment || 'Taxable',
      apply_to_run_id: row.apply_to_run_id || context.payroll_run_id || targetRun.payroll_run_id || '',
      justification: row.justification || '',
      status: row.status || 'Draft',
    };
  }
  if (mode === 'detail') {
    return {
      payroll_run_id: row.payroll_run_id || '',
      notes: '',
      rejection_reason: '',
    };
  }
  return {
    payroll_run_id: row.payroll_run_id || context.payroll_run_id || '',
    notes: '',
    rejection_reason: '',
  };
}

function createDefaultPayrollState(mode = 'run', data = {}, context = {}) {
  return {
    isOpen: false,
    mode,
    row: context.row || context.payrollRun || context.adjustment || null,
    form: createDefaultPayrollForm(mode, data, context),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function activeTrainingCourses(data = {}) {
  return rowsOf(data.trainingCourses).filter((course) => (
    ['active', 'draft'].includes(normalizeText(course.status))
    && !['generated', 'derived'].includes(normalizeText(course.source_kind))
  ));
}

function createDefaultTrainingForm(mode = 'course', data = {}, context = {}) {
  const courses = activeTrainingCourses(data);
  const assignments = rowsOf(data.trainingAssignments);
  const workers = activeWorkersFromData(data);
  const certifications = rowsOf(data.trainingCertifications);
  const row = context.row || context.course || context.assignment || context.certification || {};
  if (mode === 'course') {
    return {
      course_title: row.course_title || row.course_name || '',
      course_code: row.course_code || '',
      course_type: row.course_type || 'Compliance',
      delivery_method: row.delivery_method || 'Online Self-Paced',
      provider: row.provider || '',
      duration_minutes: row.duration_minutes || '60',
      passing_score: row.passing_score || '80',
      required: row.required === 'true' || Boolean(row.required),
      frequency: row.frequency || 'Annual',
      due_within_days: row.due_within_days || '30',
      assign_to_scope: row.assign_to_scope || '',
      course_content_url: row.course_content_url || '',
      certificate_issued: row.certificate_issued === 'true' || Boolean(row.certificate_issued),
      certificate_validity_months: row.certificate_validity_months || '12',
      expiration_reminder_lead_days: row.expiration_reminder_lead_days || '30',
      status: row.status || 'Active',
    };
  }
  if (mode === 'assignment') {
    return {
      course_id: row.course_id || context.course_id || courses[0]?.course_id || '',
      worker_ids: context.worker_id ? [context.worker_id] : workers.slice(0, 1).map((worker) => worker.worker_id),
      due_date: row.due_date || addDaysIsoDate(todayIsoDate(), 30),
      assignment_notes: row.assignment_notes || '',
      assignment_status: row.assignment_status || 'Assigned',
    };
  }
  if (mode === 'completion') {
    return {
      assignment_id: row.assignment_id || context.assignment_id || '',
      completion_date: todayIsoDate(),
      score: row.score || '',
      certificate_ref: row.certificate_ref || '',
      notes: '',
    };
  }
  if (mode === 'reminder') {
    return {
      assignment_id: row.assignment_id || context.assignment_id || assignments[0]?.assignment_id || '',
      reminder_message: 'Please complete the assigned training before the due date.',
      cc_manager: true,
      reminder_channel: 'In-App',
    };
  }
  if (mode === 'certification') {
    return {
      worker_id: row.worker_id || context.worker_id || workers[0]?.worker_id || '',
      certification_name: row.certification_name || '',
      issuing_body: row.issuing_body || '',
      issue_date: row.issue_date || todayIsoDate(),
      expiration_date: row.expiration_date || addDaysIsoDate(todayIsoDate(), 365),
      certificate_number: row.certificate_number || '',
      document_ref: row.document_ref || '',
      status: row.status || 'Active',
    };
  }
  if (mode === 'renewal') {
    return {
      certification_id: row.certification_id || context.certification_id || certifications[0]?.certification_id || '',
      issue_date: todayIsoDate(),
      expiration_date: addDaysIsoDate(todayIsoDate(), 365),
      certificate_number: '',
      document_ref: '',
      status: 'Active',
      notes: '',
    };
  }
  return {};
}

function createDefaultTrainingState(mode = 'course', data = {}, context = {}) {
  return {
    isOpen: false,
    mode,
    row: context.row || context.course || context.assignment || context.certification || null,
    form: createDefaultTrainingForm(mode, data, context),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function nextFiscalYear() {
  return String(new Date().getFullYear() + 1);
}

function createDefaultPlanningForm(mode = 'headcountPlan', data = {}, context = {}) {
  const fiscalYear = nextFiscalYear();
  const headcountPlans = rowsOf(data.headcountPlans);
  const headcountLines = rowsOf(data.headcountPlanLines);
  const laborBudgets = rowsOf(data.laborBudgets);
  const laborLines = rowsOf(data.laborBudgetLines);
  const forecastScenarios = [
    ...rowsOf(data.forecastWorkflowScenarios).filter((row) => normalizeText(row.source_kind) !== 'generated'),
    ...rowsOf(data.scenarios).map((row) => ({ ...row, status: row.scenario_status || row.status, source_kind: 'generated' })),
  ];
  const departments = rowsOf(data.departments);
  const plan = context.plan || context.row || headcountPlans[0] || {};
  const planLine = context.line || headcountLines.find((line) => line.plan_id === plan.plan_id) || {};
  const budget = context.budget || context.row || laborBudgets[0] || {};
  const budgetLine = context.line || laborLines.find((line) => line.budget_id === budget.budget_id) || {};
  const scenario = context.scenario || context.row || forecastScenarios[0] || {};
  if (mode === 'headcountPlan') {
    return {
      plan_name: `FY${fiscalYear.slice(-2)} Workforce Plan`,
      plan_period: 'Annual',
      fiscal_year: fiscalYear,
      plan_start_date: `${fiscalYear}-01-01`,
      plan_end_date: `${fiscalYear}-12-31`,
      baseline_method: 'Current Headcount',
      notes: '',
      status: 'Draft',
    };
  }
  if (mode === 'headcountLine') {
    return {
      plan_id: plan.plan_id || context.plan_id || '',
      department_id: planLine.department_id || context.department_id || departments[0]?.department_id || '',
      q1_target: planLine.q1_target || planLine.baseline_headcount || '0',
      q2_target: planLine.q2_target || planLine.baseline_headcount || '0',
      q3_target: planLine.q3_target || planLine.baseline_headcount || '0',
      q4_target: planLine.q4_target || planLine.baseline_headcount || '0',
      justification: planLine.justification || '',
    };
  }
  if (mode === 'headcountSubmit') {
    return {
      plan_id: plan.plan_id || context.plan_id || '',
      submission_notes: '',
    };
  }
  if (mode === 'headcountApprove' || mode === 'headcountReject') {
    return {
      plan_id: plan.plan_id || context.plan_id || '',
      approver_role: 'Finance Director',
      approval_notes: '',
      rejection_reason: '',
    };
  }
  if (mode === 'laborBudget') {
    return {
      budget_name: `FY${fiscalYear.slice(-2)} Labor Budget`,
      fiscal_year: fiscalYear,
      budget_period: 'Annual',
      import_from_headcount_plan: Boolean(headcountPlans[0]?.plan_id),
      headcount_plan_id: headcountPlans[0]?.plan_id || '',
      notes: '',
      status: 'Draft',
    };
  }
  if (mode === 'laborLine') {
    return {
      budget_id: budget.budget_id || context.budget_id || '',
      department_id: budgetLine.department_id || context.department_id || departments[0]?.department_id || '',
      salaries_budget: budgetLine.salaries_budget || '0.00',
      benefits_budget: budgetLine.benefits_budget || '0.00',
      overtime_budget: budgetLine.overtime_budget || '0.00',
      contractor_budget: budgetLine.contractor_budget || '0.00',
      total_budget: budgetLine.total_budget || '0.00',
      revision_reason: budgetLine.revision_reason || '',
    };
  }
  if (mode === 'laborSubmit') {
    return {
      budget_id: budget.budget_id || context.budget_id || '',
      submission_notes: '',
    };
  }
  if (mode === 'laborApprove' || mode === 'laborReject') {
    return {
      budget_id: budget.budget_id || context.budget_id || '',
      approver_role: 'Finance Director',
      approval_notes: '',
      rejection_reason: '',
    };
  }
  if (mode === 'forecastScenario') {
    return {
      scenario_name: `FY${fiscalYear.slice(-2)} Growth Case`,
      description: '',
      base_period: `PER-${new Date().getFullYear()}-01`,
      headcount_growth_assumption: '0.0500',
      compensation_inflation_assumption: '0.0400',
      benefits_cost_inflation_assumption: '0.0300',
      attrition_rate_assumption: '0.0200',
      new_hire_ramp_months: '3',
      status: 'Calculated',
    };
  }
  if (mode === 'forecastCompare') {
    const ids = forecastScenarios.slice(0, 2).map((row) => row.scenario_id).filter(Boolean);
    return {
      scenario_ids: ids,
      base_scenario_id: ids[0] || '',
    };
  }
  if (mode === 'forecastPromote') {
    return {
      scenario_id: scenario.scenario_id || context.scenario_id || '',
      budget_name: scenario.scenario_name ? `${scenario.scenario_name} Budget` : `FY${fiscalYear.slice(-2)} Scenario Budget`,
      fiscal_year: fiscalYear,
      budget_period: 'Annual',
      notes: '',
    };
  }
  if (mode === 'planActualReport' || mode === 'planActualExport') {
    return {
      report_period_start: `${new Date().getFullYear()}-01-01`,
      report_period_end: `${new Date().getFullYear()}-12-31`,
      departments: [],
      group_by: 'Department',
      include_headcount: true,
      include_compensation: true,
      include_benefits: false,
      include_overtime: false,
      format: mode === 'planActualExport' ? 'CSV' : 'JSON',
    };
  }
  return {};
}

function createDefaultPlanningState(mode = 'headcountPlan', data = {}, context = {}) {
  return {
    isOpen: false,
    mode,
    row: context.row || context.plan || context.budget || context.scenario || context.line || null,
    form: createDefaultPlanningForm(mode, data, context),
    preview: null,
    result: null,
    message: '',
    error: '',
    isPreviewing: false,
    isCommitting: false,
  };
}

function makePtoAbsenceRequestPayload(form) {
  return {
    worker_id: form.worker_id,
    absence_type: form.absence_type,
    absence_start_date: form.absence_start_date,
    absence_end_date: form.absence_end_date,
    hours_requested: form.hours_requested,
    reason_notes: form.reason_notes,
    request_date: todayIsoDate(),
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makePtoAbsenceDecisionPayload(absenceRequest, form, decision) {
  return {
    absence_request_id: absenceRequest?.absence_request_id || '',
    decision,
    decision_date: form.decision_date,
    decision_notes: form.decision_notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makePayrollRunPayload(form) {
  return {
    payroll_group: form.payroll_group,
    pay_period_start: form.pay_period_start,
    pay_period_end: form.pay_period_end,
    pay_date: form.pay_date,
    include_salaried: Boolean(form.include_salaried),
    include_hourly: Boolean(form.include_hourly),
    off_cycle_run: Boolean(form.off_cycle_run),
    notes: form.notes,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makePayrollRunActionPayload(form) {
  return {
    notes: form.notes || '',
    rejection_reason: form.rejection_reason || '',
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makePayrollAdjustmentPayload(form) {
  return {
    worker_id: form.worker_id,
    adjustment_type: form.adjustment_type,
    amount: form.amount,
    tax_treatment: form.tax_treatment,
    apply_to_run_id: form.apply_to_run_id,
    justification: form.justification,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function payrollOperationMatchesMode(mode, operationType) {
  const expectedByMode = {
    run: 'payroll_run_created',
    adjustment: 'payroll_adjustment_created',
    calculate: 'payroll_run_calculated',
    submit: 'payroll_submitted_for_approval',
    approve: 'payroll_run_approved',
    reject: 'payroll_run_rejected',
    process: 'payroll_run_processed',
  };
  return expectedByMode[mode] === operationType;
}

function makeTrainingCoursePayload(form) {
  return {
    course_title: form.course_title,
    course_code: form.course_code,
    course_type: form.course_type,
    delivery_method: form.delivery_method,
    provider: form.provider,
    duration_minutes: form.duration_minutes,
    passing_score: form.passing_score,
    required: Boolean(form.required),
    frequency: form.frequency,
    due_within_days: form.due_within_days,
    assign_to_scope: form.assign_to_scope,
    course_content_url: form.course_content_url,
    certificate_issued: Boolean(form.certificate_issued),
    certificate_validity_months: form.certificate_validity_months,
    expiration_reminder_lead_days: form.expiration_reminder_lead_days,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTrainingAssignmentPayload(form) {
  return {
    course_id: form.course_id,
    worker_ids: Array.isArray(form.worker_ids) ? form.worker_ids : String(form.worker_ids || '').split(',').map((item) => item.trim()).filter(Boolean),
    due_date: form.due_date,
    assignment_notes: form.assignment_notes,
    assignment_status: form.assignment_status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTrainingCompletionPayload(form) {
  return {
    completion_date: form.completion_date,
    score: form.score,
    certificate_ref: form.certificate_ref,
    notes: form.notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTrainingReminderPayload(form) {
  return {
    reminder_message: form.reminder_message,
    cc_manager: Boolean(form.cc_manager),
    reminder_channel: form.reminder_channel,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTrainingCertificationPayload(form) {
  return {
    worker_id: form.worker_id,
    certification_name: form.certification_name,
    issuing_body: form.issuing_body,
    issue_date: form.issue_date,
    expiration_date: form.expiration_date,
    certificate_number: form.certificate_number,
    document_ref: form.document_ref,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTrainingRenewalPayload(form) {
  return {
    issue_date: form.issue_date,
    expiration_date: form.expiration_date,
    certificate_number: form.certificate_number,
    document_ref: form.document_ref,
    status: form.status,
    notes: form.notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function trainingOperationMatchesMode(mode, operationType) {
  const expectedByMode = {
    course: 'training_course_created',
    assignment: 'training_course_assigned',
    completion: 'training_course_completed',
    reminder: 'training_reminder_sent',
    certification: 'employee_certification_recorded',
    renewal: 'employee_certification_renewed',
  };
  return expectedByMode[mode] === operationType;
}

function makeHeadcountPlanPayload(form) {
  return {
    plan_name: form.plan_name,
    plan_period: form.plan_period,
    fiscal_year: form.fiscal_year,
    plan_start_date: form.plan_start_date,
    plan_end_date: form.plan_end_date,
    baseline_method: form.baseline_method,
    notes: form.notes,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeHeadcountLinePayload(form) {
  return {
    department_id: form.department_id,
    q1_target: form.q1_target,
    q2_target: form.q2_target,
    q3_target: form.q3_target,
    q4_target: form.q4_target,
    justification: form.justification,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeHeadcountSubmitPayload(form) {
  return {
    submission_notes: form.submission_notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeHeadcountApprovalPayload(form) {
  return {
    approver_role: form.approver_role,
    approval_notes: form.approval_notes,
    rejection_reason: form.rejection_reason,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeLaborBudgetPayload(form) {
  return {
    budget_name: form.budget_name,
    fiscal_year: form.fiscal_year,
    budget_period: form.budget_period,
    import_from_headcount_plan: Boolean(form.import_from_headcount_plan),
    headcount_plan_id: form.import_from_headcount_plan ? form.headcount_plan_id : null,
    notes: form.notes,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeLaborLinePayload(form) {
  return {
    department_id: form.department_id,
    salaries_budget: form.salaries_budget,
    benefits_budget: form.benefits_budget,
    overtime_budget: form.overtime_budget,
    contractor_budget: form.contractor_budget,
    total_budget: form.total_budget,
    revision_reason: form.revision_reason,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeLaborSubmitPayload(form) {
  return {
    submission_notes: form.submission_notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeLaborApprovalPayload(form) {
  return {
    approver_role: form.approver_role,
    approval_notes: form.approval_notes,
    rejection_reason: form.rejection_reason,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeForecastScenarioPayload(form) {
  return {
    scenario_name: form.scenario_name,
    description: form.description,
    base_period: form.base_period,
    headcount_growth_assumption: form.headcount_growth_assumption,
    compensation_inflation_assumption: form.compensation_inflation_assumption,
    benefits_cost_inflation_assumption: form.benefits_cost_inflation_assumption,
    attrition_rate_assumption: form.attrition_rate_assumption,
    new_hire_ramp_months: form.new_hire_ramp_months,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeForecastComparePayload(form) {
  return {
    scenario_ids: Array.isArray(form.scenario_ids)
      ? form.scenario_ids
      : String(form.scenario_ids || '').split(',').map((item) => item.trim()).filter(Boolean),
    base_scenario_id: form.base_scenario_id,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeForecastPromotePayload(form) {
  return {
    budget_name: form.budget_name,
    fiscal_year: form.fiscal_year,
    budget_period: form.budget_period,
    notes: form.notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makePlanActualPayload(form) {
  return {
    report_period_start: form.report_period_start,
    report_period_end: form.report_period_end,
    departments: Array.isArray(form.departments)
      ? form.departments
      : String(form.departments || '').split(',').map((item) => item.trim()).filter(Boolean),
    group_by: form.group_by,
    include_headcount: Boolean(form.include_headcount),
    include_compensation: Boolean(form.include_compensation),
    include_benefits: Boolean(form.include_benefits),
    include_overtime: Boolean(form.include_overtime),
    format: form.format,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function planningOperationMatchesMode(mode, operationType) {
  const expectedByMode = {
    headcountPlan: 'headcount_plan_created',
    headcountLine: 'headcount_plan_line_updated',
    headcountSubmit: 'headcount_plan_submitted',
    headcountApprove: 'headcount_plan_approved_finance',
    headcountReject: 'headcount_plan_rejected',
    laborBudget: 'labor_budget_created',
    laborLine: 'labor_budget_line_updated',
    laborSubmit: 'labor_budget_submitted',
    laborApprove: 'labor_budget_approved',
    laborReject: 'labor_budget_rejected',
    forecastScenario: 'forecast_scenario_created',
    forecastCompare: 'forecast_scenarios_compared',
    forecastPromote: 'forecast_scenario_promoted_to_budget',
    planActualReport: 'plan_vs_actual_report_generated',
    planActualExport: 'plan_vs_actual_exported',
  };
  if (mode === 'headcountApprove') {
    return ['headcount_plan_approved_finance', 'headcount_plan_approved_hr'].includes(operationType);
  }
  return expectedByMode[mode] === operationType;
}

function makeBenefitPlanPayload(form) {
  return {
    plan_name: form.plan_name,
    plan_type: form.plan_type,
    carrier_name: form.carrier_name,
    plan_year_start: form.plan_year_start,
    plan_year_end: form.plan_year_end,
    enrollment_type: form.enrollment_type,
    employee_monthly_premium_employee_only: form.employee_monthly_premium_employee_only,
    employee_monthly_premium_family: form.employee_monthly_premium_family,
    employer_monthly_contribution_employee_only: form.employer_monthly_contribution_employee_only,
    employer_monthly_contribution_family: form.employer_monthly_contribution_family,
    deduction_frequency: form.deduction_frequency,
    pre_tax_eligible: Boolean(form.pre_tax_eligible),
    waiting_period: form.waiting_period,
    eligibility_groups: form.eligibility_groups,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeEnrollmentPeriodPayload(form) {
  return {
    enrollment_period_name: form.enrollment_period_name,
    plan_year: form.plan_year,
    enrollment_start_date: form.enrollment_start_date,
    enrollment_end_date: form.enrollment_end_date,
    coverage_effective_date: form.coverage_effective_date,
    eligible_plan_ids: form.eligible_plan_ids || [],
    eligible_employee_scope: form.eligible_employee_scope,
    allow_waiver: Boolean(form.allow_waiver),
    require_re_enrollment: Boolean(form.require_re_enrollment),
    communication_date: form.communication_date,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeEmployeeEnrollmentPayload(form) {
  return {
    worker_id: form.worker_id,
    enrollment_period_id: form.enrollment_period_id,
    plan_id: form.plan_id,
    coverage_tier: form.coverage_tier,
    waiver_selected: Boolean(form.waiver_selected),
    dependent_count: form.dependent_count,
    per_paycheck_cost: form.per_paycheck_cost,
    effective_date: form.effective_date,
    election_status: form.election_status,
    notes: form.notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeLifeEventPayload(form) {
  return {
    worker_id: form.worker_id,
    life_event_type: form.life_event_type,
    event_date: form.event_date,
    affected_plan_ids: form.affected_plan_ids || [],
    supporting_document_ref: form.supporting_document_ref,
    notes: form.notes,
    verification_status: form.verification_status,
    special_enrollment_deadline: form.special_enrollment_deadline,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTalentRequisitionPayload(form) {
  return {
    job_title: form.job_title,
    position_id: form.position_id || null,
    department_id: form.department_id,
    hiring_manager_worker_id: form.hiring_manager_worker_id,
    recruiter_name: form.recruiter_name,
    employment_type: form.employment_type,
    target_start_date: form.target_start_date,
    number_of_openings: form.number_of_openings,
    salary_min: form.salary_min,
    salary_max: form.salary_max,
    work_arrangement: form.work_arrangement,
    site_id: form.site_id,
    job_description: form.job_description,
    required_qualifications: form.required_qualifications,
    preferred_qualifications: form.preferred_qualifications,
    sourcing_channels: form.sourcing_channels,
    priority: form.priority,
    headcount_plan_reference: form.headcount_plan_reference || null,
    justification: form.justification,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTalentCandidatePayload(form) {
  return {
    requisition_id: form.requisition_id,
    first_name: form.first_name,
    last_name: form.last_name,
    email: form.email,
    phone: form.phone,
    source: form.source,
    resume_ref: form.resume_ref,
    linkedin_url: form.linkedin_url,
    current_employer: form.current_employer,
    current_title: form.current_title,
    expected_salary: form.expected_salary,
    candidate_stage: form.candidate_stage,
    status: form.status,
    notes: form.notes,
    trigger: 'human_admin',
    source_system: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTalentOfferPayload(form) {
  return {
    candidate_id: form.candidate_id,
    requisition_id: form.requisition_id,
    offer_salary: form.offer_salary,
    compensation_type: form.compensation_type,
    signing_bonus: form.signing_bonus,
    start_date: form.start_date,
    offer_expiration_date: form.offer_expiration_date,
    benefits_start_date: form.benefits_start_date,
    offer_letter_template: form.offer_letter_template,
    custom_offer_message: form.custom_offer_message,
    offer_status: form.offer_status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeOnboardingTaskPayload(form) {
  return {
    worker_id: form.worker_id || null,
    candidate_id: form.candidate_id || null,
    offer_id: form.offer_id || null,
    task_category: form.task_category,
    task_name: form.task_name,
    assignee_label: form.assignee_label,
    due_date: form.due_date,
    task_status: form.task_status,
    notes: form.notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTimecardSubmitPayload(form) {
  return {
    submitted_date: form.submitted_date,
    submission_notes: form.submission_notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTimecardDecisionPayload(form) {
  return {
    decision_date: form.decision_date,
    approval_notes: form.approval_notes,
    rejection_reason: form.rejection_reason,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeTimecardOverridePayload(form) {
  return {
    override_date: form.override_date,
    override_hours: form.override_hours,
    override_reason: form.override_reason,
    cost_center: form.cost_center,
    project_code: form.project_code,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeOvertimeRequestPayload(form) {
  return {
    worker_id: form.worker_id,
    request_date: form.request_date,
    estimated_overtime_hours: form.estimated_overtime_hours,
    business_justification: form.business_justification,
    project_code: form.project_code,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeOvertimeDecisionPayload(form) {
  return {
    decision_date: form.decision_date,
    decision_notes: form.decision_notes,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeWorkSchedulePayload(form) {
  return {
    schedule_name: form.schedule_name,
    schedule_type: form.schedule_type,
    days_per_week: form.days_per_week,
    hours_per_day: form.hours_per_day,
    break_rule: form.break_rule,
    eligibility_group: form.eligibility_group,
    status: form.status,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeScheduleAssignmentPayload(form) {
  return {
    schedule_id: form.schedule_id,
    worker_id: form.worker_id,
    effective_date: form.effective_date,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function isOpenPosition(position) {
  return String(position?.position_status || '').toLowerCase() === 'open';
}

function valueOrDash(value) {
  return value === null || value === undefined || value === '' ? '-' : value;
}

function normalizeText(value) {
  return String(value || '').toLowerCase().trim();
}

function textMatchesQuery(values, query) {
  const normalizedQuery = normalizeText(query);
  if (!normalizedQuery) return true;
  return values.some((value) => normalizeText(value).includes(normalizedQuery));
}

function uniqueOptions(values) {
  return Array.from(new Set(values.filter(Boolean))).sort((a, b) => String(a).localeCompare(String(b)));
}

function compactStatus(value) {
  return displayFromCode(value || 'unknown');
}

function siteDisplay(site, fallbackId = '') {
  if (!site) return fallbackId || 'Location pending';
  return site.site_name || site.city || fallbackId || 'Location pending';
}

function formatRateRange(jobProfile) {
  const min = numberValue(jobProfile?.rate_min);
  const max = numberValue(jobProfile?.rate_max);
  if (!min || !max) return 'Not available';
  if (String(jobProfile?.pay_type || '').toLowerCase() === 'hourly') {
    return `$${min.toFixed(0)} - $${max.toFixed(0)}/hr`;
  }
  return `${formatMoney(min)} - ${formatMoney(max)}`;
}

function useWorkerAssignmentContextMap(workers, readiness, disabled) {
  const [contexts, setContexts] = useState({});
  const [isLoading, setIsLoading] = useState(false);
  const [errorCount, setErrorCount] = useState(0);
  const workerIds = workers.map((worker) => worker.worker_id).filter(Boolean).join('|');

  useEffect(() => {
    const ids = workerIds ? workerIds.split('|').slice(0, 50) : [];
    if (disabled || readiness.isOffline || readiness.isLoading || !ids.length) {
      setContexts({});
      setIsLoading(false);
      setErrorCount(0);
      return undefined;
    }

    let isMounted = true;
    setIsLoading(true);
    Promise.allSettled(ids.map(async (workerId) => ({
      workerId,
      context: await getWorkerAssignmentContext(workerId),
    }))).then((results) => {
      if (!isMounted) return;
      const nextContexts = {};
      let nextErrors = 0;
      results.forEach((result) => {
        if (result.status === 'fulfilled') {
          nextContexts[result.value.workerId] = result.value.context;
        } else {
          nextErrors += 1;
        }
      });
      setContexts(nextContexts);
      setErrorCount(nextErrors);
      setIsLoading(false);
    });

    return () => {
      isMounted = false;
    };
  }, [workerIds, disabled, readiness.isOffline, readiness.isLoading, readiness.generationAt]);

  return { contexts, isLoading, errorCount };
}

function usePositionContextMap(positions, readiness, disabled) {
  const [contexts, setContexts] = useState({});
  const [isLoading, setIsLoading] = useState(false);
  const [errorCount, setErrorCount] = useState(0);
  const positionIds = positions.map((position) => position.position_id).filter(Boolean).join('|');

  useEffect(() => {
    const ids = positionIds ? positionIds.split('|').slice(0, 75) : [];
    if (disabled || readiness.isOffline || readiness.isLoading || !ids.length) {
      setContexts({});
      setIsLoading(false);
      setErrorCount(0);
      return undefined;
    }

    let isMounted = true;
    setIsLoading(true);
    Promise.allSettled(ids.map(async (positionId) => ({
      positionId,
      context: await getPositionContext(positionId),
    }))).then((results) => {
      if (!isMounted) return;
      const nextContexts = {};
      let nextErrors = 0;
      results.forEach((result) => {
        if (result.status === 'fulfilled') {
          nextContexts[result.value.positionId] = result.value.context;
        } else {
          nextErrors += 1;
        }
      });
      setContexts(nextContexts);
      setErrorCount(nextErrors);
      setIsLoading(false);
    });

    return () => {
      isMounted = false;
    };
  }, [positionIds, disabled, readiness.isOffline, readiness.isLoading, readiness.generationAt]);

  return { contexts, isLoading, errorCount };
}

function makePositionStaffingPayload(state) {
  return {
    position_id: state.selectedPosition?.position_id || '',
    worker_display_name: state.form.worker_display_name,
    employee_type: state.form.employee_type,
    worker_type: state.form.worker_type,
    home_country: state.form.home_country,
    effective_date: state.form.effective_date,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeWorkerTransferPayload(state) {
  return {
    worker_id: state.selectedWorker?.worker_id || '',
    target_department_id: state.form.target_department_id,
    target_position_id: state.form.target_position_id || null,
    create_position: Boolean(state.form.create_position && !state.form.target_position_id),
    effective_date: state.form.effective_date,
    transfer_reason: state.form.transfer_reason,
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function makeWorkerTerminationPayload(state) {
  return {
    worker_id: state.selectedWorker?.worker_id || '',
    effective_date: state.form.effective_date,
    last_day_worked: state.form.last_day_worked,
    termination_type: state.form.termination_type,
    termination_reason: state.form.termination_reason,
    eligible_for_rehire: Boolean(state.form.eligible_for_rehire),
    trigger: 'human_admin',
    source: 'frontend',
    actor_label: 'local reviewer',
  };
}

function defaultTargetDepartmentId(data, context) {
  const currentDepartmentId = context?.current_assignment?.department_id || context?.department?.department_id || '';
  const lookupDepartments = data.workforceLookups?.departments || [];
  const sourceDepartments = lookupDepartments.length ? lookupDepartments : rowsOf(data.departments);
  const match = sourceDepartments.find((department) => department.department_id && department.department_id !== currentDepartmentId);
  return match?.department_id || '';
}

function formatLongDate(value = new Date()) {
  return new Intl.DateTimeFormat('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  }).format(value);
}

function initials(value) {
  return String(value || '')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join('') || 'HR';
}

function buildNotificationItems(readiness, data, loadState) {
  const items = [];
  if (loadState === 'offline') {
    items.push({
      level: 'danger',
      title: 'API connection unavailable',
      detail: 'Offline preview data is showing',
      time: 'now',
    });
  }
  if (readiness.validationFreshness === 'stale' || readiness.validationStatus !== 'passed') {
    items.push({
      level: readiness.validationErrors ? 'danger' : 'warning',
      title: 'Validation needs review',
      detail: `${readiness.validationStatus || 'unknown'} - ${freshnessLabel(readiness.validationFreshness)}`,
      time: 'latest',
    });
  }
  if (readiness.exportFreshness === 'stale' || readiness.exportFreshness === 'missing') {
    items.push({
      level: 'warning',
      title: 'Export freshness pending',
      detail: `${readiness.exportBatch || 'No batch'} - ${freshnessLabel(readiness.exportFreshness)}`,
      time: 'latest',
    });
  }
  readiness.warnings.slice(0, 2).forEach((warning) => {
    items.push({
      level: warning.level,
      title: warning.label,
      detail: warning.detail,
      time: 'readiness',
    });
  });
  if (!items.length) {
    items.push({
      level: 'ready',
      title: 'Operational readiness current',
      detail: `${data.health?.service || 'Evergen HRIS'} connected`,
      time: 'now',
    });
  }
  return items.slice(0, 4);
}

function KpiCard({ label, value, note }) {
  return (
    <article className="kpi-card">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{note}</small>
    </article>
  );
}

function DataTable({ rows, columns, label = 'view', isLoading = false, isFallback = false, error = '' }) {
  if (isLoading) {
    return <div className="empty-state loading-state">Loading {label} data from FastAPI. Route controls remain visible while source data loads.</div>;
  }
  if (error) {
    return <div className="empty-state error-state">Unable to load {label}: {error}</div>;
  }
  if (isFallback) {
    return <div className="empty-state warning-state">Offline preview: API data did not load for {label}. This is not production state.</div>;
  }
  if (!rows.length) {
    return <div className="empty-state">No {label} rows are available for the current source data.</div>;
  }
  return (
    <div className="table-shell">
      <div className="table-scroll-note">Showing {formatNumber(rows.length)} rows. Scroll horizontally for additional columns.</div>
      <div className="table-wrap" role="region" tabIndex="0" aria-label={`${label} table`}>
        <table className="data-table">
          <caption>{displayFromCode(label)} records</caption>
          <thead>
            <tr>
              {columns.map((column) => (
                <th key={column}>{column.replaceAll('_', ' ')}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={`${row[columns[0]] || 'row'}-${index}`}>
                {columns.map((column) => (
                  <td key={column}>{tableCellValue(row[column])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function tableCellValue(value) {
  if (value === null || value === undefined || value === '') return '-';
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  if (Array.isArray(value)) return value.length ? `${formatNumber(value.length)} items` : 'None';
  if (typeof value === 'object') {
    return value.label || value.name || value.title || value.status || value.id || 'Structured data';
  }
  return String(value);
}

function DataSection({ config, payload, isFallback, error, isLoading }) {
  const rows = rowsOf(payload);
  const columns = tableColumns[config.key] ?? Object.keys(rows[0] ?? {}).slice(0, 6);
  return (
    <section className="section-stack">
      <PanelTitle title={config.title} meta={`${formatNumber(payload?.count ?? rows.length)} rows`} />
      <p className="section-note">{config.description}</p>
      <DataTable
        rows={rows}
        columns={columns}
        label={config.title}
        isLoading={isLoading}
        isFallback={isFallback}
        error={error}
      />
    </section>
  );
}

function WorkforceStatCard({ icon, label, value, note, tone = 'blue' }) {
  return (
    <article className={`workforce-stat-card ${tone}`}>
      <span className="workforce-stat-icon"><NavIcon name={icon} /></span>
      <div>
        <strong>{value}</strong>
        <span>{label}</span>
        <small>{note}</small>
      </div>
    </article>
  );
}

function EmployeeIdentity({ worker }) {
  return (
    <div className="employee-identity">
      <span className="employee-avatar">{initials(workerName(worker))}</span>
      <div>
        <strong>{workerName(worker)}</strong>
        <small>{worker.work_email || worker.employee_number || worker.worker_id}</small>
      </div>
    </div>
  );
}

function VisualRowAction({ label = 'View', onClick }) {
  return (
    <button type="button" className="visual-row-action" onClick={onClick} title={label} aria-label={label}>
      View
    </button>
  );
}

function WorkforceToolbar({ searchValue, onSearchChange, searchPlaceholder, children }) {
  return (
    <div className="hris-toolbar" aria-label="Current route filters and actions">
      <label className="hris-search-field">
        <UtilityIcon name="search" />
        <span className="sr-only">Search current route rows</span>
        <input value={searchValue} onChange={(event) => onSearchChange(event.target.value)} placeholder={searchPlaceholder} />
      </label>
      <div className="hris-toolbar-controls">
        {children}
      </div>
      <small className="hris-toolbar-note">Filters apply to loaded rows only; workflow actions remain guarded.</small>
    </div>
  );
}
function Workers({ data, readiness, lifecycleWorkflow }) {
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [typeFilter, setTypeFilter] = useState('All');
  const workers = rowsOf(data.workers);
  const workersFallback = fallbackFor(data, 'workers');
  const contextState = useWorkerAssignmentContextMap(workers, readiness, workersFallback);
  const workflowDisabled = readiness.isOffline || readiness.isLoading || workersFallback;
  const statusOptions = uniqueOptions(workers.map((worker) => worker.current_status));
  const typeOptions = uniqueOptions(workers.map((worker) => worker.employee_type || worker.worker_type));
  const filteredWorkers = workers.filter((worker) => {
    const context = contextState.contexts[worker.worker_id] || {};
    const department = context.department || {};
    const position = context.position || {};
    const site = context.site || {};
    const jobProfile = context.job_profile || {};
    const type = worker.employee_type || worker.worker_type || '';
    const status = worker.current_status || '';
    if (statusFilter !== 'All' && status !== statusFilter) return false;
    if (typeFilter !== 'All' && type !== typeFilter) return false;
    return textMatchesQuery([
      worker.worker_display_name,
      worker.work_email,
      worker.employee_number,
      department.department_name,
      position.position_title,
      jobProfile.job_title,
      site.site_name,
      site.city,
      type,
      status,
    ], query);
  });

  return (
    <section className="workforce-page">
      <div className="page-count-line">
        {formatNumber(filteredWorkers.length)} of {formatNumber(data.workers?.count ?? workers.length)} employees
        {contextState.isLoading && <span>Loading assignment context</span>}
        {contextState.errorCount > 0 && <span>{formatNumber(contextState.errorCount)} context request(s) unavailable</span>}
      </div>
      <WorkforceToolbar searchValue={query} onSearchChange={setQuery} searchPlaceholder="Search by name, email, position...">
        <select className="hris-filter-select" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} aria-label="Filter workers by status">
          <option value="All">All statuses</option>
          {statusOptions.map((status) => <option value={status} key={status}>{compactStatus(status)}</option>)}
        </select>
        <select className="hris-filter-select" value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)} aria-label="Filter workers by employee type">
          <option value="All">All types</option>
          {typeOptions.map((type) => <option value={type} key={type}>{displayFromCode(type)}</option>)}
        </select>
      </WorkforceToolbar>

      {readiness.isLoading || data.__errors?.workers || workersFallback || !workers.length ? (
        <DataTable
          rows={workers}
          columns={tableColumns.workers}
          label="Workers"
          isLoading={readiness.isLoading}
          isFallback={workersFallback}
          error={data.__errors?.workers}
        />
      ) : (
        <div className="table-wrap hris-table-wrap">
          <table className="hris-data-table workers-table">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Department</th>
                <th>Position</th>
                <th>Location</th>
                <th>Type</th>
                <th>Start Date</th>
                <th>Status</th>
                <th aria-label="Actions" />
              </tr>
            </thead>
            <tbody>
              {filteredWorkers.map((worker) => {
                const context = contextState.contexts[worker.worker_id] || {};
                const department = context.department || {};
                const position = context.position || {};
                const site = context.site || {};
                const jobProfile = context.job_profile || {};
                return (
                  <tr key={worker.worker_id}>
                    <td><EmployeeIdentity worker={worker} /></td>
                    <td>{valueOrDash(department.department_name || department.department_id || 'Assignment pending')}</td>
                    <td>
                      <strong>{valueOrDash(position.position_title || jobProfile.job_title || 'Position pending')}</strong>
                      {!context.current_assignment && <small className="table-note">Context from source worker record only</small>}
                    </td>
                    <td>{siteDisplay(site, worker.home_country)}</td>
                    <td>{displayFromCode(worker.employee_type || worker.worker_type)}</td>
                    <td>{valueOrDash(worker.hire_date)}</td>
                    <td><StatusBadge status={worker.current_status} /></td>
                    <td>
                      <WorkerLifecycleActions
                        worker={worker}
                        disabled={workflowDisabled}
                        onOpen={lifecycleWorkflow.onOpen}
                      />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {!filteredWorkers.length && <div className="empty-state">No workers match the current filters.</div>}
        </div>
      )}
      <WorkerLifecyclePanel
        data={data}
        readiness={readiness}
        state={lifecycleWorkflow.state}
        workflowDisabled={workflowDisabled}
        onClose={lifecycleWorkflow.onClose}
        onFieldChange={lifecycleWorkflow.onFieldChange}
        onPreview={lifecycleWorkflow.onPreview}
        onCommit={lifecycleWorkflow.onCommit}
      />
    </section>
  );
}

function departmentBudgetValue(departmentId, payrollRows, headcount, openCount) {
  const gross = payrollRows
    .filter((row) => row.department_id === departmentId)
    .reduce((total, row) => total + numberValue(row.gross_pay), 0);
  if (gross) return gross * 24;
  return (headcount * 125000) + (openCount * 90000);
}

function Departments({ data, readiness }) {
  const departments = rowsOf(data.departments);
  const positions = rowsOf(data.positions);
  const payrollRows = rowsOf(data.payroll);
  const departmentsFallback = fallbackFor(data, 'departments');
  const positionContextState = usePositionContextMap(positions, readiness, departmentsFallback);
  const sitesById = new Map((data.workforceLookups?.sites || []).map((site) => [site.site_id, site]));
  const contexts = Object.values(positionContextState.contexts);
  const departmentRows = departments.map((department) => {
    const contextRows = contexts.filter((context) => (
      context.department?.department_id === department.department_id
      || context.position?.department_id === department.department_id
    ));
    const fallbackPositions = positions
      .filter((position) => position.department_id === department.department_id)
      .map((position) => ({ position, department, site: sitesById.get(position.site_id), current_worker: null }));
    const sourceRows = contextRows.length ? contextRows : fallbackPositions;
    const workers = sourceRows.map((row) => row.current_worker).filter(Boolean);
    const headcount = workers.length || sourceRows.filter((row) => String(row.position?.position_status || '').toLowerCase() === 'filled').length;
    const openCount = sourceRows.filter((row) => isOpenPosition(row.position)).length;
    const site = sourceRows[0]?.site || sitesById.get(department.site_id) || {};
    const annualBudget = departmentBudgetValue(department.department_id, payrollRows, headcount, openCount);
    return {
      department,
      workers,
      leader: workers[0] ? workerName(workers[0]) : 'Department lead pending',
      headcount,
      openCount,
      annualBudget,
      budgetPerHead: headcount ? annualBudget / headcount : 0,
      location: siteDisplay(site, department.site_id),
    };
  }).sort((a, b) => String(a.department.department_name).localeCompare(String(b.department.department_name)));
  const totalHeadcount = departmentRows.reduce((total, row) => total + row.headcount, 0);
  const totalBudget = departmentRows.reduce((total, row) => total + row.annualBudget, 0);
  const openPositions = departmentRows.reduce((total, row) => total + row.openCount, 0);

  return (
    <section className="workforce-page">
      <div className="page-count-line">
        {formatNumber(departments.length)} departments - {formatNumber(totalHeadcount)} position-derived headcount
        {positionContextState.isLoading && <span>Loading position context</span>}
      </div>
      <section className="workforce-summary-grid">
        <WorkforceStatCard icon="departments" label="Departments" value={formatNumber(departments.length)} note="Active source departments" />
        <WorkforceStatCard icon="workers" label="Headcount" value={formatNumber(totalHeadcount)} note="Derived from position context" tone="green" />
        <WorkforceStatCard icon="positions" label="Open Positions" value={formatNumber(openPositions)} note="Open seats by department" tone="amber" />
        <WorkforceStatCard icon="budget" label="Budget View" value={formatMoney(totalBudget)} note="Annualized or derived" tone="purple" />
      </section>

      {readiness.isLoading || data.__errors?.departments || departmentsFallback || !departments.length ? (
        <DataTable
          rows={departments}
          columns={tableColumns.departments}
          label="Departments"
          isLoading={readiness.isLoading}
          isFallback={departmentsFallback}
          error={data.__errors?.departments}
        />
      ) : (
        <>
          <section className="department-card-grid" aria-label="Department cards">
            {departmentRows.map((row) => (
              <article className="department-card" key={row.department.department_id}>
                <div className="department-card-heading">
                  <div>
                    <h2>{row.department.department_name || row.department.department_id}</h2>
                    <span>Head: {row.leader}</span>
                  </div>
                  <span className="read-only-pill">Read-only</span>
                </div>
                <div className="department-metrics">
                  <div><span>Headcount</span><strong>{formatNumber(row.headcount)}</strong></div>
                  <div><span>Budget</span><strong>{formatMoney(row.annualBudget)}</strong></div>
                </div>
                <div className="department-meta">
                  <span>{row.location}</span>
                  <span>{row.department.cost_center || row.department.department_code || row.department.department_id}</span>
                </div>
                <div className="avatar-stack" aria-label="Team initials">
                  {(row.workers.length ? row.workers : [{ worker_display_name: row.department.department_name }]).slice(0, 5).map((worker, index) => (
                    <span key={`${row.department.department_id}-${worker.worker_id || index}`}>{initials(workerName(worker))}</span>
                  ))}
                </div>
              </article>
            ))}
          </section>

          <article className="panel department-summary-panel">
            <PanelTitle title="Department Summary" meta={`${formatNumber(departmentRows.length)} departments`} />
            <div className="table-wrap hris-table-wrap">
              <table className="hris-data-table">
                <thead>
                  <tr>
                    <th>Department</th>
                    <th>Head</th>
                    <th>Headcount</th>
                    <th>Annual Budget</th>
                    <th>Budget / HC</th>
                    <th>Cost Center</th>
                    <th>Location</th>
                  </tr>
                </thead>
                <tbody>
                  {departmentRows.map((row) => (
                    <tr key={row.department.department_id}>
                      <td><strong>{row.department.department_name || row.department.department_id}</strong></td>
                      <td>{row.leader}</td>
                      <td>{formatNumber(row.headcount)}</td>
                      <td>{formatMoney(row.annualBudget)}</td>
                      <td>{row.budgetPerHead ? formatMoney(row.budgetPerHead) : '-'}</td>
                      <td>{valueOrDash(row.department.cost_center || row.department.department_code)}</td>
                      <td>{row.location}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </article>
        </>
      )}
    </section>
  );
}

function PanelTitle({ title, meta }) {
  return (
    <div className="panel-heading">
      <h2>{title}</h2>
      <span>{meta}</span>
    </div>
  );
}

function NavIcon({ name }) {
  const paths = {
    dashboard: <path d="M4 5h6v6H4V5Zm10 0h6v6h-6V5ZM4 15h6v4H4v-4Zm10 0h6v4h-6v-4Z" />,
    workers: <path d="M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm8 1a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM3 19c.6-3 2.4-5 5-5s4.4 2 5 5M12 19c.4-2.2 1.8-3.8 4-3.8 2.5 0 4.2 1.6 5 3.8" />,
    departments: <path d="M4 20V7h6v13M14 20V4h6v16M2 20h20M6 10h2M6 14h2M16 8h2M16 12h2M16 16h2" />,
    positions: <path d="M5 8h14v12H5V8Zm4 0V5h6v3M8 13h8" />,
    payroll: <path d="M12 3v18M17 7.5c-.8-1-2.2-1.5-4-1.5-2.3 0-4 1.1-4 2.8 0 4.2 8 1.8 8 6 0 1.8-1.8 3.2-4.4 3.2-2 0-3.6-.7-4.6-1.9" />,
    time: <path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-13v5l3 2" />,
    benefits: <path d="M12 20s-7-4.4-8.6-9.1C2.2 7.4 4.3 5 7 5c1.6 0 3 .8 5 2.7C14 5.8 15.4 5 17 5c2.7 0 4.8 2.4 3.6 5.9C19 15.6 12 20 12 20Z" />,
    calendar: <path d="M5 5h14v15H5V5Zm0 5h14M8 3v4M16 3v4" />,
    hiring: <path d="M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM3 19c.6-3 2.4-5 5-5 1.8 0 3.2.9 4.1 2.5M17 9v8M13 13h8" />,
    training: <path d="m3 8 9-4 9 4-9 4-9-4Zm4 3v5c1.2 1.3 2.8 2 5 2s3.8-.7 5-2v-5" />,
    headcount: <path d="M4 18v-4M9 18V8M14 18v-6M19 18V5M3 20h18" />,
    budget: <path d="M4 19h16M7 17V9M12 17V5M17 17v-6" />,
    forecast: <path d="M4 16c3-5 5.5-5 8-1s5 4 8-3M4 20h16" />,
    variance: <path d="M5 8h14M5 16h14M8 5 5 8l3 3M16 13l3 3-3 3" />,
    exports: <path d="M12 4v10M8 10l4 4 4-4M5 20h14" />,
    administration: <path d="M12 3 4 6v6c0 4.5 3.1 7.4 8 9 4.9-1.6 8-4.5 8-9V6l-8-3Zm0 6v5" />,
  };
  return (
    <svg className="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
      <g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7">
        {paths[name] || paths.dashboard}
      </g>
    </svg>
  );
}

function UtilityIcon({ name }) {
  const paths = {
    search: <path d="m20 20-4.4-4.4M18 11a7 7 0 1 1-14 0 7 7 0 0 1 14 0Z" />,
    bell: <path d="M18 9a6 6 0 1 0-12 0c0 7-3 7-3 7h18s-3 0-3-7M10 20h4" />,
    chevron: <path d="m8 10 4 4 4-4" />,
    shield: <path d="M12 3 5 6v5c0 4.4 2.8 7.5 7 9 4.2-1.5 7-4.6 7-9V6l-7-3Z" />,
    user: <path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4 21c.8-4.3 3.5-6.5 8-6.5s7.2 2.2 8 6.5" />,
    settings: <path d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7ZM19 12h2M3 12h2M12 3v2M12 19v2M17.7 6.3l-1.4 1.4M7.7 16.3l-1.4 1.4M17.7 17.7l-1.4-1.4M7.7 7.7 6.3 6.3" />,
    edit: <path d="M4 20h4L19.5 8.5a2.1 2.1 0 0 0-3-3L5 17v3ZM14.8 7.2l2 2" />,
    signout: <path d="M10 5H5v14h5M14 8l4 4-4 4M18 12H9" />,
  };
  return (
    <svg className="utility-icon" viewBox="0 0 24 24" aria-hidden="true">
      <g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8">
        {paths[name] || paths.search}
      </g>
    </svg>
  );
}

function AppSidebar({ activeSection, onNavigate }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark"><UtilityIcon name="shield" /></span>
        <div>
          <strong>Evergen HRIS</strong>
          <span>Enterprise Workforce</span>
        </div>
      </div>
      <nav className="grouped-nav" aria-label="Enterprise HRIS sections">
        {navGroups.map((group) => (
          <div className="nav-group" key={group.label}>
            <span className="nav-group-label">{group.label}</span>
            {group.items.map((item) => (
              <button
                type="button"
                className={item.label === activeSection ? 'nav-item active' : 'nav-item'}
                key={item.label}
                onClick={() => onNavigate(item.label)}
              >
                <NavIcon name={item.icon} />
                <span>{item.label}</span>
                {item.label === activeSection && <span className="nav-chevron">&gt;</span>}
              </button>
            ))}
          </div>
        ))}
      </nav>
    </aside>
  );
}

function SearchShell() {
  return (
    <label className="search-shell" title="Visual shell only; search is not wired to backend filtering yet.">
      <UtilityIcon name="search" />
      <input readOnly aria-label="Search visual shell" placeholder="Search... visual only" />
      <span className="search-shell-note">read-only</span>
    </label>
  );
}

function NotificationPopover({ items, onOpenAction }) {
  return (
    <div className="notification-popover">
      <div className="popover-heading">
        <strong>Notifications</strong>
        <span>{items.length} new</span>
      </div>
      {items.map((item) => (
        <div className="notification-row" key={`${item.title}-${item.detail}`}>
          <span className={`notification-dot ${item.level}`} />
          <div>
            <strong>{item.title}</strong>
            <small>{item.detail}</small>
          </div>
          <span>{item.time}</span>
        </div>
      ))}
      <button type="button" className="popover-action-button" onClick={() => onOpenAction?.('notifications.manage')}>
        Manage Notifications
      </button>
    </div>
  );
}

function ProfileMenu({ onOpenAction }) {
  return (
    <div className="profile-popover">
      <div className="profile-summary">
        <strong>Jordan Ellis</strong>
        <span>admin@evergen.local</span>
      </div>
      <button type="button" onClick={() => onOpenAction?.('profile.myProfile')}><UtilityIcon name="user" /> My Profile</button>
      <button type="button" onClick={() => onOpenAction?.('profile.accountSettings')}><UtilityIcon name="settings" /> Account Settings</button>
      <button type="button" className="danger-action" onClick={() => onOpenAction?.('profile.signOut')}><UtilityIcon name="exports" /> Sign Out</button>
      <small>Profile actions are read-only because HRIS auth/RBAC is out of scope.</small>
    </div>
  );
}

function AppTopbar({
  activeSection,
  loadState,
  readiness,
  data,
  notificationOpen,
  profileOpen,
  onToggleNotifications,
  onToggleProfile,
  onOpenAction,
}) {
  const notificationItems = buildNotificationItems(readiness, data, loadState);
  return (
    <header className="topbar">
      <div className="breadcrumb" aria-label="Breadcrumb">
        <span>Evergen</span>
        <span>&gt;</span>
        <strong>{activeSection}</strong>
      </div>
      <div className="topbar-actions">
        <SearchShell />
        <div className="popover-anchor">
          <button
            type="button"
            className="icon-button notification-button"
            aria-label="Read notifications"
            aria-expanded={notificationOpen}
            onClick={onToggleNotifications}
          >
            <UtilityIcon name="bell" />
            <span className="notification-indicator" />
          </button>
          {notificationOpen && <NotificationPopover items={notificationItems} onOpenAction={onOpenAction} />}
        </div>
        <div className="popover-anchor">
          <button
            type="button"
            className="user-trigger"
            aria-label="Open profile menu"
            aria-expanded={profileOpen}
            onClick={onToggleProfile}
          >
            <span className="avatar">{initials('Jordan Ellis')}</span>
            <span className="user-copy">
              <strong>Jordan Ellis</strong>
              <small>HR Administrator</small>
            </span>
            <UtilityIcon name="chevron" />
          </button>
          {profileOpen && <ProfileMenu onOpenAction={onOpenAction} />}
        </div>
      </div>
    </header>
  );
}

function normalizeActionField(field) {
  const [name, label, type, required, options, target, validation] = field;
  return { name, label, type, required, options: options || [], target, validation };
}

function getActionFormSpec(actionId, context = {}) {
  const base = actionFormSpecs[actionId] || actionFormSpecs['dashboard.exportReport'];
  const fields = (base.fields || []).map(normalizeActionField);
  return {
    ...base,
    ...context,
    fields: fields.map((field) => ({
      ...field,
      value: context.defaultValues?.[field.name] ?? field.value ?? '',
    })),
  };
}

function actionFormInitialValues(fields) {
  return fields.reduce((values, field) => {
    values[field.name] = field.type === 'checkbox' ? Boolean(field.value) : (field.value || '');
    return values;
  }, {});
}

function ActionFormModal({ action, readiness, onClose }) {
  if (!action) return null;
  const spec = getActionFormSpec(action.actionId, action.context || {});
  const [values, setValues] = useState(() => actionFormInitialValues(spec.fields));
  const saveReason = readiness?.isOffline
    ? 'Save is disabled because the UI is in offline preview mode.'
    : spec.missingReason;

  function updateValue(field, value) {
    setValues((current) => ({ ...current, [field.name]: value }));
  }

  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal action-form-modal" role="dialog" aria-modal="true" aria-label={spec.modalTitle}>
        <PanelTitle title={spec.modalTitle} meta={`${spec.page} / ${spec.buttonLabel}`} />
        <div className="workflow-body">
          <p className="workflow-intent-note">
            This visible product action is retained for review. Persistence stays disabled until the required workflow table and contract are approved.
          </p>
          <div className="empty-state warning-state action-save-disabled-note">
            <strong>Save disabled</strong>
            <span>{saveReason}</span>
          </div>
          <div className="workflow-form action-form-grid">
            {spec.fields.map((field) => (
              <label className={field.type === 'textarea' ? 'wide' : ''} key={field.name}>
                <span>{field.label}{field.required ? ' *' : ''}</span>
                {field.type === 'select' ? (
                  <select value={values[field.name]} onChange={(event) => updateValue(field, event.target.value)}>
                    <option value="">Select...</option>
                    {field.options.map((option) => (
                      <option value={option} key={option}>{displayFromCode(option)}</option>
                    ))}
                  </select>
                ) : field.type === 'textarea' ? (
                  <textarea value={values[field.name]} onChange={(event) => updateValue(field, event.target.value)} rows={3} />
                ) : field.type === 'checkbox' ? (
                  <input type="checkbox" checked={Boolean(values[field.name])} onChange={(event) => updateValue(field, event.target.checked)} />
                ) : (
                  <input type={field.type || 'text'} value={values[field.name]} onChange={(event) => updateValue(field, event.target.value)} />
                )}
                <small>{field.target} / {field.validation}</small>
              </label>
            ))}
          </div>
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button type="button" className="primary" disabled title={saveReason}>Save</button>
          </div>
        </div>
      </article>
    </div>
  );
}

function BenefitPlanModal({ state, readiness, onClose, onFieldChange, onPreview, onCommit }) {
  if (!state.isOpen) return null;
  const form = state.form || createDefaultBenefitPlanForm();
  const isCompleted = state.result?.status === 'completed';
  const saveDisabledReason = readiness?.isOffline
    ? 'Connect to FastAPI real data before saving a benefit plan.'
    : !state.preview?.can_commit
      ? 'Run a successful preview before saving.'
      : '';
  const canPreview = !state.isPreviewing && !state.isCommitting && !isCompleted && !readiness?.isOffline && !readiness?.isLoading;
  const canCommit = !state.isCommitting && !isCompleted && state.preview?.can_commit && !readiness?.isOffline && !readiness?.isLoading;
  const previewPlan = state.preview?.proposed_plan;
  const createdPlan = state.result?.created_plan;
  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal benefit-plan-modal" role="dialog" aria-modal="true" aria-labelledby="benefit-plan-title">
        <PanelTitle title="Add Benefit Plan" meta="writes benefit_plans" />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{state.message}</div>}
          {readiness?.isOffline && (
            <div className="empty-state warning-state">Offline preview mode cannot save Benefit Plan Master rows.</div>
          )}
          <div className="workflow-form benefit-plan-form">
            <label className="wide">
              <span>Plan name *</span>
              <input value={form.plan_name} onChange={(event) => onFieldChange('plan_name', event.target.value)} />
            </label>
            <label>
              <span>Plan type *</span>
              <select value={form.plan_type} onChange={(event) => onFieldChange('plan_type', event.target.value)}>
                {['Medical', 'Dental', 'Vision', 'Retirement', 'Life', 'FSA'].map((option) => (
                  <option value={option} key={option}>{option}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Carrier / provider *</span>
              <input value={form.carrier_name} onChange={(event) => onFieldChange('carrier_name', event.target.value)} />
            </label>
            <label>
              <span>Plan year start *</span>
              <input type="date" value={form.plan_year_start} onChange={(event) => onFieldChange('plan_year_start', event.target.value)} />
            </label>
            <label>
              <span>Plan year end *</span>
              <input type="date" value={form.plan_year_end} onChange={(event) => onFieldChange('plan_year_end', event.target.value)} />
            </label>
            <label>
              <span>Enrollment type</span>
              <select value={form.enrollment_type} onChange={(event) => onFieldChange('enrollment_type', event.target.value)}>
                <option value="open_enrollment">Open enrollment</option>
                <option value="new_hire">New hire</option>
                <option value="life_event">Life event</option>
                <option value="annual">Annual</option>
              </select>
            </label>
            <label>
              <span>Employee premium - employee only</span>
              <input type="number" min="0" step="0.01" value={form.employee_monthly_premium_employee_only} onChange={(event) => onFieldChange('employee_monthly_premium_employee_only', event.target.value)} />
            </label>
            <label>
              <span>Employee premium - family</span>
              <input type="number" min="0" step="0.01" value={form.employee_monthly_premium_family} onChange={(event) => onFieldChange('employee_monthly_premium_family', event.target.value)} />
            </label>
            <label>
              <span>Employer contribution - employee only</span>
              <input type="number" min="0" step="0.01" value={form.employer_monthly_contribution_employee_only} onChange={(event) => onFieldChange('employer_monthly_contribution_employee_only', event.target.value)} />
            </label>
            <label>
              <span>Employer contribution - family</span>
              <input type="number" min="0" step="0.01" value={form.employer_monthly_contribution_family} onChange={(event) => onFieldChange('employer_monthly_contribution_family', event.target.value)} />
            </label>
            <label>
              <span>Deduction frequency</span>
              <select value={form.deduction_frequency} onChange={(event) => onFieldChange('deduction_frequency', event.target.value)}>
                <option value="biweekly">Biweekly</option>
                <option value="semi_monthly">Semi-monthly</option>
                <option value="monthly">Monthly</option>
              </select>
            </label>
            <label>
              <span>Status *</span>
              <select value={form.status} onChange={(event) => onFieldChange('status', event.target.value)}>
                <option value="Pending">Pending</option>
                <option value="Active">Active</option>
                <option value="Inactive">Inactive</option>
              </select>
            </label>
            <label>
              <span>Waiting period</span>
              <input value={form.waiting_period} onChange={(event) => onFieldChange('waiting_period', event.target.value)} />
            </label>
            <label className="checkbox-field">
              <input type="checkbox" checked={Boolean(form.pre_tax_eligible)} onChange={(event) => onFieldChange('pre_tax_eligible', event.target.checked)} />
              <span>Pre-tax eligible</span>
            </label>
            <label className="wide">
              <span>Eligibility groups</span>
              <textarea value={form.eligibility_groups} onChange={(event) => onFieldChange('eligibility_groups', event.target.value)} rows={3} />
            </label>
          </div>
          {(state.preview || state.result) && (
            <div className={`workflow-result ${isCompleted ? 'success' : state.preview?.can_commit ? 'success' : 'warning'}`}>
              <strong>{isCompleted ? 'Benefit plan saved' : state.preview?.can_commit ? 'Preview ready' : 'Preview blocked'}</strong>
              {state.preview?.blocking_errors?.length ? (
                <ul>
                  {state.preview.blocking_errors.map((error) => <li key={error}>{error}</li>)}
                </ul>
              ) : (
                <span>
                  Plan ID {state.result?.plan_id || state.preview?.plan_id || 'pending'}
                  {state.result?.audit_metadata_ref ? ` / Audit ${state.result.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {(createdPlan || previewPlan) && (
                <dl className="workflow-proposed-grid">
                  <div><dt>Carrier</dt><dd>{valueOrDash((createdPlan || previewPlan).carrier_name)}</dd></div>
                  <div><dt>Status</dt><dd><StatusBadge status={(createdPlan || previewPlan).status} /></dd></div>
                  <div><dt>Plan year</dt><dd>{valueOrDash((createdPlan || previewPlan).plan_year_start)} to {valueOrDash((createdPlan || previewPlan).plan_year_end)}</dd></div>
                  <div><dt>Employee only</dt><dd>{formatMoney((createdPlan || previewPlan).employee_monthly_premium_employee_only)}</dd></div>
                  <div><dt>Family</dt><dd>{formatMoney((createdPlan || previewPlan).employee_monthly_premium_family)}</dd></div>
                </dl>
              )}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button type="button" onClick={onPreview} disabled={!canPreview}>
              {state.isPreviewing ? 'Previewing...' : 'Preview'}
            </button>
            <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save Benefit Plan Master row' : saveDisabledReason}>
              {state.isCommitting ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function EnrollmentPeriodModal({
  state,
  readiness,
  planRows,
  planEndpointError,
  onClose,
  onFieldChange,
  onPreview,
  onCommit,
}) {
  if (!state.isOpen) return null;
  const form = state.form || createDefaultEnrollmentPeriodForm(planRows);
  const selectablePlans = activeOrPendingBenefitPlans(planRows);
  const selectedIds = new Set(form.eligible_plan_ids || []);
  const isCompleted = state.result?.status === 'completed';
  const saveDisabledReason = readiness?.isOffline
    ? 'Connect to FastAPI real data before saving an enrollment period.'
    : !state.preview?.can_commit
      ? 'Run a successful preview before saving.'
      : '';
  const canPreview = !state.isPreviewing
    && !state.isCommitting
    && !isCompleted
    && !readiness?.isOffline
    && !readiness?.isLoading
    && !planEndpointError;
  const canCommit = !state.isCommitting
    && !isCompleted
    && state.preview?.can_commit
    && !readiness?.isOffline
    && !readiness?.isLoading
    && !planEndpointError;
  const previewPeriod = state.preview?.proposed_enrollment_period;
  const createdPeriod = state.result?.created_enrollment_period;

  function togglePlan(planId) {
    const next = new Set(selectedIds);
    if (next.has(planId)) {
      next.delete(planId);
    } else {
      next.add(planId);
    }
    onFieldChange('eligible_plan_ids', Array.from(next));
  }

  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal enrollment-period-modal" role="dialog" aria-modal="true" aria-labelledby="enrollment-period-title">
        <PanelTitle title="Open Enrollment Period" meta="writes enrollment_periods" />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{state.message}</div>}
          {readiness?.isOffline && (
            <div className="empty-state warning-state">Offline preview mode cannot save Enrollment Period rows.</div>
          )}
          {planEndpointError && (
            <div className="empty-state warning-state">Benefit plan master could not be loaded, so eligible plan validation cannot run.</div>
          )}
          {!selectablePlans.length && !planEndpointError && (
            <div className="empty-state warning-state">Create at least one Active or Pending benefit plan before opening enrollment.</div>
          )}
          <div className="workflow-form enrollment-period-form">
            <label className="wide">
              <span>Enrollment period name *</span>
              <input value={form.enrollment_period_name} onChange={(event) => onFieldChange('enrollment_period_name', event.target.value)} />
            </label>
            <label>
              <span>Plan year *</span>
              <input value={form.plan_year} onChange={(event) => onFieldChange('plan_year', event.target.value)} />
            </label>
            <label>
              <span>Status *</span>
              <select value={form.status} onChange={(event) => onFieldChange('status', event.target.value)}>
                <option value="Draft">Draft</option>
                <option value="Open">Open</option>
                <option value="Closed">Closed</option>
                <option value="Finalized">Finalized</option>
              </select>
            </label>
            <label>
              <span>Enrollment start *</span>
              <input type="date" value={form.enrollment_start_date} onChange={(event) => onFieldChange('enrollment_start_date', event.target.value)} />
            </label>
            <label>
              <span>Enrollment end *</span>
              <input type="date" value={form.enrollment_end_date} onChange={(event) => onFieldChange('enrollment_end_date', event.target.value)} />
            </label>
            <label>
              <span>Coverage effective *</span>
              <input type="date" value={form.coverage_effective_date} onChange={(event) => onFieldChange('coverage_effective_date', event.target.value)} />
            </label>
            <label>
              <span>Communication date</span>
              <input type="date" value={form.communication_date} onChange={(event) => onFieldChange('communication_date', event.target.value)} />
            </label>
            <label className="wide">
              <span>Eligible employee scope</span>
              <select value={form.eligible_employee_scope} onChange={(event) => onFieldChange('eligible_employee_scope', event.target.value)}>
                <option value="All active employees">All active employees</option>
                <option value="Full-time employees">Full-time employees</option>
                <option value="Part-time employees">Part-time employees</option>
                <option value="Selected department">Selected department</option>
              </select>
            </label>
            <label className="checkbox-field">
              <input type="checkbox" checked={Boolean(form.allow_waiver)} onChange={(event) => onFieldChange('allow_waiver', event.target.checked)} />
              <span>Allow waiver</span>
            </label>
            <label className="checkbox-field">
              <input type="checkbox" checked={Boolean(form.require_re_enrollment)} onChange={(event) => onFieldChange('require_re_enrollment', event.target.checked)} />
              <span>Require re-enrollment</span>
            </label>
            <div className="wide enrollment-plan-picker">
              <span>Eligible plans *</span>
              <div className="eligible-plan-checklist">
                {selectablePlans.map((plan) => (
                  <label className="plan-checkbox" key={plan.plan_id}>
                    <input
                      type="checkbox"
                      checked={selectedIds.has(plan.plan_id)}
                      onChange={() => togglePlan(plan.plan_id)}
                    />
                    <span>
                      <strong>{plan.plan_name || plan.plan_id}</strong>
                      <small>{plan.plan_id} / {plan.plan_type} / {plan.status}</small>
                    </span>
                  </label>
                ))}
                {!selectablePlans.length && <small>No Active or Pending plans are available.</small>}
              </div>
            </div>
          </div>
          {(state.preview || state.result) && (
            <div className={`workflow-result ${isCompleted ? 'success' : state.preview?.can_commit ? 'success' : 'warning'}`}>
              <strong>{isCompleted ? 'Enrollment period saved' : state.preview?.can_commit ? 'Preview ready' : 'Preview blocked'}</strong>
              {state.preview?.blocking_errors?.length ? (
                <ul>
                  {state.preview.blocking_errors.map((error) => <li key={error}>{error}</li>)}
                </ul>
              ) : (
                <span>
                  Enrollment Period ID {state.result?.enrollment_period_id || state.preview?.enrollment_period_id || 'pending'}
                  {state.result?.audit_metadata_ref ? ` / Audit ${state.result.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {(createdPeriod || previewPeriod) && (
                <dl className="workflow-proposed-grid">
                  <div><dt>Window</dt><dd>{valueOrDash((createdPeriod || previewPeriod).enrollment_start_date)} to {valueOrDash((createdPeriod || previewPeriod).enrollment_end_date)}</dd></div>
                  <div><dt>Coverage</dt><dd>{valueOrDash((createdPeriod || previewPeriod).coverage_effective_date)}</dd></div>
                  <div><dt>Status</dt><dd><StatusBadge status={(createdPeriod || previewPeriod).status} /></dd></div>
                  <div><dt>Plans</dt><dd>{valueOrDash((createdPeriod || previewPeriod).eligible_plan_ids)}</dd></div>
                  <div><dt>Scope</dt><dd>{valueOrDash((createdPeriod || previewPeriod).eligible_employee_scope)}</dd></div>
                </dl>
              )}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button type="button" onClick={onPreview} disabled={!canPreview}>
              {state.isPreviewing ? 'Previewing...' : 'Preview'}
            </button>
            <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save Open Enrollment Period row' : saveDisabledReason}>
              {state.isCommitting ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function EmployeeEnrollmentModal({
  state,
  readiness,
  workers,
  periodRows,
  planRows,
  dependenciesUnavailable,
  onClose,
  onFieldChange,
  onPreview,
  onCommit,
}) {
  if (!state.isOpen) return null;
  const form = state.form || createDefaultEmployeeEnrollmentForm(workers, periodRows, planRows);
  const isCompleted = state.result?.status === 'completed';
  const activeWorkers = workers.filter((worker) => normalizeText(worker.current_status) === 'active');
  const periods = selectableEnrollmentPeriods(periodRows);
  const selectedPeriod = periodRows.find((period) => period.enrollment_period_id === form.enrollment_period_id) || {};
  const allowedPlanIds = new Set(planIdsFromPeriod(selectedPeriod));
  const planOptions = activeOrPendingBenefitPlans(planRows).filter((plan) => !allowedPlanIds.size || allowedPlanIds.has(plan.plan_id));
  const saveDisabledReason = readiness?.isOffline
    ? 'Connect to FastAPI real data before saving an employee enrollment.'
    : !state.preview?.can_commit
      ? 'Run a successful preview before saving.'
      : '';
  const canPreview = !state.isPreviewing
    && !state.isCommitting
    && !isCompleted
    && !readiness?.isOffline
    && !readiness?.isLoading
    && !dependenciesUnavailable;
  const canCommit = !state.isCommitting
    && !isCompleted
    && state.preview?.can_commit
    && !readiness?.isOffline
    && !readiness?.isLoading
    && !dependenciesUnavailable;
  const previewEnrollment = state.preview?.proposed_enrollment;
  const createdEnrollment = state.result?.created_enrollment;
  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal enrollment-period-modal" role="dialog" aria-modal="true">
        <PanelTitle title="Enroll Employee" meta="writes employee_enrollments" />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{state.message}</div>}
          {readiness?.isOffline && <div className="empty-state warning-state">Offline preview mode cannot save employee elections.</div>}
          {dependenciesUnavailable && <div className="empty-state warning-state">Workers, plan master, and enrollment periods must be loaded before employee enrollment.</div>}
          <div className="workflow-form enrollment-period-form">
            <label>
              <span>Worker *</span>
              <select value={form.worker_id} onChange={(event) => onFieldChange('worker_id', event.target.value)}>
                <option value="">Select worker...</option>
                {activeWorkers.map((worker) => (
                  <option value={worker.worker_id} key={worker.worker_id}>{workerName(worker)} / {worker.worker_id}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Enrollment period *</span>
              <select value={form.enrollment_period_id} onChange={(event) => onFieldChange('enrollment_period_id', event.target.value)}>
                <option value="">Select period...</option>
                {periods.map((period) => (
                  <option value={period.enrollment_period_id} key={period.enrollment_period_id}>
                    {period.enrollment_period_name} / {period.status}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Plan *</span>
              <select value={form.plan_id} onChange={(event) => onFieldChange('plan_id', event.target.value)}>
                <option value="">Select plan...</option>
                {planOptions.map((plan) => (
                  <option value={plan.plan_id} key={plan.plan_id}>{plan.plan_name || plan.plan_id} / {plan.status}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Coverage tier</span>
              <select value={form.coverage_tier} onChange={(event) => onFieldChange('coverage_tier', event.target.value)}>
                {['Employee Only', 'Employee + Spouse', 'Employee + Child(ren)', 'Family', 'Waived'].map((tier) => (
                  <option value={tier} key={tier}>{tier}</option>
                ))}
              </select>
            </label>
            <label className="checkbox-field">
              <input type="checkbox" checked={Boolean(form.waiver_selected)} onChange={(event) => onFieldChange('waiver_selected', event.target.checked)} />
              <span>Waiver selected</span>
            </label>
            <label>
              <span>Dependent count</span>
              <input type="number" min="0" step="1" value={form.dependent_count} onChange={(event) => onFieldChange('dependent_count', event.target.value)} />
            </label>
            <label>
              <span>Per-paycheck cost</span>
              <input type="number" min="0" step="0.01" value={form.per_paycheck_cost} onChange={(event) => onFieldChange('per_paycheck_cost', event.target.value)} />
            </label>
            <label>
              <span>Effective date *</span>
              <input type="date" value={form.effective_date} onChange={(event) => onFieldChange('effective_date', event.target.value)} />
            </label>
            <label>
              <span>Election status *</span>
              <select value={form.election_status} onChange={(event) => onFieldChange('election_status', event.target.value)}>
                <option value="Draft">Draft</option>
                <option value="Submitted">Submitted</option>
                <option value="Finalized">Finalized</option>
                <option value="Cancelled">Cancelled</option>
              </select>
            </label>
            <label className="wide">
              <span>Notes</span>
              <textarea value={form.notes} onChange={(event) => onFieldChange('notes', event.target.value)} rows={3} />
            </label>
          </div>
          {(state.preview || state.result) && (
            <div className={`workflow-result ${isCompleted ? 'success' : state.preview?.can_commit ? 'success' : 'warning'}`}>
              <strong>{isCompleted ? 'Enrollment saved' : state.preview?.can_commit ? 'Preview ready' : 'Preview blocked'}</strong>
              {state.preview?.blocking_errors?.length ? (
                <ul>{state.preview.blocking_errors.map((error) => <li key={error}>{error}</li>)}</ul>
              ) : (
                <span>
                  Enrollment ID {state.result?.enrollment_id || state.preview?.enrollment_id || 'pending'}
                  {state.result?.audit_metadata_ref ? ` / Audit ${state.result.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {(createdEnrollment || previewEnrollment) && (
                <dl className="workflow-proposed-grid">
                  <div><dt>Worker</dt><dd>{valueOrDash((createdEnrollment || previewEnrollment).worker_id)}</dd></div>
                  <div><dt>Plan</dt><dd>{valueOrDash((createdEnrollment || previewEnrollment).plan_id)}</dd></div>
                  <div><dt>Status</dt><dd><StatusBadge status={(createdEnrollment || previewEnrollment).election_status} /></dd></div>
                  <div><dt>Coverage</dt><dd>{valueOrDash((createdEnrollment || previewEnrollment).coverage_tier)}</dd></div>
                  <div><dt>Cost</dt><dd>{formatMoney((createdEnrollment || previewEnrollment).per_paycheck_cost)} / pay</dd></div>
                </dl>
              )}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button type="button" onClick={onPreview} disabled={!canPreview}>{state.isPreviewing ? 'Previewing...' : 'Preview'}</button>
            <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save employee enrollment row' : saveDisabledReason}>
              {state.isCommitting ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function LifeEventModal({
  state,
  readiness,
  workers,
  planRows,
  dependenciesUnavailable,
  onClose,
  onFieldChange,
  onPreview,
  onCommit,
}) {
  if (!state.isOpen) return null;
  const form = state.form || createDefaultLifeEventForm(workers, planRows);
  const isCompleted = state.result?.status === 'completed';
  const activeWorkers = workers.filter((worker) => normalizeText(worker.current_status) === 'active');
  const selectablePlans = activeOrPendingBenefitPlans(planRows);
  const selectedIds = new Set(form.affected_plan_ids || []);
  const previewEvent = state.preview?.proposed_life_event;
  const createdEvent = state.result?.created_life_event;
  const saveDisabledReason = readiness?.isOffline
    ? 'Connect to FastAPI real data before saving a life event.'
    : !state.preview?.can_commit
      ? 'Run a successful preview before saving.'
      : '';
  const canPreview = !state.isPreviewing && !state.isCommitting && !isCompleted && !readiness?.isOffline && !readiness?.isLoading && !dependenciesUnavailable;
  const canCommit = !state.isCommitting && !isCompleted && state.preview?.can_commit && !readiness?.isOffline && !readiness?.isLoading && !dependenciesUnavailable;

  function togglePlan(planId) {
    const next = new Set(selectedIds);
    if (next.has(planId)) next.delete(planId);
    else next.add(planId);
    onFieldChange('affected_plan_ids', Array.from(next));
  }

  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal enrollment-period-modal" role="dialog" aria-modal="true">
        <PanelTitle title="Report Life Event" meta="writes benefit_life_events" />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{state.message}</div>}
          {readiness?.isOffline && <div className="empty-state warning-state">Offline preview mode cannot save life events.</div>}
          {dependenciesUnavailable && <div className="empty-state warning-state">Workers and plan master must be loaded before reporting a life event.</div>}
          <div className="workflow-form enrollment-period-form">
            <label>
              <span>Worker *</span>
              <select value={form.worker_id} onChange={(event) => onFieldChange('worker_id', event.target.value)}>
                <option value="">Select worker...</option>
                {activeWorkers.map((worker) => (
                  <option value={worker.worker_id} key={worker.worker_id}>{workerName(worker)} / {worker.worker_id}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Life event type *</span>
              <select value={form.life_event_type} onChange={(event) => onFieldChange('life_event_type', event.target.value)}>
                {['Marriage', 'Divorce', 'Birth of Child', 'Adoption', 'Death of Dependent', 'Loss of Other Coverage', 'Gain of Other Coverage', 'Child Loses Dependent Status'].map((option) => (
                  <option value={option} key={option}>{option}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Event date *</span>
              <input
                type="date"
                value={form.event_date}
                onChange={(event) => {
                  onFieldChange('event_date', event.target.value);
                  onFieldChange('special_enrollment_deadline', addDaysIsoDate(event.target.value, 30));
                }}
              />
            </label>
            <label>
              <span>Deadline</span>
              <input type="date" value={form.special_enrollment_deadline} onChange={(event) => onFieldChange('special_enrollment_deadline', event.target.value)} />
            </label>
            <label>
              <span>Supporting document</span>
              <input value={form.supporting_document_ref} onChange={(event) => onFieldChange('supporting_document_ref', event.target.value)} placeholder="document reference" />
            </label>
            <label>
              <span>Status</span>
              <select value={form.verification_status} onChange={(event) => onFieldChange('verification_status', event.target.value)}>
                <option value="Submitted">Submitted</option>
              </select>
            </label>
            <div className="wide enrollment-plan-picker">
              <span>Affected plans *</span>
              <div className="eligible-plan-checklist">
                {selectablePlans.map((plan) => (
                  <label className="plan-checkbox" key={plan.plan_id}>
                    <input type="checkbox" checked={selectedIds.has(plan.plan_id)} onChange={() => togglePlan(plan.plan_id)} />
                    <span>
                      <strong>{plan.plan_name || plan.plan_id}</strong>
                      <small>{plan.plan_id} / {plan.plan_type} / {plan.status}</small>
                    </span>
                  </label>
                ))}
                {!selectablePlans.length && <small>No Active or Pending plans are available.</small>}
              </div>
            </div>
            <label className="wide">
              <span>Notes</span>
              <textarea value={form.notes} onChange={(event) => onFieldChange('notes', event.target.value)} rows={3} />
            </label>
          </div>
          {(state.preview || state.result) && (
            <div className={`workflow-result ${isCompleted ? 'success' : state.preview?.can_commit ? 'success' : 'warning'}`}>
              <strong>{isCompleted ? 'Life event reported' : state.preview?.can_commit ? 'Preview ready' : 'Preview blocked'}</strong>
              {state.preview?.blocking_errors?.length ? (
                <ul>{state.preview.blocking_errors.map((error) => <li key={error}>{error}</li>)}</ul>
              ) : (
                <span>
                  Event ID {state.result?.event_id || state.preview?.event_id || 'pending'}
                  {state.result?.audit_metadata_ref ? ` / Audit ${state.result.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {(createdEvent || previewEvent) && (
                <dl className="workflow-proposed-grid">
                  <div><dt>Worker</dt><dd>{valueOrDash((createdEvent || previewEvent).worker_id)}</dd></div>
                  <div><dt>Event</dt><dd>{valueOrDash((createdEvent || previewEvent).life_event_type)}</dd></div>
                  <div><dt>Status</dt><dd><StatusBadge status={(createdEvent || previewEvent).verification_status} /></dd></div>
                  <div><dt>Deadline</dt><dd>{valueOrDash((createdEvent || previewEvent).special_enrollment_deadline)}</dd></div>
                  <div><dt>Plans</dt><dd>{formatEligiblePlanIds((createdEvent || previewEvent).affected_plan_ids)}</dd></div>
                </dl>
              )}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button type="button" onClick={onPreview} disabled={!canPreview}>{state.isPreviewing ? 'Previewing...' : 'Preview'}</button>
            <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save life event row' : saveDisabledReason}>
              {state.isCommitting ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function LifeEventDecisionModal({ state, readiness, onClose, onFieldChange, onSave }) {
  if (!state.isOpen) return null;
  const isApprove = state.decision === 'approve';
  const title = isApprove ? 'Approve Life Event' : 'Deny Life Event';
  const isCompleted = state.result?.status === 'completed';
  const canSave = !state.isSaving && !isCompleted && !readiness?.isOffline && !readiness?.isLoading;
  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal action-form-modal" role="dialog" aria-modal="true">
        <PanelTitle title={title} meta={state.event?.event_id || 'life event'} />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{state.message}</div>}
          <div className="workflow-form action-form-grid">
            <label className="wide">
              <span>Supporting document {isApprove ? '*' : ''}</span>
              <input value={state.form.supporting_document_ref} onChange={(event) => onFieldChange('supporting_document_ref', event.target.value)} />
              <small>Required for approval if the event row does not already have a document reference.</small>
            </label>
            <label className="wide">
              <span>Decision notes {isApprove ? '' : '*'}</span>
              <textarea value={state.form.decision_notes} onChange={(event) => onFieldChange('decision_notes', event.target.value)} rows={3} />
              <small>Deny requires notes. Approval notes are optional.</small>
            </label>
          </div>
          {state.result && (
            <div className={`workflow-result ${isCompleted ? 'success' : 'warning'}`}>
              <strong>{isCompleted ? 'Decision saved' : 'Decision blocked'}</strong>
              {state.result.blocking_errors?.length ? (
                <ul>{state.result.blocking_errors.map((error) => <li key={error}>{error}</li>)}</ul>
              ) : (
                <span>{state.result.audit_event_type || state.result.operation_type} / {state.result.event_id}</span>
              )}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button type="button" className="primary" onClick={onSave} disabled={!canSave}>
              {state.isSaving ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function TalentWorkflowModal({ state, data, readiness, onClose, onFieldChange, onPreview, onCommit }) {
  if (!state.isOpen) return null;
  const mode = state.mode;
  const form = state.form || {};
  const isCompleted = ['completed', 'reminder_recorded'].includes(state.result?.status);
  const createModes = new Set(['requisition', 'candidate', 'offer', 'onboarding']);
  const usesPreview = createModes.has(mode);
  const canPreview = usesPreview && !state.isPreviewing && !state.isCommitting && !isCompleted && !readiness?.isOffline && !readiness?.isLoading;
  const canCommit = !state.isCommitting
    && !isCompleted
    && !readiness?.isOffline
    && !readiness?.isLoading
    && (usesPreview ? state.preview?.can_commit : true);
  const departments = rowsOf(data.departments);
  const sites = uniqueOptions([
    ...rowsOf(data.positions).map((row) => row.site_id),
    ...departments.map((row) => row.site_id),
  ]);
  const workers = activeWorkersFromData(data);
  const requisitions = activeTalentRequisitions(data);
  const candidates = activeTalentCandidates(data);
  const offerCandidates = offerReadyCandidates(data);
  const offers = rowsOf(data.talentOffers);
  const tasks = rowsOf(data.onboardingTasks);
  const selectedCandidate = candidates.find((row) => row.candidate_id === form.candidate_id) || {};
  const titleByMode = {
    requisition: 'Create Requisition',
    candidate: 'Add Candidate',
    candidateAdvance: 'Advance Candidate Stage',
    candidateReject: 'Reject Candidate',
    offer: 'Extend Offer',
    offerAccept: 'Accept Offer',
    offerDecline: 'Decline Offer',
    onboarding: 'Create Onboarding Task',
    onboardingComplete: 'Complete Onboarding Task',
    onboardingReminder: 'Send Onboarding Reminder',
  };
  const metaByMode = {
    requisition: 'writes talent_requisitions',
    candidate: 'writes talent_candidates',
    candidateAdvance: state.row?.candidate_id || 'candidate',
    candidateReject: state.row?.candidate_id || 'candidate',
    offer: 'writes talent_offers',
    offerAccept: state.row?.offer_id || 'offer',
    offerDecline: state.row?.offer_id || 'offer',
    onboarding: 'writes onboarding_tasks',
    onboardingComplete: state.row?.task_id || 'onboarding task',
    onboardingReminder: state.row?.task_id || 'onboarding task',
  };
  const previewRow = state.preview?.proposed_requisition
    || state.preview?.proposed_candidate
    || state.preview?.proposed_offer
    || state.preview?.proposed_onboarding_task;
  const resultRow = state.result?.created_requisition
    || state.result?.created_candidate
    || state.result?.updated_candidate
    || state.result?.created_offer
    || state.result?.updated_offer
    || state.result?.created_onboarding_task
    || state.result?.updated_onboarding_task
    || state.result?.onboarding_task;
  const blockingErrors = state.preview?.blocking_errors || state.result?.blocking_errors || [];
  const warnings = state.preview?.warnings || state.result?.warnings || [];
  const resultId = state.result?.requisition_id
    || state.result?.candidate_id
    || state.result?.offer_id
    || state.result?.task_id
    || state.preview?.requisition_id
    || state.preview?.candidate_id
    || state.preview?.offer_id
    || state.preview?.task_id;

  function renderInput(field, label, options = {}) {
    const className = options.wide ? 'wide' : options.checkbox ? 'checkbox-field' : '';
    if (options.checkbox) {
      return (
        <label className={className} key={field}>
          <input type="checkbox" checked={Boolean(form[field])} onChange={(event) => onFieldChange(field, event.target.checked)} />
          <span>{label}</span>
        </label>
      );
    }
    if (options.type === 'textarea') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <textarea value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)} rows={options.rows || 3} />
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    if (options.type === 'select') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <select value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)}>
            {options.placeholder !== false && <option value="">{options.placeholder || 'Select...'}</option>}
            {(options.values || []).map((option) => (
              <option value={option.value ?? option} key={option.value ?? option}>{option.label ?? displayFromCode(option)}</option>
            ))}
          </select>
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    return (
      <label className={className} key={field}>
        <span>{label}</span>
        <input
          type={options.type || 'text'}
          min={options.min}
          step={options.step}
          value={form[field] || ''}
          onChange={(event) => onFieldChange(field, event.target.value)}
        />
        {options.note && <small>{options.note}</small>}
      </label>
    );
  }

  function renderFields() {
    if (mode === 'requisition') {
      return (
        <>
          {renderInput('job_title', 'Job title *', { wide: true })}
          {renderInput('department_id', 'Department *', { type: 'select', values: departments.map((row) => ({ value: row.department_id, label: `${row.department_name || row.department_id} / ${row.department_id}` })) })}
          {renderInput('hiring_manager_worker_id', 'Hiring manager *', { type: 'select', values: workers.map((row) => ({ value: row.worker_id, label: `${workerName(row)} / ${row.worker_id}` })) })}
          {renderInput('recruiter_name', 'Recruiter')}
          {renderInput('employment_type', 'Employment type *', { type: 'select', values: ['Full-Time', 'Part-Time', 'Contract', 'Intern'] })}
          {renderInput('target_start_date', 'Target start date *', { type: 'date' })}
          {renderInput('number_of_openings', 'Openings *', { type: 'number', min: '1', step: '1' })}
          {renderInput('salary_min', 'Salary min *', { type: 'number', min: '0', step: '1' })}
          {renderInput('salary_max', 'Salary max *', { type: 'number', min: '0', step: '1' })}
          {renderInput('work_arrangement', 'Work arrangement *', { type: 'select', values: ['On-Site', 'Hybrid', 'Remote'] })}
          {renderInput('site_id', 'Site', { type: 'select', values: sites })}
          {renderInput('position_id', 'Linked position', { type: 'select', values: rowsOf(data.positions).map((row) => ({ value: row.position_id, label: `${row.position_title || row.position_id} / ${row.position_status}` })) })}
          {renderInput('priority', 'Priority', { type: 'select', values: ['Low', 'Medium', 'High', 'Critical'] })}
          {renderInput('status', 'Status', { type: 'select', values: ['Draft', 'Submitted', 'Pending Approval', 'Approved', 'Open', 'Closed'] })}
          {renderInput('headcount_plan_reference', 'Headcount plan reference')}
          {renderInput('job_description', 'Job description *', { type: 'textarea', wide: true })}
          {renderInput('required_qualifications', 'Required qualifications *', { type: 'textarea', wide: true })}
          {renderInput('preferred_qualifications', 'Preferred qualifications', { type: 'textarea', wide: true })}
          {renderInput('sourcing_channels', 'Sourcing channels', { note: 'Separate multiple channels with |' })}
          {renderInput('justification', 'Justification', { type: 'textarea', wide: true, note: 'Required if no headcount plan reference is provided.' })}
        </>
      );
    }
    if (mode === 'candidate') {
      return (
        <>
          {renderInput('requisition_id', 'Requisition *', { type: 'select', wide: true, values: requisitions.map((row) => ({ value: row.requisition_id, label: `${row.job_title || row.requisition_id} / ${row.status} / ${row.requisition_id}` })) })}
          {renderInput('first_name', 'First name *')}
          {renderInput('last_name', 'Last name *')}
          {renderInput('email', 'Email *', { type: 'email' })}
          {renderInput('phone', 'Phone')}
          {renderInput('source', 'Source *', { type: 'select', values: ['LinkedIn', 'Internal', 'Referral', 'Agency', 'Career Site', 'Sourced'] })}
          {renderInput('candidate_stage', 'Stage', { type: 'select', values: ['Applied', 'Sourced', 'Screening', 'Interviewing', 'Offer', 'Hired', 'Rejected'] })}
          {renderInput('status', 'Status', { type: 'select', values: ['Active', 'Rejected', 'Withdrawn', 'Hired'] })}
          {renderInput('expected_salary', 'Expected salary', { type: 'number', min: '0', step: '1' })}
          {renderInput('resume_ref', 'Resume reference')}
          {renderInput('linkedin_url', 'LinkedIn URL')}
          {renderInput('current_employer', 'Current employer')}
          {renderInput('current_title', 'Current title')}
          {renderInput('notes', 'Notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'offer') {
      return (
        <>
          {renderInput('candidate_id', 'Candidate *', { type: 'select', wide: true, values: offerCandidates.map((row) => ({ value: row.candidate_id, label: `${row.first_name} ${row.last_name} / ${row.candidate_stage} / ${row.candidate_id}` })) })}
          {renderInput('requisition_id', 'Requisition *', { type: 'select', values: rowsOf(data.talentRequisitions).map((row) => ({ value: row.requisition_id, label: `${row.job_title || row.requisition_id} / ${row.status}` })) })}
          {renderInput('offer_salary', 'Offer salary *', { type: 'number', min: '0', step: '1' })}
          {renderInput('compensation_type', 'Compensation type', { type: 'select', values: ['Salary', 'Hourly', 'Contract'] })}
          {renderInput('signing_bonus', 'Signing bonus', { type: 'number', min: '0', step: '1' })}
          {renderInput('start_date', 'Start date *', { type: 'date' })}
          {renderInput('offer_expiration_date', 'Offer expiration *', { type: 'date' })}
          {renderInput('benefits_start_date', 'Benefits start date', { type: 'date' })}
          {renderInput('offer_letter_template', 'Offer letter template *', { type: 'select', values: ['standard-exempt', 'standard-hourly', 'executive', 'contractor'] })}
          {renderInput('offer_status', 'Offer status', { type: 'select', values: ['Draft', 'Extended', 'Accepted', 'Declined', 'Expired'] })}
          {renderInput('custom_offer_message', 'Custom offer message', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'onboarding') {
      return (
        <>
          {renderInput('candidate_id', 'Candidate', { type: 'select', values: candidates.map((row) => ({ value: row.candidate_id, label: `${row.first_name} ${row.last_name} / ${row.status}` })) })}
          {renderInput('offer_id', 'Offer', { type: 'select', values: offers.map((row) => ({ value: row.offer_id, label: `${row.offer_id} / ${row.offer_status} / ${formatMoney(row.offer_salary)}` })) })}
          {renderInput('worker_id', 'Worker', { type: 'select', values: workers.map((row) => ({ value: row.worker_id, label: `${workerName(row)} / ${row.worker_id}` })) })}
          {renderInput('task_category', 'Task category *', { type: 'select', values: ['IT Setup', 'Facilities', 'Payroll Setup', 'Benefits Enrollment', 'Policy Acknowledgement', 'Training', 'Manager Intro', 'HR Orientation'] })}
          {renderInput('task_name', 'Task name *', { wide: true })}
          {renderInput('assignee_label', 'Assignee *')}
          {renderInput('due_date', 'Due date *', { type: 'date' })}
          {renderInput('task_status', 'Task status', { type: 'select', values: ['Open', 'In Progress', 'Completed', 'Cancelled'] })}
          {renderInput('notes', 'Notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'candidateAdvance') {
      return (
        <>
          <div className="wide empty-state">Candidate: {state.row?.first_name} {state.row?.last_name} / {state.row?.candidate_id}</div>
          {renderInput('candidate_stage', 'Next stage *', { type: 'select', values: ['Screening', 'Interviewing', 'Offer', 'Hired'] })}
          {renderInput('notes', 'Stage notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'candidateReject') {
      return (
        <>
          <div className="wide empty-state">Candidate: {state.row?.first_name} {state.row?.last_name} / {state.row?.candidate_id}</div>
          {renderInput('rejection_reason', 'Rejection reason *', { wide: true })}
          {renderInput('notify_candidate', 'Record candidate notification flag', { checkbox: true })}
          {renderInput('notes', 'Notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'offerAccept' || mode === 'offerDecline') {
      return (
        <>
          <div className="wide empty-state">Offer: {state.row?.offer_id} / Candidate {state.row?.candidate_id}</div>
          {renderInput('decision_notes', 'Decision notes', { type: 'textarea', wide: true })}
          {mode === 'offerDecline' && renderInput('close_candidate', 'Close candidate after decline', { checkbox: true })}
        </>
      );
    }
    if (mode === 'onboardingComplete') {
      return (
        <>
          <div className="wide empty-state">Task: {state.row?.task_name || state.row?.task_id}</div>
          {renderInput('completion_notes', 'Completion notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'onboardingReminder') {
      return (
        <>
          <div className="wide empty-state">Task: {state.row?.task_name || state.row?.task_id}</div>
          {renderInput('reminder_notes', 'Reminder notes', { type: 'textarea', wide: true })}
          <div className="wide empty-state warning-state">This records reminder audit metadata only. Notification delivery infrastructure is not implemented.</div>
        </>
      );
    }
    return null;
  }

  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal enrollment-period-modal" role="dialog" aria-modal="true">
        <PanelTitle title={titleByMode[mode] || 'Talent Workflow'} meta={metaByMode[mode] || 'talent workflow'} />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{state.message}</div>}
          {readiness?.isOffline && <div className="empty-state warning-state">Offline preview mode cannot save Talent workflow rows.</div>}
          <div className="workflow-form enrollment-period-form">{renderFields()}</div>
          {(state.preview || state.result) && (
            <div className={`workflow-result ${isCompleted ? 'success' : blockingErrors.length ? 'warning' : 'success'}`}>
              <strong>{isCompleted ? 'Workflow saved' : blockingErrors.length ? 'Workflow blocked' : 'Preview ready'}</strong>
              {blockingErrors.length ? (
                <ul>{blockingErrors.map((error) => <li key={error}>{error}</li>)}</ul>
              ) : (
                <span>
                  {resultId ? `ID ${resultId}` : state.result?.status || 'Ready'}
                  {state.result?.audit_metadata_ref ? ` / Audit ${state.result.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {warnings.length ? <WorkflowMessages title="Warnings" items={warnings} /> : null}
              {(resultRow || previewRow) && (
                <dl className="workflow-proposed-grid">
                  {Object.entries(resultRow || previewRow).slice(0, 8).map(([key, value]) => (
                    <div key={key}><dt>{displayFromCode(key)}</dt><dd>{valueOrDash(value)}</dd></div>
                  ))}
                </dl>
              )}
              {state.result?.notification_note && <span>{state.result.notification_note}</span>}
              {state.result?.next_action && <span>Next action: {displayFromCode(state.result.next_action)}</span>}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            {usesPreview && (
              <button type="button" onClick={onPreview} disabled={!canPreview}>
                {state.isPreviewing ? 'Previewing...' : 'Preview'}
              </button>
            )}
            <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save Talent workflow' : 'Run a successful preview before saving.'}>
              {state.isCommitting ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function TimeWorkflowModal({ state, data, readiness, onClose, onFieldChange, onPreview, onCommit }) {
  if (!state.isOpen) return null;
  const mode = state.mode;
  const form = state.form || {};
  const isCompleted = state.result?.status === 'completed';
  const usesPreview = ['overtime', 'schedule'].includes(mode);
  const canPreview = usesPreview && !state.isPreviewing && !state.isCommitting && !isCompleted && !readiness?.isOffline && !readiness?.isLoading;
  const canCommit = !state.isCommitting
    && !isCompleted
    && !readiness?.isOffline
    && !readiness?.isLoading
    && (usesPreview ? state.preview?.can_commit : true);
  const workers = activeWorkersFromData(data);
  const timecards = rowsOf(data.timecards);
  const overtimeRequests = rowsOf(data.overtimeRequests);
  const schedules = rowsOf(data.workSchedules);
  const timecardOptions = timecards.map((row) => ({
    value: row.timecard_id,
    label: `${row.timecard_id} / ${row.worker_id} / ${displayFromCode(row.approval_status || 'open')} / ${fullDate(row.period_end_date)}`,
  }));
  const submittedTimecards = timecards.filter(canDecideTimecard).map((row) => ({
    value: row.timecard_id,
    label: `${row.timecard_id} / ${row.worker_id} / ${displayFromCode(row.approval_status)}`,
  }));
  const pendingOvertime = overtimeRequests.filter((row) => normalizeText(row.status) === 'submitted');
  const activeSchedules = schedules.filter((row) => normalizeText(row.status) === 'active');
  const titleByMode = {
    submitTimecard: 'Submit Timecard',
    approveTimecard: 'Approve Timecard',
    rejectTimecard: 'Reject Timecard',
    overrideTimecard: 'Admin Timecard Override',
    overtime: 'Add Overtime Request',
    overtimeApprove: 'Approve Overtime Request',
    overtimeDeny: 'Deny Overtime Request',
    schedule: 'Create Schedule',
    scheduleAssign: 'Assign Schedule',
  };
  const metaByMode = {
    submitTimecard: 'updates adp_timecards and timecard_approval_events',
    approveTimecard: 'updates adp_timecards and timecard_approval_events',
    rejectTimecard: 'updates adp_timecards and timecard_approval_events',
    overrideTimecard: 'writes timecard_approval_events',
    overtime: 'writes overtime_requests',
    overtimeApprove: 'updates overtime_requests',
    overtimeDeny: 'updates overtime_requests',
    schedule: 'writes work_schedules',
    scheduleAssign: 'writes schedule_assignments',
  };
  const previewRow = state.preview?.proposed_overtime_request || state.preview?.proposed_work_schedule || state.preview?.proposed_timecard;
  const resultRow = state.result?.updated_timecard
    || state.result?.created_event
    || state.result?.created_overtime_request
    || state.result?.updated_overtime_request
    || state.result?.created_work_schedule
    || state.result?.created_schedule_assignment;
  const blockingErrors = state.preview?.blocking_errors || state.result?.blocking_errors || [];
  const warnings = state.preview?.warnings || state.result?.warnings || [];
  const resultId = state.result?.timecard_id
    || state.result?.request_id
    || state.result?.schedule_id
    || state.result?.schedule_assignment_id
    || state.preview?.request_id
    || state.preview?.schedule_id
    || state.result?.operation_id;

  function renderInput(field, label, options = {}) {
    const className = options.wide ? 'wide' : '';
    if (options.type === 'textarea') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <textarea value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)} rows={options.rows || 3} />
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    if (options.type === 'select') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <select value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)}>
            {options.placeholder !== false && <option value="">{options.placeholder || 'Select...'}</option>}
            {(options.values || []).map((option) => (
              <option value={option.value ?? option} key={option.value ?? option}>{option.label ?? displayFromCode(option)}</option>
            ))}
          </select>
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    return (
      <label className={className} key={field}>
        <span>{label}</span>
        <input
          type={options.type || 'text'}
          min={options.min}
          max={options.max}
          step={options.step}
          value={form[field] || ''}
          onChange={(event) => onFieldChange(field, event.target.value)}
        />
        {options.note && <small>{options.note}</small>}
      </label>
    );
  }

  function renderFields() {
    if (mode === 'submitTimecard') {
      return (
        <>
          {renderInput('timecard_id', 'Timecard *', { type: 'select', wide: true, values: timecardOptions.filter((option) => canSubmitTimecard(timecards.find((row) => row.timecard_id === option.value))) })}
          {renderInput('submitted_date', 'Submitted date *', { type: 'date' })}
          {renderInput('submission_notes', 'Submission notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'approveTimecard' || mode === 'rejectTimecard') {
      return (
        <>
          {renderInput('timecard_id', 'Submitted timecard *', { type: 'select', wide: true, values: submittedTimecards.length ? submittedTimecards : timecardOptions })}
          {renderInput('decision_date', 'Decision date *', { type: 'date' })}
          {mode === 'approveTimecard'
            ? renderInput('approval_notes', 'Approval notes', { type: 'textarea', wide: true })
            : renderInput('rejection_reason', 'Rejection reason *', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'overrideTimecard') {
      return (
        <>
          {renderInput('timecard_id', 'Timecard *', { type: 'select', wide: true, values: timecardOptions })}
          {renderInput('override_date', 'Override date *', { type: 'date' })}
          {renderInput('override_hours', 'Override hours *', { type: 'number', min: '0', max: '24', step: '0.25' })}
          {renderInput('cost_center', 'Cost center')}
          {renderInput('project_code', 'Project code')}
          {renderInput('override_reason', 'Override reason *', { type: 'textarea', wide: true, note: 'This workflow records an event-only override and does not recalculate payroll-derived timecard lines.' })}
        </>
      );
    }
    if (mode === 'overtime') {
      return (
        <>
          {renderInput('worker_id', 'Worker *', { type: 'select', values: workers.map((row) => ({ value: row.worker_id, label: `${workerName(row)} / ${row.worker_id}` })) })}
          {renderInput('request_date', 'Request date *', { type: 'date' })}
          {renderInput('estimated_overtime_hours', 'Estimated overtime hours *', { type: 'number', min: '0.25', max: '16', step: '0.25' })}
          {renderInput('project_code', 'Project code')}
          {renderInput('status', 'Status', { type: 'select', values: ['Submitted', 'Approved', 'Denied', 'Cancelled'] })}
          {renderInput('business_justification', 'Business justification *', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'overtimeApprove' || mode === 'overtimeDeny') {
      return (
        <>
          {renderInput('request_id', 'Overtime request *', { type: 'select', wide: true, values: pendingOvertime.map((row) => ({ value: row.request_id, label: `${row.request_id} / ${row.worker_id} / ${formatNumber(row.estimated_overtime_hours)}h` })) })}
          {renderInput('decision_date', 'Decision date *', { type: 'date' })}
          {renderInput('decision_notes', 'Decision notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'schedule') {
      return (
        <>
          {renderInput('schedule_name', 'Schedule name *', { wide: true })}
          {renderInput('schedule_type', 'Schedule type *', { type: 'select', values: ['Fixed', 'Flexible', 'Rotating', 'Shift'] })}
          {renderInput('days_per_week', 'Days per week *', { type: 'number', min: '1', max: '7', step: '1' })}
          {renderInput('hours_per_day', 'Hours per day *', { type: 'number', min: '0.25', max: '24', step: '0.25' })}
          {renderInput('break_rule', 'Break rule')}
          {renderInput('eligibility_group', 'Eligibility group')}
          {renderInput('status', 'Status', { type: 'select', values: ['Active', 'Inactive', 'Draft'] })}
        </>
      );
    }
    if (mode === 'scheduleAssign') {
      return (
        <>
          {renderInput('schedule_id', 'Schedule *', { type: 'select', values: activeSchedules.map((row) => ({ value: row.schedule_id, label: `${row.schedule_name || row.schedule_id} / ${row.schedule_id}` })) })}
          {renderInput('worker_id', 'Worker *', { type: 'select', values: workers.map((row) => ({ value: row.worker_id, label: `${workerName(row)} / ${row.worker_id}` })) })}
          {renderInput('effective_date', 'Effective date *', { type: 'date' })}
        </>
      );
    }
    return null;
  }

  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal enrollment-period-modal" role="dialog" aria-modal="true">
        <PanelTitle title={titleByMode[mode] || 'Time Workflow'} meta={metaByMode[mode] || 'time workflow'} />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{state.message}</div>}
          {readiness?.isOffline && <div className="empty-state warning-state">Offline preview mode cannot save Time workflow rows.</div>}
          <div className="workflow-form enrollment-period-form">{renderFields()}</div>
          {(state.preview || state.result) && (
            <div className={`workflow-result ${isCompleted ? 'success' : blockingErrors.length ? 'warning' : 'success'}`}>
              <strong>{isCompleted ? 'Workflow saved' : blockingErrors.length ? 'Workflow blocked' : 'Preview ready'}</strong>
              {blockingErrors.length ? (
                <ul>{blockingErrors.map((error) => <li key={error}>{error}</li>)}</ul>
              ) : (
                <span>
                  {resultId ? `ID ${resultId}` : state.result?.status || 'Ready'}
                  {state.result?.audit_metadata_ref ? ` / Audit ${state.result.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {warnings.length ? <WorkflowMessages title="Warnings" items={warnings} /> : null}
              {(resultRow || previewRow) && (
                <dl className="workflow-proposed-grid">
                  {Object.entries(resultRow || previewRow).slice(0, 8).map(([key, value]) => (
                    <div key={key}><dt>{displayFromCode(key)}</dt><dd>{valueOrDash(value)}</dd></div>
                  ))}
                </dl>
              )}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            {usesPreview && (
              <button type="button" onClick={onPreview} disabled={!canPreview}>
                {state.isPreviewing ? 'Previewing...' : 'Preview'}
              </button>
            )}
            <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save Time workflow' : 'Run a successful preview before saving.'}>
              {state.isCommitting ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function PayrollWorkflowModal({ state, data, readiness, onClose, onFieldChange, onPreview, onCommit }) {
  if (!state.isOpen) return null;
  const mode = state.mode;
  const form = state.form || {};
  const row = state.row || {};
  const activePreview = payrollOperationMatchesMode(mode, state.preview?.operation_type) ? state.preview : null;
  const activeResult = payrollOperationMatchesMode(mode, state.result?.operation_type) ? state.result : null;
  const isCompleted = activeResult?.status === 'completed';
  const activeMessage = state.result && !activeResult ? '' : state.message;
  const usesPreview = ['run', 'adjustment'].includes(mode);
  const isDetail = mode === 'detail';
  const canPreview = usesPreview && !state.isPreviewing && !state.isCommitting && !isCompleted && !readiness?.isOffline && !readiness?.isLoading;
  const canCommit = !isDetail
    && !state.isCommitting
    && !isCompleted
    && !readiness?.isOffline
    && !readiness?.isLoading
    && (usesPreview ? activePreview?.can_commit : true);
  const workers = activeWorkersFromData(data);
  const payrollRuns = rowsOf(data.payrollRuns);
  const titleByMode = {
    run: 'Create Payroll Run',
    adjustment: 'New Payroll Adjustment',
    calculate: 'Calculate Payroll Run',
    submit: 'Submit Payroll Run',
    approve: 'Approve Payroll Run',
    reject: 'Reject Payroll Run',
    process: 'Process Payroll Run',
    detail: 'Payroll Run Detail',
  };
  const metaByMode = {
    run: 'writes payroll_run_workflow_events',
    adjustment: 'writes payroll_adjustments',
    calculate: 'updates payroll_run_workflow_events with estimated totals',
    submit: 'moves Calculated run to Pending Approval',
    approve: 'moves Pending Approval run to Approved',
    reject: 'moves Pending Approval run to Rejected',
    process: 'moves Approved run to Processed without ACH generation',
    detail: 'read-only workflow run context',
  };
  const previewRow = activePreview?.proposed_run || activePreview?.proposed_adjustment;
  const resultRow = activeResult?.created_run || activeResult?.updated_run || activeResult?.created_adjustment;
  const blockingErrors = activePreview?.blocking_errors || activeResult?.blocking_errors || [];
  const warnings = activePreview?.warnings || activeResult?.warnings || [];
  const resultId = activeResult?.payroll_run_id
    || activeResult?.adjustment_id
    || activePreview?.payroll_run_id
    || activePreview?.adjustment_id
    || row.payroll_run_id
    || activeResult?.operation_id;

  function renderInput(field, label, options = {}) {
    const className = options.wide ? 'wide' : '';
    if (options.checkbox) {
      return (
        <label className="checkbox-field" key={field}>
          <input type="checkbox" checked={Boolean(form[field])} onChange={(event) => onFieldChange(field, event.target.checked)} />
          <span>{label}</span>
        </label>
      );
    }
    if (options.type === 'textarea') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <textarea value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)} rows={options.rows || 3} />
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    if (options.type === 'select') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <select value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)}>
            {options.placeholder !== false && <option value="">{options.placeholder || 'Select...'}</option>}
            {(options.values || []).map((option) => (
              <option value={option.value ?? option} key={option.value ?? option}>{option.label ?? displayFromCode(option)}</option>
            ))}
          </select>
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    return (
      <label className={className} key={field}>
        <span>{label}</span>
        <input
          type={options.type || 'text'}
          min={options.min}
          step={options.step}
          value={form[field] || ''}
          onChange={(event) => onFieldChange(field, event.target.value)}
        />
        {options.note && <small>{options.note}</small>}
      </label>
    );
  }

  function renderFields() {
    if (mode === 'run') {
      return (
        <>
          {renderInput('payroll_group', 'Payroll group *')}
          {renderInput('status', 'Initial status *', { type: 'select', values: ['Draft', 'Calculated', 'Pending Approval', 'Approved', 'Processed', 'Rejected', 'Voided'] })}
          {renderInput('pay_period_start', 'Pay period start *', { type: 'date' })}
          {renderInput('pay_period_end', 'Pay period end *', { type: 'date' })}
          {renderInput('pay_date', 'Pay date *', { type: 'date' })}
          {renderInput('include_salaried', 'Include salaried workers', { checkbox: true })}
          {renderInput('include_hourly', 'Include hourly workers', { checkbox: true })}
          {renderInput('off_cycle_run', 'Off-cycle run', { checkbox: true })}
          {renderInput('notes', 'Notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'adjustment') {
      return (
        <>
          {renderInput('worker_id', 'Worker *', { type: 'select', values: workers.map((worker) => ({ value: worker.worker_id, label: `${workerName(worker)} / ${worker.worker_id}` })) })}
          {renderInput('apply_to_run_id', 'Apply to run', { type: 'select', values: payrollRuns.map((run) => ({ value: run.payroll_run_id, label: `${run.payroll_run_id} / ${run.run_status || run.status}` })), placeholder: 'Optional...' })}
          {renderInput('adjustment_type', 'Adjustment type *', { type: 'select', values: ['Bonus', 'Commission', 'Retro Pay', 'Correction', 'Deduction Correction', 'Tax Correction', 'Reimbursement', 'Reversal'] })}
          {renderInput('amount', 'Amount *', { type: 'number', step: '0.01' })}
          {renderInput('tax_treatment', 'Tax treatment *', { type: 'select', values: ['Taxable', 'Pre-Tax', 'Post-Tax', 'Non-Taxable'] })}
          {renderInput('status', 'Status *', { type: 'select', values: ['Draft', 'Pending Approval', 'Approved', 'Rejected', 'Voided'] })}
          {renderInput('justification', 'Justification *', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'detail') {
      return (
        <dl className="workflow-proposed-grid wide">
          <div><dt>Run</dt><dd>{row.payroll_run_id}</dd></div>
          <div><dt>Group</dt><dd>{row.payroll_group}</dd></div>
          <div><dt>Period</dt><dd>{fullDate(row.pay_period_start)} to {fullDate(row.pay_period_end)}</dd></div>
          <div><dt>Pay date</dt><dd>{fullDate(row.pay_date)}</dd></div>
          <div><dt>Status</dt><dd><StatusBadge status={row.run_status} /></dd></div>
          <div><dt>Gross</dt><dd>{formatMoney(row.grossPay)}</dd></div>
          <div><dt>Net</dt><dd>{formatMoney(row.netPay)}</dd></div>
          <div><dt>Basis</dt><dd>{valueOrDash(row.payroll_calculation_basis || row.source_kind)}</dd></div>
        </dl>
      );
    }
    return (
      <>
        <div className="wide empty-state">
          Payroll run {row.payroll_run_id} / {row.payroll_group} / {row.run_status}
        </div>
        {mode === 'reject' && renderInput('rejection_reason', 'Rejection reason *', { type: 'textarea', wide: true })}
        {renderInput('notes', 'Notes', { type: 'textarea', wide: true })}
        {mode === 'calculate' && <div className="wide empty-state warning-state">Calculation records estimated totals from generated source data and approved workflow adjustments; pay statement line recalculation is not implemented.</div>}
        {mode === 'process' && <div className="wide empty-state warning-state">Processing records status only. ACH and real bank file generation are not implemented.</div>}
      </>
    );
  }

  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal enrollment-period-modal" role="dialog" aria-modal="true">
        <PanelTitle title={titleByMode[mode] || 'Payroll Workflow'} meta={metaByMode[mode] || 'payroll workflow'} />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {activeMessage && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{activeMessage}</div>}
          {readiness?.isOffline && <div className="empty-state warning-state">Offline preview mode cannot save Payroll workflow rows.</div>}
          <div className="workflow-form enrollment-period-form">{renderFields()}</div>
          {(activePreview || activeResult) && (
            <div className={`workflow-result ${isCompleted ? 'success' : blockingErrors.length ? 'warning' : 'success'}`}>
              <strong>{isCompleted ? 'Workflow saved' : blockingErrors.length ? 'Workflow blocked' : 'Preview ready'}</strong>
              {blockingErrors.length ? (
                <ul>{blockingErrors.map((error) => <li key={error}>{error}</li>)}</ul>
              ) : (
                <span>
                  {resultId ? `ID ${resultId}` : activeResult?.status || 'Ready'}
                  {activeResult?.audit_metadata_ref ? ` / Audit ${activeResult.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {warnings.length ? <WorkflowMessages title="Warnings" items={warnings} /> : null}
              {(resultRow || previewRow) && (
                <dl className="workflow-proposed-grid">
                  {Object.entries(resultRow || previewRow).slice(0, 10).map(([key, value]) => (
                    <div key={key}><dt>{displayFromCode(key)}</dt><dd>{valueOrDash(value)}</dd></div>
                  ))}
                </dl>
              )}
              {activeResult?.message && <span>{activeResult.message}</span>}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            {usesPreview && (
              <button type="button" onClick={onPreview} disabled={!canPreview}>
                {state.isPreviewing ? 'Previewing...' : 'Preview'}
              </button>
            )}
            {!isDetail && (
              <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save Payroll workflow' : 'Run a successful preview before saving or connect to real data.'}>
                {state.isCommitting ? 'Saving...' : 'Save'}
              </button>
            )}
          </div>
        </div>
      </article>
    </div>
  );
}

function TrainingWorkflowModal({ state, data, readiness, onClose, onFieldChange, onPreview, onCommit }) {
  if (!state.isOpen) return null;
  const mode = state.mode;
  const form = state.form || {};
  const row = state.row || {};
  const activePreview = trainingOperationMatchesMode(mode, state.preview?.operation_type) ? state.preview : null;
  const activeResult = trainingOperationMatchesMode(mode, state.result?.operation_type) ? state.result : null;
  const isCompleted = ['completed', 'reminder_recorded'].includes(activeResult?.status);
  const activeMessage = state.result && !activeResult ? '' : state.message;
  const usesPreview = ['course', 'assignment', 'certification'].includes(mode);
  const hasDirectTarget = !['completion', 'reminder'].includes(mode)
    || Boolean(form.assignment_id || row.assignment_id);
  const hasRenewalTarget = mode !== 'renewal' || Boolean(form.certification_id || row.certification_id);
  const canPreview = usesPreview && !state.isPreviewing && !state.isCommitting && !isCompleted && !readiness?.isOffline && !readiness?.isLoading;
  const canCommit = !state.isCommitting
    && !isCompleted
    && !readiness?.isOffline
    && !readiness?.isLoading
    && hasDirectTarget
    && hasRenewalTarget
    && (usesPreview ? activePreview?.can_commit : true);
  const workers = activeWorkersFromData(data);
  const courses = activeTrainingCourses(data);
  const assignments = rowsOf(data.trainingAssignments);
  const certifications = rowsOf(data.trainingCertifications);
  const actionableAssignments = assignments.filter((assignment) => !['completed', 'cancelled'].includes(normalizeText(assignment.assignment_status)));
  const titleByMode = {
    course: 'Add Training Course',
    assignment: 'Assign Course',
    completion: 'Mark Assignment Complete',
    reminder: 'Send Training Reminder',
    certification: 'Add Certification',
    renewal: 'Renew Certification',
  };
  const metaByMode = {
    course: 'writes training_courses and optional assignments',
    assignment: 'writes training_course_assignments',
    completion: 'updates assignment and appends training record',
    reminder: 'records reminder event; notification delivery is not implemented',
    certification: 'writes employee_certifications',
    renewal: 'records a renewed employee certification',
  };
  const previewRow = activePreview?.proposed_course
    || activePreview?.proposed_certification
    || activePreview?.proposed_assignments?.[0];
  const resultRow = activeResult?.created_course
    || activeResult?.created_certification
    || activeResult?.updated_certification
    || activeResult?.created_assignments?.[0]
    || activeResult?.updated_assignment
    || activeResult?.created_reminder;
  const blockingErrors = activePreview?.blocking_errors || activeResult?.blocking_errors || [];
  const warnings = activePreview?.warnings || activeResult?.warnings || [];
  const resultId = activeResult?.course_id
    || activeResult?.certification_id
    || activeResult?.new_certification_id
    || activeResult?.assignment_id
    || activeResult?.reminder_event_id
    || activePreview?.course_id
    || activePreview?.certification_id
    || activeResult?.operation_id;

  function renderInput(field, label, options = {}) {
    const className = options.wide ? 'wide' : '';
    if (options.checkbox) {
      return (
        <label className="checkbox-field" key={field}>
          <input type="checkbox" checked={Boolean(form[field])} onChange={(event) => onFieldChange(field, event.target.checked)} />
          <span>{label}</span>
        </label>
      );
    }
    if (options.type === 'textarea') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <textarea value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)} rows={options.rows || 3} />
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    if (options.type === 'multiselect') {
      const selected = Array.isArray(form[field]) ? form[field] : String(form[field] || '').split(',').filter(Boolean);
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <select
            multiple
            value={selected}
            onChange={(event) => onFieldChange(field, Array.from(event.target.selectedOptions).map((option) => option.value))}
          >
            {(options.values || []).map((option) => (
              <option value={option.value ?? option} key={option.value ?? option}>{option.label ?? displayFromCode(option)}</option>
            ))}
          </select>
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    if (options.type === 'select') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <select value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)}>
            {options.placeholder !== false && <option value="">{options.placeholder || 'Select...'}</option>}
            {(options.values || []).map((option) => (
              <option value={option.value ?? option} key={option.value ?? option}>{option.label ?? displayFromCode(option)}</option>
            ))}
          </select>
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    return (
      <label className={className} key={field}>
        <span>{label}</span>
        <input
          type={options.type || 'text'}
          min={options.min}
          max={options.max}
          step={options.step}
          value={form[field] || ''}
          onChange={(event) => onFieldChange(field, event.target.value)}
        />
        {options.note && <small>{options.note}</small>}
      </label>
    );
  }

  function renderFields() {
    if (mode === 'course') {
      return (
        <>
          {renderInput('course_title', 'Course title *')}
          {renderInput('course_code', 'Course code *')}
          {renderInput('course_type', 'Course type *', { type: 'select', values: ['Compliance', 'Professional Development', 'Technical', 'Onboarding', 'Safety', 'Leadership'], placeholder: false })}
          {renderInput('delivery_method', 'Delivery method *', { type: 'select', values: ['Online Self-Paced', 'Instructor-Led', 'Blended', 'External Provider'], placeholder: false })}
          {renderInput('provider', 'Provider')}
          {renderInput('duration_minutes', 'Duration minutes *', { type: 'number', min: '1' })}
          {renderInput('passing_score', 'Passing score', { type: 'number', min: '0', max: '100', step: '0.1' })}
          {renderInput('frequency', 'Frequency *', { type: 'select', values: ['Once', 'Annual', 'Bi-Annual', 'Every 3 Years', 'As Assigned'], placeholder: false })}
          {renderInput('due_within_days', 'Due within days', { type: 'number', min: '0' })}
          {renderInput('assign_to_scope', 'Assignment scope', { type: 'select', values: ['Manual Only', 'All Active Workers', 'Controlled Role Workers'], placeholder: false, note: 'Automatic assignment is generated only for safe scopes.' })}
          {renderInput('certificate_validity_months', 'Certificate validity months', { type: 'number', min: '0' })}
          {renderInput('expiration_reminder_lead_days', 'Reminder lead days', { type: 'number', min: '0' })}
          {renderInput('course_content_url', 'Content URL', { wide: true })}
          {renderInput('required', 'Required course', { checkbox: true })}
          {renderInput('certificate_issued', 'Issues certificate', { checkbox: true })}
          {renderInput('status', 'Status *', { type: 'select', values: ['Active', 'Inactive', 'Draft'], placeholder: false })}
        </>
      );
    }
    if (mode === 'assignment') {
      return (
        <>
          {renderInput('course_id', 'Course *', { type: 'select', values: courses.map((course) => ({ value: course.course_id, label: `${course.course_title || course.course_name || course.course_code} / ${course.course_id}` })) })}
          {renderInput('worker_ids', 'Workers *', {
            type: 'multiselect',
            wide: true,
            values: workers.map((worker) => ({ value: worker.worker_id, label: `${workerName(worker)} / ${worker.worker_id}` })),
            note: 'Use Ctrl or Shift to select multiple workers.',
          })}
          {renderInput('due_date', 'Due date *', { type: 'date' })}
          {renderInput('assignment_status', 'Status *', { type: 'select', values: ['Assigned', 'In Progress', 'Completed', 'Overdue', 'Cancelled'], placeholder: false })}
          {renderInput('assignment_notes', 'Assignment notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'completion') {
      return (
        <>
          {renderInput('assignment_id', 'Assignment *', { type: 'select', values: assignments.map((assignment) => ({ value: assignment.assignment_id, label: `${assignment.assignment_id} / ${assignment.worker_id} / ${assignment.assignment_status}` })) })}
          {renderInput('completion_date', 'Completion date *', { type: 'date' })}
          {renderInput('score', 'Score', { type: 'number', min: '0', max: '100', step: '0.1' })}
          {renderInput('certificate_ref', 'Certificate reference')}
          {renderInput('notes', 'Completion notes', { type: 'textarea', wide: true })}
          <div className="wide empty-state">Completion writes a source training record and updates the assignment status.</div>
        </>
      );
    }
    if (mode === 'reminder') {
      return (
        <>
          {renderInput('assignment_id', 'Assignment *', { type: 'select', values: actionableAssignments.map((assignment) => ({ value: assignment.assignment_id, label: `${assignment.assignment_id} / ${assignment.worker_id} / due ${fullDate(assignment.due_date)}` })) })}
          {renderInput('reminder_channel', 'Reminder channel *', { type: 'select', values: ['In-App', 'Email', 'Manager'], placeholder: false })}
          {renderInput('cc_manager', 'CC manager', { checkbox: true })}
          {renderInput('reminder_message', 'Reminder message *', { type: 'textarea', wide: true })}
          <div className="wide empty-state warning-state">Notification delivery is not implemented; Save records a reminder event and audit metadata only.</div>
        </>
      );
    }
    if (mode === 'certification') {
      return (
        <>
          {renderInput('worker_id', 'Worker *', { type: 'select', values: workers.map((worker) => ({ value: worker.worker_id, label: `${workerName(worker)} / ${worker.worker_id}` })) })}
          {renderInput('certification_name', 'Certification name *')}
          {renderInput('issuing_body', 'Issuing body *')}
          {renderInput('issue_date', 'Issue date *', { type: 'date' })}
          {renderInput('expiration_date', 'Expiration date *', { type: 'date' })}
          {renderInput('certificate_number', 'Certificate number')}
          {renderInput('document_ref', 'Document reference')}
          {renderInput('status', 'Status *', { type: 'select', values: ['Active', 'Expiring', 'Expired', 'Renewed', 'Revoked'], placeholder: false })}
        </>
      );
    }
    if (mode === 'renewal') {
      return (
        <>
          {renderInput('certification_id', 'Certification *', { type: 'select', values: certifications.map((certification) => ({ value: certification.certification_id, label: `${certification.certification_name} / ${certification.worker_id} / ${certification.certification_id}` })) })}
          {renderInput('issue_date', 'Renewal issue date *', { type: 'date' })}
          {renderInput('expiration_date', 'New expiration date *', { type: 'date' })}
          {renderInput('certificate_number', 'New certificate number')}
          {renderInput('document_ref', 'Document reference')}
          {renderInput('status', 'Status *', { type: 'select', values: ['Active', 'Expiring', 'Expired', 'Renewed', 'Revoked'], placeholder: false })}
          {renderInput('notes', 'Renewal notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    return null;
  }

  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal enrollment-period-modal" role="dialog" aria-modal="true">
        <PanelTitle title={titleByMode[mode] || 'Training Workflow'} meta={metaByMode[mode] || 'training workflow'} />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {activeMessage && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{activeMessage}</div>}
          {readiness?.isOffline && <div className="empty-state warning-state">Offline preview mode cannot save Training workflow rows.</div>}
          <div className="workflow-form enrollment-period-form">{renderFields()}</div>
          {(activePreview || activeResult) && (
            <div className={`workflow-result ${isCompleted ? 'success' : blockingErrors.length ? 'warning' : 'success'}`}>
              <strong>{isCompleted ? 'Workflow saved' : blockingErrors.length ? 'Workflow blocked' : 'Preview ready'}</strong>
              {blockingErrors.length ? (
                <ul>{blockingErrors.map((error) => <li key={error}>{error}</li>)}</ul>
              ) : (
                <span>
                  {resultId ? `ID ${resultId}` : activeResult?.status || 'Ready'}
                  {activeResult?.audit_metadata_ref ? ` / Audit ${activeResult.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {warnings.length ? <WorkflowMessages title="Warnings" items={warnings} /> : null}
              {activePreview?.assignment_count != null && <span>{formatNumber(activePreview.assignment_count)} assignment row(s) in preview.</span>}
              {(resultRow || previewRow) && (
                <dl className="workflow-proposed-grid">
                  {Object.entries(resultRow || previewRow).slice(0, 10).map(([key, value]) => (
                    <div key={key}><dt>{displayFromCode(key)}</dt><dd>{valueOrDash(value)}</dd></div>
                  ))}
                </dl>
              )}
              {activeResult?.message && <span>{activeResult.message}</span>}
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            {usesPreview && (
              <button type="button" onClick={onPreview} disabled={!canPreview}>
                {state.isPreviewing ? 'Previewing...' : 'Preview'}
              </button>
            )}
            <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save Training workflow' : 'Run a successful preview before saving or connect to real data.'}>
              {state.isCommitting ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function PlanningWorkflowModal({ state, data, readiness, onClose, onFieldChange, onPreview, onCommit }) {
  if (!state.isOpen) return null;
  const mode = state.mode;
  const form = state.form || {};
  const row = state.row || {};
  const activePreview = planningOperationMatchesMode(mode, state.preview?.operation_type) ? state.preview : null;
  const activeResult = planningOperationMatchesMode(mode, state.result?.operation_type) ? state.result : null;
  const isCompleted = activeResult?.status === 'completed';
  const activeMessage = state.result && !activeResult ? '' : state.message;
  const usesPreview = ['headcountPlan', 'laborBudget', 'forecastScenario'].includes(mode);
  const canPreview = usesPreview && !state.isPreviewing && !state.isCommitting && !isCompleted && !readiness?.isOffline && !readiness?.isLoading;
  const needsTarget = ['headcountLine', 'headcountSubmit', 'headcountApprove', 'headcountReject'].includes(mode)
    ? Boolean(form.plan_id)
    : true;
  const needsBudget = ['laborLine', 'laborSubmit', 'laborApprove', 'laborReject'].includes(mode)
    ? Boolean(form.budget_id)
    : true;
  const needsScenario = mode === 'forecastPromote' ? Boolean(form.scenario_id) : true;
  const canCommit = !state.isCommitting
    && !isCompleted
    && !readiness?.isOffline
    && !readiness?.isLoading
    && needsTarget
    && needsBudget
    && needsScenario
    && (usesPreview ? activePreview?.can_commit : true);
  const departments = rowsOf(data.departments);
  const headcountPlans = rowsOf(data.headcountPlans);
  const headcountLines = rowsOf(data.headcountPlanLines);
  const laborBudgets = rowsOf(data.laborBudgets);
  const laborLines = rowsOf(data.laborBudgetLines);
  const forecastScenarios = [
    ...rowsOf(data.forecastWorkflowScenarios).filter((scenario) => normalizeText(scenario.source_kind) !== 'generated'),
    ...rowsOf(data.scenarios).map((scenario) => ({ ...scenario, status: scenario.scenario_status || scenario.status, source_kind: 'generated' })),
  ];
  const titleByMode = {
    headcountPlan: 'Create Headcount Plan',
    headcountLine: 'Edit Plan Line',
    headcountSubmit: 'Submit Headcount Plan',
    headcountApprove: 'Approve Headcount Plan',
    headcountReject: 'Reject Headcount Plan',
    laborBudget: 'Create Labor Budget',
    laborLine: 'Update Budget Line',
    laborSubmit: 'Submit Labor Budget',
    laborApprove: 'Approve Labor Budget',
    laborReject: 'Reject Labor Budget',
    forecastScenario: 'Create Forecast Scenario',
    forecastCompare: 'Compare Forecast Scenarios',
    forecastPromote: 'Promote Scenario to Budget',
    planActualReport: 'Run Variance Report',
    planActualExport: 'Export Variance Report',
  };
  const metaByMode = {
    headcountPlan: 'writes headcount_plans and headcount_plan_lines',
    headcountLine: 'updates a headcount_plan_lines row',
    headcountSubmit: 'moves plan into approval flow',
    headcountApprove: 'records finance or HR approval',
    headcountReject: 'records rejected approval state',
    laborBudget: 'writes labor_budgets and labor_budget_lines',
    laborLine: 'updates a labor_budget_lines row',
    laborSubmit: 'moves budget into finance approval',
    laborApprove: 'records finance approval',
    laborReject: 'records rejected finance state',
    forecastScenario: 'writes forecast_scenarios and forecast_outputs',
    forecastCompare: 'read-only comparison of selected scenarios',
    forecastPromote: 'creates a draft labor budget from forecast outputs',
    planActualReport: 'read-only variance calculation with audit metadata',
    planActualExport: 'records planning_report_requests export metadata',
  };
  const blockingErrors = activePreview?.blocking_errors || activeResult?.blocking_errors || [];
  const warnings = activePreview?.warnings || activeResult?.warnings || [];
  const resultId = activeResult?.plan_id
    || activeResult?.budget_id
    || activeResult?.scenario_id
    || activeResult?.report_request_id
    || activePreview?.plan_id
    || activePreview?.budget_id
    || activePreview?.scenario_id
    || activeResult?.operation_id;

  function renderInput(field, label, options = {}) {
    const className = options.wide ? 'wide' : '';
    if (options.checkbox) {
      return (
        <label className="checkbox-field" key={field}>
          <input type="checkbox" checked={Boolean(form[field])} onChange={(event) => onFieldChange(field, event.target.checked)} />
          <span>{label}</span>
        </label>
      );
    }
    if (options.type === 'textarea') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <textarea value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)} rows={options.rows || 3} />
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    if (options.type === 'multiselect') {
      const selected = Array.isArray(form[field]) ? form[field] : String(form[field] || '').split(',').filter(Boolean);
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <select
            multiple
            value={selected}
            onChange={(event) => onFieldChange(field, Array.from(event.target.selectedOptions).map((option) => option.value))}
          >
            {(options.values || []).map((option) => (
              <option value={option.value ?? option} key={option.value ?? option}>{option.label ?? displayFromCode(option)}</option>
            ))}
          </select>
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    if (options.type === 'select') {
      return (
        <label className={className} key={field}>
          <span>{label}</span>
          <select value={form[field] || ''} onChange={(event) => onFieldChange(field, event.target.value)}>
            {options.placeholder !== false && <option value="">{options.placeholder || 'Select...'}</option>}
            {(options.values || []).map((option) => (
              <option value={option.value ?? option} key={option.value ?? option}>{option.label ?? displayFromCode(option)}</option>
            ))}
          </select>
          {options.note && <small>{options.note}</small>}
        </label>
      );
    }
    return (
      <label className={className} key={field}>
        <span>{label}</span>
        <input
          type={options.type || 'text'}
          min={options.min}
          max={options.max}
          step={options.step}
          value={form[field] || ''}
          onChange={(event) => onFieldChange(field, event.target.value)}
        />
        {options.note && <small>{options.note}</small>}
      </label>
    );
  }

  function renderFields() {
    if (mode === 'headcountPlan') {
      return (
        <>
          {renderInput('plan_name', 'Plan name *')}
          {renderInput('fiscal_year', 'Fiscal year *', { type: 'number', min: '2020' })}
          {renderInput('plan_period', 'Plan period *', { type: 'select', values: ['Annual', 'H1', 'H2', 'Quarterly'], placeholder: false })}
          {renderInput('baseline_method', 'Baseline method *', { type: 'select', values: ['Current Headcount', 'Last Year Actuals', 'Custom'], placeholder: false })}
          {renderInput('plan_start_date', 'Plan start *', { type: 'date' })}
          {renderInput('plan_end_date', 'Plan end *', { type: 'date' })}
          {renderInput('status', 'Status *', { type: 'select', values: ['Draft'], placeholder: false })}
          {renderInput('notes', 'Notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'headcountLine') {
      return (
        <>
          {renderInput('plan_id', 'Plan *', { type: 'select', values: headcountPlans.map((plan) => ({ value: plan.plan_id, label: `${plan.plan_name || plan.plan_id} / ${plan.status}` })) })}
          {renderInput('department_id', 'Department *', { type: 'select', values: departments.map((department) => ({ value: department.department_id, label: department.department_name || department.department_id })) })}
          {['q1_target', 'q2_target', 'q3_target', 'q4_target'].map((field) => renderInput(field, `${field.slice(0, 2).toUpperCase()} target *`, { type: 'number', min: '0' }))}
          {renderInput('justification', 'Justification', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'headcountSubmit') {
      return (
        <>
          {renderInput('plan_id', 'Plan *', { type: 'select', values: headcountPlans.map((plan) => ({ value: plan.plan_id, label: `${plan.plan_name || plan.plan_id} / ${plan.status}` })) })}
          {renderInput('submission_notes', 'Submission notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'headcountApprove' || mode === 'headcountReject') {
      return (
        <>
          {renderInput('plan_id', 'Plan *', { type: 'select', values: headcountPlans.map((plan) => ({ value: plan.plan_id, label: `${plan.plan_name || plan.plan_id} / ${plan.status}` })) })}
          {renderInput('approver_role', 'Approver role *', { type: 'select', values: ['Finance Director', 'HR Admin'], placeholder: false })}
          {mode === 'headcountReject'
            ? renderInput('rejection_reason', 'Rejection reason *', { type: 'textarea', wide: true })
            : renderInput('approval_notes', 'Approval notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'laborBudget') {
      return (
        <>
          {renderInput('budget_name', 'Budget name *')}
          {renderInput('fiscal_year', 'Fiscal year *', { type: 'number', min: '2020' })}
          {renderInput('budget_period', 'Budget period *', { type: 'select', values: ['Annual', 'H1', 'H2', 'Quarterly'], placeholder: false })}
          {renderInput('import_from_headcount_plan', 'Import from headcount plan', { checkbox: true })}
          {renderInput('headcount_plan_id', 'Headcount plan', { type: 'select', values: headcountPlans.map((plan) => ({ value: plan.plan_id, label: `${plan.plan_name || plan.plan_id} / ${plan.status}` })) })}
          {renderInput('status', 'Status *', { type: 'select', values: ['Draft'], placeholder: false })}
          {renderInput('notes', 'Notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'laborLine') {
      return (
        <>
          {renderInput('budget_id', 'Budget *', { type: 'select', values: laborBudgets.map((budget) => ({ value: budget.budget_id, label: `${budget.budget_name || budget.budget_id} / ${budget.status}` })) })}
          {renderInput('department_id', 'Department *', { type: 'select', values: departments.map((department) => ({ value: department.department_id, label: department.department_name || department.department_id })) })}
          {renderInput('salaries_budget', 'Salaries budget *', { type: 'number', min: '0', step: '0.01' })}
          {renderInput('benefits_budget', 'Benefits budget *', { type: 'number', min: '0', step: '0.01' })}
          {renderInput('overtime_budget', 'Overtime budget *', { type: 'number', min: '0', step: '0.01' })}
          {renderInput('contractor_budget', 'Contractor budget *', { type: 'number', min: '0', step: '0.01' })}
          {renderInput('total_budget', 'Total budget *', { type: 'number', min: '0', step: '0.01' })}
          {renderInput('revision_reason', 'Revision reason', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'laborSubmit') {
      return (
        <>
          {renderInput('budget_id', 'Budget *', { type: 'select', values: laborBudgets.map((budget) => ({ value: budget.budget_id, label: `${budget.budget_name || budget.budget_id} / ${budget.status}` })) })}
          {renderInput('submission_notes', 'Submission notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'laborApprove' || mode === 'laborReject') {
      return (
        <>
          {renderInput('budget_id', 'Budget *', { type: 'select', values: laborBudgets.map((budget) => ({ value: budget.budget_id, label: `${budget.budget_name || budget.budget_id} / ${budget.status}` })) })}
          {renderInput('approver_role', 'Approver role *', { type: 'select', values: ['Finance Director'], placeholder: false })}
          {mode === 'laborReject'
            ? renderInput('rejection_reason', 'Rejection reason *', { type: 'textarea', wide: true })
            : renderInput('approval_notes', 'Approval notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'forecastScenario') {
      return (
        <>
          {renderInput('scenario_name', 'Scenario name *')}
          {renderInput('base_period', 'Base period *')}
          {renderInput('headcount_growth_assumption', 'Headcount growth *', { type: 'number', step: '0.0001' })}
          {renderInput('compensation_inflation_assumption', 'Comp inflation *', { type: 'number', step: '0.0001' })}
          {renderInput('benefits_cost_inflation_assumption', 'Benefits inflation *', { type: 'number', step: '0.0001' })}
          {renderInput('attrition_rate_assumption', 'Attrition rate *', { type: 'number', step: '0.0001' })}
          {renderInput('new_hire_ramp_months', 'New hire ramp months *', { type: 'number', min: '0' })}
          {renderInput('status', 'Status *', { type: 'select', values: ['Draft', 'Calculated'], placeholder: false })}
          {renderInput('description', 'Description', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'forecastCompare') {
      return (
        <>
          {renderInput('scenario_ids', 'Scenarios *', {
            type: 'multiselect',
            wide: true,
            values: forecastScenarios.map((scenario) => ({ value: scenario.scenario_id, label: `${scenario.scenario_name || scenario.scenario_id} / ${scenario.scenario_id}` })),
            note: 'Select at least two scenarios.',
          })}
          {renderInput('base_scenario_id', 'Base scenario', { type: 'select', values: forecastScenarios.map((scenario) => ({ value: scenario.scenario_id, label: scenario.scenario_name || scenario.scenario_id })) })}
        </>
      );
    }
    if (mode === 'forecastPromote') {
      return (
        <>
          {renderInput('scenario_id', 'Scenario *', { type: 'select', values: forecastScenarios.map((scenario) => ({ value: scenario.scenario_id, label: `${scenario.scenario_name || scenario.scenario_id} / ${scenario.status || scenario.scenario_status || 'status unknown'}` })) })}
          {renderInput('budget_name', 'Budget name *')}
          {renderInput('fiscal_year', 'Fiscal year *', { type: 'number', min: '2020' })}
          {renderInput('budget_period', 'Budget period *', { type: 'select', values: ['Annual', 'H1', 'H2', 'Quarterly'], placeholder: false })}
          {renderInput('notes', 'Notes', { type: 'textarea', wide: true })}
        </>
      );
    }
    if (mode === 'planActualReport' || mode === 'planActualExport') {
      return (
        <>
          {renderInput('report_period_start', 'Report start *', { type: 'date' })}
          {renderInput('report_period_end', 'Report end *', { type: 'date' })}
          {renderInput('departments', 'Departments', {
            type: 'multiselect',
            wide: true,
            values: departments.map((department) => ({ value: department.department_id, label: department.department_name || department.department_id })),
            note: 'Leave empty to include all departments.',
          })}
          {renderInput('group_by', 'Group by *', { type: 'select', values: ['Department', 'Site', 'Period'], placeholder: false })}
          {renderInput('format', 'Format *', { type: 'select', values: mode === 'planActualExport' ? ['CSV', 'JSON', 'XLSX'] : ['JSON'], placeholder: false })}
          {renderInput('include_headcount', 'Include headcount', { checkbox: true })}
          {renderInput('include_compensation', 'Include compensation', { checkbox: true })}
          {renderInput('include_benefits', 'Include benefits', { checkbox: true })}
          {renderInput('include_overtime', 'Include overtime', { checkbox: true })}
        </>
      );
    }
    return null;
  }

  const previewRows = activePreview?.proposed_lines || activePreview?.proposed_outputs || activeResult?.report_rows || [];
  const resultRows = activeResult?.created_lines || activeResult?.report_rows || activeResult?.comparison || [];

  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal enrollment-period-modal" role="dialog" aria-modal="true">
        <PanelTitle title={titleByMode[mode] || 'Planning Workflow'} meta={metaByMode[mode] || 'planning workflow'} />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {activeMessage && <div className={`empty-state ${isCompleted ? 'success-state' : ''}`}>{activeMessage}</div>}
          {readiness?.isOffline && <div className="empty-state warning-state">Offline preview mode cannot save Planning workflow rows.</div>}
          <div className="workflow-form enrollment-period-form">{renderFields()}</div>
          {(activePreview || activeResult) && (
            <div className={`workflow-result ${isCompleted ? 'success' : blockingErrors.length ? 'warning' : 'success'}`}>
              <strong>{isCompleted ? 'Workflow saved' : blockingErrors.length ? 'Workflow blocked' : 'Preview ready'}</strong>
              {blockingErrors.length ? (
                <ul>{blockingErrors.map((error) => <li key={error}>{error}</li>)}</ul>
              ) : (
                <span>
                  {resultId ? `ID ${resultId}` : activeResult?.status || 'Ready'}
                  {activeResult?.audit_metadata_ref ? ` / Audit ${activeResult.audit_metadata_ref.entity_id}` : ''}
                </span>
              )}
              {warnings.length > 0 && <small>{warnings.join(' ')}</small>}
              {(previewRows.length > 0 || resultRows.length > 0) && (
                <small>
                  {formatNumber((previewRows.length || resultRows.length))} related row(s) available in this workflow result.
                </small>
              )}
            </div>
          )}
          {activeResult?.summary && (
            <div className="preview-grid">
              <div><span>Planned HC</span><strong>{formatNumber(activeResult.summary.planned_headcount)}</strong></div>
              <div><span>Actual HC</span><strong>{formatNumber(activeResult.summary.actual_headcount)}</strong></div>
              <div><span>Planned Cost</span><strong>{formatMoney(activeResult.summary.planned_labor_cost)}</strong></div>
              <div><span>Actual Cost</span><strong>{formatMoney(activeResult.summary.actual_labor_cost)}</strong></div>
            </div>
          )}
          <div className="modal-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            {usesPreview && (
              <button type="button" onClick={onPreview} disabled={!canPreview}>
                {state.isPreviewing ? 'Previewing...' : 'Preview'}
              </button>
            )}
            <button type="button" className="primary" onClick={onCommit} disabled={!canCommit} title={canCommit ? 'Save Planning workflow' : 'Run preview if required, select a target, or connect to real data.'}>
              {state.isCommitting ? 'Saving...' : mode === 'forecastCompare' || mode === 'planActualReport' ? 'Run' : 'Save'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function PageHeading({ activeSection, onNavigate, onOpenAction }) {
  const isDashboard = activeSection === 'Dashboard';
  const sectionGroup = sectionGroupByLabel[activeSection] || 'System';
  const routePath = sectionRoutes[activeSection] || sectionRoutes.Dashboard;
  const routeContext = routeContextByGroup[sectionGroup] || 'Operational route using connected source data and guarded actions.';
  const pageActions = {
    Workers: [
      { label: 'Add Employee', actionId: 'employee.add', primary: true },
    ],
    Departments: [
      { label: 'Add Department', actionId: 'departments.add', primary: true },
    ],
    Positions: [
      { label: 'Add Position', actionId: 'positions.add', primary: true },
    ],
    Payroll: [
      { label: 'Export Payroll', actionId: 'payroll.export' },
      { label: 'New Adjustment', actionId: 'payroll.newAdjustment' },
      { label: 'Create Payroll Run', actionId: 'payroll.createRun', primary: true },
    ],
    'Time & Attendance': [
      { label: 'Submit Timecard', actionId: 'time.submitTimecard' },
      { label: 'Approve Timesheets', actionId: 'time.approveTimecard', primary: true },
      { label: 'Add Overtime Request', actionId: 'time.addOvertime' },
      { label: 'Create Schedule', actionId: 'time.createSchedule' },
    ],
    Benefits: [
      { label: 'Add Plan', actionId: 'benefits.addPlan', primary: true },
      { label: 'Open Enrollment', actionId: 'benefits.openEnrollment' },
      { label: 'Report Life Event', actionId: 'benefits.reportLifeEvent' },
      { label: 'Enroll Employee', actionId: 'benefits.enrollEmployee' },
    ],
    'Hiring & Terminations': [
      { label: 'Create Requisition', actionId: 'talent.createRequisition', primary: true },
      { label: 'Add Candidate', actionId: 'talent.addCandidate' },
      { label: 'Extend Offer', actionId: 'talent.extendOffer' },
      { label: 'Create Onboarding Task', actionId: 'talent.createOnboardingTask' },
    ],
    'Training / Compliance': [
      { label: 'Add Course', actionId: 'training.addCourse', primary: true },
      { label: 'Assign Course', actionId: 'training.assignCourse' },
      { label: 'Add Certification', actionId: 'training.addCertification' },
    ],
    'Headcount Planning': [
      { label: 'Create Headcount Plan', actionId: 'headcount.createPlan', primary: true },
      { label: 'Submit for Approval', actionId: 'headcount.submit' },
    ],
    'Labor Budget': [
      { label: 'Create Labor Budget', actionId: 'labor.createBudget', primary: true },
      { label: 'Export Budget', actionId: 'planActual.export' },
    ],
    'Forecast Scenarios': [
      { label: 'Create Scenario', actionId: 'forecast.newScenario', primary: true },
      { label: 'Compare Scenarios', actionId: 'forecast.compare' },
    ],
    'Plan vs Actual': [
      { label: 'Run Variance Report', actionId: 'planActual.report', primary: true },
      { label: 'Export Variance Report', actionId: 'planActual.export' },
    ],
    'Reports / Exports': [
      { label: 'Custom Export', actionId: 'exports.custom', primary: true },
    ],
  };
  const actionConfigs = (pageActions[activeSection] || []).map((action) => (
    typeof action === 'string' ? { label: action, actionId: 'dashboard.exportReport' } : action
  ));
  return (
    <div className={isDashboard ? 'page-heading dashboard-page-heading' : 'page-heading'}>
      <div className="page-heading-copy">
        <div className="route-meta-row" aria-label={`${activeSection} route context`}>
          <span>{sectionGroup}</span>
          <span>{routePath}</span>
          <span>Launch disabled</span>
        </div>
        <h1>{activeSection}</h1>
        <p>{isDashboard ? `${formatLongDate()} - Welcome back, Jordan.` : sectionDescriptions[activeSection]}</p>
        <div className="route-helper-row">
          <span>{routeContext}</span>
          <span>Visible actions open guarded workflows or explain missing persistence.</span>
        </div>
      </div>
      {isDashboard && (
        <div className="page-actions" aria-label="Dashboard actions">
          <button type="button" onClick={() => onOpenAction?.('dashboard.exportReport')}>Export Report</button>
          <button type="button" className="primary" onClick={() => onOpenAction?.('employee.add')}>Add Employee</button>
        </div>
      )}
      {!isDashboard && actionConfigs.length > 0 && (
        <div className="page-actions" aria-label={`${activeSection} actions`}>
          {actionConfigs.map((action, index) => (
            <button
              type="button"
              className={action.primary || index === actionConfigs.length - 1 ? 'primary' : ''}
              onClick={action.actionId ? () => onOpenAction?.(action.actionId) : () => onNavigate?.(action.section)}
              title={action.actionId ? 'Open action form' : `Open ${action.section}`}
              key={action.label}
            >
              {action.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function StatusBadge({ status }) {
  const token = statusToken(status);
  return <span className={`status-badge ${token}`}>{displayFromCode(status || 'unknown')}</span>;
}

function WorkflowMessages({ title, items, level = 'warning' }) {
  if (!items?.length) return null;
  return (
    <div className={`workflow-message ${level}`}>
      <strong>{title}</strong>
      <ul>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function StaffingPreviewDetails({ preview }) {
  if (!preview) {
    return <div className="empty-state">Run preview to see proposed IDs, validation results, and position context.</div>;
  }
  const worker = preview.proposed_worker || {};
  const assignment = preview.proposed_assignment || {};
  const context = preview.position_context || {};
  const position = context.position || {};
  const site = context.site || {};
  const department = context.department || {};
  const jobProfile = context.job_profile || {};
  const affectedEntities = preview.affected_entities || [];

  return (
    <div className="workflow-preview">
      <div className="workflow-status-row">
        <StatusBadge status={preview.can_commit ? 'ready' : preview.status} />
        <span>{preview.can_commit ? 'Preview can be committed.' : 'Preview is blocked.'}</span>
      </div>
      <WorkflowMessages title="Blocking errors" items={preview.blocking_errors || []} level="danger" />
      <WorkflowMessages title="Warnings" items={preview.warnings || []} />
      <div className="preview-grid">
        <div>
          <span>Proposed worker</span>
          <strong>{valueOrDash(worker.worker_id)}</strong>
          <small>{valueOrDash(worker.employee_number)} / {valueOrDash(worker.worker_display_name)}</small>
        </div>
        <div>
          <span>Proposed assignment</span>
          <strong>{valueOrDash(assignment.assignment_id)}</strong>
          <small>{valueOrDash(assignment.effective_start_date)} / {valueOrDash(assignment.fte)} FTE</small>
        </div>
        <div>
          <span>Position</span>
          <strong>{valueOrDash(position.position_id)}</strong>
          <small>{valueOrDash(position.position_title)}</small>
        </div>
        <div>
          <span>Site</span>
          <strong>{valueOrDash(site.site_id || position.site_id)}</strong>
          <small>{valueOrDash(site.site_name || site.city)}</small>
        </div>
        <div>
          <span>Department</span>
          <strong>{valueOrDash(department.department_id || position.department_id)}</strong>
          <small>{valueOrDash(department.department_name || department.cost_center)}</small>
        </div>
        <div>
          <span>Job profile</span>
          <strong>{valueOrDash(jobProfile.job_profile_id || position.job_profile_id)}</strong>
          <small>{valueOrDash(jobProfile.job_title || jobProfile.job_level)}</small>
        </div>
      </div>
      {affectedEntities.length > 0 && (
        <div className="affected-entities" aria-label="Affected entities">
          {affectedEntities.map((entity) => (
            <span key={`${entity.entity_type}-${entity.entity_id}`}>
              {entity.entity_type}: {entity.entity_id}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function StaffingWorkflowPanel({
  readiness,
  state,
  workflowDisabled,
  onClose,
  onFieldChange,
  onPreview,
  onCommit,
}) {
  if (!state.selectedPosition) return null;
  const canCommit = Boolean(state.preview?.can_commit) && !workflowDisabled && !state.isCommitting;
  const position = state.selectedPosition;
  const result = state.result;
  const auditRef = result?.audit_metadata_ref?.entity_id || result?.audit_metadata_path || 'not available';

  return (
    <article className="panel staffing-workflow-panel">
      <PanelTitle title={`Staff position ${position.position_id}`} meta={position.position_title || 'open position'} />
      <div className="workflow-body">
        {workflowDisabled && (
          <div className="empty-state warning-state">Connect to FastAPI real data before previewing or committing staffing changes.</div>
        )}
        {state.error && <div className="empty-state error-state">{state.error}</div>}
        {state.message && <div className="empty-state success-state">{state.message}</div>}
        <div className="workflow-form">
          <label>
            <span>Worker display name</span>
            <input
              type="text"
              value={state.form.worker_display_name}
              onChange={(event) => onFieldChange('worker_display_name', event.target.value)}
              placeholder="Avery Taylor"
            />
          </label>
          <label>
            <span>Employee type</span>
            <select value={state.form.employee_type} onChange={(event) => onFieldChange('employee_type', event.target.value)}>
              <option value="regular_full_time">regular_full_time</option>
              <option value="regular_part_time">regular_part_time</option>
              <option value="contractor">contractor</option>
            </select>
          </label>
          <label>
            <span>Worker type</span>
            <select value={state.form.worker_type} onChange={(event) => onFieldChange('worker_type', event.target.value)}>
              <option value="employee">employee</option>
              <option value="contingent_worker">contingent_worker</option>
            </select>
          </label>
          <label>
            <span>Home country</span>
            <input
              type="text"
              value={state.form.home_country}
              onChange={(event) => onFieldChange('home_country', event.target.value)}
            />
          </label>
          <label>
            <span>Effective date</span>
            <input
              type="date"
              value={state.form.effective_date}
              onChange={(event) => onFieldChange('effective_date', event.target.value)}
            />
          </label>
        </div>
        <div className="workflow-actions">
          <button type="button" onClick={onClose}>Close</button>
          <button type="button" className="primary" disabled={workflowDisabled || state.isPreviewing} onClick={onPreview}>
            {state.isPreviewing ? 'Previewing' : 'Preview'}
          </button>
          <button type="button" disabled={!canCommit} onClick={onCommit}>
            {state.isCommitting ? 'Committing' : 'Commit staffing'}
          </button>
        </div>
        <StaffingPreviewDetails preview={state.preview} />
        {result && (
          <div className={`workflow-result ${result.status === 'completed' ? 'success' : 'warning'}`}>
            <strong>{result.status === 'completed' ? 'Staffing committed' : 'Commit blocked'}</strong>
            <div className="preview-grid compact">
              <div><span>Operation</span><strong>{valueOrDash(result.operation_id)}</strong><small>{result.status}</small></div>
              <div><span>Worker</span><strong>{valueOrDash(result.worker_id)}</strong><small>created worker id</small></div>
              <div><span>Assignment</span><strong>{valueOrDash(result.assignment_id)}</strong><small>created assignment id</small></div>
              <div><span>Audit</span><strong>{valueOrDash(auditRef)}</strong><small>workforce operation metadata</small></div>
              <div><span>Validation</span><strong>{freshnessLabel(readiness.validationFreshness)}</strong><small>{result.validation_status || readiness.validationStatus}</small></div>
              <div><span>Export</span><strong>{freshnessLabel(readiness.exportFreshness)}</strong><small>{readiness.exportBatch || 'none'}</small></div>
            </div>
            <WorkflowMessages title="Commit blocking errors" items={result.blocking_errors || []} level="danger" />
            <WorkflowMessages title="Commit warnings" items={result.warnings || []} />
          </div>
        )}
      </div>
    </article>
  );
}

function WorkerLifecycleActions({ worker, disabled, onOpen }) {
  const active = String(worker.current_status || '').toLowerCase() === 'active';
  const locked = disabled || !active;
  const lockedTitle = disabled
    ? 'Connect to FastAPI real data before running lifecycle workflows.'
    : 'Only active workers can be transferred or terminated.';
  return (
    <div className="lifecycle-row-actions">
      <button
        type="button"
        disabled={locked}
        title={locked ? lockedTitle : 'Preview and commit a worker transfer'}
        onClick={() => onOpen('transfer', worker)}
      >
        Transfer
      </button>
      <button
        type="button"
        className="danger-action"
        disabled={locked}
        title={locked ? lockedTitle : 'Preview and commit a worker termination'}
        onClick={() => onOpen('termination', worker)}
      >
        Terminate
      </button>
    </div>
  );
}

function LifecyclePreviewDetails({ state }) {
  const preview = state.preview;
  if (!preview) {
    return <div className="empty-state">Run preview to see validation, affected entities, and proposed source-table changes.</div>;
  }
  const transfer = state.mode === 'transfer';
  const proposedAssignment = preview.proposed_assignment || {};
  const proposedPosition = preview.proposed_position || {};
  const proposedEvent = transfer ? preview.proposed_transfer_event || {} : preview.proposed_termination_event || {};
  const proposedWorker = preview.proposed_worker || {};
  const eventLabel = transfer ? 'Transfer event' : 'Termination event';
  const eventId = transfer ? proposedEvent.transfer_event_id : proposedEvent.termination_event_id;

  return (
    <div className="workflow-preview">
      <div className="workflow-status-row">
        <StatusBadge status={preview.can_commit ? 'ready' : preview.status} />
        <span>{preview.can_commit ? 'Preview can be committed.' : 'Preview is blocked.'}</span>
      </div>
      <WorkflowMessages title="Blocking errors" items={preview.blocking_errors || []} level="danger" />
      <WorkflowMessages title="Warnings" items={preview.warnings || []} />
      <div className="preview-grid">
        <div>
          <span>Worker</span>
          <strong>{valueOrDash(state.selectedWorker?.worker_id)}</strong>
          <small>{valueOrDash(proposedWorker.worker_display_name || workerName(state.selectedWorker))}</small>
        </div>
        <div>
          <span>Assignment</span>
          <strong>{valueOrDash(proposedAssignment.assignment_id)}</strong>
          <small>{valueOrDash(proposedAssignment.effective_start_date || proposedAssignment.effective_end_date)}</small>
        </div>
        <div>
          <span>Position</span>
          <strong>{valueOrDash(proposedPosition.position_id)}</strong>
          <small>{valueOrDash(proposedPosition.position_status || proposedPosition.position_title)}</small>
        </div>
        <div>
          <span>{eventLabel}</span>
          <strong>{valueOrDash(eventId)}</strong>
          <small>{valueOrDash(proposedEvent.reason || proposedEvent.termination_reason)}</small>
        </div>
        {transfer ? (
          <>
            <div>
              <span>Target department</span>
              <strong>{valueOrDash(proposedEvent.to_department_id)}</strong>
              <small>from {valueOrDash(proposedEvent.from_department_id)}</small>
            </div>
            <div>
              <span>Target site</span>
              <strong>{valueOrDash(proposedEvent.to_site_id)}</strong>
              <small>from {valueOrDash(proposedEvent.from_site_id)}</small>
            </div>
          </>
        ) : (
          <>
            <div>
              <span>Last day worked</span>
              <strong>{valueOrDash(proposedEvent.last_day_worked)}</strong>
              <small>{displayFromCode(proposedEvent.termination_type)}</small>
            </div>
            <div>
              <span>Rehire eligible</span>
              <strong>{displayFromCode(proposedEvent.eligible_for_rehire)}</strong>
              <small>worker status becomes terminated</small>
            </div>
          </>
        )}
      </div>
      {(preview.affected_entities || []).length > 0 && (
        <div className="affected-entities" aria-label="Affected entities">
          {preview.affected_entities.map((entity) => (
            <span key={`${entity.entity_type}-${entity.entity_id}`}>
              {entity.entity_type}: {entity.entity_id}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function WorkerLifecyclePanel({
  data,
  readiness,
  state,
  workflowDisabled,
  onClose,
  onFieldChange,
  onPreview,
  onCommit,
}) {
  if (!state.selectedWorker) return null;
  const transfer = state.mode === 'transfer';
  const departments = data.workforceLookups?.departments?.length ? data.workforceLookups.departments : rowsOf(data.departments);
  const openPositions = data.workforceLookups?.open_positions || rowsOf(data.workforceOpenPositions).map((row) => row.position || row);
  const targetPositions = openPositions.filter((position) => (
    !state.form.target_department_id || position.department_id === state.form.target_department_id
  ));
  const context = state.context || {};
  const worker = context.worker || state.selectedWorker;
  const assignment = context.current_assignment || {};
  const position = context.position || {};
  const department = context.department || {};
  const site = context.site || {};
  const canCommit = Boolean(state.preview?.can_commit) && !workflowDisabled && !state.isCommitting;
  const result = state.result;
  const auditRef = result?.audit_metadata_ref?.entity_id || result?.audit_metadata_path || 'not available';
  const title = transfer ? `Transfer ${workerName(worker)}` : `Terminate ${workerName(worker)}`;

  return (
    <article className="panel staffing-workflow-panel lifecycle-workflow-panel">
      <PanelTitle title={title} meta={state.selectedWorker.worker_id || 'selected worker'} />
      <div className="workflow-body">
        {workflowDisabled && (
          <div className="empty-state warning-state">Connect to FastAPI real data before previewing or committing lifecycle changes.</div>
        )}
        {state.isLoadingContext && <div className="empty-state">Loading current assignment context.</div>}
        {state.error && <div className="empty-state error-state">{state.error}</div>}
        {state.message && <div className="empty-state success-state">{state.message}</div>}
        <div className="preview-grid compact lifecycle-context-grid">
          <div><span>Worker</span><strong>{valueOrDash(worker.worker_id)}</strong><small>{workerName(worker)}</small></div>
          <div><span>Current department</span><strong>{valueOrDash(department.department_name || assignment.department_id)}</strong><small>{valueOrDash(department.department_id)}</small></div>
          <div><span>Current position</span><strong>{valueOrDash(position.position_id || assignment.position_id)}</strong><small>{valueOrDash(position.position_title)}</small></div>
          <div><span>Site</span><strong>{valueOrDash(site.site_name || assignment.site_id)}</strong><small>{valueOrDash(site.site_id)}</small></div>
        </div>

        {transfer ? (
          <div className="workflow-form">
            <label>
              <span>Target department</span>
              <select
                value={state.form.target_department_id}
                onChange={(event) => onFieldChange('target_department_id', event.target.value)}
              >
                <option value="">Select a department</option>
                {departments.map((row) => (
                  <option value={row.department_id} key={row.department_id}>
                    {row.department_name || row.department_id}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Target open position</span>
              <select
                value={state.form.target_position_id}
                disabled={state.form.create_position}
                onChange={(event) => onFieldChange('target_position_id', event.target.value)}
              >
                <option value="">Create a new transfer position</option>
                {targetPositions.map((row) => (
                  <option value={row.position_id} key={row.position_id}>
                    {row.position_title || row.position_id}
                  </option>
                ))}
              </select>
            </label>
            <label className="checkbox-field">
              <input
                type="checkbox"
                checked={state.form.create_position}
                onChange={(event) => onFieldChange('create_position', event.target.checked)}
              />
              <span>Create transfer position if no open target is selected</span>
            </label>
            <label>
              <span>Effective date</span>
              <input type="date" value={state.form.effective_date} onChange={(event) => onFieldChange('effective_date', event.target.value)} />
            </label>
            <label className="wide">
              <span>Transfer reason</span>
              <input type="text" value={state.form.transfer_reason} onChange={(event) => onFieldChange('transfer_reason', event.target.value)} />
            </label>
          </div>
        ) : (
          <div className="workflow-form">
            <label>
              <span>Effective date</span>
              <input type="date" value={state.form.effective_date} onChange={(event) => onFieldChange('effective_date', event.target.value)} />
            </label>
            <label>
              <span>Last day worked</span>
              <input type="date" value={state.form.last_day_worked} onChange={(event) => onFieldChange('last_day_worked', event.target.value)} />
            </label>
            <label>
              <span>Termination type</span>
              <select value={state.form.termination_type} onChange={(event) => onFieldChange('termination_type', event.target.value)}>
                <option value="voluntary">voluntary</option>
                <option value="involuntary">involuntary</option>
              </select>
            </label>
            <label>
              <span>Termination reason</span>
              <select value={state.form.termination_reason} onChange={(event) => onFieldChange('termination_reason', event.target.value)}>
                <option value="career_growth">career_growth</option>
                <option value="attendance">attendance</option>
                <option value="relocation">relocation</option>
                <option value="performance">performance</option>
                <option value="retirement">retirement</option>
              </select>
            </label>
            <label className="checkbox-field">
              <input
                type="checkbox"
                checked={state.form.eligible_for_rehire}
                onChange={(event) => onFieldChange('eligible_for_rehire', event.target.checked)}
              />
              <span>Eligible for rehire</span>
            </label>
          </div>
        )}

        <div className="workflow-actions">
          <button type="button" onClick={onClose}>Close</button>
          <button type="button" className="primary" disabled={workflowDisabled || state.isLoadingContext || state.isPreviewing} onClick={onPreview}>
            {state.isPreviewing ? 'Previewing' : 'Preview'}
          </button>
          <button type="button" disabled={!canCommit} onClick={onCommit}>
            {state.isCommitting ? 'Committing' : `Commit ${transfer ? 'transfer' : 'termination'}`}
          </button>
        </div>

        <LifecyclePreviewDetails state={state} />
        {result && (
          <div className={`workflow-result ${result.status === 'completed' ? 'success' : 'warning'}`}>
            <strong>{result.status === 'completed' ? 'Lifecycle workflow committed' : 'Commit blocked'}</strong>
            <div className="preview-grid compact">
              <div><span>Operation</span><strong>{valueOrDash(result.operation_id)}</strong><small>{result.status}</small></div>
              <div><span>Type</span><strong>{valueOrDash(result.operation_type)}</strong><small>shared workflow</small></div>
              <div><span>Audit</span><strong>{valueOrDash(auditRef)}</strong><small>workforce operation metadata</small></div>
              <div><span>Validation</span><strong>{result.validation_status || 'not_run'}</strong><small>{freshnessLabel(readiness.validationFreshness)}</small></div>
            </div>
            <WorkflowMessages title="Commit blocking errors" items={result.blocking_errors || []} level="danger" />
            <WorkflowMessages title="Commit warnings" items={result.warnings || []} />
          </div>
        )}
      </div>
    </article>
  );
}

function Positions({ data, readiness, workflow, onOpenAction }) {
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [departmentFilter, setDepartmentFilter] = useState('All');
  const positions = rowsOf(data.positions);
  const openPositionRows = rowsOf(data.workforceOpenPositions);
  const positionsFallback = fallbackFor(data, 'positions');
  const openContextFallback = fallbackFor(data, 'workforceOpenPositions');
  const positionContextState = usePositionContextMap(positions, readiness, positionsFallback);
  const openDetailsById = openPositionRows.reduce((acc, item) => {
    const positionId = item?.position?.position_id;
    if (positionId) acc[positionId] = item;
    return acc;
  }, {});
  const contextById = { ...openDetailsById, ...positionContextState.contexts };
  const openCount = positions.filter(isOpenPosition).length;
  const filledCount = positions.filter((position) => String(position.position_status || '').toLowerCase() === 'filled').length;
  const otherCount = Math.max(0, positions.length - openCount - filledCount);
  const workflowDisabled = readiness.isOffline || readiness.isLoading || positionsFallback;
  const departmentOptions = uniqueOptions(positions.map((position) => {
    const context = contextById[position.position_id] || {};
    return context.department?.department_name || position.department_id;
  }));
  const statusOptions = uniqueOptions(positions.map((position) => position.position_status));
  const filteredPositions = positions.filter((position) => {
    const context = contextById[position.position_id] || {};
    const department = context.department || {};
    const site = context.site || {};
    const jobProfile = context.job_profile || {};
    const currentWorker = context.current_worker || {};
    const departmentLabel = department.department_name || position.department_id || '';
    if (statusFilter !== 'All' && position.position_status !== statusFilter) return false;
    if (departmentFilter !== 'All' && departmentFilter !== departmentLabel) return false;
    return textMatchesQuery([
      position.position_id,
      position.position_code,
      position.position_title,
      position.position_status,
      departmentLabel,
      site.site_name,
      site.city,
      jobProfile.job_title,
      jobProfile.job_level,
      currentWorker.worker_display_name,
    ], query);
  });

  return (
    <section className="workforce-page">
      <div className="page-count-line">
        {formatNumber(filteredPositions.length)} of {formatNumber(data.positions?.count ?? positions.length)} positions
        {positionContextState.isLoading && <span>Loading job profile context</span>}
        {positionContextState.errorCount > 0 && <span>{formatNumber(positionContextState.errorCount)} context request(s) unavailable</span>}
      </div>
      <section className="workforce-summary-grid">
        <WorkforceStatCard icon="positions" label="Open Positions" value={formatNumber(openCount)} note="Available for guarded staffing" />
        <WorkforceStatCard icon="workers" label="Filled Positions" value={formatNumber(filledCount)} note="Current source status" tone="green" />
        <WorkforceStatCard icon="forecast" label="Other Status" value={formatNumber(otherCount)} note="Frozen, closed, or pending" tone="slate" />
      </section>
      <WorkforceToolbar searchValue={query} onSearchChange={setQuery} searchPlaceholder="Search positions...">
        <select className="hris-filter-select" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} aria-label="Filter positions by status">
          <option value="All">All statuses</option>
          {statusOptions.map((status) => <option value={status} key={status}>{compactStatus(status)}</option>)}
        </select>
        <select className="hris-filter-select" value={departmentFilter} onChange={(event) => setDepartmentFilter(event.target.value)} aria-label="Filter positions by department">
          <option value="All">All departments</option>
          {departmentOptions.map((department) => <option value={department} key={department}>{department}</option>)}
        </select>
      </WorkforceToolbar>

      {data.__errors?.workforceOpenPositions && !openContextFallback && (
        <div className="empty-state warning-state">Open-position context failed to load: {data.__errors.workforceOpenPositions}</div>
      )}

      {readiness.isLoading || data.__errors?.positions || positionsFallback || !positions.length ? (
        <DataTable
          rows={positions}
          columns={tableColumns.positions}
          label="Positions"
          isLoading={readiness.isLoading}
          isFallback={positionsFallback}
          error={data.__errors?.positions}
        />
      ) : (
        <div className="table-wrap hris-table-wrap">
          <table className="hris-data-table positions-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Title</th>
                <th>Department</th>
                <th>Level</th>
                <th>Status</th>
                <th>Filled By</th>
                <th>Salary Range</th>
                <th>Open Date</th>
                <th aria-label="Actions" />
              </tr>
            </thead>
            <tbody>
              {filteredPositions.map((position, index) => {
                const open = isOpenPosition(position);
                const context = contextById[position.position_id] || {};
                const contextPosition = context.position || position;
                const department = context.department || {};
                const jobProfile = context.job_profile || {};
                const currentWorker = context.current_worker || {};
                return (
                  <tr key={position.position_id || index}>
                    <td>{valueOrDash(position.position_id)}</td>
                    <td>
                      <strong>{valueOrDash(contextPosition.position_title || position.position_title)}</strong>
                      <small className="table-note">{valueOrDash(contextPosition.position_code || position.position_code || contextPosition.job_profile_id || position.job_profile_id)}</small>
                    </td>
                    <td>{valueOrDash(department.department_name || contextPosition.department_id || position.department_id)}</td>
                    <td><span className="level-pill">{valueOrDash(jobProfile.job_level || jobProfile.pay_type || 'N/A')}</span></td>
                    <td><StatusBadge status={contextPosition.position_status || position.position_status} /></td>
                    <td>{valueOrDash(currentWorker.worker_display_name || (open ? '' : 'Context pending'))}</td>
                    <td>{formatRateRange(jobProfile)}</td>
                    <td>{valueOrDash(contextPosition.opened_date || position.opened_date)}</td>
                    <td className="action-cell">
                      {open ? (
                        <button
                          type="button"
                          disabled={workflowDisabled}
                          onClick={() => workflow.onOpen(position)}
                        >
                          Staff position
                        </button>
                      ) : (
                        <VisualRowAction
                          label="View position action"
                          onClick={() => onOpenAction?.('positions.rowAction', {
                            defaultValues: {
                              position_id: position.position_id,
                              position_status: position.position_status,
                              department_id: position.department_id,
                            },
                          })}
                        />
                      )}
                      {context?.warnings?.length ? <small className="table-note">{context.warnings.join(' ')}</small> : null}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {!filteredPositions.length && <div className="empty-state">No positions match the current filters.</div>}
        </div>
      )}

      {openContextFallback && (
        <div className="empty-state warning-state">Offline preview: open-position workflow context is not real operational data.</div>
      )}

      <StaffingWorkflowPanel
        readiness={readiness}
        state={workflow.state}
        workflowDisabled={workflowDisabled}
        onClose={workflow.onClose}
        onFieldChange={workflow.onFieldChange}
        onPreview={workflow.onPreview}
        onCommit={workflow.onCommit}
      />
    </section>
  );
}

function WarningChips({ readiness }) {
  if (readiness.isLoading) {
    return <span className="readiness-chip loading">Loading readiness</span>;
  }
  if (!readiness.warnings.length) {
    return <span className="readiness-chip ready">No active warnings</span>;
  }
  return readiness.warnings.slice(0, 5).map((warning) => (
    <span className={`readiness-chip ${warning.level}`} key={`${warning.label}-${warning.detail}`}>
      {warning.label}
    </span>
  ));
}

function StatusBanner({ readiness, actionState }) {
  return (
    <section className={`status-banner readiness-banner ${readiness.level}`}>
      <div className="readiness-message">
        <strong>{readiness.summary}</strong>
        <span>{actionState || readiness.detail}</span>
      </div>
      <div className="readiness-facts" aria-label="Operational readiness facts">
        <div>
          <span>API</span>
          <strong>{readiness.connectionLabel}</strong>
          <small>{readiness.apiBaseUrl}</small>
        </div>
        <div>
          <span>Storage</span>
          <strong>{readiness.storageBackend}</strong>
          <small>default source mode</small>
        </div>
        <div>
          <span>Generation</span>
          <strong>{formatTimestamp(readiness.generationAt)}</strong>
          <small>latest source write</small>
        </div>
        <div>
          <span>Validation</span>
          <strong>{readiness.validationStatus}</strong>
          <small>{freshnessLabel(readiness.validationFreshness)}</small>
        </div>
        <div>
          <span>Export</span>
          <strong>{readiness.exportBatch}</strong>
          <small>{freshnessLabel(readiness.exportFreshness)}</small>
        </div>
      </div>
      <div className="readiness-chips" aria-label="Active readiness warnings">
        <WarningChips readiness={readiness} />
      </div>
      <div className="deployment-disabled-note">
        <StatusBadge status="launch pending" />
        <span>HR production launch remains disabled until hosting, DNS, TLS, health checks, and Product/Security/Ops approval are complete.</span>
      </div>
    </section>
  );
}

function OperationConsole({ data, readiness, actionState, onAction, onContinuousStart, onContinuousStop }) {
  const [cycles, setCycles] = useState(1);
  const [intervalSeconds, setIntervalSeconds] = useState(5);
  const latestValidation = data.validationLatest || {};
  const latestExport = data.exportLatest || {};
  const continuous = data.continuous || {};
  const logRows = (data.continuousLogs?.lines || []).slice(-10).map((line, index) => ({ line: index + 1, message: line }));
  const runRows = (data.runs?.runs || []).slice(0, 8);
  const actionsDisabled = readiness.isOffline || readiness.isLoading;

  return (
    <section className="section-stack">
      <details className="panel wide admin-controls-panel">
        <summary>
          <span>Operational Controls</span>
          <small>{actionState || data.generation?.status || 'idle'}</small>
        </summary>
        <div className="admin-controls-body">
          <p className="section-note admin-controls-note">
            Guarded mutation controls write to local source data and remain explicit for review.
            {actionsDisabled ? ' Connect to the FastAPI API before running admin actions.' : ''}
          </p>
          <div className="control-row">
            <button type="button" className="primary" disabled={actionsDisabled} onClick={() => onAction('seed')}>Generate seed</button>
            <button type="button" disabled={actionsDisabled} onClick={() => onAction('incremental')}>Run incremental</button>
            <button type="button" disabled={actionsDisabled} onClick={() => onAction('validate')}>Run validation</button>
            <button type="button" disabled={actionsDisabled} onClick={() => onAction('export')}>Export batch</button>
          </div>
          <div className="control-form">
            <label>
              <span>Cycles</span>
              <input type="number" min="1" max="100" value={cycles} onChange={(event) => setCycles(Number(event.target.value))} />
            </label>
            <label>
              <span>Interval seconds</span>
              <input type="number" min="5" value={intervalSeconds} onChange={(event) => setIntervalSeconds(Number(event.target.value))} />
            </label>
            <button type="button" disabled={actionsDisabled} onClick={() => onContinuousStart({ cycles, intervalSeconds })}>Start continuous</button>
            <button type="button" disabled={actionsDisabled} onClick={onContinuousStop}>Stop continuous</button>
          </div>
          <div className="metric-strip">
            <div><span>Continuous</span><strong>{continuous.status || 'stopped'}</strong></div>
            <div><span>Cycles</span><strong>{formatNumber(continuous.cycles_completed || 0)}</strong></div>
            <div><span>Validation</span><strong>{latestValidation.validation_status || 'not_run'}</strong></div>
            <div><span>Latest export</span><strong>{latestExport.extraction_batch_id || 'none'}</strong></div>
          </div>
        </div>
      </details>

      <section className="section-grid">
        <article className="panel">
          <PanelTitle title="Run History" meta={`${formatNumber(runRows.length)} latest`} />
          <DataTable
            rows={runRows}
            columns={['run_id', 'run_type', 'mode', 'status', 'generated_at', 'row_count']}
            label="run history"
            isLoading={readiness.isLoading}
            isFallback={fallbackFor(data, 'runs')}
            error={data.__errors?.runs}
          />
        </article>
        <article className="panel">
          <PanelTitle title="Generation Logs" meta={data.continuousLogs?.status || 'no_data'} />
          <DataTable
            rows={logRows}
            columns={['line', 'message']}
            label="generation logs"
            isLoading={readiness.isLoading}
            isFallback={fallbackFor(data, 'continuousLogs')}
            error={data.__errors?.continuousLogs}
          />
        </article>
      </section>
    </section>
  );
}

function ReadinessOverview({ readiness }) {
  const cards = [
    ['API', readiness.connectionLabel, readiness.apiBaseUrl],
    ['Generation', formatTimestamp(readiness.generationAt), 'latest source write'],
    ['Validation', readiness.validationStatus, `${freshnessLabel(readiness.validationFreshness)} · ${formatTimestamp(readiness.validationAt)}`],
    ['Export', readiness.exportBatch, `${freshnessLabel(readiness.exportFreshness)} · ${formatTimestamp(readiness.exportAt)}`],
    ['Warnings', formatNumber(readiness.warningCount), readiness.warningCount ? 'review active chips' : 'no active warnings'],
  ];
  return (
    <section className="readiness-overview" aria-label="Operational readiness overview">
      {cards.map(([label, value, note]) => (
        <article className={`readiness-card ${readiness.level}`} key={label}>
          <span>{label}</span>
          <strong>{value}</strong>
          <small>{note}</small>
        </article>
      ))}
    </section>
  );
}

function numberValue(value) {
  const number = Number(value);
  return Number.isFinite(number) ? number : 0;
}

function displayFromCode(value) {
  const text = String(value || 'unknown').replaceAll('_', ' ');
  return text.replace(/\b\w/g, (character) => character.toUpperCase());
}

function statusToken(value) {
  return String(value || 'unknown').toLowerCase().replace(/[^a-z0-9]+/g, '-');
}

function compactDate(value) {
  const parsed = timestampMs(value);
  if (!parsed) return 'Not scheduled';
  return new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' }).format(new Date(parsed));
}

function workerName(worker) {
  return worker?.worker_display_name || [worker?.first_name, worker?.last_name].filter(Boolean).join(' ') || worker?.worker_id || 'Unknown worker';
}

function sumField(rows, field) {
  return rows.reduce((total, row) => total + numberValue(row[field]), 0);
}

function workersById(workers) {
  return new Map(workers.map((worker) => [worker.worker_id, worker]));
}

function fullDate(value) {
  const parsed = timestampMs(value);
  if (!parsed) return '-';
  return new Intl.DateTimeFormat('en-US', { year: 'numeric', month: 'short', day: '2-digit' }).format(new Date(parsed));
}

function monthLabel(value) {
  const parsed = timestampMs(value);
  if (!parsed) return 'Undated';
  return new Intl.DateTimeFormat('en-US', { month: 'short', year: 'numeric' }).format(new Date(parsed));
}

function monthKey(value) {
  const parsed = timestampMs(value);
  if (!parsed) return 'undated';
  return new Date(parsed).toISOString().slice(0, 7);
}

function addDaysLabel(value, days) {
  const parsed = timestampMs(value);
  if (!parsed) return 'Not scheduled';
  const date = new Date(parsed);
  date.setDate(date.getDate() + days);
  return new Intl.DateTimeFormat('en-US', { month: 'short', day: '2-digit', year: 'numeric' }).format(date);
}

function dayCountFromHours(hours) {
  const days = numberValue(hours) / 8;
  if (!days) return '0d';
  return `${Number.isInteger(days) ? days : days.toFixed(1)}d`;
}

function percentNumber(value, total) {
  if (!total) return 0;
  return Math.max(0, Math.min(100, (numberValue(value) / total) * 100));
}

function averageValue(rows, field) {
  if (!rows.length) return 0;
  return rows.reduce((total, row) => total + numberValue(row[field]), 0) / rows.length;
}

function latestByDate(rows, field) {
  return [...rows].sort((a, b) => (timestampMs(b[field]) || 0) - (timestampMs(a[field]) || 0))[0] || null;
}

function ProgressBar({ value, max = 100, label }) {
  const percentage = percentNumber(value, max);
  return (
    <div className="progress-meter" aria-label={label || `${Math.round(percentage)} percent`}>
      <span style={{ width: `${Math.max(4, percentage)}%` }} />
      <strong>{Math.round(percentage)}%</strong>
    </div>
  );
}

function buildPayrollTrend(planActualRows, payrollCost) {
  const grouped = new Map();
  planActualRows.forEach((row) => {
    const key = row.planning_period_id || row.period_id || row.generated_at || 'Current';
    const current = grouped.get(key) || { key, plan: 0, actual: 0 };
    current.plan += numberValue(row.planned_labor_cost || row.planned_payroll_cost || row.planned_cost);
    current.actual += numberValue(row.actual_labor_cost || row.actual_payroll_cost || row.actual_cost);
    grouped.set(key, current);
  });

  const sourceSeries = Array.from(grouped.values())
    .filter((row) => row.plan || row.actual)
    .sort((a, b) => String(a.key).localeCompare(String(b.key)))
    .slice(-6)
    .map((row) => ({
      label: String(row.key).replace('PER-', ''),
      plan: row.plan,
      actual: row.actual,
    }));

  if (sourceSeries.length) {
    return {
      series: sourceSeries,
      note: 'Source: Adaptive-like plan/actual bridge.',
    };
  }

  const base = payrollCost || 1;
  const monthLabels = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'];
  return {
    series: monthLabels.map((label, index) => ({
      label,
      plan: base * (0.9 + index * 0.018),
      actual: base * (0.88 + index * 0.022),
    })),
    note: 'Derived from current payroll summary until monthly trend data is loaded.',
  };
}

function chartPoints(series, key, maxValue) {
  const width = 600;
  const height = 220;
  const paddingX = 30;
  const paddingY = 28;
  const innerWidth = width - paddingX * 2;
  const innerHeight = height - paddingY * 2;
  const divisor = Math.max(series.length - 1, 1);
  return series.map((row, index) => {
    const x = paddingX + (index / divisor) * innerWidth;
    const y = height - paddingY - (numberValue(row[key]) / maxValue) * innerHeight;
    return { x, y };
  });
}

function pointsAttribute(points) {
  return points.map((point) => `${point.x.toFixed(1)},${point.y.toFixed(1)}`).join(' ');
}

function buildWorkforceTypeSegments(workers, activeWorkerCount) {
  const palette = ['#2563eb', '#14b8a6', '#f59e0b', '#7c3aed'];
  const counts = new Map();
  workers.forEach((worker) => {
    if (String(worker.current_status || '').toLowerCase() && String(worker.current_status || '').toLowerCase() !== 'active') {
      return;
    }
    const label = displayFromCode(worker.employee_type || worker.worker_type || 'Unknown');
    counts.set(label, (counts.get(label) || 0) + 1);
  });

  const segments = Array.from(counts.entries()).map(([label, value], index) => ({
    label,
    value,
    color: palette[index % palette.length],
  }));

  if (segments.length) return segments;

  return [{
    label: 'Active workforce',
    value: activeWorkerCount,
    color: palette[0],
  }];
}

function donutGradient(segments) {
  const total = segments.reduce((sum, segment) => sum + segment.value, 0);
  if (!total) return '#e7edf5';
  let cursor = 0;
  return `conic-gradient(${segments.map((segment) => {
    const start = cursor;
    const end = cursor + (segment.value / total) * 360;
    cursor = end;
    return `${segment.color} ${start}deg ${end}deg`;
  }).join(', ')})`;
}

function buildDepartmentHeadcount(payrollRows, departments, positions) {
  const departmentNames = new Map(departments.map((row) => [row.department_id, row.department_name || row.department_id]));
  const payrollCounts = new Map();

  payrollRows.forEach((row) => {
    const departmentId = row.department_id || 'unknown';
    const existing = payrollCounts.get(departmentId) || new Set();
    existing.add(row.worker_id || row.pay_statement_id);
    payrollCounts.set(departmentId, existing);
  });

  const rows = Array.from(payrollCounts.entries()).map(([departmentId, workerIds]) => ({
    label: departmentNames.get(departmentId) || departmentId,
    value: workerIds.size,
  }));

  if (rows.length) {
    return rows.sort((a, b) => b.value - a.value).slice(0, 5);
  }

  const positionCounts = new Map();
  positions.forEach((row) => {
    const departmentId = row.department_id || 'unknown';
    positionCounts.set(departmentId, (positionCounts.get(departmentId) || 0) + 1);
  });

  return Array.from(positionCounts.entries())
    .map(([departmentId, value]) => ({ label: departmentNames.get(departmentId) || departmentId, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 5);
}

function openPositionRows(workforceOpenPositions, positions) {
  const rows = rowsOf(workforceOpenPositions);
  if (rows.length) return rows;
  return positions
    .filter((position) => isOpenPosition(position))
    .map((position) => ({ position, department: null, site: null, job_profile: null, staffing_eligible: true }));
}

function DashboardKpiCard({ icon, label, value, note, tone = 'blue' }) {
  return (
    <article className={`dashboard-kpi-card ${tone}`}>
      <div className="dashboard-kpi-topline">
        <span>{label}</span>
        <span className="dashboard-kpi-icon"><NavIcon name={icon} /></span>
      </div>
      <strong>{value}</strong>
      <small>{note}</small>
    </article>
  );
}

function PayrollPlanChart({ planActualRows, payrollCost }) {
  const { series, note } = buildPayrollTrend(planActualRows, payrollCost);
  const maxValue = Math.max(1, ...series.flatMap((row) => [numberValue(row.plan), numberValue(row.actual)]));
  const planPoints = chartPoints(series, 'plan', maxValue);
  const actualPoints = chartPoints(series, 'actual', maxValue);
  const actualLine = pointsAttribute(actualPoints);
  const planLine = pointsAttribute(planPoints);
  const areaPoints = `${actualLine} ${actualPoints.at(-1)?.x.toFixed(1) || 570},192 30,192`;
  const latest = series.at(-1) || {};

  return (
    <article className="panel dashboard-chart-panel dashboard-payroll-panel">
      <div className="dashboard-panel-heading">
        <div>
          <h2>Payroll - Plan vs Actual</h2>
          <span>{note}</span>
        </div>
        <strong>{formatMoney(latest.actual || payrollCost)}</strong>
      </div>
      <svg className="payroll-chart" viewBox="0 0 600 220" role="img" aria-label="Payroll plan versus actual chart">
        {[44, 81, 118, 155, 192].map((y) => (
          <line key={y} x1="30" x2="570" y1={y} y2={y} />
        ))}
        <polygon points={areaPoints} className="chart-area" />
        <polyline points={planLine} className="chart-line plan" />
        <polyline points={actualLine} className="chart-line actual" />
        {series.map((row, index) => {
          const point = actualPoints[index];
          return (
            <g key={row.label}>
              <circle cx={point.x} cy={point.y} r="4" />
              <text x={point.x} y="212">{row.label}</text>
            </g>
          );
        })}
      </svg>
      <div className="dashboard-chart-legend">
        <span><i className="legend-dot actual" /> Actual</span>
        <span><i className="legend-dot plan" /> Plan</span>
      </div>
    </article>
  );
}

function WorkforceTypeCard({ segments }) {
  const total = segments.reduce((sum, segment) => sum + segment.value, 0);
  return (
    <article className="panel dashboard-chart-panel">
      <div className="dashboard-panel-heading">
        <div>
          <h2>Workforce Type</h2>
          <span>Derived from connected worker records.</span>
        </div>
      </div>
      <div className="donut-layout">
        <div className="donut-ring" style={{ background: donutGradient(segments) }}>
          <strong>{formatNumber(total)}</strong>
          <span>workers</span>
        </div>
        <div className="donut-legend">
          {segments.map((segment) => (
            <div key={segment.label}>
              <i style={{ background: segment.color }} />
              <span>{segment.label}</span>
              <strong>{formatNumber(segment.value)}</strong>
            </div>
          ))}
        </div>
      </div>
    </article>
  );
}

function DepartmentHeadcountCard({ rows }) {
  const maxValue = Math.max(1, ...rows.map((row) => row.value));
  return (
    <article className="panel dashboard-list-panel">
      <div className="dashboard-panel-heading">
        <div>
          <h2>Headcount by Department</h2>
          <span>Payroll-derived workforce distribution.</span>
        </div>
      </div>
      <div className="department-bars">
        {rows.length ? rows.map((row) => (
          <div className="department-bar-row" key={row.label}>
            <div>
              <span>{row.label}</span>
              <strong>{formatNumber(row.value)}</strong>
            </div>
            <div className="department-track">
              <span style={{ width: `${Math.max(8, (row.value / maxValue) * 100)}%` }} />
            </div>
          </div>
        )) : <div className="empty-state">No department distribution is available.</div>}
      </div>
    </article>
  );
}

function RecentPtoCard({ absenceRows, workersById }) {
  const rows = [...absenceRows]
    .sort((a, b) => (timestampMs(b.request_date) || 0) - (timestampMs(a.request_date) || 0))
    .slice(0, 4);
  return (
    <article className="panel dashboard-list-panel">
      <div className="dashboard-panel-heading">
        <div>
          <h2>Recent PTO Requests</h2>
          <span>From ADP-like absence requests.</span>
        </div>
      </div>
      <div className="dashboard-record-list">
        {rows.length ? rows.map((row) => {
          const worker = workersById.get(row.worker_id);
          return (
            <div className="dashboard-record-row" key={row.absence_request_id || row.worker_id}>
              <span className="mini-avatar">{initials(workerName(worker))}</span>
              <div>
                <strong>{workerName(worker)}</strong>
                <span>{displayFromCode(row.absence_type)} - {formatNumber(row.hours_requested || 0)} hours - {compactDate(row.request_date)}</span>
              </div>
              <span className={`status-pill ${statusToken(row.approval_status)}`}>{row.approval_status || 'unknown'}</span>
            </div>
          );
        }) : <div className="empty-state">No PTO or absence requests are available.</div>}
      </div>
    </article>
  );
}

function OpenPositionsCard({ rows }) {
  return (
    <article className="panel dashboard-list-panel">
      <div className="dashboard-panel-heading">
        <div>
          <h2>Open Requisitions</h2>
          <span>Open positions eligible for staffing review.</span>
        </div>
      </div>
      <div className="dashboard-record-list">
        {rows.slice(0, 4).map((row) => {
          const position = row.position || row;
          const department = row.department || {};
          const site = row.site || {};
          return (
            <div className="dashboard-record-row open-position-row" key={position.position_id}>
              <div>
                <strong>{position.position_title || position.position_id}</strong>
                <span>{department.department_name || position.department_id || 'Department pending'} - {site.site_name || position.site_id || 'Site pending'}</span>
              </div>
              <span className={`status-pill ${row.staffing_eligible ? 'approved' : 'pending'}`}>
                {row.staffing_eligible ? 'Open' : 'Review'}
              </span>
            </div>
          );
        })}
        {!rows.length && <div className="empty-state">No open positions are available.</div>}
      </div>
    </article>
  );
}

function Dashboard({ data, readiness }) {
  const dashboard = data.dashboard || {};
  const workers = rowsOf(data.workers);
  const departments = rowsOf(data.departments);
  const positions = rowsOf(data.positions);
  const payrollRows = rowsOf(data.payroll);
  const absenceRows = rowsOf(data.absence);
  const planActualRows = rowsOf(data.planActual);
  const activeWorkerCount = numberValue(dashboard.active_workers) || workers.filter((worker) => String(worker.current_status || '').toLowerCase() === 'active').length;
  const payrollCost = numberValue(dashboard.payroll_cost) || sumField(payrollRows, 'gross_pay');
  const openPositions = openPositionRows(data.workforceOpenPositions, positions);
  const openPositionCount = numberValue(dashboard.open_positions) || numberValue(data.workforceOpenPositions?.count) || openPositions.length;
  const absenceCount = numberValue(data.absence?.count) || absenceRows.length;
  const warningEquivalent = readiness.warningCount || numberValue(dashboard.validation_error_count);
  const ptoKpiLabel = absenceCount ? 'PTO Requests' : 'Readiness Warnings';
  const ptoKpiValue = absenceCount || warningEquivalent;
  const workersById = new Map(workers.map((worker) => [worker.worker_id, worker]));
  const workforceTypeSegments = buildWorkforceTypeSegments(workers, activeWorkerCount);
  const departmentHeadcount = buildDepartmentHeadcount(payrollRows, departments, positions);
  const fallbackKeys = ['dashboard', 'workers', 'positions', 'departments', 'payroll', 'absence', 'planActual']
    .filter((key) => fallbackFor(data, key));

  return (
    <section className="dashboard-workspace">
      <div className="dashboard-source-note">
        <span>{readiness.connectionLabel}</span>
        <strong>{readiness.storageBackend} storage</strong>
        <small>
          {fallbackKeys.length
            ? `Offline preview or degraded endpoint data: ${fallbackKeys.join(', ')}.`
            : `Latest source generation ${formatTimestamp(readiness.generationAt)}.`}
        </small>
      </div>

      <section className="dashboard-kpi-grid" aria-label="Workforce dashboard summary">
        <DashboardKpiCard icon="workers" label="Total Headcount" value={formatNumber(activeWorkerCount)} note="Active workers from source data" />
        <DashboardKpiCard icon="payroll" label="Monthly Payroll" value={formatMoney(payrollCost)} note="Latest payroll summary" tone="green" />
        <DashboardKpiCard icon="positions" label="Open Positions" value={formatNumber(openPositionCount)} note="Open requisitions for staffing" tone="amber" />
        <DashboardKpiCard icon="calendar" label={ptoKpiLabel} value={formatNumber(ptoKpiValue)} note={absenceCount ? 'Absence request records' : 'Validation/export warning equivalent'} tone="purple" />
      </section>

      <section className="dashboard-main-grid">
        <PayrollPlanChart planActualRows={planActualRows} payrollCost={payrollCost} />
        <WorkforceTypeCard segments={workforceTypeSegments} />
      </section>

      <section className="dashboard-bottom-grid">
        <DepartmentHeadcountCard rows={departmentHeadcount} />
        <RecentPtoCard absenceRows={absenceRows} workersById={workersById} />
        <OpenPositionsCard rows={openPositions} />
      </section>
    </section>
  );
}

function normalizePayrollRun(row) {
  const payrollGroup = row.payroll_group || row.pay_group || 'source pay group';
  const periodStart = row.pay_period_start || row.period_start_date || '';
  const periodEnd = row.pay_period_end || row.period_end_date || '';
  const payDate = row.pay_date || row.check_date || '';
  const status = row.run_status || row.status || 'derived';
  return {
    ...row,
    payroll_group: payrollGroup,
    pay_period_start: periodStart,
    pay_period_end: periodEnd,
    pay_date: payDate,
    check_date: payDate,
    period_start_date: periodStart,
    period_end_date: periodEnd,
    run_status: status,
    status,
    employeeCount: numberValue(row.estimated_employee_count || row.employeeCount),
    grossPay: numberValue(row.estimated_gross_pay || row.grossPay),
    netPay: numberValue(row.estimated_net_pay || row.netPay),
    taxAmount: numberValue(row.estimated_tax_amount),
    deductionAmount: numberValue(row.estimated_deduction_amount),
    pendingAdjustmentCount: numberValue(row.pending_adjustment_count),
  };
}

function buildPayrollRunRows(payStatements, payrollRuns) {
  if ((payrollRuns || []).length) {
    return payrollRuns.map(normalizePayrollRun)
      .sort((a, b) => (timestampMs(b.pay_date || b.pay_period_end) || 0) - (timestampMs(a.pay_date || a.pay_period_end) || 0));
  }
  const runMap = new Map();

  payStatements.forEach((statement) => {
    const runId = statement.payroll_run_id || 'unassigned';
    if (!runMap.has(runId)) {
      runMap.set(runId, {
        payroll_run_id: runId,
        payroll_group: statement.pay_group || 'source pay group',
        pay_period_start: statement.period_start_date,
        pay_period_end: statement.period_end_date,
        pay_date: statement.check_date,
        run_status: 'derived',
        source_kind: 'derived',
        employeeIds: new Set(),
        grossPay: 0,
        netPay: 0,
      });
    }
    const run = runMap.get(runId);
    run.employeeIds.add(statement.worker_id);
    run.grossPay += numberValue(statement.gross_pay);
    run.netPay += numberValue(statement.net_pay);
  });

  return Array.from(runMap.values())
    .map((run) => normalizePayrollRun({ ...run, estimated_employee_count: run.employeeIds.size }))
    .sort((a, b) => (timestampMs(b.pay_date) || 0) - (timestampMs(a.pay_date) || 0));
}

function payrollRunActionItems(run) {
  if (run.source_kind === 'generated') return [];
  const status = normalizeText(run.run_status || run.status);
  const actions = [];
  if (status === 'draft' || status === 'rejected') actions.push(['Calculate', 'payroll.calculateRun']);
  if (status === 'calculated') actions.push(['Submit', 'payroll.submitRun']);
  if (status === 'pending approval') {
    actions.push(['Approve', 'payroll.approveRun']);
    actions.push(['Reject', 'payroll.rejectRun']);
  }
  if (status === 'approved') actions.push(['Process', 'payroll.processRun']);
  return actions;
}

function buildPayrollMonthRows(payStatements) {
  const grouped = new Map();
  payStatements.forEach((statement) => {
    const key = monthKey(statement.check_date || statement.period_end_date);
    const row = grouped.get(key) || { key, label: monthLabel(statement.check_date || statement.period_end_date), grossPay: 0, netPay: 0 };
    row.grossPay += numberValue(statement.gross_pay);
    row.netPay += numberValue(statement.net_pay);
    grouped.set(key, row);
  });
  return Array.from(grouped.values()).sort((a, b) => a.key.localeCompare(b.key)).slice(-6);
}

function Payroll({ data, readiness, onOpenAction }) {
  const [activeTab, setActiveTab] = useState('runs');
  const payStatements = rowsOf(data.payroll);
  const payrollRuns = rowsOf(data.payrollRuns);
  const generatedPayrollRuns = data.payroll?.payroll_runs || [];
  const adjustments = rowsOf(data.payrollAdjustments);
  const workers = rowsOf(data.workers);
  const workerLookup = workersById(workers);
  const payrollFallback = fallbackFor(data, 'payroll');
  const payrollRunsFallback = fallbackFor(data, 'payrollRuns');
  const adjustmentsFallback = fallbackFor(data, 'payrollAdjustments');
  const workerFallback = fallbackFor(data, 'workers');
  const runRows = buildPayrollRunRows(payStatements, payrollRuns.length ? payrollRuns : generatedPayrollRuns);
  const monthlyRows = buildPayrollMonthRows(payStatements);
  const latestRun = runRows[0] || {};
  const uniquePaidWorkers = new Set(payStatements.map((row) => row.worker_id).filter(Boolean));
  const ytdGross = sumField(payStatements, 'gross_pay');
  const ytdNet = sumField(payStatements, 'net_pay');
  const maxMonthValue = Math.max(1, ...monthlyRows.flatMap((row) => [row.grossPay, row.netPay]));
  const pendingAdjustments = adjustments.filter((row) => ['draft', 'pending approval'].includes(normalizeText(row.status)));
  const workflowDisabled = readiness.isOffline || readiness.isLoading || payrollRunsFallback || workerFallback;
  const reportTemplates = [
    ['Payroll Register', 'Employee-level gross, deductions, taxes, net pay, and status by run.'],
    ['Tax Liability Summary', 'Federal, state, and local tax liability by pay period.'],
    ['Deduction Register', 'Benefit and other deductions by worker and pay run.'],
    ['ACH / Bank File Request', 'Processing handoff placeholder. Bank file generation is not implemented.'],
  ];

  function renderRunActions(run) {
    const actions = payrollRunActionItems(run);
    return (
      <div className="row-action-cluster">
        <button type="button" onClick={() => onOpenAction?.('payroll.viewRun', { row: run })}>View</button>
        {actions.map(([label, actionId]) => (
          <button
            type="button"
            key={actionId}
            onClick={() => onOpenAction?.(actionId, { row: run })}
            disabled={workflowDisabled}
            title={workflowDisabled ? 'Connect to real Payroll data before mutating runs.' : `${label} payroll run`}
          >
            {label}
          </button>
        ))}
      </div>
    );
  }

  return (
    <section className="workforce-page compensation-page">
      <div className="page-count-line">
        Manage pay runs, adjustments, statements, and payroll reports.
        {(workerFallback || payrollRunsFallback || adjustmentsFallback) && <span>Some payroll data is offline preview or degraded.</span>}
      </div>
      <section className="workforce-summary-grid payroll-summary-grid">
        <WorkforceStatCard icon="calendar" label="Next Pay Date" value={fullDate(latestRun.pay_date) || addDaysLabel(latestRun.check_date, 14)} note={latestRun.payroll_run_id || 'No run loaded'} />
        <WorkforceStatCard icon="workers" label="Employees in Run" value={formatNumber(latestRun.employeeCount || uniquePaidWorkers.size)} note="Latest loaded run" tone="purple" />
        <WorkforceStatCard icon="payroll" label="Estimated Gross" value={formatMoney(latestRun.grossPay || ytdGross)} note={latestRun.source_kind === 'workflow' ? 'Workflow estimate' : 'Source pay statements'} tone="green" />
        <WorkforceStatCard icon="budget" label="Pending Adjustments" value={formatNumber(pendingAdjustments.length)} note="Draft or pending approval" tone="amber" />
      </section>

      {readiness.isLoading || data.__errors?.payroll || data.__errors?.payrollRuns || payrollFallback ? (
        <DataTable
          rows={payStatements}
          columns={tableColumns.payroll}
          label="payroll"
          isLoading={readiness.isLoading}
          isFallback={payrollFallback}
          error={data.__errors?.payroll || data.__errors?.payrollRuns}
        />
      ) : (
        <>
          <article className="panel compensation-chart-panel">
            <div className="dashboard-panel-heading">
              <div>
                <h2>Monthly Payroll Summary</h2>
                <span>Gross vs net pay by loaded check month.</span>
              </div>
              <strong>{formatMoney(ytdNet)} net</strong>
            </div>
            <div className="payroll-bar-chart">
              {monthlyRows.length ? monthlyRows.map((row) => (
                <div className="payroll-bar-column" key={row.key}>
                  <div className="payroll-bar-stack">
                    <span className="gross" style={{ height: `${Math.max(8, (row.grossPay / maxMonthValue) * 100)}%` }} title={`Gross ${formatMoney(row.grossPay)}`} />
                    <span className="net" style={{ height: `${Math.max(8, (row.netPay / maxMonthValue) * 100)}%` }} title={`Net ${formatMoney(row.netPay)}`} />
                  </div>
                  <small>{row.label}</small>
                </div>
              )) : <div className="empty-state">No payroll month data is available.</div>}
            </div>
            <div className="dashboard-chart-legend">
              <span><i className="legend-dot actual" /> Gross Pay</span>
              <span><i className="legend-dot plan" /> Net Pay</span>
            </div>
          </article>

          <div className="module-tabs" aria-label="Payroll views">
            <button type="button" className={activeTab === 'runs' ? 'active' : ''} onClick={() => setActiveTab('runs')}>Payroll Runs</button>
            <button type="button" className={activeTab === 'statements' ? 'active' : ''} onClick={() => setActiveTab('statements')}>Pay Statements</button>
            <button type="button" className={activeTab === 'adjustments' ? 'active' : ''} onClick={() => setActiveTab('adjustments')}>Adjustments</button>
            <button type="button" className={activeTab === 'reports' ? 'active' : ''} onClick={() => setActiveTab('reports')}>Payroll Reports</button>
          </div>

          {activeTab === 'runs' ? (
            <div className="table-wrap hris-table-wrap">
              <table className="hris-data-table">
                <thead>
                  <tr>
                    <th>Pay Period</th>
                    <th>Employees</th>
                    <th>Gross Pay</th>
                    <th>Net Pay</th>
                    <th>Status</th>
                    <th>Pay Date</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {runRows.map((run) => (
                    <tr key={run.payroll_run_id}>
                      <td>
                        <strong>{fullDate(run.pay_period_start)} - {fullDate(run.pay_period_end)}</strong>
                        <small className="table-note">{run.payroll_run_id} / {run.payroll_group}</small>
                      </td>
                      <td>{formatNumber(run.employeeCount)}</td>
                      <td>{formatMoney(run.grossPay)}</td>
                      <td>{formatMoney(run.netPay)}</td>
                      <td><StatusBadge status={run.run_status || 'derived'} /></td>
                      <td>{fullDate(run.pay_date)}</td>
                      <td>{renderRunActions(run)}</td>
                    </tr>
                  ))}
                  {!runRows.length && (
                    <tr><td colSpan="7"><div className="empty-state">No payroll runs are available.</div></td></tr>
                  )}
                </tbody>
              </table>
            </div>
          ) : activeTab === 'statements' ? (
            <div className="table-wrap hris-table-wrap">
              <table className="hris-data-table">
                <thead>
                  <tr>
                    <th>Employee</th>
                    <th>Pay Run</th>
                    <th>Gross Pay</th>
                    <th>Net Pay</th>
                    <th>Regular Hours</th>
                    <th>Overtime</th>
                    <th>Check Date</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {payStatements.map((statement) => (
                    <tr key={statement.pay_statement_id}>
                      <td><EmployeeIdentity worker={workerLookup.get(statement.worker_id) || { worker_id: statement.worker_id }} /></td>
                      <td>{statement.payroll_run_id}</td>
                      <td>{formatMoney(statement.gross_pay)}</td>
                      <td>{formatMoney(statement.net_pay)}</td>
                      <td>{formatNumber(statement.regular_hours)}</td>
                      <td>{formatNumber(statement.overtime_hours)}</td>
                      <td>{fullDate(statement.check_date)}</td>
                      <td>
                        <div className="row-action-cluster">
                          <button type="button" onClick={() => onOpenAction?.('payroll.statementView', { defaultValues: statement })}>View</button>
                          <button type="button" onClick={() => onOpenAction?.('payroll.statementDownload', { defaultValues: statement })}>Download</button>
                          <button type="button" onClick={() => onOpenAction?.('payroll.statementEmail', { defaultValues: statement })}>Email</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                  {!payStatements.length && (
                    <tr><td colSpan="8"><div className="empty-state">No pay statements are available.</div></td></tr>
                  )}
                </tbody>
              </table>
            </div>
          ) : activeTab === 'adjustments' ? (
            <article className="panel">
              <PanelTitle title="Payroll Adjustments" meta={`${formatNumber(adjustments.length)} workflow rows`} />
              <div className="table-wrap hris-table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Adjustment</th>
                      <th>Worker</th>
                      <th>Run</th>
                      <th>Type</th>
                      <th>Amount</th>
                      <th>Tax Treatment</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {adjustments.map((row) => (
                      <tr key={row.adjustment_id}>
                        <td>
                          <strong>{row.adjustment_id}</strong>
                          <small className="table-note">{row.justification || 'No justification text'}</small>
                        </td>
                        <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                        <td>{row.apply_to_run_id || 'Unassigned'}</td>
                        <td>{displayFromCode(row.adjustment_type)}</td>
                        <td>{formatMoney(row.amount)}</td>
                        <td>{row.tax_treatment}</td>
                        <td><StatusBadge status={row.status} /></td>
                      </tr>
                    ))}
                    {!adjustments.length && (
                      <tr><td colSpan="7"><div className="empty-state">No payroll adjustments have been created yet.</div></td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </article>
          ) : (
            <section className="reports-grid">
              {reportTemplates.map(([title, description]) => (
                <article className="panel report-card" key={title}>
                  <PanelTitle title={title} meta="Payroll Reports" />
                  <p>{description}</p>
                  <div className="workflow-actions compact-actions">
                    <button
                      type="button"
                      onClick={() => onOpenAction?.('payroll.export', {
                        defaultValues: {
                          report_type: title,
                          pay_period: monthKey(latestRun.pay_period_end || latestRun.pay_date),
                          format: 'CSV',
                        },
                      })}
                    >
                      Configure
                    </button>
                  </div>
                </article>
              ))}
            </section>
          )}
        </>
      )}
    </section>
  );
}

function TimeAttendance({ data, readiness, onOpenAction }) {
  const [activeTab, setActiveTab] = useState('timecards');
  const timecards = rowsOf(data.timecards);
  const attendanceEvents = rowsOf(data.attendanceEvents);
  const overtimeRequests = rowsOf(data.overtimeRequests);
  const schedules = rowsOf(data.workSchedules);
  const scheduleAssignments = rowsOf(data.scheduleAssignments);
  const workers = rowsOf(data.workers);
  const workerLookup = workersById(workers);
  const timecardsFallback = fallbackFor(data, 'timecards');
  const workerFallback = fallbackFor(data, 'workers');
  const workflowDisabled = readiness.isOffline || readiness.isLoading || timecardsFallback || workerFallback || data.__errors?.timecards || data.__errors?.workers;
  const latestByWorker = Array.from(timecards.reduce((acc, row) => {
    const existing = acc.get(row.worker_id);
    if (!existing || (timestampMs(row.period_end_date) || 0) > (timestampMs(existing.period_end_date) || 0)) {
      acc.set(row.worker_id, row);
    }
    return acc;
  }, new Map()).values());
  const pendingCount = timecards.filter(canDecideTimecard).length;
  const approvedCount = timecards.filter((row) => normalizeText(row.approval_status) === 'approved').length;
  const overtimeHours = sumField(timecards, 'overtime_hours');
  const missingCount = Math.max(activeWorkersFromData(data).length - latestByWorker.length, 0);
  const pendingOvertime = overtimeRequests.filter((row) => normalizeText(row.status) === 'submitted');
  const tabs = [
    ['timecards', 'Timecards'],
    ['attendance', 'Team Attendance'],
    ['overtime', 'Overtime Requests'],
    ['schedules', 'Schedules'],
  ];

  function renderTabButtons() {
    return (
      <div className="module-tabs">
        {tabs.map(([key, label]) => (
          <button type="button" key={key} className={activeTab === key ? 'active' : ''} onClick={() => setActiveTab(key)}>
            {label}
          </button>
        ))}
      </div>
    );
  }

  function renderTimecards() {
    if (readiness.isLoading || data.__errors?.timecards || timecardsFallback) {
      return (
        <DataTable
          rows={timecards}
          columns={tableColumns.timecards}
          label="timecards"
          isLoading={readiness.isLoading}
          isFallback={timecardsFallback}
          error={data.__errors?.timecards}
        />
      );
    }
    return (
      <article className="panel">
        <PanelTitle title="Timecards" meta={`${formatNumber(timecards.length)} pay-period records`} />
        <div className="table-wrap">
          <table className="hris-data-table">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Period</th>
                <th>Regular</th>
                <th>Overtime</th>
                <th>Total</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {timecards.map((row) => (
                <tr key={row.timecard_id}>
                  <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                  <td>{fullDate(row.period_start_date)} - {fullDate(row.period_end_date)}</td>
                  <td>{formatNumber(row.regular_hours)}h</td>
                  <td>{formatNumber(row.overtime_hours)}h</td>
                  <td><strong>{formatNumber(row.total_hours)}h</strong></td>
                  <td><StatusBadge status={row.approval_status || 'open'} /></td>
                  <td>
                    <div className="row-actions">
                      {canSubmitTimecard(row) && (
                        <button type="button" disabled={workflowDisabled} onClick={() => onOpenAction?.('time.submitTimecard', { timecard: row, row, timecard_id: row.timecard_id })}>Submit</button>
                      )}
                      {canDecideTimecard(row) && (
                        <>
                          <button type="button" disabled={workflowDisabled} onClick={() => onOpenAction?.('time.approveTimecard', { timecard: row, row, timecard_id: row.timecard_id })}>Approve</button>
                          <button type="button" disabled={workflowDisabled} onClick={() => onOpenAction?.('time.rejectTimecard', { timecard: row, row, timecard_id: row.timecard_id })}>Reject</button>
                        </>
                      )}
                      <button type="button" disabled={workflowDisabled} onClick={() => onOpenAction?.('time.overrideTimecard', { timecard: row, row, timecard_id: row.timecard_id })}>Override</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!timecards.length && <div className="empty-state">No timecards are available from the connected source.</div>}
        </div>
      </article>
    );
  }

  function renderAttendance() {
    return (
      <article className="panel">
        <PanelTitle title="Team Attendance" meta={`${formatNumber(attendanceEvents.length)} attendance events`} />
        <div className="table-wrap">
          <table className="hris-data-table">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Event Date</th>
                <th>Event Type</th>
                <th>Resolved</th>
                <th>Resolution Note</th>
              </tr>
            </thead>
            <tbody>
              {attendanceEvents.map((row) => (
                <tr key={row.attendance_event_id}>
                  <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                  <td>{fullDate(row.event_date)}</td>
                  <td>{displayFromCode(row.event_type)}</td>
                  <td><StatusBadge status={row.resolved_flag === 'true' ? 'resolved' : 'open'} /></td>
                  <td>{valueOrDash(row.resolution_note)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!attendanceEvents.length && <div className="empty-state">No attendance exceptions are available from the connected source.</div>}
        </div>
      </article>
    );
  }

  function renderOvertime() {
    return (
      <article className="panel">
        <PanelTitle title="Overtime Requests" meta={`${formatNumber(overtimeRequests.length)} workflow requests`} />
        <div className="table-wrap">
          <table className="hris-data-table">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Request Date</th>
                <th>Estimated Hours</th>
                <th>Project</th>
                <th>Status</th>
                <th>Justification</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {overtimeRequests.map((row) => {
                const isPending = normalizeText(row.status) === 'submitted';
                return (
                  <tr key={row.request_id}>
                    <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                    <td>{fullDate(row.request_date)}</td>
                    <td>{formatNumber(row.estimated_overtime_hours)}h</td>
                    <td>{valueOrDash(row.project_code)}</td>
                    <td><StatusBadge status={row.status} /></td>
                    <td>{valueOrDash(row.business_justification)}</td>
                    <td>
                      <div className="row-actions">
                        {isPending && (
                          <>
                            <button type="button" disabled={workflowDisabled} onClick={() => onOpenAction?.('time.approveOvertime', { overtimeRequest: row, row, request_id: row.request_id })}>Approve</button>
                            <button type="button" disabled={workflowDisabled} onClick={() => onOpenAction?.('time.denyOvertime', { overtimeRequest: row, row, request_id: row.request_id })}>Deny</button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {!overtimeRequests.length && <div className="empty-state">No overtime requests have been created yet. Use Add Overtime Request to create one.</div>}
        </div>
      </article>
    );
  }

  function renderSchedules() {
    return (
      <div className="two-column-grid">
        <article className="panel">
          <PanelTitle title="Work Schedules" meta={`${formatNumber(schedules.length)} schedules`} />
          <div className="table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Schedule</th>
                  <th>Type</th>
                  <th>Pattern</th>
                  <th>Status</th>
                  <th>Assignments</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {schedules.map((row) => (
                  <tr key={row.schedule_id}>
                    <td>{row.schedule_name || row.schedule_id}</td>
                    <td>{displayFromCode(row.schedule_type)}</td>
                    <td>{valueOrDash(row.days_per_week)} days / {formatNumber(row.hours_per_day)}h</td>
                    <td><StatusBadge status={row.status} /></td>
                    <td>{formatNumber(row.active_assignment_count || 0)}</td>
                    <td>
                      <button type="button" disabled={workflowDisabled || normalizeText(row.status) !== 'active'} onClick={() => onOpenAction?.('time.assignSchedule', { schedule: row, row, schedule_id: row.schedule_id })}>Assign</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!schedules.length && <div className="empty-state">No work schedules have been created yet. Use Create Schedule to add one.</div>}
          </div>
        </article>
        <article className="panel">
          <PanelTitle title="Schedule Assignments" meta={`${formatNumber(scheduleAssignments.length)} assignments`} />
          <div className="table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Schedule</th>
                  <th>Effective Date</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {scheduleAssignments.map((row) => {
                  const schedule = schedules.find((item) => item.schedule_id === row.schedule_id) || {};
                  return (
                    <tr key={row.schedule_assignment_id}>
                      <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                      <td>{schedule.schedule_name || row.schedule_id}</td>
                      <td>{fullDate(row.effective_date)}</td>
                      <td><StatusBadge status={row.assignment_status} /></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {!scheduleAssignments.length && <div className="empty-state">No schedule assignments have been created yet.</div>}
          </div>
        </article>
      </div>
    );
  }

  return (
    <section className="workforce-page compensation-page">
      <div className="page-count-line">
        Track timecards, attendance exceptions, overtime approvals, and schedule assignments.
        {workerFallback && <span>Employee names use offline preview fallback</span>}
        {workflowDisabled && <span>Mutations disabled until connected real Time data is available</span>}
      </div>
      <section className="workforce-summary-grid">
        <WorkforceStatCard icon="calendar" label="Pending Approval" value={formatNumber(pendingCount)} note="Submitted or pending approval" tone="amber" />
        <WorkforceStatCard icon="forecast" label="Overtime Hours" value={`${formatNumber(overtimeHours)}h`} note="Loaded pay-period timecards" tone="purple" />
        <WorkforceStatCard icon="workers" label="Missing Timecards" value={formatNumber(missingCount)} note="Active workers without a loaded latest card" />
        <WorkforceStatCard icon="time" label="Approved This Period" value={formatNumber(approvedCount)} note="Approved loaded records" tone="green" />
      </section>
      {renderTabButtons()}
      {activeTab === 'timecards' && renderTimecards()}
      {activeTab === 'attendance' && renderAttendance()}
      {activeTab === 'overtime' && renderOvertime()}
      {activeTab === 'schedules' && renderSchedules()}
      {pendingOvertime.length > 0 && <div className="empty-state">Pending overtime approvals: {formatNumber(pendingOvertime.length)}</div>}
    </section>
  );
}

function benefitCategory(planName) {
  const name = normalizeText(planName);
  if (name.includes('medical') || name.includes('health')) return 'Health';
  if (name.includes('dental')) return 'Dental';
  if (name.includes('vision')) return 'Vision';
  if (name.includes('401') || name.includes('retirement')) return 'Retirement';
  if (name.includes('life')) return 'Insurance';
  if (name.includes('fsa') || name.includes('flex')) return 'Flex';
  return 'Benefit';
}

function buildBenefitPlans(benefitRows, eligibleCount) {
  const grouped = new Map();
  benefitRows.forEach((row) => {
    const key = row.benefit_plan_code || row.benefit_plan_name || 'unknown';
    const group = grouped.get(key) || {
      key,
      planName: row.benefit_plan_name || key,
      category: benefitCategory(row.benefit_plan_name || key),
      enrolledWorkers: new Set(),
      employeeCost: 0,
      employerCost: 0,
      rowCount: 0,
    };
    if (row.enrollment_status === 'active') group.enrolledWorkers.add(row.worker_id);
    group.employeeCost += numberValue(row.employee_cost_per_pay);
    group.employerCost += numberValue(row.employer_cost_per_pay);
    group.rowCount += 1;
    grouped.set(key, group);
  });
  return Array.from(grouped.values()).map((group) => ({
    ...group,
    enrolledCount: group.enrolledWorkers.size,
    eligibleCount,
    employeeMonthlyAvg: group.rowCount ? (group.employeeCost / group.rowCount) * 2 : 0,
    employerMonthlyAvg: group.rowCount ? (group.employerCost / group.rowCount) * 2 : 0,
    enrollmentRate: eligibleCount ? (group.enrolledWorkers.size / eligibleCount) * 100 : 0,
  })).sort((a, b) => a.planName.localeCompare(b.planName));
}

function buildBenefitPlanMasterCards(planRows, benefitRows, eligibleCount) {
  return planRows.map((row) => {
    const enrolledWorkers = new Set(
      benefitRows
        .filter((benefit) => (
          benefit.benefit_plan_name === row.plan_name
          || benefit.benefit_plan_code === row.plan_id
        ) && benefit.enrollment_status === 'active')
        .map((benefit) => benefit.worker_id)
    );
    return {
      key: row.plan_id || `${row.plan_name}-${row.plan_type}`,
      planName: row.plan_name || row.plan_id || 'Unnamed plan',
      category: row.plan_type || benefitCategory(row.plan_name),
      status: row.status || 'unknown',
      carrierName: row.carrier_name,
      enrolledCount: enrolledWorkers.size,
      eligibleCount,
      employeeMonthlyAvg: numberValue(row.employee_monthly_premium_employee_only),
      employerMonthlyAvg: numberValue(row.employer_monthly_contribution_employee_only),
      enrollmentRate: eligibleCount ? (enrolledWorkers.size / eligibleCount) * 100 : 0,
      source: 'plan_master',
      meta: `${valueOrDash(row.plan_year_start)} to ${valueOrDash(row.plan_year_end)}`,
    };
  }).sort((a, b) => a.planName.localeCompare(b.planName));
}

function formatEligiblePlanIds(value) {
  const ids = String(value || '').split('|').filter(Boolean);
  return ids.length ? ids.join(', ') : '-';
}

function Benefits({ data, readiness, onOpenAction }) {
  const [activeTab, setActiveTab] = useState('plans');
  const benefitRows = rowsOf(data.benefits);
  const benefitPlanRows = rowsOf(data.benefitPlans);
  const enrollmentPeriodRows = rowsOf(data.enrollmentPeriods);
  const employeeEnrollmentRows = rowsOf(data.employeeEnrollments);
  const lifeEventRows = rowsOf(data.lifeEvents);
  const workers = rowsOf(data.workers);
  const workerLookup = workersById(workers);
  const benefitsFallback = fallbackFor(data, 'benefits');
  const workerFallback = fallbackFor(data, 'workers');
  const planMasterStatus = data.benefitPlans?.status || (data.__errors?.benefitPlans ? 'unavailable' : 'missing');
  const enrollmentPeriodStatus = data.enrollmentPeriods?.status || (data.__errors?.enrollmentPeriods ? 'unavailable' : 'missing');
  const employeeEnrollmentStatus = data.employeeEnrollments?.status || (data.__errors?.employeeEnrollments ? 'unavailable' : 'missing');
  const lifeEventStatus = data.lifeEvents?.status || (data.__errors?.lifeEvents ? 'unavailable' : 'missing');
  const usingPlanMaster = benefitPlanRows.length > 0;
  const usingEmployeeEnrollmentTable = employeeEnrollmentRows.length > 0;
  const eligibleCount = workers.length || new Set(benefitRows.map((row) => row.worker_id)).size;
  const plans = usingPlanMaster
    ? buildBenefitPlanMasterCards(benefitPlanRows, benefitRows, eligibleCount)
    : buildBenefitPlans(benefitRows, eligibleCount);
  const activeEnrollments = benefitRows.filter((row) => row.enrollment_status === 'active');
  const totalEmployerMonthly = activeEnrollments.reduce((total, row) => total + numberValue(row.employer_cost_per_pay) * 2, 0);
  const averageEnrollmentRate = plans.length ? plans.reduce((total, plan) => total + plan.enrollmentRate, 0) / plans.length : 0;

  return (
    <section className="workforce-page compensation-page">
      <div className="page-count-line">
        Manage benefit plans and employee enrollment.
        {workerFallback && <span>Employee names use offline preview fallback</span>}
        {usingPlanMaster ? (
          <span>Plan master loaded from /api/benefits/plans.</span>
        ) : data.__errors?.benefitPlans ? (
          <span>Benefit plan master endpoint unavailable; plan cards are derived from enrollment rows.</span>
        ) : (
          <span>Benefit plan master is {planMasterStatus}; cards are derived from enrollment rows until plans are added.</span>
        )}
        <span>Enrollment periods are {enrollmentPeriodStatus}.</span>
        <span>Employee enrollments are {employeeEnrollmentStatus}; life events are {lifeEventStatus}.</span>
      </div>
      <section className="workforce-summary-grid benefits-summary-grid">
        <WorkforceStatCard icon="benefits" label="Active Plans" value={formatNumber(plans.length)} note={`${formatNumber(activeEnrollments.length)} active enrollments`} />
        <WorkforceStatCard icon="calendar" label="Enrollment Periods" value={formatNumber(enrollmentPeriodRows.length)} note="Open enrollment windows" tone="amber" />
        <WorkforceStatCard icon="workers" label="Employee Elections" value={formatNumber(employeeEnrollmentRows.length || benefitRows.length)} note={usingEmployeeEnrollmentTable ? 'Workflow elections' : 'Source enrollment fallback'} tone="green" />
        <WorkforceStatCard icon="hiring" label="Life Events" value={formatNumber(lifeEventRows.length)} note="Benefits qualifying events" tone="purple" />
      </section>

      {readiness.isLoading || data.__errors?.benefits || benefitsFallback ? (
        <DataTable
          rows={benefitRows}
          columns={tableColumns.benefits}
          label="benefits"
          isLoading={readiness.isLoading}
          isFallback={benefitsFallback}
          error={data.__errors?.benefits}
        />
      ) : (
        <>
          <div className="module-tabs" aria-label="Benefits views">
            <button type="button" className={activeTab === 'plans' ? 'active' : ''} onClick={() => setActiveTab('plans')}>Benefit Plans</button>
            <button type="button" className={activeTab === 'periods' ? 'active' : ''} onClick={() => setActiveTab('periods')}>Enrollment Periods</button>
            <button type="button" className={activeTab === 'enrollment' ? 'active' : ''} onClick={() => setActiveTab('enrollment')}>Employee Enrollment</button>
            <button type="button" className={activeTab === 'lifeEvents' ? 'active' : ''} onClick={() => setActiveTab('lifeEvents')}>Life Events</button>
          </div>
          {activeTab === 'plans' ? (
            <section className="benefit-plan-grid" aria-label="Benefit plan cards">
              {plans.map((plan) => (
                <article className="benefit-plan-card" key={plan.key}>
                  <div className="benefit-plan-heading">
                    <span className={`benefit-category ${statusToken(plan.category)}`}>{plan.category}</span>
                    <StatusBadge status={plan.status || 'active'} />
                  </div>
                  <h2>{plan.planName}</h2>
                  {plan.carrierName && <p>{plan.carrierName}</p>}
                  <dl>
                    <div><dt>Enrolled / Eligible</dt><dd>{formatNumber(plan.enrolledCount)} / {formatNumber(plan.eligibleCount)}</dd></div>
                    <div><dt>Employer / Mo</dt><dd>{formatMoney(plan.employerMonthlyAvg)}</dd></div>
                    <div><dt>Employee / Mo</dt><dd>{formatMoney(plan.employeeMonthlyAvg)}</dd></div>
                    <div><dt>Enrollment Rate</dt><dd>{Math.round(plan.enrollmentRate)}%</dd></div>
                  </dl>
                  {plan.meta && <small className="table-note">{plan.meta}</small>}
                  <ProgressBar value={plan.enrolledCount} max={plan.eligibleCount || 1} label={`${plan.planName} enrollment`} />
                </article>
              ))}
              {!plans.length && <div className="empty-state">No benefit plans or enrollment-derived plans are available.</div>}
            </section>
          ) : activeTab === 'periods' ? (
            <article className="panel">
              <PanelTitle title="Enrollment Periods" meta={`${formatNumber(enrollmentPeriodRows.length)} periods`} />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Plan Year</th>
                      <th>Enrollment Window</th>
                      <th>Coverage Effective</th>
                      <th>Eligible Plans</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {enrollmentPeriodRows.map((row) => (
                      <tr key={row.enrollment_period_id}>
                        <td><strong>{row.enrollment_period_name}</strong><small className="table-note">{row.enrollment_period_id}</small></td>
                        <td>{valueOrDash(row.plan_year)}</td>
                        <td>{valueOrDash(row.enrollment_start_date)} to {valueOrDash(row.enrollment_end_date)}</td>
                        <td>{valueOrDash(row.coverage_effective_date)}</td>
                        <td>{formatEligiblePlanIds(row.eligible_plan_ids)}</td>
                        <td><StatusBadge status={row.status} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {!enrollmentPeriodRows.length && <div className="empty-state">No enrollment periods have been created yet.</div>}
            </article>
          ) : activeTab === 'enrollment' ? (
            <article className="panel">
              <PanelTitle title="Employee Enrollment" meta={`${formatNumber(employeeEnrollmentRows.length || benefitRows.length)} rows`} />
              {!usingEmployeeEnrollmentTable && (
                <div className="empty-state warning-state">employee_enrollments is empty; showing read-only adp_benefit_enrollments source fallback.</div>
              )}
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Employee</th>
                      <th>Plan</th>
                      <th>Coverage</th>
                      <th>Cost</th>
                      <th>Effective</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {usingEmployeeEnrollmentTable ? employeeEnrollmentRows.map((row) => (
                      <tr key={row.enrollment_id}>
                        <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                        <td><strong>{valueOrDash(row.plan_id)}</strong><small className="table-note">{row.enrollment_period_id}</small></td>
                        <td>{valueOrDash(row.coverage_tier)}</td>
                        <td>{formatMoney(row.per_paycheck_cost)} / pay</td>
                        <td>{valueOrDash(row.effective_date)}</td>
                        <td><StatusBadge status={row.election_status} /></td>
                      </tr>
                    )) : benefitRows.map((row) => (
                      <tr key={row.benefit_enrollment_id}>
                        <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                        <td>{row.benefit_plan_name || row.benefit_plan_code}</td>
                        <td>{displayFromCode(row.coverage_tier)}</td>
                        <td>{formatMoney(row.employee_cost_per_pay)} / pay</td>
                        <td>{valueOrDash(row.coverage_start_date)}</td>
                        <td><StatusBadge status={row.enrollment_status} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {!employeeEnrollmentRows.length && !benefitRows.length && <div className="empty-state">No employee enrollments are available.</div>}
            </article>
          ) : (
            <article className="panel">
              <PanelTitle title="Life Events" meta={`${formatNumber(lifeEventRows.length)} events`} />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Employee</th>
                      <th>Event</th>
                      <th>Event Date</th>
                      <th>Affected Plans</th>
                      <th>Deadline</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {lifeEventRows.map((row) => {
                      const submitted = normalizeText(row.verification_status) === 'submitted';
                      return (
                        <tr key={row.event_id}>
                          <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                          <td><strong>{row.life_event_type}</strong><small className="table-note">{row.event_id}</small></td>
                          <td>{valueOrDash(row.event_date)}</td>
                          <td>{formatEligiblePlanIds(row.affected_plan_ids)}</td>
                          <td>{valueOrDash(row.special_enrollment_deadline)}</td>
                          <td><StatusBadge status={row.verification_status} /></td>
                          <td className="action-cell">
                            {submitted ? (
                              <div className="row-action-stack">
                                <button type="button" onClick={() => onOpenAction?.('benefits.approveLifeEvent', { event: row })}>Approve</button>
                                <button type="button" onClick={() => onOpenAction?.('benefits.denyLifeEvent', { event: row })}>Deny</button>
                              </div>
                            ) : (
                              <span className="table-note">Decision complete</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              {!lifeEventRows.length && <div className="empty-state">No life events have been reported yet.</div>}
            </article>
          )}
        </>
      )}
    </section>
  );
}

function PtoRequestModal({
  state,
  workers,
  onClose,
  onFieldChange,
  onSave,
}) {
  if (!state.isOpen) return null;
  const form = state.form || createDefaultPtoRequestForm(workers);
  const isCompleted = state.result?.status === 'completed';
  const canSave = !state.isSaving && !isCompleted;
  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal" role="dialog" aria-modal="true" aria-labelledby="pto-request-title">
        <PanelTitle title="New PTO / Absence Request" meta="writes adp_absence_requests" />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${state.result?.status === 'completed' ? 'success-state' : ''}`}>{state.message}</div>}
          <div className="workflow-form">
            <label>
              <span>Worker</span>
              <select value={form.worker_id} onChange={(event) => onFieldChange('worker_id', event.target.value)}>
                {workers.map((worker) => (
                  <option value={worker.worker_id} key={worker.worker_id}>
                    {workerName(worker)} / {worker.worker_id}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Absence type</span>
              <select value={form.absence_type} onChange={(event) => onFieldChange('absence_type', event.target.value)}>
                <option value="pto">PTO</option>
                <option value="sick">Sick</option>
                <option value="personal">Personal</option>
              </select>
            </label>
            <label>
              <span>Start date</span>
              <input type="date" value={form.absence_start_date} onChange={(event) => onFieldChange('absence_start_date', event.target.value)} />
            </label>
            <label>
              <span>End date</span>
              <input type="date" value={form.absence_end_date} onChange={(event) => onFieldChange('absence_end_date', event.target.value)} />
            </label>
            <label>
              <span>Requested hours</span>
              <input type="number" min="0.25" step="0.25" value={form.hours_requested} onChange={(event) => onFieldChange('hours_requested', event.target.value)} />
            </label>
            <label className="wide">
              <span>Reason / notes</span>
              <textarea value={form.reason_notes} onChange={(event) => onFieldChange('reason_notes', event.target.value)} rows={3} />
            </label>
          </div>
          {state.result && (
            <div className={`workflow-result ${isCompleted ? 'success' : 'warning'}`}>
              <strong>{isCompleted ? 'Request saved' : 'Request blocked'}</strong>
              <div className="preview-grid compact">
                <div><span>Operation</span><strong>{valueOrDash(state.result.operation_id)}</strong><small>{state.result.status}</small></div>
                <div><span>Request</span><strong>{valueOrDash(state.result.absence_request_id)}</strong><small>pending approval</small></div>
                <div><span>PTO balance</span><strong>{state.result.pto_balance_updated ? 'Updated' : 'Unchanged'}</strong><small>pending requests do not consume balance</small></div>
              </div>
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>{state.result ? 'Close' : 'Cancel'}</button>
            <button type="button" className="primary" disabled={!canSave} onClick={onSave}>
              {state.isSaving ? 'Saving' : 'Save request'}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function PtoDecisionModal({
  state,
  onClose,
  onFieldChange,
  onSave,
}) {
  if (!state.isOpen || !state.request) return null;
  const form = state.form || createDefaultPtoDecisionForm();
  const decisionLabel = state.decision === 'approved' ? 'Approve' : 'Deny';
  const isCompleted = state.result?.status === 'completed';
  const canSave = !state.isSaving && !isCompleted;
  return (
    <div className="workflow-modal-backdrop" role="presentation">
      <article className="panel workflow-modal" role="dialog" aria-modal="true" aria-labelledby="pto-decision-title">
        <PanelTitle title={`${decisionLabel} PTO / Absence Request`} meta={state.request.absence_request_id} />
        <div className="workflow-body">
          {state.error && <div className="empty-state error-state">{state.error}</div>}
          {state.message && <div className={`empty-state ${state.result?.status === 'completed' ? 'success-state' : ''}`}>{state.message}</div>}
          <div className="preview-grid compact">
            <div><span>Worker</span><strong>{valueOrDash(state.request.worker_id)}</strong><small>{displayFromCode(state.request.absence_type)}</small></div>
            <div><span>Dates</span><strong>{fullDate(state.request.absence_start_date)}</strong><small>to {fullDate(state.request.absence_end_date)}</small></div>
            <div><span>Hours</span><strong>{formatNumber(state.request.hours_requested)}</strong><small>requested</small></div>
            <div><span>Status</span><strong>{displayFromCode(state.request.approval_status)}</strong><small>current source status</small></div>
          </div>
          <div className="workflow-form">
            <label>
              <span>Decision date</span>
              <input type="date" value={form.decision_date} onChange={(event) => onFieldChange('decision_date', event.target.value)} />
            </label>
            <label className="wide">
              <span>Decision notes</span>
              <textarea value={form.decision_notes} onChange={(event) => onFieldChange('decision_notes', event.target.value)} rows={3} />
            </label>
          </div>
          {state.result && (
            <div className={`workflow-result ${isCompleted ? 'success' : 'warning'}`}>
              <strong>{isCompleted ? 'Decision saved' : 'Decision blocked'}</strong>
              <div className="preview-grid compact">
                <div><span>Operation</span><strong>{valueOrDash(state.result.operation_id)}</strong><small>{state.result.status}</small></div>
                <div><span>Decision</span><strong>{displayFromCode(state.result.decision)}</strong><small>source status updated</small></div>
                <div><span>PTO balance</span><strong>{state.result.pto_balance_updated ? 'Updated' : 'Unchanged'}</strong><small>only PTO approvals update balance</small></div>
              </div>
            </div>
          )}
          <div className="workflow-actions">
            <button type="button" onClick={onClose}>{state.result ? 'Close' : 'Cancel'}</button>
            <button type="button" className={state.decision === 'denied' ? 'danger-action' : 'primary'} disabled={!canSave} onClick={onSave}>
              {state.isSaving ? 'Saving' : `${decisionLabel} request`}
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}

function PtoAbsence({ data, readiness, onRefresh }) {
  const [statusFilter, setStatusFilter] = useState('All');
  const [requestState, setRequestState] = useState({ isOpen: false, form: null, message: '', error: '', isSaving: false, result: null });
  const [decisionState, setDecisionState] = useState({ isOpen: false, request: null, decision: 'approved', form: null, message: '', error: '', isSaving: false, result: null });
  const ptoRows = rowsOf(data.pto);
  const absenceRows = rowsOf(data.absence);
  const workers = rowsOf(data.workers);
  const workerLookup = workersById(workers);
  const ptoFallback = fallbackFor(data, 'pto');
  const absenceFallback = fallbackFor(data, 'absence');
  const workerFallback = fallbackFor(data, 'workers');
  const activeWorkers = workers.filter((worker) => String(worker.current_status || '').toLowerCase() === 'active');
  const latestRequest = latestByDate(absenceRows, 'request_date');
  const latestMonth = monthKey(latestRequest?.request_date);
  const pendingRequests = absenceRows.filter((row) => row.approval_status === 'pending');
  const approvedThisMonth = absenceRows.filter((row) => row.approval_status === 'approved' && monthKey(row.request_date) === latestMonth);
  const totalDaysOut = absenceRows.reduce((total, row) => total + numberValue(row.hours_requested) / 8, 0);
  const statusTabs = ['All', 'pending', 'approved', 'denied'];
  const filteredAbsenceRows = absenceRows
    .filter((row) => statusFilter === 'All' || row.approval_status === statusFilter)
    .sort((a, b) => (timestampMs(b.request_date) || 0) - (timestampMs(a.request_date) || 0));
  const workflowDisabled = readiness.isOffline || readiness.isLoading || ptoFallback || absenceFallback || workerFallback || !activeWorkers.length;

  function openRequestModal() {
    setRequestState({
      isOpen: true,
      form: createDefaultPtoRequestForm(activeWorkers),
      message: '',
      error: '',
      isSaving: false,
      result: null,
    });
  }

  function updateRequestForm(field, value) {
    setRequestState((current) => ({
      ...current,
      form: { ...(current.form || createDefaultPtoRequestForm(activeWorkers)), [field]: value },
      message: '',
      error: '',
    }));
  }

  function closeRequestModal() {
    setRequestState({ isOpen: false, form: null, message: '', error: '', isSaving: false, result: null });
  }

  function openDecisionModal(row, decision) {
    setDecisionState({
      isOpen: true,
      request: row,
      decision,
      form: createDefaultPtoDecisionForm(),
      message: '',
      error: '',
      isSaving: false,
      result: null,
    });
  }

  function updateDecisionForm(field, value) {
    setDecisionState((current) => ({
      ...current,
      form: { ...(current.form || createDefaultPtoDecisionForm()), [field]: value },
      message: '',
      error: '',
    }));
  }

  function closeDecisionModal() {
    setDecisionState({ isOpen: false, request: null, decision: 'approved', form: null, message: '', error: '', isSaving: false, result: null });
  }

  function validateRequestForm(form) {
    const errors = [];
    if (!form.worker_id) errors.push('Worker is required.');
    if (!form.absence_type) errors.push('Absence type is required.');
    if (!form.absence_start_date) errors.push('Start date is required.');
    if (!form.absence_end_date) errors.push('End date is required.');
    if (form.absence_start_date && form.absence_end_date && form.absence_end_date < form.absence_start_date) {
      errors.push('End date cannot be before start date.');
    }
    if (!Number.isFinite(Number(form.hours_requested)) || Number(form.hours_requested) <= 0) {
      errors.push('Requested hours must be greater than 0.');
    }
    return errors;
  }

  async function saveRequest() {
    if (workflowDisabled) {
      setRequestState((current) => ({ ...current, error: 'Connect to FastAPI real data before saving PTO requests.' }));
      return;
    }
    const form = requestState.form || createDefaultPtoRequestForm(activeWorkers);
    const errors = validateRequestForm(form);
    if (errors.length) {
      setRequestState((current) => ({ ...current, error: errors.join(' '), message: '' }));
      return;
    }
    setRequestState((current) => ({ ...current, isSaving: true, error: '', message: 'Saving request' }));
    try {
      const result = await postPtoAbsenceRequest(makePtoAbsenceRequestPayload(form));
      let refreshMessage = '';
      try {
        await onRefresh?.();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      setRequestState((current) => ({
        ...current,
        isSaving: false,
        result,
        message: result.status === 'completed' ? `Request saved: ${result.absence_request_id}.${refreshMessage}` : `Request blocked by backend validation.${refreshMessage}`,
        error: result.status === 'completed' ? '' : (result.blocking_errors || []).join(' '),
      }));
    } catch (error) {
      setRequestState((current) => ({
        ...current,
        isSaving: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function saveDecision() {
    if (workflowDisabled) {
      setDecisionState((current) => ({ ...current, error: 'Connect to FastAPI real data before saving PTO decisions.' }));
      return;
    }
    const form = decisionState.form || createDefaultPtoDecisionForm();
    if (!form.decision_date) {
      setDecisionState((current) => ({ ...current, error: 'Decision date is required.', message: '' }));
      return;
    }
    setDecisionState((current) => ({ ...current, isSaving: true, error: '', message: 'Saving decision' }));
    try {
      const result = await postPtoAbsenceDecision(makePtoAbsenceDecisionPayload(decisionState.request, form, decisionState.decision));
      let refreshMessage = '';
      try {
        await onRefresh?.();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      setDecisionState((current) => ({
        ...current,
        isSaving: false,
        result,
        message: result.status === 'completed' ? `Decision saved: ${result.operation_id}.${refreshMessage}` : `Decision blocked by backend validation.${refreshMessage}`,
        error: result.status === 'completed' ? '' : (result.blocking_errors || []).join(' '),
      }));
    } catch (error) {
      setDecisionState((current) => ({
        ...current,
        isSaving: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  return (
    <section className="workforce-page compensation-page">
      <div className="page-count-line">
        Manage time-off requests, approvals, and balances.
        {fallbackFor(data, 'workers') && <span>Employee names use offline preview fallback</span>}
      </div>
      <section className="workforce-summary-grid benefits-summary-grid">
        <WorkforceStatCard icon="calendar" label="Pending Approval" value={formatNumber(pendingRequests.length)} note="Requests awaiting review" tone="amber" />
        <WorkforceStatCard icon="benefits" label="Approved This Month" value={formatNumber(approvedThisMonth.length)} note={latestMonth === 'undated' ? 'No month available' : latestMonth} tone="green" />
        <WorkforceStatCard icon="time" label="Total Days Out" value={`${totalDaysOut.toFixed(1)}d`} note="Loaded request hours / 8" />
      </section>

      {readiness.isLoading || data.__errors?.absence || absenceFallback ? (
        <DataTable
          rows={absenceRows}
          columns={tableColumns.absence}
          label="absence requests"
          isLoading={readiness.isLoading}
          isFallback={absenceFallback}
          error={data.__errors?.absence}
        />
      ) : (
        <>
          <div className="hris-toolbar pto-action-toolbar">
            <button type="button" className="primary" disabled={workflowDisabled} onClick={openRequestModal}>
              New Request
            </button>
            <span className="toolbar-derived-note">
              {workflowDisabled ? 'Connect to FastAPI real data before saving PTO changes.' : 'Requests write to adp_absence_requests; balances update only on PTO approval.'}
            </span>
          </div>
          <div className="module-tabs pto-tabs" aria-label="PTO request filters">
            {statusTabs.map((tab) => (
              <button type="button" className={statusFilter === tab ? 'active' : ''} onClick={() => setStatusFilter(tab)} key={tab}>
                {tab === 'All' ? 'All' : displayFromCode(tab)}
              </button>
            ))}
          </div>
          <div className="table-wrap hris-table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Type</th>
                  <th>Start Date</th>
                  <th>End Date</th>
                  <th>Days</th>
                  <th>Status</th>
                  <th>Submitted</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredAbsenceRows.map((row) => {
                  const pending = row.approval_status === 'pending';
                  return (
                    <tr key={row.absence_request_id}>
                      <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                      <td>{displayFromCode(row.absence_type)}</td>
                      <td>{fullDate(row.absence_start_date)}</td>
                      <td>{fullDate(row.absence_end_date)}</td>
                      <td><strong>{dayCountFromHours(row.hours_requested)}</strong></td>
                      <td><StatusBadge status={row.approval_status} /></td>
                      <td>{fullDate(row.request_date)}</td>
                      <td>
                        {pending ? (
                          <div className="inline-action-pair">
                            <button type="button" disabled={workflowDisabled} onClick={() => openDecisionModal(row, 'approved')}>Approve</button>
                            <button type="button" disabled={workflowDisabled} onClick={() => openDecisionModal(row, 'denied')}>Deny</button>
                          </div>
                        ) : (
                          <span className="table-muted">-</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {!filteredAbsenceRows.length && <div className="empty-state">No PTO requests match the current filter.</div>}
          </div>
        </>
      )}

      <article className="panel">
        <PanelTitle title="PTO Balances" meta={`${formatNumber(data.pto?.count ?? ptoRows.length)} rows`} />
        {readiness.isLoading || data.__errors?.pto || ptoFallback ? (
          <DataTable
            rows={ptoRows}
            columns={tableColumns.pto}
            label="PTO balances"
            isLoading={readiness.isLoading}
            isFallback={ptoFallback}
            error={data.__errors?.pto}
          />
        ) : (
          <div className="table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Accrued Hours</th>
                  <th>Used Hours</th>
                  <th>Remaining</th>
                  <th>Usage</th>
                </tr>
              </thead>
              <tbody>
                {ptoRows.map((row) => {
                  const used = numberValue(row.hours_used_ytd);
                  const remaining = numberValue(row.ending_balance_hours);
                  return (
                    <tr key={row.pto_balance_id}>
                      <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                      <td>{formatNumber(row.hours_accrued_ytd)}</td>
                      <td>{formatNumber(row.hours_used_ytd)}</td>
                      <td><strong>{formatNumber(row.ending_balance_hours)}</strong></td>
                      <td><ProgressBar value={used} max={used + remaining || 1} label={`${row.worker_id} PTO usage`} /></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </article>
      <PtoRequestModal
        state={requestState}
        workers={activeWorkers}
        onClose={closeRequestModal}
        onFieldChange={updateRequestForm}
        onSave={saveRequest}
      />
      <PtoDecisionModal
        state={decisionState}
        onClose={closeDecisionModal}
        onFieldChange={updateDecisionForm}
        onSave={saveDecision}
      />
    </section>
  );
}

function departmentNameFromId(departments, departmentId) {
  const sourceId = String(departmentId || '').replace(/^ADPT-/, '');
  const match = departments.find((department) => department.department_id === sourceId);
  return match?.department_name || sourceId || 'Department pending';
}

function periodInfo(periodId) {
  const match = String(periodId || '').match(/(\d{4})-(\d{2})/);
  if (!match) return { label: periodId || 'Unplanned', quarter: 'Q4', month: 'Unknown' };
  const month = Number(match[2]);
  return {
    label: `${match[1]}-${match[2]}`,
    quarter: `Q${Math.max(1, Math.ceil(month / 3))}`,
    month: new Intl.DateTimeFormat('en-US', { month: 'short' }).format(new Date(Number(match[1]), month - 1, 1)),
  };
}

function varianceTone(value) {
  const number = numberValue(value);
  if (number > 0) return 'danger';
  if (number < 0) return 'good';
  return 'neutral';
}

function buildOpenRequisitionCards(openPositions, positions, departments) {
  const openRows = rowsOf(openPositions).length
    ? rowsOf(openPositions)
    : positions.filter(isOpenPosition).map((position) => ({ position }));
  return openRows.slice(0, 6).map((row, index) => {
    const position = row.position || row;
    const departmentName = row.department?.department_name || departmentNameFromId(departments, position.department_id);
    const stageIndex = index % 4;
    return {
      position,
      departmentName,
      priority: index < 2 ? 'High' : index < 4 ? 'Medium' : 'Low',
      stage: ['Applied', 'Screening', 'Interviewing', 'Offer'][stageIndex],
      candidateCount: Math.max(3, 6 + index * 4 + numberValue(position.planned_fte)),
      postedDate: position.opened_date || position.generated_at || '',
      recruiter: index % 2 ? 'Talent team' : 'HR operations',
      stageIndex,
    };
  });
}

function HiringTerminations({ data, readiness, lifecycleWorkflow, onOpenAction }) {
  const [activeTab, setActiveTab] = useState('requisitions');
  const [query, setQuery] = useState('');
  const [selectedTerminationWorkerId, setSelectedTerminationWorkerId] = useState('');
  const lifecycle = data.lifecycle || {};
  const terminationRows = rowsOf(lifecycle.termination_events);
  const workers = rowsOf(data.workers);
  const requisitions = rowsOf(data.talentRequisitions);
  const candidates = rowsOf(data.talentCandidates);
  const offers = rowsOf(data.talentOffers);
  const onboardingTasks = rowsOf(data.onboardingTasks);
  const requisitionLookup = new Map(requisitions.map((row) => [row.requisition_id, row]));
  const candidateLookup = new Map(candidates.map((row) => [row.candidate_id, row]));
  const workersFallback = fallbackFor(data, 'workers');
  const activeWorkers = workers.filter((worker) => String(worker.current_status || '').toLowerCase() === 'active');
  const selectedTerminationWorker = activeWorkers.find((worker) => worker.worker_id === selectedTerminationWorkerId) || activeWorkers[0] || null;
  const lifecycleFallback = fallbackFor(data, 'lifecycle');
  const workflowDisabled = readiness.isOffline || readiness.isLoading || workersFallback;
  const talentEndpointIssue = data.__errors?.talentRequisitions
    || data.__errors?.talentCandidates
    || data.__errors?.talentOffers
    || data.__errors?.onboardingTasks;
  const ytdTerminations = terminationRows.filter((row) => {
    const parsed = timestampMs(row.event_date);
    return parsed && new Date(parsed).getFullYear() === 2026;
  }).length || terminationRows.length;
  const visibleRequisitions = requisitions.filter((row) => textMatchesQuery([row.requisition_id, row.job_title, row.department_id, row.status, row.recruiter_name], query));
  const visibleCandidates = candidates.filter((row) => textMatchesQuery([row.candidate_id, row.first_name, row.last_name, row.email, row.candidate_stage, row.status], query));
  const visibleOffers = offers.filter((row) => textMatchesQuery([row.offer_id, row.candidate_id, row.offer_status, row.requisition_id], query));
  const visibleTasks = onboardingTasks.filter((row) => textMatchesQuery([row.task_id, row.task_name, row.task_category, row.assignee_label, row.task_status], query));
  const openReqs = requisitions.filter((row) => ['open', 'approved'].includes(normalizeText(row.status)));
  const pendingOffers = offers.filter((row) => ['draft', 'extended'].includes(normalizeText(row.offer_status)));
  const filledThisMonth = candidates.filter((row) => {
    const updatedAt = timestampMs(row.updated_at || row.generated_at || row.created_at);
    return normalizeText(row.status) === 'hired' && updatedAt && new Date(updatedAt).getMonth() === new Date().getMonth();
  });

  function renderEndpointWarning() {
    if (!talentEndpointIssue && !readiness.isOffline) return null;
    return (
      <div className="empty-state warning-state">
        {readiness.isOffline
          ? 'Offline preview mode cannot save Talent workflow rows.'
          : `Talent endpoint issue: ${talentEndpointIssue}`}
      </div>
    );
  }

  return (
    <section className="workforce-page talent-page">
      <div className="page-count-line">Manage requisitions, candidate pipeline, offers, onboarding, and offboarding workflows.</div>
      <section className="workforce-summary-grid">
        <WorkforceStatCard icon="positions" label="Open Reqs" value={formatNumber(openReqs.length)} note="Open or approved requisitions" />
        <WorkforceStatCard icon="workers" label="Candidates in Pipeline" value={formatNumber(candidates.filter((row) => normalizeText(row.status) === 'active').length)} note="Active candidate rows" tone="green" />
        <WorkforceStatCard icon="hiring" label="Offers Pending" value={formatNumber(pendingOffers.length)} note="Draft or extended offers" tone="amber" />
        <WorkforceStatCard icon="time" label="Filled This Month" value={formatNumber(filledThisMonth.length)} note={`${formatNumber(ytdTerminations)} terminations YTD`} tone="purple" />
      </section>

      <div className="module-tabs" aria-label="Hiring and termination views">
        <button type="button" className={activeTab === 'requisitions' ? 'active' : ''} onClick={() => setActiveTab('requisitions')}>Requisitions</button>
        <button type="button" className={activeTab === 'candidates' ? 'active' : ''} onClick={() => setActiveTab('candidates')}>Candidates</button>
        <button type="button" className={activeTab === 'offers' ? 'active' : ''} onClick={() => setActiveTab('offers')}>Offers</button>
        <button type="button" className={activeTab === 'onboarding' ? 'active' : ''} onClick={() => setActiveTab('onboarding')}>Onboarding</button>
        <button type="button" className={activeTab === 'terminations' ? 'active' : ''} onClick={() => setActiveTab('terminations')}>Termination Log</button>
      </div>
      <WorkforceToolbar searchValue={query} onSearchChange={setQuery} searchPlaceholder="Search talent pipeline...">
        <span className="toolbar-derived-note">Talent Foundation tables are CSV/JSON backed workflow rows</span>
      </WorkforceToolbar>

      {renderEndpointWarning()}

      {activeTab === 'requisitions' ? (
        <article className="panel">
          <PanelTitle title="Requisitions" meta={`${formatNumber(visibleRequisitions.length)} rows`} />
          <div className="table-wrap hris-table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Requisition</th>
                  <th>Department</th>
                  <th>Manager</th>
                  <th>Start</th>
                  <th>Salary</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {visibleRequisitions.map((row) => (
                  <tr key={row.requisition_id}>
                    <td><strong>{row.job_title}</strong><small className="table-note">{row.requisition_id} / {row.priority}</small></td>
                    <td>{row.department_id}</td>
                    <td>{row.hiring_manager_worker_id}</td>
                    <td>{fullDate(row.target_start_date)}</td>
                    <td>{formatMoney(row.salary_min)} - {formatMoney(row.salary_max)}</td>
                    <td><StatusBadge status={row.status} /></td>
                    <td className="row-action-cell">
                      <button type="button" disabled={workflowDisabled} onClick={() => onOpenAction?.('talent.addCandidate', { requisition: row, requisition_id: row.requisition_id })}>Add Candidate</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!visibleRequisitions.length && (
            <div className="empty-state">
              No requisitions yet. Use Create Requisition to write the first talent_requisitions row.
            </div>
          )}
        </article>
      ) : activeTab === 'candidates' ? (
        <article className="panel">
          <PanelTitle title="Candidate Pipeline" meta={`${formatNumber(visibleCandidates.length)} rows`} />
          <div className="table-wrap hris-table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Candidate</th>
                  <th>Requisition</th>
                  <th>Source</th>
                  <th>Stage</th>
                  <th>Status</th>
                  <th>Expected Salary</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {visibleCandidates.map((row) => {
                  const requisition = requisitionLookup.get(row.requisition_id) || {};
                  const isMutable = normalizeText(row.status) === 'active';
                  const canOffer = ['interviewing', 'offer'].includes(normalizeText(row.candidate_stage));
                  return (
                    <tr key={row.candidate_id}>
                      <td><strong>{row.first_name} {row.last_name}</strong><small className="table-note">{row.email} / {row.candidate_id}</small></td>
                      <td>{requisition.job_title || row.requisition_id}</td>
                      <td>{row.source}</td>
                      <td><StatusBadge status={row.candidate_stage} /></td>
                      <td><StatusBadge status={row.status} /></td>
                      <td>{formatMoney(row.expected_salary)}</td>
                      <td className="row-action-cell">
                        <button type="button" disabled={workflowDisabled || !isMutable} onClick={() => onOpenAction?.('talent.advanceCandidate', { candidate: row, row })}>Advance</button>
                        <button type="button" disabled={workflowDisabled || !isMutable} onClick={() => onOpenAction?.('talent.rejectCandidate', { candidate: row, row })}>Reject</button>
                        <button type="button" disabled={workflowDisabled || !isMutable || !canOffer} onClick={() => onOpenAction?.('talent.extendOffer', { candidate: row, row })}>Extend Offer</button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!visibleCandidates.length && <div className="empty-state">No candidates yet. Add Candidate writes to talent_candidates after a guarded preview.</div>}
        </article>
      ) : activeTab === 'offers' ? (
        <article className="panel">
          <PanelTitle title="Offers" meta={`${formatNumber(visibleOffers.length)} rows`} />
          <div className="table-wrap hris-table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Offer</th>
                  <th>Candidate</th>
                  <th>Salary</th>
                  <th>Start</th>
                  <th>Expires</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {visibleOffers.map((row) => {
                  const candidate = candidateLookup.get(row.candidate_id) || {};
                  const isDecidable = ['draft', 'extended'].includes(normalizeText(row.offer_status));
                  return (
                    <tr key={row.offer_id}>
                      <td><strong>{row.offer_id}</strong><small className="table-note">{row.offer_letter_template}</small></td>
                      <td>{candidate.first_name ? `${candidate.first_name} ${candidate.last_name}` : row.candidate_id}</td>
                      <td>{formatMoney(row.offer_salary)}</td>
                      <td>{fullDate(row.start_date)}</td>
                      <td>{fullDate(row.offer_expiration_date)}</td>
                      <td><StatusBadge status={row.offer_status} /></td>
                      <td className="row-action-cell">
                        <button type="button" disabled={workflowDisabled || !isDecidable} onClick={() => onOpenAction?.('talent.acceptOffer', { offer: row, row })}>Accept</button>
                        <button type="button" disabled={workflowDisabled || !isDecidable} onClick={() => onOpenAction?.('talent.declineOffer', { offer: row, row })}>Decline</button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!visibleOffers.length && <div className="empty-state">No offers yet. Extend Offer writes to talent_offers and updates the candidate stage.</div>}
        </article>
      ) : activeTab === 'onboarding' ? (
        <article className="panel">
          <PanelTitle title="Onboarding Tasks" meta={`${formatNumber(visibleTasks.length)} rows`} />
          <div className="table-wrap hris-table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Task</th>
                  <th>Person</th>
                  <th>Assignee</th>
                  <th>Due</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {visibleTasks.map((row) => {
                  const candidate = candidateLookup.get(row.candidate_id) || {};
                  const isOpen = ['open', 'in progress'].includes(normalizeText(row.task_status));
                  return (
                    <tr key={row.task_id}>
                      <td><strong>{row.task_name}</strong><small className="table-note">{row.task_category} / {row.task_id}</small></td>
                      <td>{candidate.first_name ? `${candidate.first_name} ${candidate.last_name}` : row.worker_id || row.candidate_id || row.offer_id}</td>
                      <td>{row.assignee_label}</td>
                      <td>{fullDate(row.due_date)}</td>
                      <td><StatusBadge status={row.task_status} /></td>
                      <td className="row-action-cell">
                        <button type="button" disabled={workflowDisabled || !isOpen} onClick={() => onOpenAction?.('talent.completeOnboarding', { task: row, row })}>Complete</button>
                        <button type="button" disabled={workflowDisabled} onClick={() => onOpenAction?.('talent.remindOnboarding', { task: row, row })}>Send Reminder</button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!visibleTasks.length && <div className="empty-state">No onboarding tasks yet. Create Onboarding Task writes to onboarding_tasks.</div>}
        </article>
      ) : (
        <>
          <article className="panel lifecycle-entry-panel">
            <PanelTitle title="Terminate Worker Workflow" meta="guarded preview and commit" />
            <div className="workflow-inline-form">
              <label>
                <span>Active worker</span>
                <select
                  value={selectedTerminationWorker?.worker_id || ''}
                  disabled={workflowDisabled || !activeWorkers.length}
                  onChange={(event) => setSelectedTerminationWorkerId(event.target.value)}
                >
                  {activeWorkers.map((worker) => (
                    <option value={worker.worker_id} key={worker.worker_id}>
                      {workerName(worker)} / {worker.worker_id}
                    </option>
                  ))}
                </select>
              </label>
              <button
                type="button"
                className="primary"
                disabled={workflowDisabled || !selectedTerminationWorker}
                onClick={() => lifecycleWorkflow.onOpen('termination', selectedTerminationWorker)}
              >
                Start termination workflow
              </button>
              <span>{workflowDisabled ? 'Connect to FastAPI real data before committing lifecycle changes.' : 'Uses the shared worker termination workflow.'}</span>
            </div>
          </article>
          <div className="table-wrap hris-table-wrap">
            <table className="hris-data-table">
              <thead>
                <tr>
                  <th>Worker</th>
                  <th>Event Date</th>
                  <th>Last Day</th>
                  <th>Type</th>
                  <th>Reason</th>
                  <th>Rehire Eligible</th>
                </tr>
              </thead>
              <tbody>
                {terminationRows.map((row) => (
                  <tr key={row.termination_event_id}>
                    <td>{row.worker_id}</td>
                    <td>{fullDate(row.event_date)}</td>
                    <td>{fullDate(row.last_day_worked)}</td>
                    <td>{displayFromCode(row.termination_type)}</td>
                    <td>{displayFromCode(row.termination_reason)}</td>
                    <td><StatusBadge status={row.eligible_for_rehire === 'true' ? 'eligible' : 'not eligible'} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      <WorkerLifecyclePanel
        data={data}
        readiness={readiness}
        state={lifecycleWorkflow.state}
        workflowDisabled={workflowDisabled}
        onClose={lifecycleWorkflow.onClose}
        onFieldChange={lifecycleWorkflow.onFieldChange}
        onPreview={lifecycleWorkflow.onPreview}
        onCommit={lifecycleWorkflow.onCommit}
      />
    </section>
  );
}

function buildCourseSummaries(trainingRows, workerCount) {
  const grouped = new Map();
  trainingRows.forEach((row) => {
    const key = row.course_code || row.course_name;
    const course = grouped.get(key) || {
      key,
      courseName: row.course_name || key,
      required: row.required_for_controlled_role === 'true',
      completedWorkers: new Set(),
      totalRows: 0,
      overdue: 0,
      upcoming: 0,
      expirationDate: row.expiration_date,
    };
    if (row.training_status === 'complete') course.completedWorkers.add(row.worker_id);
    if ((timestampMs(row.expiration_date) || Infinity) < Date.now()) course.overdue += 1;
    if ((timestampMs(row.expiration_date) || Infinity) < Date.now() + 90 * 24 * 60 * 60 * 1000) course.upcoming += 1;
    course.totalRows += 1;
    course.expirationDate = row.expiration_date || course.expirationDate;
    grouped.set(key, course);
  });
  return Array.from(grouped.values()).map((course) => ({
    ...course,
    completedCount: course.completedWorkers.size,
    eligibleCount: workerCount || course.totalRows,
    completionRate: percentNumber(course.completedWorkers.size, workerCount || course.totalRows || 1),
  })).sort((a, b) => a.courseName.localeCompare(b.courseName));
}

function TrainingCompliance({ data, readiness, onOpenAction }) {
  const trainingRows = rowsOf(data.training);
  const courseRows = rowsOf(data.trainingCourses);
  const assignmentRows = rowsOf(data.trainingAssignments);
  const reminderRows = rowsOf(data.trainingReminders);
  const certificationRows = rowsOf(data.trainingCertifications);
  const workers = rowsOf(data.workers);
  const workerLookup = workersById(workers);
  const [activeTab, setActiveTab] = useState('catalog');
  const trainingFallback = fallbackFor(data, 'training') && fallbackFor(data, 'trainingCourses');
  const workflowDisabled = Boolean(readiness.isOffline || readiness.isLoading || fallbackFor(data, 'trainingCourses') || fallbackFor(data, 'workers'));
  const derivedCourseSummaries = buildCourseSummaries(trainingRows, workers.length || new Set(trainingRows.map((row) => row.worker_id)).size);
  const courses = courseRows.length ? courseRows : derivedCourseSummaries.map((course) => ({
    course_id: course.key,
    course_code: course.key,
    course_title: course.courseName,
    course_type: course.required ? 'Compliance' : 'Professional Development',
    required: course.required ? 'true' : 'false',
    status: 'Active',
    source_kind: 'derived',
    completion_count: String(course.completedCount),
    overdue_count: String(course.overdue),
  }));
  const completedTraining = trainingRows.filter((row) => normalizeText(row.training_status) === 'complete').length;
  const completedAssignments = assignmentRows.filter((row) => normalizeText(row.assignment_status) === 'completed').length;
  const totalCompletionRows = Math.max(1, trainingRows.length + assignmentRows.length);
  const overallRate = percentNumber(completedTraining + completedAssignments, totalCompletionRows);
  const todayMs = timestampMs(todayIsoDate());
  const overdueAssignments = assignmentRows.filter((row) => (
    !['completed', 'cancelled'].includes(normalizeText(row.assignment_status))
    && timestampMs(row.due_date)
    && timestampMs(row.due_date) < todayMs
  )).length;
  const expiredTraining = trainingRows.filter((row) => (
    normalizeText(row.training_status) !== 'complete'
    && timestampMs(row.expiration_date)
    && timestampMs(row.expiration_date) < todayMs
  )).length;
  const upcomingCerts = certificationRows.filter((row) => {
    const expires = timestampMs(row.expiration_date);
    return expires && expires >= todayMs && expires <= todayMs + 30 * 24 * 60 * 60 * 1000;
  }).length;
  const completedMatrixRows = [
    ...assignmentRows.map((row) => ({
      id: row.assignment_id,
      worker_id: row.worker_id,
      course: row.course_title || row.course_id,
      status: row.assignment_status,
      completed: row.completion_date,
      due_or_expires: row.due_date,
      source: 'Assignment',
    })),
    ...trainingRows.map((row) => ({
      id: row.training_record_id,
      worker_id: row.worker_id,
      course: row.course_name || row.course_code,
      status: row.training_status,
      completed: row.completion_date,
      due_or_expires: row.expiration_date,
      source: 'Generated source',
    })),
  ];
  const tabs = [
    ['catalog', 'Course Catalog', courses.length],
    ['assignments', 'Assignments', assignmentRows.length],
    ['matrix', 'Completion Matrix', completedMatrixRows.length],
    ['certifications', 'Certifications', certificationRows.length],
    ['reminders', 'Reminder Log', reminderRows.length],
  ];

  return (
    <section className="workforce-page talent-page">
      <div className="page-count-line">Track training completions, certifications, and compliance status.</div>
      <section className="workforce-summary-grid">
        <WorkforceStatCard icon="training" label="Overall Compliance Rate" value={`${Math.round(overallRate)}%`} note="Required and optional courses" tone="amber" />
        <WorkforceStatCard icon="training" label="Active Courses" value={formatNumber(courses.filter((course) => normalizeText(course.status) === 'active').length)} note={`${formatNumber(courses.filter((course) => course.required === 'true' || course.required === true).length)} required`} />
        <WorkforceStatCard icon="time" label="Overdue Completions" value={formatNumber(overdueAssignments + expiredTraining)} note="Assignments and generated source rows" tone="red" />
        <WorkforceStatCard icon="calendar" label="Expiring Certifications" value={formatNumber(upcomingCerts)} note="Within 30 days" tone="amber" />
      </section>
      {readiness.isLoading || data.__errors?.training || trainingFallback ? (
        <DataTable
          rows={trainingRows}
          columns={tableColumns.training}
          label="training"
          isLoading={readiness.isLoading}
          isFallback={trainingFallback}
          error={data.__errors?.training}
        />
      ) : (
        <>
          <div className="module-tabs" aria-label="Training views">
            {tabs.map(([tabId, label, count]) => (
              <button type="button" className={activeTab === tabId ? 'active' : ''} onClick={() => setActiveTab(tabId)} key={tabId}>
                {label} <span>{formatNumber(count)}</span>
              </button>
            ))}
          </div>
          {workflowDisabled && <div className="empty-state warning-state">Training mutations require connected FastAPI data. Offline/mock preview can browse only.</div>}
          {activeTab === 'catalog' && (
            <section className="course-card-grid">
              {courses.map((course) => {
                const required = course.required === 'true' || course.required === true;
                const isWorkflowCourse = course.source_kind !== 'generated' && course.source_kind !== 'derived';
                const canAssign = !workflowDisabled && isWorkflowCourse && ['active', 'draft'].includes(normalizeText(course.status));
                return (
                  <article className="course-card" key={course.course_id || course.course_code}>
                    <div className="benefit-plan-heading">
                      <span className={`benefit-category ${required ? 'health' : 'dental'}`}>{course.course_type || (required ? 'Compliance' : 'Development')}</span>
                      {required && <span className="level-pill">Required</span>}
                      <span className="level-pill">{course.source_kind || 'workflow'}</span>
                    </div>
                    <h2>{course.course_title || course.course_name || course.course_code}</h2>
                    <span className="course-date">{course.course_code || course.course_id} / {course.delivery_method || 'Training course'}</span>
                    <div className="metric-list compact">
                      <div><span>Status</span><strong><StatusBadge status={course.status || 'Active'} /></strong></div>
                      <div><span>Provider</span><strong>{valueOrDash(course.provider)}</strong></div>
                      <div><span>Duration</span><strong>{course.duration_minutes ? `${course.duration_minutes} min` : 'not set'}</strong></div>
                      <div><span>Overdue</span><strong>{formatNumber(course.overdue_count || 0)}</strong></div>
                    </div>
                    <div className="course-footer row-action-cluster">
                      <button
                        type="button"
                        onClick={() => onOpenAction?.('training.assignCourse', { course, course_id: course.course_id })}
                        disabled={!canAssign}
                        title={canAssign ? 'Assign this course' : 'Assignment requires a workflow-backed active/draft course and connected data.'}
                      >
                        Assign Course
                      </button>
                      <button type="button" disabled title="Edit Course requires a future approved course-change workflow.">Edit Course</button>
                    </div>
                  </article>
                );
              })}
              {!courses.length && <div className="empty-state">No training courses are available yet. Use Add Course to create the first workflow-backed catalog row.</div>}
            </section>
          )}
          {activeTab === 'assignments' && (
            <article className="panel">
              <PanelTitle title="Course Assignments" meta={`${formatNumber(assignmentRows.length)} assignments`} />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Employee</th>
                      <th>Course</th>
                      <th>Due Date</th>
                      <th>Status</th>
                      <th>Completed</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {assignmentRows.map((assignment) => {
                      const status = normalizeText(assignment.assignment_status);
                      const isClosed = ['completed', 'cancelled'].includes(status);
                      return (
                        <tr key={assignment.assignment_id}>
                          <td><EmployeeIdentity worker={workerLookup.get(assignment.worker_id) || { worker_id: assignment.worker_id }} /></td>
                          <td>{assignment.course_title || assignment.course_id}<small>{assignment.assignment_id}</small></td>
                          <td>{fullDate(assignment.due_date)}</td>
                          <td><StatusBadge status={assignment.assignment_status} /></td>
                          <td>{fullDate(assignment.completion_date)}</td>
                          <td>
                            <div className="row-action-cluster">
                              <button
                                type="button"
                                onClick={() => onOpenAction?.('training.markComplete', { assignment })}
                                disabled={workflowDisabled || isClosed}
                                title={isClosed ? 'Closed assignments cannot be completed again.' : 'Mark assignment complete'}
                              >
                                Mark Complete
                              </button>
                              <button
                                type="button"
                                onClick={() => onOpenAction?.('training.sendReminder', { assignment })}
                                disabled={workflowDisabled || isClosed}
                                title={isClosed ? 'Closed assignments do not need reminders.' : 'Record a reminder event'}
                              >
                                Send Reminder
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                    {!assignmentRows.length && (
                      <tr><td colSpan="6"><div className="empty-state">No course assignments yet. Use Assign Course after creating a workflow-backed course.</div></td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </article>
          )}
          {activeTab === 'matrix' && (
            <article className="panel">
              <PanelTitle title="Completion Matrix" meta={`${formatNumber(completedMatrixRows.length)} records`} />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Employee</th>
                      <th>Course</th>
                      <th>Status</th>
                      <th>Completed</th>
                      <th>Due / Expires</th>
                      <th>Source</th>
                    </tr>
                  </thead>
                  <tbody>
                    {completedMatrixRows.map((row) => (
                      <tr key={`${row.source}-${row.id}`}>
                        <td><EmployeeIdentity worker={workerLookup.get(row.worker_id) || { worker_id: row.worker_id }} /></td>
                        <td>{row.course}</td>
                        <td><StatusBadge status={row.status} /></td>
                        <td>{fullDate(row.completed)}</td>
                        <td>{fullDate(row.due_or_expires)}</td>
                        <td>{row.source}</td>
                      </tr>
                    ))}
                    {!completedMatrixRows.length && (
                      <tr><td colSpan="6"><div className="empty-state">No completion records or assignments are available yet.</div></td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </article>
          )}
          {activeTab === 'certifications' && (
            <article className="panel">
              <PanelTitle title="Employee Certifications" meta={`${formatNumber(certificationRows.length)} certifications`} />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Employee</th>
                      <th>Certification</th>
                      <th>Issuer</th>
                      <th>Issued</th>
                      <th>Expires</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {certificationRows.map((certification) => (
                      <tr key={certification.certification_id}>
                        <td><EmployeeIdentity worker={workerLookup.get(certification.worker_id) || { worker_id: certification.worker_id }} /></td>
                        <td>{certification.certification_name}<small>{certification.certification_id}</small></td>
                        <td>{valueOrDash(certification.issuing_body)}</td>
                        <td>{fullDate(certification.issue_date)}</td>
                        <td>{fullDate(certification.expiration_date)}</td>
                        <td><StatusBadge status={certification.status} /></td>
                        <td>
                          <button
                            type="button"
                            onClick={() => onOpenAction?.('training.renewCertification', { certification })}
                            disabled={readiness.isOffline || readiness.isLoading}
                            title="Renew this certification through the workflow"
                          >
                            Renew Certification
                          </button>
                        </td>
                      </tr>
                    ))}
                    {!certificationRows.length && (
                      <tr><td colSpan="7"><div className="empty-state">No employee certifications are available yet. Use Add Certification to record one.</div></td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </article>
          )}
          {activeTab === 'reminders' && (
            <article className="panel">
              <PanelTitle title="Reminder Log" meta={`${formatNumber(reminderRows.length)} recorded reminders`} />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Reminder</th>
                      <th>Employee</th>
                      <th>Course</th>
                      <th>Channel</th>
                      <th>Recorded</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reminderRows.map((reminder) => (
                      <tr key={reminder.reminder_event_id}>
                        <td>{reminder.reminder_event_id}</td>
                        <td><EmployeeIdentity worker={workerLookup.get(reminder.worker_id) || { worker_id: reminder.worker_id }} /></td>
                        <td>{reminder.course_id}</td>
                        <td>{reminder.reminder_channel}</td>
                        <td>{formatTimestamp(reminder.reminder_timestamp)}</td>
                        <td><StatusBadge status={reminder.delivery_status || 'recorded'} /></td>
                      </tr>
                    ))}
                    {!reminderRows.length && (
                      <tr><td colSpan="6"><div className="empty-state">No reminder events have been recorded yet.</div></td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </article>
          )}
        </>
      )}
    </section>
  );
}

function buildHeadcountRows(headcountRows, departments, positions) {
  const rowsByDepartment = new Map();
  departments.forEach((department) => {
    rowsByDepartment.set(department.department_id, {
      department,
      current: positions.filter((position) => position.department_id === department.department_id && position.position_status === 'filled').length,
      q1: 0,
      q2: 0,
      q3: 0,
      q4: 0,
      approved: department.is_active !== 'false',
    });
  });
  headcountRows.forEach((row) => {
    const departmentId = row.source_department_id || String(row.adaptive_department_id || '').replace(/^ADPT-/, '');
    if (!rowsByDepartment.has(departmentId)) {
      rowsByDepartment.set(departmentId, {
        department: { department_id: departmentId, department_name: departmentNameFromId(departments, departmentId) },
        current: 0,
        q1: 0,
        q2: 0,
        q3: 0,
        q4: 0,
        approved: row.record_status === 'active',
      });
    }
    const target = rowsByDepartment.get(departmentId);
    const quarter = periodInfo(row.planning_period_id).quarter.toLowerCase();
    target[quarter] += numberValue(row.planned_headcount);
  });
  return Array.from(rowsByDepartment.values()).map((row) => ({
    ...row,
    q1: row.q1 || row.current,
    q2: row.q2 || row.q1 || row.current,
    q3: row.q3 || row.q2 || row.current,
    q4: row.q4 || row.q3 || row.current,
  })).sort((a, b) => String(a.department.department_name).localeCompare(String(b.department.department_name)));
}

function HeadcountPlanning({ data, readiness, onOpenAction }) {
  const headcountRows = rowsOf(data.headcount);
  const planRows = rowsOf(data.headcountPlans);
  const planLineRows = rowsOf(data.headcountPlanLines);
  const departments = rowsOf(data.departments);
  const positions = rowsOf(data.positions);
  const [activeView, setActiveView] = useState('Plan Table');
  const workflowRows = planLineRows.map((line) => ({
    department: {
      department_id: line.department_id,
      department_name: line.department_name || departmentNameFromId(departments, line.department_id),
    },
    plan: planRows.find((plan) => plan.plan_id === line.plan_id) || {},
    line,
    current: numberValue(line.baseline_headcount),
    q1: numberValue(line.q1_target),
    q2: numberValue(line.q2_target),
    q3: numberValue(line.q3_target),
    q4: numberValue(line.q4_target),
    approved: normalizeText(planRows.find((plan) => plan.plan_id === line.plan_id)?.status) === 'approved',
  }));
  const rows = workflowRows.length ? workflowRows : buildHeadcountRows(headcountRows, departments, positions);
  const current = rows.reduce((total, row) => total + row.current, 0);
  const q4 = rows.reduce((total, row) => total + row.q4, 0);
  const approved = rows.filter((row) => row.approved).length;
  const activePlan = planRows[0] || {};
  const views = ['Plan Table', 'Chart View', 'Approval Status', 'Historical Comparison'];

  return (
    <section className="workforce-page planning-page">
      <div className="page-count-line">
        {workflowRows.length ? 'Workflow-backed headcount plans with editable line actions.' : 'Adaptive-derived headcount targets; create a workflow plan to edit lines.'}
      </div>
      <section className="workforce-summary-grid">
        <WorkforceStatCard icon="workers" label="Current Headcount" value={formatNumber(current)} note="Filled source positions" />
        <WorkforceStatCard icon="headcount" label="Q4 Target" value={formatNumber(q4)} note={workflowRows.length ? 'Workflow plan lines' : 'Adaptive-like plan rows'} />
        <WorkforceStatCard icon="hiring" label="Net New Hires" value={`+${formatNumber(Math.max(0, q4 - current))}`} note="Q4 target minus current" tone="green" />
        <WorkforceStatCard icon="administration" label="Approved Depts" value={`${formatNumber(approved)}/${formatNumber(rows.length)}`} note="Derived approval state" tone="amber" />
      </section>
      {readiness.isLoading || (data.__errors?.headcount && !workflowRows.length) || (fallbackFor(data, 'headcount') && !workflowRows.length) ? (
        <DataTable
          rows={headcountRows}
          columns={tableColumns.headcount}
          label="headcount planning"
          isLoading={readiness.isLoading}
          isFallback={fallbackFor(data, 'headcount')}
          error={data.__errors?.headcount}
        />
      ) : (
        <>
          <div className="module-tabs" aria-label="Headcount planning views">
            {views.map((view) => (
              <button type="button" className={activeView === view ? 'active' : ''} onClick={() => setActiveView(view)} key={view}>{view}</button>
            ))}
          </div>
          {activeView === 'Plan Table' && (
            <div className="table-wrap hris-table-wrap">
              <table className="hris-data-table">
                <thead>
                  <tr>
                    <th>Department</th>
                    <th>Plan</th>
                    <th>Current</th>
                    <th>Q1 Target</th>
                    <th>Q2 Target</th>
                    <th>Q3 Target</th>
                    <th>Q4 Target</th>
                    <th>Net New</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={`${row.plan?.plan_id || 'adaptive'}-${row.department.department_id}`}>
                      <td><strong>{row.department.department_name || row.department.department_id}</strong></td>
                      <td>{row.plan?.plan_name || 'Adaptive baseline'}</td>
                      <td>{formatNumber(row.current)}</td>
                      {[row.q1, row.q2, row.q3, row.q4].map((value, index) => (
                        <td key={`${row.department.department_id}-q${index + 1}`}>
                          <input className="readonly-plan-input" value={formatNumber(value)} readOnly disabled aria-label="Headcount target" />
                        </td>
                      ))}
                      <td><strong className={row.q4 >= row.current ? 'positive-value' : 'negative-value'}>{row.q4 - row.current >= 0 ? '+' : ''}{formatNumber(row.q4 - row.current)}</strong></td>
                      <td><StatusBadge status={row.plan?.status || (row.approved ? 'approved' : 'baseline')} /></td>
                      <td>
                        {row.line ? (
                          <button type="button" className="table-action" onClick={() => onOpenAction?.('headcount.editLine', { plan: row.plan, line: row.line })}>Edit line</button>
                        ) : (
                          <button type="button" className="table-action" onClick={() => onOpenAction?.('headcount.createPlan')}>Create plan</button>
                        )}
                      </td>
                    </tr>
                  ))}
                  <tr>
                    <td><strong>Total</strong></td>
                    <td />
                    <td>{formatNumber(current)}</td>
                    <td>{formatNumber(rows.reduce((total, row) => total + row.q1, 0))}</td>
                    <td>{formatNumber(rows.reduce((total, row) => total + row.q2, 0))}</td>
                    <td>{formatNumber(rows.reduce((total, row) => total + row.q3, 0))}</td>
                    <td>{formatNumber(q4)}</td>
                    <td><strong className="positive-value">+{formatNumber(Math.max(0, q4 - current))}</strong></td>
                    <td />
                    <td />
                  </tr>
                </tbody>
              </table>
            </div>
          )}
          {activeView === 'Chart View' && <DepartmentBudgetChart rows={rows.map((row) => ({ departmentId: row.department.department_id, departmentName: row.department.department_name, budgeted: row.q4, actual: row.current }))} />}
          {activeView === 'Approval Status' && (
            <article className="panel">
              <PanelTitle title="Approval Status" meta={`${formatNumber(planRows.length)} workflow plan(s)`} />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead><tr><th>Plan</th><th>Fiscal Year</th><th>Status</th><th>Lines</th><th>Actions</th></tr></thead>
                  <tbody>
                    {planRows.map((plan) => (
                      <tr key={plan.plan_id}>
                        <td><strong>{plan.plan_name}</strong><small>{plan.plan_id}</small></td>
                        <td>{plan.fiscal_year}</td>
                        <td><StatusBadge status={plan.status} /></td>
                        <td>{formatNumber(plan.line_count || planLineRows.filter((line) => line.plan_id === plan.plan_id).length)}</td>
                        <td>
                          <button type="button" className="table-action" onClick={() => onOpenAction?.('headcount.submit', { plan })}>Submit</button>
                          <button type="button" className="table-action" onClick={() => onOpenAction?.('headcount.approve', { plan })}>Approve</button>
                          <button type="button" className="table-action" onClick={() => onOpenAction?.('headcount.reject', { plan })}>Reject</button>
                        </td>
                      </tr>
                    ))}
                    {!planRows.length && <tr><td colSpan="5"><div className="empty-state">No workflow headcount plans yet. Create a plan to start approval tracking.</div></td></tr>}
                  </tbody>
                </table>
              </div>
            </article>
          )}
          {activeView === 'Historical Comparison' && (
            <article className="panel">
              <PanelTitle title="Historical Comparison" meta="Current plan compared with Adaptive baseline" />
              <div className="preview-grid">
                <div><span>Active Plan</span><strong>{activePlan.plan_name || 'None'}</strong><small>{activePlan.plan_id || 'Create a plan to compare'}</small></div>
                <div><span>Workflow Lines</span><strong>{formatNumber(planLineRows.length)}</strong><small>headcount_plan_lines</small></div>
                <div><span>Adaptive Rows</span><strong>{formatNumber(headcountRows.length)}</strong><small>adaptive_headcount_plan</small></div>
                <div><span>Q4 Delta</span><strong>{formatNumber(q4 - current)}</strong><small>target minus current</small></div>
              </div>
            </article>
          )}
        </>
      )}
    </section>
  );
}

function buildLaborBudgetRows(laborBudgetRows, planActualRows, departments) {
  const grouped = new Map();
  laborBudgetRows.forEach((row) => {
    const departmentId = String(row.adaptive_department_id || '').replace(/^ADPT-/, '') || row.source_department_id || 'unknown';
    const current = grouped.get(departmentId) || {
      departmentId,
      departmentName: departmentNameFromId(departments, departmentId),
      budgeted: 0,
      actual: 0,
    };
    current.budgeted += numberValue(row.total_department_budget || row.labor_budget_amount);
    grouped.set(departmentId, current);
  });
  planActualRows.forEach((row) => {
    const departmentId = row.source_department_id || String(row.adaptive_department_id || '').replace(/^ADPT-/, '') || 'unknown';
    const current = grouped.get(departmentId) || {
      departmentId,
      departmentName: departmentNameFromId(departments, departmentId),
      budgeted: 0,
      actual: 0,
    };
    current.actual += numberValue(row.actual_labor_cost);
    grouped.set(departmentId, current);
  });
  return Array.from(grouped.values()).map((row) => {
    const actual = row.actual || row.budgeted * 0.98;
    const variance = row.budgeted - actual;
    const used = percentNumber(actual, row.budgeted || 1);
    return {
      ...row,
      actual,
      variance,
      used,
      status: used > 100 ? 'over budget' : used > 92 ? 'near limit' : 'on track',
    };
  }).sort((a, b) => b.budgeted - a.budgeted);
}

function DepartmentBudgetChart({ rows }) {
  const maxValue = Math.max(1, ...rows.flatMap((row) => [row.budgeted, row.actual]));
  return (
    <article className="panel compensation-chart-panel">
      <div className="dashboard-panel-heading">
        <div>
          <h2>Budget vs Actual by Department</h2>
          <span>Figures from Adaptive-like budget and plan/actual rows.</span>
        </div>
      </div>
      <div className="comparison-bar-chart">
        {rows.slice(0, 8).map((row) => (
          <div className="comparison-bar-column" key={row.departmentId}>
            <div className="comparison-bars">
              <span className="budgeted" style={{ height: `${Math.max(8, (row.budgeted / maxValue) * 100)}%` }} title={`Budgeted ${formatMoney(row.budgeted)}`} />
              <span className="actual" style={{ height: `${Math.max(8, (row.actual / maxValue) * 100)}%` }} title={`Actual ${formatMoney(row.actual)}`} />
            </div>
            <small>{row.departmentName.slice(0, 8)}</small>
          </div>
        ))}
      </div>
      <div className="dashboard-chart-legend">
        <span><i className="legend-dot budgeted" /> Budgeted</span>
        <span><i className="legend-dot actual" /> Actual</span>
      </div>
    </article>
  );
}

function LaborBudget({ data, readiness, onOpenAction }) {
  const laborBudgetRows = rowsOf(data.laborBudget);
  const budgetRows = rowsOf(data.laborBudgets);
  const budgetLineRows = rowsOf(data.laborBudgetLines);
  const planActualRows = rowsOf(data.planActual);
  const departments = rowsOf(data.departments);
  const workflowRows = budgetLineRows.map((line) => ({
    departmentId: line.department_id,
    departmentName: line.department_name || departmentNameFromId(departments, line.department_id),
    budget: budgetRows.find((budget) => budget.budget_id === line.budget_id) || {},
    line,
    budgeted: numberValue(line.total_budget),
    actual: planActualRows
      .filter((row) => row.source_department_id === line.department_id)
      .reduce((total, row) => total + numberValue(row.actual_labor_cost), 0),
  })).map((row) => {
    const actual = row.actual || row.budgeted * 0.98;
    const variance = row.budgeted - actual;
    const used = percentNumber(actual, row.budgeted || 1);
    return { ...row, actual, variance, used, status: used > 100 ? 'over budget' : used > 92 ? 'near limit' : 'on track' };
  });
  const rows = workflowRows.length ? workflowRows : buildLaborBudgetRows(laborBudgetRows, planActualRows, departments);
  const totalBudgeted = rows.reduce((total, row) => total + row.budgeted, 0);
  const totalActual = rows.reduce((total, row) => total + row.actual, 0);
  const variance = totalBudgeted - totalActual;
  const [activeView, setActiveView] = useState('Budget Table');

  return (
    <section className="workforce-page planning-page">
      <div className="page-count-line">{workflowRows.length ? 'Workflow-backed labor budgets with editable line actions.' : 'Adaptive-derived budget vs actual labor spend by department.'}</div>
      <section className="workforce-summary-grid benefits-summary-grid">
        <WorkforceStatCard icon="budget" label="Total Budgeted" value={formatMoney(totalBudgeted)} note={workflowRows.length ? 'Workflow budget lines' : 'Adaptive-like budget'} />
        <WorkforceStatCard icon="payroll" label="Total Actual" value={formatMoney(totalActual)} note="Plan/actual bridge rows" />
        <WorkforceStatCard icon="variance" label="Variance" value={`${variance >= 0 ? '+' : ''}${formatMoney(variance)}`} note={variance >= 0 ? 'Under budget' : 'Over budget'} tone={variance >= 0 ? 'green' : 'red'} />
      </section>
      {readiness.isLoading || (data.__errors?.laborBudget && !workflowRows.length) || (fallbackFor(data, 'laborBudget') && !workflowRows.length) ? (
        <DataTable
          rows={laborBudgetRows}
          columns={tableColumns.laborBudget}
          label="labor budget"
          isLoading={readiness.isLoading}
          isFallback={fallbackFor(data, 'laborBudget')}
          error={data.__errors?.laborBudget}
        />
      ) : (
        <>
          <div className="module-tabs" aria-label="Labor budget views">
            {['Budget Table', 'Chart View', 'Approval Status'].map((view) => (
              <button type="button" className={activeView === view ? 'active' : ''} onClick={() => setActiveView(view)} key={view}>{view}</button>
            ))}
          </div>
          {activeView === 'Chart View' && <DepartmentBudgetChart rows={rows} />}
          {activeView === 'Budget Table' && (
            <article className="panel">
              <PanelTitle title="Department Breakdown" meta="YTD through loaded periods" />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead>
                    <tr>
                      <th>Department</th>
                      <th>Budget</th>
                      <th>Budgeted</th>
                      <th>Actual</th>
                      <th>Variance</th>
                      <th>% Used</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr key={`${row.budget?.budget_id || 'adaptive'}-${row.departmentId}`}>
                        <td><strong>{row.departmentName}</strong></td>
                        <td>{row.budget?.budget_name || 'Adaptive baseline'}</td>
                        <td>{formatMoney(row.budgeted)}</td>
                        <td>{formatMoney(row.actual)}</td>
                        <td><strong className={row.variance >= 0 ? 'positive-value' : 'negative-value'}>{row.variance >= 0 ? '+' : ''}{formatMoney(row.variance)}</strong></td>
                        <td><ProgressBar value={row.actual} max={row.budgeted || 1} label={`${row.departmentName} budget used`} /></td>
                        <td><StatusBadge status={row.status} /></td>
                        <td>
                          {row.line ? (
                            <button type="button" className="table-action" onClick={() => onOpenAction?.('labor.updateLine', { budget: row.budget, line: row.line })}>Update line</button>
                          ) : (
                            <button type="button" className="table-action" onClick={() => onOpenAction?.('labor.createBudget')}>Create budget</button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </article>
          )}
          {activeView === 'Approval Status' && (
            <article className="panel">
              <PanelTitle title="Approval Status" meta={`${formatNumber(budgetRows.length)} workflow budget(s)`} />
              <div className="table-wrap">
                <table className="hris-data-table">
                  <thead><tr><th>Budget</th><th>Fiscal Year</th><th>Status</th><th>Total</th><th>Actions</th></tr></thead>
                  <tbody>
                    {budgetRows.map((budget) => (
                      <tr key={budget.budget_id}>
                        <td><strong>{budget.budget_name}</strong><small>{budget.budget_id}</small></td>
                        <td>{budget.fiscal_year}</td>
                        <td><StatusBadge status={budget.status} /></td>
                        <td>{formatMoney(budget.total_budget)}</td>
                        <td>
                          <button type="button" className="table-action" onClick={() => onOpenAction?.('labor.submit', { budget })}>Submit</button>
                          <button type="button" className="table-action" onClick={() => onOpenAction?.('labor.approve', { budget })}>Approve</button>
                          <button type="button" className="table-action" onClick={() => onOpenAction?.('labor.reject', { budget })}>Reject</button>
                        </td>
                      </tr>
                    ))}
                    {!budgetRows.length && <tr><td colSpan="5"><div className="empty-state">No workflow labor budgets yet. Create a budget to start approval tracking.</div></td></tr>}
                  </tbody>
                </table>
              </div>
            </article>
          )}
        </>
      )}
    </section>
  );
}

function buildScenarioSummaries(scenarios, headcountRows, laborBudgetRows) {
  return scenarios.map((scenario) => {
    const scenarioHeadcount = headcountRows.filter((row) => row.scenario_id === scenario.scenario_id);
    const scenarioBudgets = laborBudgetRows.filter((row) => row.scenario_id === scenario.scenario_id);
    const headcount = scenarioHeadcount.reduce((total, row) => total + numberValue(row.planned_headcount), 0);
    const comp = scenarioBudgets.reduce((total, row) => total + numberValue(row.labor_budget_amount), 0);
    const benefits = scenarioBudgets.reduce((total, row) => total + numberValue(row.benefits_budget_amount), 0);
    const taxes = scenarioBudgets.reduce((total, row) => total + numberValue(row.payroll_tax_budget_amount), 0);
    const totalCost = scenarioBudgets.reduce((total, row) => total + numberValue(row.total_department_budget), 0) || comp + benefits + taxes;
    return {
      ...scenario,
      headcount,
      comp,
      benefits,
      taxes,
      totalCost,
    };
  });
}

function ScenarioCostChart({ selected, baseline }) {
  const rows = [
    ['Comp', baseline?.comp || 0, selected?.comp || 0],
    ['Benefits', baseline?.benefits || 0, selected?.benefits || 0],
    ['Taxes', baseline?.taxes || 0, selected?.taxes || 0],
    ['Total', baseline?.totalCost || 0, selected?.totalCost || 0],
  ];
  const maxValue = Math.max(1, ...rows.flatMap((row) => [row[1], row[2]]));
  return (
    <article className="panel compensation-chart-panel">
      <div className="dashboard-panel-heading">
        <div>
          <h2>Cost Breakdown by Category</h2>
          <span>Selected scenario compared with baseline.</span>
        </div>
      </div>
      <div className="comparison-bar-chart scenario-chart">
        {rows.map(([label, baseValue, selectedValue]) => (
          <div className="comparison-bar-column" key={label}>
            <div className="comparison-bars">
              <span className="budgeted" style={{ height: `${Math.max(8, (baseValue / maxValue) * 100)}%` }} />
              <span className="actual" style={{ height: `${Math.max(8, (selectedValue / maxValue) * 100)}%` }} />
            </div>
            <small>{label}</small>
          </div>
        ))}
      </div>
    </article>
  );
}

function ForecastScenarios({ data, readiness, onOpenAction }) {
  const generatedScenarios = rowsOf(data.scenarios);
  const workflowScenarios = rowsOf(data.forecastWorkflowScenarios);
  const scenarios = workflowScenarios.length
    ? [
        ...workflowScenarios,
        ...generatedScenarios
          .filter((scenario) => !workflowScenarios.some((workflow) => workflow.scenario_id === scenario.scenario_id))
          .map((scenario) => ({ ...scenario, source_kind: 'generated' })),
      ]
    : generatedScenarios;
  const headcountRows = rowsOf(data.headcount);
  const laborBudgetRows = rowsOf(data.laborBudget);
  const forecastOutputs = rowsOf(data.forecastOutputs);
  const summaries = buildScenarioSummaries(scenarios, headcountRows, laborBudgetRows).map((scenario) => {
    const outputs = forecastOutputs.filter((output) => output.scenario_id === scenario.scenario_id);
    if (!outputs.length) return scenario;
    return {
      ...scenario,
      headcount: outputs.reduce((total, output) => total + numberValue(output.forecast_headcount), 0),
      comp: outputs.reduce((total, output) => total + numberValue(output.forecast_labor_cost), 0),
      benefits: 0,
      taxes: 0,
      totalCost: outputs.reduce((total, output) => total + numberValue(output.forecast_labor_cost), 0),
    };
  });
  const [selectedScenarioId, setSelectedScenarioId] = useState(summaries[1]?.scenario_id || summaries[0]?.scenario_id || '');
  const baseline = summaries.find((scenario) => scenario.scenario_id === 'SCN-BASE') || summaries[0] || {};
  const selected = summaries.find((scenario) => scenario.scenario_id === selectedScenarioId) || baseline;

  return (
    <section className="workforce-page planning-page">
      <div className="page-count-line">Model different workforce growth and cost scenarios.</div>
      <div className="scenario-selector" aria-label="Scenario selector">
        {summaries.map((scenario) => (
          <button type="button" className={scenario.scenario_id === selected.scenario_id ? 'active' : ''} onClick={() => setSelectedScenarioId(scenario.scenario_id)} key={scenario.scenario_id}>
            {scenario.scenario_name || scenario.scenario_id}
          </button>
        ))}
      </div>
      {readiness.isLoading || (data.__errors?.scenarios && !workflowScenarios.length) || (fallbackFor(data, 'scenarios') && !workflowScenarios.length) ? (
        <DataTable
          rows={generatedScenarios}
          columns={tableColumns.scenarios}
          label="forecast scenarios"
          isLoading={readiness.isLoading}
          isFallback={fallbackFor(data, 'scenarios')}
          error={data.__errors?.scenarios}
        />
      ) : (
        <>
          <section className="scenario-card-grid">
            {summaries.map((scenario) => (
              <article className={scenario.scenario_id === selected.scenario_id ? 'scenario-card active' : 'scenario-card'} key={scenario.scenario_id}>
                <div className="scenario-dot" />
                <span className="level-pill">{scenario.status || scenario.scenario_status || 'active'}</span>
                <h2>{scenario.scenario_name || scenario.scenario_id}</h2>
                <div className="scenario-facts">
                  <div><span>Headcount</span><strong>{formatNumber(scenario.headcount)}</strong></div>
                  <div><span>Total Comp</span><strong>{formatMoney(scenario.comp)}</strong></div>
                  <div><span>Benefits</span><strong>{formatMoney(scenario.benefits)}</strong></div>
                  <div><span>Total Cost</span><strong>{formatMoney(scenario.totalCost)}</strong></div>
                </div>
                {normalizeText(scenario.source_kind) !== 'generated' && (
                  <button type="button" className="table-action" onClick={() => onOpenAction?.('forecast.promote', { scenario })}>Promote to budget</button>
                )}
              </article>
            ))}
          </section>
          <ScenarioCostChart selected={selected} baseline={baseline} />
          <article className="panel">
            <PanelTitle title="Scenario Comparison" meta={selected.scenario_name || selected.scenario_id} />
            <div className="table-wrap">
              <table className="hris-data-table">
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th>{baseline.scenario_name || 'Baseline'}</th>
                    <th>{selected.scenario_name || 'Selected'}</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    ['Headcount', formatNumber(baseline.headcount), formatNumber(selected.headcount)],
                    ['Total Comp', formatMoney(baseline.comp), formatMoney(selected.comp)],
                    ['Benefits', formatMoney(baseline.benefits), formatMoney(selected.benefits)],
                    ['Payroll Taxes', formatMoney(baseline.taxes), formatMoney(selected.taxes)],
                    ['Total Cost', formatMoney(baseline.totalCost), formatMoney(selected.totalCost)],
                  ].map(([metric, baseValue, selectedValue]) => (
                    <tr key={metric}>
                      <td><strong>{metric}</strong></td>
                      <td>{baseValue}</td>
                      <td>{selectedValue}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </article>
        </>
      )}
    </section>
  );
}

function buildPlanActualSeries(planActualRows) {
  const grouped = new Map();
  planActualRows.forEach((row) => {
    const key = row.planning_period_id || row.generated_at || 'unknown';
    const current = grouped.get(key) || { key, label: periodInfo(key).month, planned: 0, actual: 0, variance: 0 };
    current.planned += numberValue(row.planned_labor_cost);
    current.actual += numberValue(row.actual_labor_cost);
    current.variance += numberValue(row.variance_amount || (numberValue(row.actual_labor_cost) - numberValue(row.planned_labor_cost)));
    grouped.set(key, current);
  });
  return Array.from(grouped.values()).sort((a, b) => String(a.key).localeCompare(String(b.key))).slice(-8);
}

function PlanActualTrendChart({ series }) {
  const maxValue = Math.max(1, ...series.flatMap((row) => [row.planned, row.actual]));
  const plannedPoints = chartPoints(series, 'planned', maxValue);
  const actualPoints = chartPoints(series, 'actual', maxValue);
  const actualLine = pointsAttribute(actualPoints);
  const plannedLine = pointsAttribute(plannedPoints);
  const areaPoints = `${actualLine} ${actualPoints.at(-1)?.x.toFixed(1) || 570},192 30,192`;
  return (
    <article className="panel compensation-chart-panel">
      <div className="dashboard-panel-heading">
        <div>
          <h2>Monthly Labor Cost - Plan vs Actual</h2>
          <span>Dashed line is planned; solid line is actual.</span>
        </div>
      </div>
      <svg className="payroll-chart" viewBox="0 0 600 220" role="img" aria-label="Plan versus actual labor cost trend">
        {[44, 81, 118, 155, 192].map((y) => <line key={y} x1="30" x2="570" y1={y} y2={y} />)}
        <polygon points={areaPoints} className="chart-area" />
        <polyline points={plannedLine} className="chart-line plan" />
        <polyline points={actualLine} className="chart-line actual" />
        {series.map((row, index) => {
          const point = actualPoints[index];
          return (
            <g key={row.key}>
              <circle cx={point.x} cy={point.y} r="4" />
              <text x={point.x} y="212">{row.label}</text>
            </g>
          );
        })}
      </svg>
    </article>
  );
}

function PlanActual({ data, readiness, onOpenAction }) {
  const planActualRows = rowsOf(data.planActual);
  const reportRequests = rowsOf(data.planningReportRequests);
  const departments = rowsOf(data.departments);
  const series = buildPlanActualSeries(planActualRows);
  const totalPlanned = series.reduce((total, row) => total + row.planned, 0);
  const totalActual = series.reduce((total, row) => total + row.actual, 0);
  const totalVariance = totalActual - totalPlanned;
  const monthsOver = series.filter((row) => row.actual > row.planned).length;
  const maxVariance = Math.max(1, ...series.map((row) => Math.abs(row.variance)));

  return (
    <section className="workforce-page planning-page">
      <div className="page-count-line">Compare planned labor costs against actual spend.</div>
      <section className="workforce-summary-grid">
        <WorkforceStatCard icon="budget" label="Total Planned" value={formatMoney(totalPlanned)} note="Loaded periods" />
        <WorkforceStatCard icon="payroll" label="Total Actual" value={formatMoney(totalActual)} note="Loaded periods" />
        <WorkforceStatCard icon="variance" label="Total Variance" value={`${totalVariance >= 0 ? '+' : ''}${formatMoney(totalVariance)}`} note="Actual minus planned" tone={totalVariance > 0 ? 'red' : 'green'} />
        <WorkforceStatCard icon="calendar" label="Months Over Plan" value={formatNumber(monthsOver)} note={`${formatNumber(series.length)} months tracked`} tone="red" />
      </section>
      {readiness.isLoading || data.__errors?.planActual || fallbackFor(data, 'planActual') ? (
        <DataTable
          rows={planActualRows}
          columns={tableColumns.planActual}
          label="plan vs actual"
          isLoading={readiness.isLoading}
          isFallback={fallbackFor(data, 'planActual')}
          error={data.__errors?.planActual}
        />
      ) : (
        <>
          <PlanActualTrendChart series={series} />
          <article className="panel compensation-chart-panel">
            <div className="dashboard-panel-heading">
              <div>
                <h2>Monthly Variance</h2>
                <span>Positive is over plan, negative is under plan.</span>
              </div>
            </div>
            <div className="variance-bar-chart">
              {series.map((row) => (
                <div className="variance-bar-column" key={row.key}>
                  <span className={row.variance >= 0 ? 'over' : 'under'} style={{ height: `${Math.max(8, (Math.abs(row.variance) / maxVariance) * 100)}%` }} />
                  <small>{row.label}</small>
                </div>
              ))}
            </div>
          </article>
          <article className="panel">
            <PanelTitle title="Monthly Detail" meta={`${formatNumber(planActualRows.length)} bridge rows`} />
            <div className="table-wrap">
              <table className="hris-data-table">
                <thead>
                  <tr>
                    <th>Period</th>
                    <th>Department</th>
                    <th>Planned HC</th>
                    <th>Actual HC</th>
                    <th>Planned Cost</th>
                    <th>Actual Cost</th>
                    <th>Variance</th>
                  </tr>
                </thead>
                <tbody>
                  {planActualRows.map((row) => (
                    <tr key={row.plan_actual_bridge_id}>
                      <td>{periodInfo(row.planning_period_id).label}</td>
                      <td>{departmentNameFromId(departments, row.source_department_id)}</td>
                      <td>{formatNumber(row.planned_headcount)}</td>
                      <td>{formatNumber(row.actual_headcount)}</td>
                      <td>{formatMoney(row.planned_labor_cost)}</td>
                      <td>{formatMoney(row.actual_labor_cost)}</td>
                      <td><strong className={varianceTone(row.variance_amount) === 'danger' ? 'negative-value' : 'positive-value'}>{formatMoney(row.variance_amount)}</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </article>
          <article className="panel">
            <div className="dashboard-panel-heading">
              <div>
                <h2>Recent Variance Reports</h2>
                <span>Workflow report/export requests from planning_report_requests.</span>
              </div>
              <button type="button" className="table-action" onClick={() => onOpenAction?.('planActual.report')}>Run report</button>
            </div>
            <div className="table-wrap">
              <table className="hris-data-table">
                <thead>
                  <tr>
                    <th>Request</th>
                    <th>Period</th>
                    <th>Format</th>
                    <th>Status</th>
                    <th>Variance</th>
                  </tr>
                </thead>
                <tbody>
                  {reportRequests.map((request) => (
                    <tr key={request.report_request_id}>
                      <td><strong>{request.report_type}</strong><small>{request.report_request_id}</small></td>
                      <td>{fullDate(request.report_period_start)} - {fullDate(request.report_period_end)}</td>
                      <td>{request.format}</td>
                      <td><StatusBadge status={request.status} /></td>
                      <td>{formatMoney(request.variance_amount)}</td>
                    </tr>
                  ))}
                  {!reportRequests.length && (
                    <tr><td colSpan="5"><div className="empty-state">No variance report exports have been recorded yet.</div></td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </article>
        </>
      )}
    </section>
  );
}

const exportCategories = [
  'All',
  'Workforce',
  'Payroll',
  'Benefits',
  'Time & Attendance',
  'Compliance',
  'Planning',
  'Administration',
];

const exportTemplateDefinitions = [
  {
    title: 'Employee Master List',
    category: 'Workforce',
    format: 'CSV',
    fields: 18,
    description: 'Worker identifiers, status, type, country, and effective workforce attributes.',
    source: 'adp_workers',
  },
  {
    title: 'Position Inventory',
    category: 'Workforce',
    format: 'CSV',
    fields: 15,
    description: 'Open, filled, and frozen positions with department, site, and job profile context.',
    source: 'adp_positions',
  },
  {
    title: 'Payroll Summary',
    category: 'Payroll',
    format: 'XLSX',
    fields: 14,
    description: 'Gross pay, net pay, overtime, deductions, and recent pay run totals.',
    source: 'adp_payroll_statements',
  },
  {
    title: 'Time & Attendance Detail',
    category: 'Time & Attendance',
    format: 'CSV',
    fields: 12,
    description: 'Approved hours, overtime, and timecard status by worker and period.',
    source: 'adp_timecards',
  },
  {
    title: 'Benefits Enrollment',
    category: 'Benefits',
    format: 'CSV',
    fields: 13,
    description: 'Coverage tier, plan enrollment, employee cost, and employer contribution fields.',
    source: 'adp_benefits',
  },
  {
    title: 'PTO Balance Report',
    category: 'Time & Attendance',
    format: 'CSV',
    fields: 10,
    description: 'Accrued, used, scheduled, and remaining PTO balances from source data.',
    source: 'adp_pto',
  },
  {
    title: 'Training Compliance Matrix',
    category: 'Compliance',
    format: 'PDF',
    fields: 11,
    description: 'Course completion and expiration status for compliance review.',
    source: 'adp_training',
  },
  {
    title: 'Headcount Plan Export',
    category: 'Planning',
    format: 'XLSX',
    fields: 16,
    description: 'Planning period, scenario, department, and planned headcount lines.',
    source: 'adaptive_headcount',
  },
  {
    title: 'Labor Budget Export',
    category: 'Planning',
    format: 'XLSX',
    fields: 17,
    description: 'Budget, forecast, actuals, and variance lines for labor planning review.',
    source: 'adaptive_labor_budget',
  },
  {
    title: 'Operation Audit Extract',
    category: 'Administration',
    format: 'CSV',
    fields: 9,
    description: 'Generation, validation, export, and workforce operation run metadata.',
    source: 'metadata run history',
  },
];

const adminSections = [
  { label: 'General', icon: 'administration' },
  { label: 'Approval Inbox', icon: 'calendar' },
  { label: 'User Management', icon: 'workers' },
  { label: 'Roles', icon: 'administration' },
  { label: 'Security', icon: 'administration' },
  { label: 'Notifications', icon: 'calendar' },
  { label: 'Workflow Forms', icon: 'administration' },
  { label: 'Workflow Timeline', icon: 'calendar' },
  { label: 'Schedule Builder', icon: 'time' },
  { label: 'Reports', icon: 'exports' },
  { label: 'Integrations', icon: 'forecast' },
  { label: 'Audit Log', icon: 'exports' },
];

function ExportActionPanel({ readiness, actionState, onExport }) {
  const actionsDisabled = readiness.isOffline || readiness.isLoading;
  return (
    <article className="panel export-action-panel">
      <PanelTitle title="Export Readiness" meta={freshnessLabel(readiness.exportFreshness)} />
      <div className="export-action-body">
        <div className="metric-list compact">
          <div><span>Latest generation</span><strong>{formatTimestamp(readiness.generationAt)}</strong></div>
          <div><span>Latest export</span><strong>{formatTimestamp(readiness.exportAt)}</strong></div>
          <div><span>Batch</span><strong>{readiness.exportBatch}</strong></div>
          <div><span>Files</span><strong>{formatNumber(readiness.exportFileCount)}</strong></div>
          <div><span>Rows</span><strong>{formatNumber(readiness.exportRowCount)}</strong></div>
          <div><span>Status</span><strong>{freshnessLabel(readiness.exportFreshness)}</strong></div>
        </div>
        <div className="export-action-controls">
          <button type="button" className="primary" disabled={actionsDisabled} onClick={onExport}>
            Create fresh export
          </button>
          <span>{actionState || (actionsDisabled ? 'Connect to FastAPI before exporting.' : 'Guarded export action writes a timestamped source batch.')}</span>
        </div>
      </div>
    </article>
  );
}

function ExportTemplateCard({ template, onOpenAction }) {
  return (
    <article className="export-template-card">
      <div className="export-template-topline">
        <span className={`format-badge ${template.format.toLowerCase()}`}>{template.format}</span>
        <span className="template-category">{template.category}</span>
      </div>
      <div>
        <h2>{template.title}</h2>
        <p>{template.description}</p>
      </div>
      <div className="export-template-meta">
        <span>{formatNumber(template.fields)} fields</span>
        <span>{template.source}</span>
      </div>
      <button
        type="button"
        className="primary"
        onClick={() => onOpenAction?.('exports.templateDownload', {
          defaultValues: {
            template_name: template.title,
            source_table: template.source,
            format: template.format,
          },
        })}
      >
        Download
      </button>
    </article>
  );
}

function buildAuditRows(data) {
  const monitoringRows = [
    ...(data.runHistory?.recent_generation_runs || []).map((row) => ({ ...row, source: 'Generation' })),
    ...(data.runHistory?.recent_validation_runs || []).map((row) => ({ ...row, source: 'Validation' })),
    ...(data.runHistory?.recent_export_runs || []).map((row) => ({ ...row, source: 'Export' })),
  ];
  if (monitoringRows.length) {
    return monitoringRows
      .sort((a, b) => (timestampMs(b.finished_at) || 0) - (timestampMs(a.finished_at) || 0))
      .slice(0, 25);
  }
  return (data.runs?.runs || []).slice(0, 25).map((row) => ({
    source: displayFromCode(row.run_type || 'run'),
    run_id: row.run_id || row.generation_run_id || row.extraction_batch_id,
    run_type: row.run_type,
    status: row.status,
    finished_at: row.finished_at || row.generated_at,
    rows_affected: row.row_count || 0,
    error_message: row.error_message || '',
  }));
}

function AdminSettingField({ label, value, note, wide = false }) {
  return (
    <label className={wide ? 'admin-setting-field wide' : 'admin-setting-field'}>
      <span>{label}</span>
      <input type="text" value={valueOrDash(value)} readOnly aria-readonly="true" />
      {note && <small>{note}</small>}
    </label>
  );
}

function IntegrationCard({ title, status, detail, tone = 'ready' }) {
  return (
    <article className="integration-card">
      <div>
        <h2>{title}</h2>
        <p>{detail}</p>
      </div>
      <StatusBadge status={tone || status} />
      <strong>{status}</strong>
    </article>
  );
}

function createEmployeeWorkflowFormDefaults(workflowType) {
  const common = {
    employee_id: '',
    effective_date: todayIsoDate(),
    submitted_by: 'USR_HR_ADMIN',
  };
  if (workflowType === 'manager_change') {
    return {
      ...common,
      current_manager_id: '',
      proposed_manager_id: '',
      business_reason: '',
    };
  }
  if (workflowType === 'promotion') {
    return {
      ...common,
      current_job_id: '',
      proposed_job_id: '',
      current_title: '',
      proposed_title: '',
      current_level: '',
      proposed_level: '',
      compensation_change_included: false,
      business_reason: '',
    };
  }
  if (workflowType === 'rehire') {
    return {
      former_employee_id: '',
      rehire_date: todayIsoDate(),
      new_position: '',
      new_manager: '',
      new_department: '',
      new_location: '',
      employment_type: 'regular_full_time',
      annual_salary: '',
      currency: 'USD',
      pay_frequency: 'biweekly',
      reason: '',
      submitted_by: 'USR_HR_ADMIN',
    };
  }
  if (workflowType === 'leave_of_absence') {
    return {
      employee_id: '',
      leave_type: 'medical',
      start_date: todayIsoDate(),
      expected_return_date: addDaysIsoDate(todayIsoDate(), 14),
      actual_return_date: '',
      paid_or_unpaid: 'unpaid',
      documentation_required: false,
      business_reason: '',
      submitted_by: 'USR_HR_ADMIN',
    };
  }
  if (workflowType === 'leave_return') {
    return {
      leave_id: '',
      actual_return_date: todayIsoDate(),
      business_reason: '',
      submitted_by: 'USR_HR_ADMIN',
    };
  }
  return {
    ...common,
    current_compensation: '',
    proposed_compensation: '',
    currency: 'USD',
    pay_frequency: 'Annual',
    reason_code: 'merit',
    business_justification: '',
  };
}

function WorkflowInput({ label, name, value, onChange, type = 'text', required = false, textarea = false }) {
  const inputProps = {
    id: `workflow-${name}`,
    name,
    value: value ?? '',
    required,
    onChange: (event) => onChange(name, event.target.value),
  };
  return (
    <label className={textarea ? 'wide' : ''}>
      <span>{label}{required ? ' *' : ''}</span>
      {textarea ? (
        <textarea {...inputProps} rows={3} />
      ) : (
        <input {...inputProps} type={type} />
      )}
    </label>
  );
}

function WorkflowTimeline({ timeline, isLoading, error }) {
  const events = timeline?.events || [];
  return (
    <article className="panel workflow-timeline-panel">
      <PanelTitle title="Workflow Timeline" meta={timeline?.workflow_id || 'select a workflow'} />
      {error && <div className="empty-state error-state">{error}</div>}
      {isLoading ? (
        <div className="empty-state">Loading workflow timeline...</div>
      ) : events.length ? (
        <ol className="workflow-timeline">
          {events.map((event, index) => (
            <li key={`${event.event_type}-${event.timestamp}-${index}`}>
              <span className="timeline-dot" aria-hidden="true" />
              <div>
                <strong>{displayFromCode(event.event_type)}</strong>
                <p>{event.comment || displayFromCode(event.state)}</p>
                <small>{formatTimestamp(event.timestamp)} · {event.actor_user_id || 'system'} · {displayFromCode(event.state)}</small>
              </div>
            </li>
          ))}
        </ol>
      ) : (
        <div className="empty-state">Select a workflow request to load approval, audit, and notification history.</div>
      )}
    </article>
  );
}

function createScheduleBlockDefaults() {
  return {
    employee_id: '',
    date: todayIsoDate(),
    start_time: '09:00',
    end_time: '17:00',
    location: '',
    department: '',
    role_or_job: '',
    status: 'scheduled',
    created_by: 'USR_HR_ADMIN',
    updated_by: 'USR_HR_ADMIN',
  };
}

function createRoleFormDefaults() {
  return {
    role_id: '',
    role_name: '',
    description: '',
    status: 'active',
    permission: 'workforce.read',
  };
}

function createUserAdminFormDefaults() {
  return {
    user_id: '',
    email: '',
    display_name: '',
    status: 'active',
    employee_id: '',
    role_id: 'ROLE_EMPLOYEE',
  };
}

function createSecuritySettingsDefaults(settings = {}) {
  const domains = Array.isArray(settings.allowed_email_domains)
    ? settings.allowed_email_domains.join(', ')
    : settings.allowed_email_domains || '';
  return {
    session_timeout_minutes: settings.session_timeout_minutes || 30,
    password_policy_enabled: Boolean(settings.password_policy_enabled),
    mfa_required: Boolean(settings.mfa_required),
    allowed_email_domains: domains,
    approval_reauthentication_required: Boolean(settings.approval_reauthentication_required),
    audit_retention_days: settings.audit_retention_days || 365,
  };
}

function createIntegrationFormDefaults() {
  return {
    connection_id: '',
    display_name: '',
    integration_type: 'adp',
    status: 'disabled',
    config_metadata_json: '{ "environment": "demo" }',
    credential_reference_json: '{ "reference_id": "vault/integration/demo" }',
  };
}

function createReportBuilderDefaults() {
  return {
    domain: 'employees',
    fieldsText: 'worker_id, display_name, current_status',
    filterField: '',
    filterOperator: 'contains',
    filterValue: '',
    sortField: '',
    sortDirection: 'asc',
    pageSize: 25,
    reportName: '',
    reportDescription: '',
  };
}

function createIntegrationMappingFormDefaults() {
  return {
    mapping_id: '',
    connection_id: '',
    event_type: 'employee.updated',
    status: 'enabled',
    config_metadata_json: '{}',
  };
}

function createIntegrationSyncJobFormDefaults() {
  return {
    job_id: '',
    connection_id: '',
    job_name: 'Manual domain event sync',
    job_type: 'manual',
    status: 'active',
    schedule: '',
    config_metadata_json: '{}',
    force_status: 'succeeded',
  };
}

function createAuditFilterDefaults() {
  return {
    actor: '',
    target_type: '',
    target_id: '',
    event_type: '',
    date_from: '',
    date_to: '',
    workflow_id: '',
    correlation_id: '',
    request_id: '',
  };
}

function parseJsonObjectField(value, label) {
  if (!String(value || '').trim()) return {};
  try {
    const parsed = JSON.parse(value);
    if (!parsed || Array.isArray(parsed) || typeof parsed !== 'object') {
      throw new Error(`${label} must be a JSON object.`);
    }
    return parsed;
  } catch (error) {
    throw new Error(`${label} must be valid JSON object text.`);
  }
}

function Exports({ data, readiness, actionState, onExport, onOpenAction }) {
  const [activeCategory, setActiveCategory] = useState('All');
  const batches = data.exports?.batches ?? [];
  const manifest = data.exportLatest?.extraction_batch_id ? data.exportLatest : data.exports?.latest_manifest || {};
  const templates = activeCategory === 'All'
    ? exportTemplateDefinitions
    : exportTemplateDefinitions.filter((template) => template.category === activeCategory);
  const exportRunRows = (data.runHistory?.recent_export_runs || []).map((row) => ({
    extraction_batch_id: row.run_id,
    generated_at: row.finished_at,
    file_count: manifest.file_count || readiness.exportFileCount,
    row_count: row.rows_affected || manifest.row_count || readiness.exportRowCount,
    batch_path: 'metadata run history',
    status: row.status,
  }));
  const recentRows = batches.length ? batches : exportRunRows;
  return (
    <section className="section-stack exports-page">
      <div className="system-page-header">
        <div>
          <h2>Reports / Exports</h2>
          <p>Report templates and source export batches from the connected Evergen HRIS simulator data.</p>
        </div>
        <button type="button" className="primary" onClick={() => onOpenAction?.('exports.custom')}>
          Custom Export
        </button>
      </div>
      <ExportActionPanel readiness={readiness} actionState={actionState} onExport={onExport} />
      <section className="kpi-grid compact">
        <KpiCard label="Latest batch" value={readiness.exportBatch || manifest.extraction_batch_id || 'none'} note="Current export manifest" />
        <KpiCard label="Files" value={formatNumber(readiness.exportFileCount)} note="CSV files in latest batch" />
        <KpiCard label="Rows" value={formatNumber(readiness.exportRowCount)} note="Rows in latest batch" />
        <KpiCard label="Generated" value={formatTimestamp(readiness.exportAt)} note="Latest export timestamp" />
        <KpiCard label="Freshness" value={freshnessLabel(readiness.exportFreshness)} note="Compared with latest generation" />
        <KpiCard label="Generation" value={formatTimestamp(readiness.generationAt)} note="Latest source write" />
      </section>
      <article className="panel export-template-panel">
        <PanelTitle title="Export Templates" meta={`${formatNumber(templates.length)} visible`} />
        <div className="module-tabs export-category-tabs" aria-label="Export template categories">
          {exportCategories.map((category) => (
            <button
              type="button"
              className={category === activeCategory ? 'active' : ''}
              key={category}
              onClick={() => setActiveCategory(category)}
            >
              {category}
            </button>
          ))}
        </div>
        <div className="export-template-grid">
          {templates.map((template) => (
            <ExportTemplateCard template={template} key={`${template.category}-${template.title}`} onOpenAction={onOpenAction} />
          ))}
        </div>
      </article>
      <article className="panel">
        <PanelTitle title="Recent Exports" meta={data.exports?.status || 'no_data'} />
        <DataTable
          rows={recentRows}
          columns={['extraction_batch_id', 'generated_at', 'file_count', 'row_count', 'status', 'batch_path']}
          label="export batches"
          isLoading={readiness.isLoading}
          isFallback={fallbackFor(data, 'exports') && fallbackFor(data, 'runHistory')}
          error={data.__errors?.exports || data.__errors?.runHistory}
        />
      </article>
    </section>
  );
}

function Administration({ data, readiness, actionState, onAction, onContinuousStart, onContinuousStop, onRefresh, onOpenAction }) {
  const [activeAdminSection, setActiveAdminSection] = useState('General');
  const [approvalNotes, setApprovalNotes] = useState({});
  const [approvalUiState, setApprovalUiState] = useState({ isSaving: false, message: '', error: '' });
  const [activeEmployeeWorkflow, setActiveEmployeeWorkflow] = useState('manager_change');
  const [employeeWorkflowForm, setEmployeeWorkflowForm] = useState(() => createEmployeeWorkflowFormDefaults('manager_change'));
  const [employeeWorkflowState, setEmployeeWorkflowState] = useState({ isSaving: false, result: null, message: '', error: '' });
  const [timelineState, setTimelineState] = useState({ isLoading: false, workflowId: '', timeline: null, error: '' });
  const [scheduleForm, setScheduleForm] = useState(() => createScheduleBlockDefaults());
  const [scheduleWeekStart, setScheduleWeekStart] = useState(todayIsoDate());
  const [scheduleState, setScheduleState] = useState({ isSaving: false, editingId: '', message: '', error: '' });
  const [roleForm, setRoleForm] = useState(() => createRoleFormDefaults());
  const [roleState, setRoleState] = useState({ isSaving: false, message: '', error: '' });
  const [userForm, setUserForm] = useState(() => createUserAdminFormDefaults());
  const [userSearch, setUserSearch] = useState('');
  const [userState, setUserState] = useState({ isSaving: false, message: '', error: '' });
  const [securityForm, setSecurityForm] = useState(() => createSecuritySettingsDefaults());
  const [securityState, setSecurityState] = useState({ isSaving: false, message: '', error: '' });
  const [integrationForm, setIntegrationForm] = useState(() => createIntegrationFormDefaults());
  const [integrationState, setIntegrationState] = useState({ isSaving: false, message: '', error: '' });
  const [reportBuilderForm, setReportBuilderForm] = useState(() => createReportBuilderDefaults());
  const [reportState, setReportState] = useState({ isSaving: false, preview: null, exportResult: null, message: '', error: '' });
  const [integrationMappingForm, setIntegrationMappingForm] = useState(() => createIntegrationMappingFormDefaults());
  const [integrationSyncJobForm, setIntegrationSyncJobForm] = useState(() => createIntegrationSyncJobFormDefaults());
  const [auditFilters, setAuditFilters] = useState(() => createAuditFilterDefaults());
  const [auditSearchState, setAuditSearchState] = useState({ isLoading: false, rows: null, message: '', error: '' });
  const build = data.health?.build || {};
  const storage = data.health?.storage || {};
  const auditRows = buildAuditRows(data);
  const securityEvents = data.securityEvents?.events || [];
  const userAccessEvents = data.userAccess?.events || [];
  const approvalTasks = data.approvalInbox?.tasks || [];
  const notificationTemplates = rowsOf(data.notificationTemplates);
  const workflowDefinitions = rowsOf(data.workflowDefinitions);
  const employeeWorkflowRequests = rowsOf(data.employeeWorkflowRequests);
  const roleRows = data.controlPlaneRoles?.roles || [];
  const permissionOptions = data.controlPlanePermissions?.all_permissions || [];
  const controlPlaneUsers = data.controlPlaneUsers?.users || [];
  const auditEventRows = auditSearchState.rows || data.controlPlaneAuditEvents?.rows || [];
  const reportCatalogDomains = data.reportCatalog?.domains || [];
  const savedReportRows = data.savedReports?.reports || [];
  const dataEventRows = data.dataEvents?.events || [];
  const integrationRows = data.integrations?.connections || [];
  const integrationMappingRows = data.integrationEventMappings?.mappings || data.integrations?.event_mappings || [];
  const integrationSyncJobRows = data.integrationSyncJobs?.jobs || data.integrations?.sync_jobs || [];
  const integrationSyncRuns = data.integrationSyncHistory?.runs || data.integrations?.sync_runs || [];
  const scheduleBlocks = rowsOf(data.scheduleBlocks);
  const workerRows = rowsOf(data.workers);
  const departmentRows = rowsOf(data.departments);
  const positionRows = rowsOf(data.positions);
  const administrationFallback = fallbackFor(data, 'approvalInbox') || fallbackFor(data, 'controlPlaneUsers');
  const workflowActionsDisabled = readiness.isOffline || readiness.isLoading || administrationFallback;
  const healthRows = [
    { name: 'API base URL', value: displayApiBaseUrl() },
    { name: 'Service', value: data.health?.service || 'evergen-enterprise-hris' },
    { name: 'Version', value: data.health?.version || data.config?.version || '0.4.0' },
    { name: 'Build SHA', value: build.build_sha || 'unknown' },
    { name: 'Build branch', value: build.build_branch || 'unknown' },
    { name: 'Health', value: data.health?.status || 'offline' },
    { name: 'Data status', value: data.health?.data_status || 'offline' },
    { name: 'Storage backend', value: readiness.storageBackend },
    { name: 'Database status', value: storage.database_status || 'not_enabled' },
    { name: 'Data root', value: readiness.dataRoot },
    { name: 'Export root', value: readiness.exportRoot },
    { name: 'Latest generation', value: formatTimestamp(readiness.generationAt) },
    { name: 'Latest validation', value: `${readiness.validationStatus} / ${freshnessLabel(readiness.validationFreshness)} / ${formatTimestamp(readiness.validationAt)}` },
    { name: 'Latest export', value: `${readiness.exportBatch} / ${freshnessLabel(readiness.exportFreshness)} / ${formatTimestamp(readiness.exportAt)}` },
    { name: 'Active warnings', value: readiness.warningCount },
    { name: 'Continuous status', value: data.continuous?.status || 'stopped' },
    { name: 'Continuous cycles', value: data.continuous?.cycles_completed || 0 },
  ];
  const integrationCards = [
    {
      title: 'FastAPI Backend',
      status: readiness.connectionLabel,
      detail: readiness.apiBaseUrl,
      tone: readiness.isOffline ? 'warning' : 'ready',
    },
    {
      title: 'CSV/JSON Source Storage',
      status: readiness.storageBackend,
      detail: readiness.dataRoot,
      tone: readiness.storageBackend === 'csv' ? 'ready' : readiness.storageBackend,
    },
    {
      title: 'Export Manifest',
      status: freshnessLabel(readiness.exportFreshness),
      detail: `${readiness.exportBatch || 'none'} / ${formatNumber(readiness.exportFileCount)} files / ${formatNumber(readiness.exportRowCount)} rows`,
      tone: readiness.exportFreshness,
    },
    {
      title: 'Validation Metadata',
      status: readiness.validationStatus,
      detail: `${freshnessLabel(readiness.validationFreshness)} / ${formatTimestamp(readiness.validationAt)}`,
      tone: readiness.validationFreshness,
    },
    {
      title: 'Continuous Simulator',
      status: data.continuous?.status || 'stopped',
      detail: `${formatNumber(data.continuous?.cycles_completed || 0)} completed cycles`,
      tone: data.continuous?.status || 'stopped',
    },
    {
      title: 'PostgreSQL Optional Path',
      status: storage.database_status || 'not_enabled',
      detail: 'Optional backend only; CSV/JSON remains the default storage mode.',
      tone: storage.database_status || 'unknown',
    },
  ];

  useEffect(() => {
    const settingsPayload = data.securitySettings?.settings || data.securitySettings;
    if (settingsPayload?.settings_id) {
      setSecurityForm(createSecuritySettingsDefaults(settingsPayload));
    }
  }, [data.securitySettings?.settings?.updated_at, data.securitySettings?.updated_at]);

  async function refreshAdministrationData() {
    await onRefresh?.();
  }

  function handleRoleField(name, value) {
    setRoleForm((current) => ({ ...current, [name]: value }));
  }

  function editRole(row) {
    setRoleForm({
      role_id: row.role_id || '',
      role_name: row.role_name || '',
      description: row.description || '',
      status: row.status || 'active',
      permission: (row.permissions || [])[0] || permissionOptions[0] || 'workforce.read',
    });
    setRoleState({ isSaving: false, message: `Editing ${row.role_id}`, error: '' });
  }

  async function handleRoleSave(event) {
    event.preventDefault();
    if (workflowActionsDisabled || roleState.isSaving) return;
    if (!roleForm.role_name.trim()) {
      setRoleState({ isSaving: false, message: '', error: 'Role name is required.' });
      return;
    }
    const confirmed = window.confirm(`${roleForm.role_id ? 'Update' : 'Create'} role ${roleForm.role_name}?`);
    if (!confirmed) return;
    setRoleState({ isSaving: true, message: 'Saving role', error: '' });
    try {
      const payload = {
        role_name: roleForm.role_name,
        description: roleForm.description,
        status: roleForm.status || 'active',
      };
      const result = roleForm.role_id
        ? await putControlPlaneRole(roleForm.role_id, payload)
        : await postControlPlaneRole(payload);
      await refreshAdministrationData();
      setRoleForm({ ...createRoleFormDefaults(), role_id: result.role_id || '' });
      setRoleState({ isSaving: false, message: `Role saved: ${result.role_id}`, error: '' });
    } catch (error) {
      setRoleState({ isSaving: false, message: '', error: `Role save failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleRolePermissionAdd(event) {
    event.preventDefault();
    if (workflowActionsDisabled || roleState.isSaving || !roleForm.role_id || !roleForm.permission) return;
    setRoleState({ isSaving: true, message: 'Updating role permission', error: '' });
    try {
      await postControlPlaneRolePermission(roleForm.role_id, { permission: roleForm.permission, status: 'active' });
      await refreshAdministrationData();
      setRoleState({ isSaving: false, message: `Permission added: ${roleForm.permission}`, error: '' });
    } catch (error) {
      setRoleState({ isSaving: false, message: '', error: `Permission update failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleRolePermissionRemove(roleId, permission) {
    if (workflowActionsDisabled || roleState.isSaving) return;
    if (!window.confirm(`Remove ${permission} from ${roleId}?`)) return;
    setRoleState({ isSaving: true, message: 'Removing role permission', error: '' });
    try {
      await deleteControlPlaneRolePermission(roleId, permission);
      await refreshAdministrationData();
      setRoleState({ isSaving: false, message: `Permission removed: ${permission}`, error: '' });
    } catch (error) {
      setRoleState({ isSaving: false, message: '', error: `Permission removal failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleRoleDeactivate(roleId) {
    if (workflowActionsDisabled || roleState.isSaving) return;
    if (!window.confirm(`Deactivate role ${roleId}? Protected system roles will be blocked by the backend.`)) return;
    setRoleState({ isSaving: true, message: 'Deactivating role', error: '' });
    try {
      await postControlPlaneRoleDeactivate(roleId);
      await refreshAdministrationData();
      setRoleState({ isSaving: false, message: `Role deactivated: ${roleId}`, error: '' });
    } catch (error) {
      setRoleState({ isSaving: false, message: '', error: `Role deactivation failed: ${error?.message || 'request failed'}` });
    }
  }

  function handleUserField(name, value) {
    setUserForm((current) => ({ ...current, [name]: value }));
  }

  function editUser(row) {
    setUserForm({
      user_id: row.user_id || '',
      email: row.email || '',
      display_name: row.display_name || '',
      status: row.status || 'active',
      employee_id: row.employee_id || '',
      role_id: (row.roles || [])[0]?.role_id || roleRows[0]?.role_id || 'ROLE_EMPLOYEE',
    });
    setUserState({ isSaving: false, message: `Editing ${row.user_id}`, error: '' });
  }

  async function handleUserSave(event) {
    event.preventDefault();
    if (workflowActionsDisabled || userState.isSaving) return;
    if (!userForm.email.trim() || !userForm.display_name.trim()) {
      setUserState({ isSaving: false, message: '', error: 'Display name and email are required.' });
      return;
    }
    if (!window.confirm(`Save user ${userForm.user_id || userForm.email}?`)) return;
    setUserState({ isSaving: true, message: 'Saving user', error: '' });
    try {
      const result = await postControlPlaneUser({
        user_id: userForm.user_id || undefined,
        email: userForm.email,
        display_name: userForm.display_name,
        status: userForm.status,
        employee_id: userForm.employee_id,
      });
      await refreshAdministrationData();
      setUserForm((current) => ({ ...current, user_id: result.user_id || current.user_id }));
      setUserState({ isSaving: false, message: `User saved: ${result.user_id}`, error: '' });
    } catch (error) {
      setUserState({ isSaving: false, message: '', error: `User save failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleUserStatus(status) {
    if (workflowActionsDisabled || userState.isSaving || !userForm.user_id) return;
    if (!window.confirm(`Set ${userForm.user_id} to ${status}? Last-admin protection is enforced by the backend.`)) return;
    setUserState({ isSaving: true, message: 'Updating user status', error: '' });
    try {
      const result = await putControlPlaneUserStatus(userForm.user_id, { status });
      await refreshAdministrationData();
      setUserForm((current) => ({ ...current, status: result.status || status }));
      setUserState({ isSaving: false, message: `User status updated: ${result.status}`, error: '' });
    } catch (error) {
      setUserState({ isSaving: false, message: '', error: `Status update failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleUserEmployeeLink() {
    if (workflowActionsDisabled || userState.isSaving || !userForm.user_id) return;
    setUserState({ isSaving: true, message: 'Linking employee', error: '' });
    try {
      await putControlPlaneUserEmployeeLink(userForm.user_id, { employee_id: userForm.employee_id });
      await refreshAdministrationData();
      setUserState({ isSaving: false, message: `Employee link updated for ${userForm.user_id}`, error: '' });
    } catch (error) {
      setUserState({ isSaving: false, message: '', error: `Employee link failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleUserRoleAssign() {
    if (workflowActionsDisabled || userState.isSaving || !userForm.user_id || !userForm.role_id) return;
    setUserState({ isSaving: true, message: 'Assigning role', error: '' });
    try {
      await postControlPlaneUserRole(userForm.user_id, { role_id: userForm.role_id, status: 'active' });
      await refreshAdministrationData();
      setUserState({ isSaving: false, message: `Role assigned: ${userForm.role_id}`, error: '' });
    } catch (error) {
      setUserState({ isSaving: false, message: '', error: `Role assignment failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleUserRoleRemove(roleId) {
    if (workflowActionsDisabled || userState.isSaving || !userForm.user_id || !roleId) return;
    if (!window.confirm(`Remove role ${roleId} from ${userForm.user_id}?`)) return;
    setUserState({ isSaving: true, message: 'Removing role', error: '' });
    try {
      await deleteControlPlaneUserRole(userForm.user_id, roleId);
      await refreshAdministrationData();
      setUserState({ isSaving: false, message: `Role removed: ${roleId}`, error: '' });
    } catch (error) {
      setUserState({ isSaving: false, message: '', error: `Role removal failed: ${error?.message || 'request failed'}` });
    }
  }

  function handleSecurityField(name, value) {
    setSecurityForm((current) => ({ ...current, [name]: value }));
  }

  async function handleSecuritySave(event) {
    event.preventDefault();
    if (workflowActionsDisabled || securityState.isSaving) return;
    const timeout = Number(securityForm.session_timeout_minutes);
    const retention = Number(securityForm.audit_retention_days);
    const domains = String(securityForm.allowed_email_domains || '')
      .split(',')
      .map((domain) => domain.trim().toLowerCase())
      .filter(Boolean);
    if (!Number.isFinite(timeout) || timeout < 5) {
      setSecurityState({ isSaving: false, message: '', error: 'Session timeout must be at least 5 minutes.' });
      return;
    }
    if (!Number.isFinite(retention) || retention < 30) {
      setSecurityState({ isSaving: false, message: '', error: 'Audit retention must be at least 30 days.' });
      return;
    }
    if (domains.some((domain) => !domain.includes('.') || domain.includes('@'))) {
      setSecurityState({ isSaving: false, message: '', error: 'Allowed email domains must look like example.com.' });
      return;
    }
    if (!window.confirm('Update security settings?')) return;
    setSecurityState({ isSaving: true, message: 'Saving security settings', error: '' });
    try {
      const result = await putSecuritySettings({
        session_timeout_minutes: timeout,
        password_policy_enabled: Boolean(securityForm.password_policy_enabled),
        mfa_required: Boolean(securityForm.mfa_required),
        allowed_email_domains: domains,
        approval_reauthentication_required: Boolean(securityForm.approval_reauthentication_required),
        audit_retention_days: retention,
      });
      await refreshAdministrationData();
      setSecurityForm(createSecuritySettingsDefaults(result));
      setSecurityState({ isSaving: false, message: 'Security settings saved.', error: '' });
    } catch (error) {
      setSecurityState({ isSaving: false, message: '', error: `Security update failed: ${error?.message || 'request failed'}` });
    }
  }

  function handleIntegrationField(name, value) {
    setIntegrationForm((current) => ({ ...current, [name]: value }));
  }

  function editIntegration(row) {
    setIntegrationForm({
      connection_id: row.connection_id || '',
      display_name: row.display_name || '',
      integration_type: row.integration_type || 'adp',
      status: row.status || 'disabled',
      config_metadata_json: JSON.stringify(row.config_metadata || {}, null, 2),
      credential_reference_json: JSON.stringify(row.credential_reference || {}, null, 2),
    });
    setIntegrationState({ isSaving: false, message: `Editing ${row.connection_id}`, error: '' });
  }

  async function handleIntegrationSave(event) {
    event.preventDefault();
    if (workflowActionsDisabled || integrationState.isSaving) return;
    let configMetadata;
    let credentialReference;
    try {
      configMetadata = parseJsonObjectField(integrationForm.config_metadata_json, 'Config metadata');
      credentialReference = parseJsonObjectField(integrationForm.credential_reference_json, 'Credential reference');
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: error.message });
      return;
    }
    if (!integrationForm.display_name.trim()) {
      setIntegrationState({ isSaving: false, message: '', error: 'Integration display name is required.' });
      return;
    }
    if (!window.confirm(`${integrationForm.connection_id ? 'Update' : 'Create'} integration ${integrationForm.display_name}?`)) return;
    setIntegrationState({ isSaving: true, message: 'Saving integration', error: '' });
    try {
      const payload = {
        display_name: integrationForm.display_name,
        integration_type: integrationForm.integration_type,
        status: integrationForm.status || 'disabled',
        config_metadata: configMetadata,
        credential_reference: credentialReference,
      };
      const result = integrationForm.connection_id
        ? await putIntegrationConnection(integrationForm.connection_id, payload)
        : await postIntegrationConnection({ ...payload, status: 'disabled' });
      await refreshAdministrationData();
      setIntegrationForm((current) => ({ ...current, connection_id: result.connection_id || current.connection_id }));
      setIntegrationState({ isSaving: false, message: `Integration saved: ${result.connection_id}`, error: '' });
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: `Integration save failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleIntegrationStatus(row, status) {
    if (workflowActionsDisabled || integrationState.isSaving || !row.connection_id) return;
    if (!window.confirm(`${displayFromCode(status)} integration ${row.connection_id}?`)) return;
    setIntegrationState({ isSaving: true, message: 'Updating integration status', error: '' });
    try {
      await postIntegrationStatus(row.connection_id, status);
      await refreshAdministrationData();
      setIntegrationState({ isSaving: false, message: `Integration ${status}: ${row.connection_id}`, error: '' });
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: `Integration status failed: ${error?.message || 'request failed'}` });
    }
  }

  function selectedReportDomain() {
    return reportCatalogDomains.find((domain) => domain.domain === reportBuilderForm.domain) || reportCatalogDomains[0] || { domain: 'employees', fields: [] };
  }

  function reportFieldKeysFromText(value = reportBuilderForm.fieldsText) {
    return String(value || '')
      .split(/[\n,]+/)
      .map((field) => field.trim())
      .filter(Boolean);
  }

  function reportQueryPayload() {
    const fields = reportFieldKeysFromText();
    const filters = reportBuilderForm.filterField && reportBuilderForm.filterValue
      ? [{ field: reportBuilderForm.filterField, op: reportBuilderForm.filterOperator || 'contains', value: reportBuilderForm.filterValue }]
      : [];
    const sort = reportBuilderForm.sortField
      ? { field: reportBuilderForm.sortField, direction: reportBuilderForm.sortDirection || 'asc' }
      : null;
    return {
      domain: reportBuilderForm.domain,
      fields,
      filters,
      sort,
      page: 1,
      page_size: Number(reportBuilderForm.pageSize) || 25,
    };
  }

  function handleReportBuilderField(name, value) {
    if (name === 'domain') {
      const domain = reportCatalogDomains.find((item) => item.domain === value);
      const fieldText = (domain?.fields || []).slice(0, 4).map((field) => field.key).join(', ');
      setReportBuilderForm((current) => ({
        ...current,
        domain: value,
        fieldsText: fieldText || current.fieldsText,
        filterField: '',
        sortField: '',
      }));
      return;
    }
    setReportBuilderForm((current) => ({ ...current, [name]: value }));
  }

  async function handleReportPreview(event) {
    event.preventDefault();
    if (workflowActionsDisabled || reportState.isSaving) return;
    setReportState((current) => ({ ...current, isSaving: true, message: 'Running report preview', error: '', exportResult: null }));
    try {
      const result = await postReportQuery(reportQueryPayload());
      setReportState({ isSaving: false, preview: result, exportResult: null, message: `${formatNumber(result.total || 0)} rows matched.`, error: '' });
    } catch (error) {
      setReportState((current) => ({ ...current, isSaving: false, message: '', error: `Report preview failed: ${error?.message || 'request failed'}` }));
    }
  }

  async function handleSavedReportSave() {
    if (workflowActionsDisabled || reportState.isSaving) return;
    if (!reportBuilderForm.reportName.trim()) {
      setReportState((current) => ({ ...current, error: 'Report name is required before saving.' }));
      return;
    }
    if (!window.confirm(`Save report ${reportBuilderForm.reportName}?`)) return;
    setReportState((current) => ({ ...current, isSaving: true, message: 'Saving report', error: '' }));
    try {
      const result = await postSavedReport({
        name: reportBuilderForm.reportName,
        description: reportBuilderForm.reportDescription,
        query: reportQueryPayload(),
      });
      await refreshAdministrationData();
      setReportState((current) => ({ ...current, isSaving: false, message: `Saved report: ${result.report_id}`, error: '' }));
    } catch (error) {
      setReportState((current) => ({ ...current, isSaving: false, message: '', error: `Save report failed: ${error?.message || 'request failed'}` }));
    }
  }

  async function handleSavedReportRun(reportId) {
    if (workflowActionsDisabled || reportState.isSaving) return;
    setReportState((current) => ({ ...current, isSaving: true, message: 'Running saved report', error: '', exportResult: null }));
    try {
      const result = await postSavedReportRun(reportId);
      await refreshAdministrationData();
      setReportState({ isSaving: false, preview: result, exportResult: null, message: `Saved report run: ${result.run?.run_id || reportId}`, error: '' });
    } catch (error) {
      setReportState((current) => ({ ...current, isSaving: false, message: '', error: `Saved report run failed: ${error?.message || 'request failed'}` }));
    }
  }

  async function handleSavedReportDeactivate(reportId) {
    if (workflowActionsDisabled || reportState.isSaving) return;
    if (!window.confirm(`Deactivate saved report ${reportId}?`)) return;
    setReportState((current) => ({ ...current, isSaving: true, message: 'Deactivating report', error: '' }));
    try {
      await postSavedReportDeactivate(reportId);
      await refreshAdministrationData();
      setReportState((current) => ({ ...current, isSaving: false, message: `Saved report deactivated: ${reportId}`, error: '' }));
    } catch (error) {
      setReportState((current) => ({ ...current, isSaving: false, message: '', error: `Deactivate report failed: ${error?.message || 'request failed'}` }));
    }
  }

  async function handleReportExport() {
    if (workflowActionsDisabled || reportState.isSaving) return;
    if (!window.confirm('Export this report preview to CSV? Field-level permissions are enforced by the backend.')) return;
    setReportState((current) => ({ ...current, isSaving: true, message: 'Exporting CSV', error: '' }));
    try {
      const result = await postReportExport({ query: reportQueryPayload(), format: 'csv', max_rows: 1000 });
      await refreshAdministrationData();
      setReportState((current) => ({ ...current, isSaving: false, exportResult: result, message: `CSV export ready: ${result.filename}`, error: '' }));
    } catch (error) {
      setReportState((current) => ({ ...current, isSaving: false, message: '', error: `CSV export failed: ${error?.message || 'request failed'}` }));
    }
  }

  async function handleSavedReportExport(reportId) {
    if (workflowActionsDisabled || reportState.isSaving) return;
    if (!window.confirm(`Export saved report ${reportId} to CSV?`)) return;
    setReportState((current) => ({ ...current, isSaving: true, message: 'Exporting saved report', error: '' }));
    try {
      const result = await postSavedReportExport(reportId, 1000);
      await refreshAdministrationData();
      setReportState((current) => ({ ...current, isSaving: false, exportResult: result, message: `CSV export ready: ${result.filename}`, error: '' }));
    } catch (error) {
      setReportState((current) => ({ ...current, isSaving: false, message: '', error: `Saved report export failed: ${error?.message || 'request failed'}` }));
    }
  }

  function handleIntegrationMappingField(name, value) {
    setIntegrationMappingForm((current) => ({ ...current, [name]: value }));
  }

  function editIntegrationMapping(row) {
    setIntegrationMappingForm({
      mapping_id: row.mapping_id || '',
      connection_id: row.connection_id || '',
      event_type: row.event_type || 'employee.updated',
      status: row.status || 'enabled',
      config_metadata_json: JSON.stringify(row.config_metadata || {}, null, 2),
    });
    setIntegrationState({ isSaving: false, message: `Editing mapping ${row.mapping_id}`, error: '' });
  }

  async function handleIntegrationMappingSave(event) {
    event.preventDefault();
    if (workflowActionsDisabled || integrationState.isSaving) return;
    let configMetadata;
    try {
      configMetadata = parseJsonObjectField(integrationMappingForm.config_metadata_json, 'Mapping metadata');
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: error.message });
      return;
    }
    if (!integrationMappingForm.connection_id || !integrationMappingForm.event_type) {
      setIntegrationState({ isSaving: false, message: '', error: 'Connection ID and event type are required for mappings.' });
      return;
    }
    setIntegrationState({ isSaving: true, message: 'Saving event mapping', error: '' });
    try {
      const payload = {
        connection_id: integrationMappingForm.connection_id,
        event_type: integrationMappingForm.event_type,
        status: integrationMappingForm.status || 'enabled',
        config_metadata: configMetadata,
      };
      const result = integrationMappingForm.mapping_id
        ? await putIntegrationEventMapping(integrationMappingForm.mapping_id, payload)
        : await postIntegrationEventMapping(payload);
      await refreshAdministrationData();
      setIntegrationMappingForm((current) => ({ ...current, mapping_id: result.mapping_id || current.mapping_id }));
      setIntegrationState({ isSaving: false, message: `Event mapping saved: ${result.mapping_id}`, error: '' });
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: `Event mapping save failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleIntegrationMappingStatus(row, status) {
    if (workflowActionsDisabled || integrationState.isSaving || !row.mapping_id) return;
    setIntegrationState({ isSaving: true, message: 'Updating event mapping', error: '' });
    try {
      await postIntegrationEventMappingStatus(row.mapping_id, status);
      await refreshAdministrationData();
      setIntegrationState({ isSaving: false, message: `Mapping ${status}: ${row.mapping_id}`, error: '' });
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: `Mapping status failed: ${error?.message || 'request failed'}` });
    }
  }

  function handleIntegrationSyncJobField(name, value) {
    setIntegrationSyncJobForm((current) => ({ ...current, [name]: value }));
  }

  async function handleIntegrationSyncJobSave(event) {
    event.preventDefault();
    if (workflowActionsDisabled || integrationState.isSaving) return;
    let configMetadata;
    try {
      configMetadata = parseJsonObjectField(integrationSyncJobForm.config_metadata_json, 'Sync job metadata');
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: error.message });
      return;
    }
    if (!integrationSyncJobForm.connection_id || !integrationSyncJobForm.job_name) {
      setIntegrationState({ isSaving: false, message: '', error: 'Connection ID and job name are required for sync jobs.' });
      return;
    }
    setIntegrationState({ isSaving: true, message: 'Saving sync job', error: '' });
    try {
      const result = await postIntegrationSyncJob({
        connection_id: integrationSyncJobForm.connection_id,
        job_name: integrationSyncJobForm.job_name,
        job_type: integrationSyncJobForm.job_type || 'manual',
        status: integrationSyncJobForm.status || 'active',
        schedule: integrationSyncJobForm.schedule,
        config_metadata: configMetadata,
        job_id: integrationSyncJobForm.job_id || undefined,
      });
      await refreshAdministrationData();
      setIntegrationSyncJobForm((current) => ({ ...current, job_id: result.job_id || current.job_id }));
      setIntegrationState({ isSaving: false, message: `Sync job saved: ${result.job_id}`, error: '' });
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: `Sync job save failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleIntegrationSyncRun(job, forceStatus = integrationSyncJobForm.force_status || 'succeeded') {
    if (workflowActionsDisabled || integrationState.isSaving || !job.job_id) return;
    setIntegrationState({ isSaving: true, message: 'Starting sync run', error: '' });
    try {
      const result = await postIntegrationSyncRun(job.job_id, { force_status: forceStatus, metadata: { ui_trigger: true } });
      await refreshAdministrationData();
      setIntegrationState({ isSaving: false, message: `Sync run ${result.status}: ${result.sync_run_id}`, error: '' });
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: `Sync run failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleIntegrationSyncRunCancel(row) {
    if (workflowActionsDisabled || integrationState.isSaving || !row.sync_run_id) return;
    setIntegrationState({ isSaving: true, message: 'Cancelling sync run', error: '' });
    try {
      await postIntegrationSyncRunCancel(row.sync_run_id);
      await refreshAdministrationData();
      setIntegrationState({ isSaving: false, message: `Sync run cancelled: ${row.sync_run_id}`, error: '' });
    } catch (error) {
      setIntegrationState({ isSaving: false, message: '', error: `Sync run cancel failed: ${error?.message || 'request failed'}` });
    }
  }

  function handleAuditFilter(name, value) {
    setAuditFilters((current) => ({ ...current, [name]: value }));
  }

  async function handleAuditSearch(event) {
    event.preventDefault();
    setAuditSearchState({ isLoading: true, rows: auditSearchState.rows, message: 'Searching audit events', error: '' });
    try {
      const result = await getControlPlaneAuditEvents(auditFilters);
      setAuditSearchState({ isLoading: false, rows: result.rows || [], message: `${formatNumber(result.count || 0)} audit events matched.`, error: '' });
    } catch (error) {
      setAuditSearchState({ isLoading: false, rows: auditSearchState.rows, message: '', error: `Audit search failed: ${error?.message || 'request failed'}` });
    }
  }

  function resetEmployeeWorkflowForm(workflowType) {
    setActiveEmployeeWorkflow(workflowType);
    setEmployeeWorkflowForm(createEmployeeWorkflowFormDefaults(workflowType));
    setEmployeeWorkflowState({ isSaving: false, result: null, message: '', error: '' });
  }

  function handleEmployeeWorkflowField(name, value) {
    setEmployeeWorkflowForm((current) => ({ ...current, [name]: value }));
  }

  function workflowSubmitPayload() {
    if (activeEmployeeWorkflow === 'rehire') {
      const { annual_salary, currency, pay_frequency, ...rest } = employeeWorkflowForm;
      return {
        ...rest,
        compensation_details: {
          annual_salary,
          currency,
          pay_frequency,
        },
      };
    }
    return employeeWorkflowForm;
  }

  async function loadWorkflowTimeline(workflowId) {
    if (!workflowId) return;
    setTimelineState({ isLoading: true, workflowId, timeline: null, error: '' });
    try {
      const timeline = await getWorkflowTimeline(workflowId);
      setTimelineState({ isLoading: false, workflowId, timeline, error: '' });
    } catch (error) {
      setTimelineState({ isLoading: false, workflowId, timeline: null, error: `Timeline failed: ${error?.message || 'request failed'}` });
    }
  }

  function handleScheduleField(name, value) {
    setScheduleForm((current) => ({ ...current, [name]: value }));
    if (name === 'date' && value) {
      setScheduleWeekStart(value);
    }
  }

  function resetScheduleForm() {
    setScheduleForm(createScheduleBlockDefaults());
    setScheduleState({ isSaving: false, editingId: '', message: '', error: '' });
  }

  function editScheduleBlock(row) {
    setScheduleForm({
      employee_id: row.employee_id || '',
      date: row.date || todayIsoDate(),
      start_time: row.start_time || '09:00',
      end_time: row.end_time || '17:00',
      location: row.location || '',
      department: row.department || '',
      role_or_job: row.role_or_job || '',
      status: row.status || 'scheduled',
      created_by: row.created_by || 'USR_HR_ADMIN',
      updated_by: 'USR_HR_ADMIN',
    });
    if (row.date) {
      setScheduleWeekStart(row.date);
    }
    setScheduleState({ isSaving: false, editingId: row.schedule_id || '', message: `Editing ${row.schedule_id}`, error: '' });
  }

  async function handleScheduleSubmit(event) {
    event.preventDefault();
    if (workflowActionsDisabled || scheduleState.isSaving) return;
    const label = scheduleState.editingId ? `Update ${scheduleState.editingId}` : 'Create schedule block';
    if (!window.confirm(`${label}? This writes a dated employee schedule block and emits audit metadata.`)) return;
    setScheduleState((current) => ({ ...current, isSaving: true, message: `${label} running`, error: '' }));
    try {
      const result = scheduleState.editingId
        ? await postScheduleBlockUpdate(scheduleState.editingId, scheduleForm)
        : await postScheduleBlockCreate(scheduleForm);
      let refreshMessage = '';
      try {
        await onRefresh?.();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const blocked = result.status === 'blocked';
      setScheduleState({
        isSaving: false,
        editingId: blocked ? scheduleState.editingId : '',
        message: blocked ? `Schedule blocked.${refreshMessage}` : `Schedule saved: ${result.schedule_id || 'complete'}.${refreshMessage}`,
        error: blocked ? (result.blocking_errors || []).join(' ') : '',
      });
      if (!blocked) {
        setScheduleWeekStart(scheduleForm.date || scheduleWeekStart);
        setScheduleForm({ ...createScheduleBlockDefaults(), date: scheduleForm.date || todayIsoDate() });
      }
    } catch (error) {
      setScheduleState((current) => ({ ...current, isSaving: false, message: '', error: `Schedule action failed: ${error?.message || 'request failed'}` }));
    }
  }

  async function handleScheduleCancel(row) {
    if (workflowActionsDisabled || scheduleState.isSaving || !row.schedule_id) return;
    if (!window.confirm(`Cancel schedule ${row.schedule_id}? This keeps the block for audit history and marks it cancelled.`)) return;
    setScheduleState((current) => ({ ...current, isSaving: true, message: `Cancelling ${row.schedule_id}`, error: '' }));
    try {
      const result = await postScheduleBlockCancel(row.schedule_id, {
        updated_by: 'USR_HR_ADMIN',
        cancel_reason: 'Cancelled from Schedule Builder',
      });
      let refreshMessage = '';
      try {
        await onRefresh?.();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const blocked = result.status === 'blocked';
      setScheduleState({
        isSaving: false,
        editingId: '',
        message: blocked ? `Cancel blocked.${refreshMessage}` : `Schedule cancelled: ${row.schedule_id}.${refreshMessage}`,
        error: blocked ? (result.blocking_errors || []).join(' ') : '',
      });
      if (!blocked) setScheduleForm({ ...createScheduleBlockDefaults(), date: row.date || scheduleWeekStart });
    } catch (error) {
      setScheduleState((current) => ({ ...current, isSaving: false, message: '', error: `Schedule cancel failed: ${error?.message || 'request failed'}` }));
    }
  }

  async function handleApprovalDecision(task, decision) {
    const approvalRequestId = task?.approval_request?.approval_request_id;
    if (!approvalRequestId || approvalUiState.isSaving) return;
    const comments = (approvalNotes[approvalRequestId] || '').trim();
    if (decision === 'reject' && !comments) {
      setApprovalUiState({ isSaving: false, message: '', error: 'Rejection comments are required before rejecting an approval task.' });
      return;
    }
    const confirmed = window.confirm(`${decision === 'approve' ? 'Approve' : 'Reject'} ${approvalRequestId}? This updates approval state, audit events, notifications, and any approved workflow writes.`);
    if (!confirmed) return;
    setApprovalUiState({ isSaving: true, message: `${displayFromCode(decision)} running`, error: '' });
    try {
      const result = decision === 'approve'
        ? await postApprovalApprove(approvalRequestId, { notes: comments || 'Approved from Administration approval inbox.' })
        : await postApprovalReject(approvalRequestId, { notes: comments });
      let refreshMessage = '';
      try {
        await onRefresh?.();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      setApprovalNotes((current) => ({ ...current, [approvalRequestId]: '' }));
      setApprovalUiState({
        isSaving: false,
        message: `${displayFromCode(decision)} recorded for ${approvalRequestId}. ${result?.state || result?.approval_request?.state || ''}${refreshMessage}`,
        error: '',
      });
    } catch (error) {
      setApprovalUiState({ isSaving: false, message: '', error: `Approval action failed: ${error?.message || 'request failed'}` });
    }
  }

  async function handleEmployeeWorkflowSubmit(event) {
    event.preventDefault();
    if (workflowActionsDisabled || employeeWorkflowState.isSaving) return;
    const workflowLabel = displayFromCode(activeEmployeeWorkflow);
    const confirmed = window.confirm(`Submit ${workflowLabel}? This creates an approval request and emits workflow audit/notification records.`);
    if (!confirmed) return;
    const submitters = {
      manager_change: postManagerChangeSubmit,
      promotion: postPromotionSubmit,
      compensation_change: postCompensationChangeSubmit,
      rehire: postRehireSubmit,
      leave_of_absence: postLeaveOfAbsenceSubmit,
      leave_return: postLeaveReturn,
    };
    setEmployeeWorkflowState({ isSaving: true, result: null, message: `${workflowLabel} submission running`, error: '' });
    try {
      const result = await submitters[activeEmployeeWorkflow](workflowSubmitPayload());
      let refreshMessage = '';
      try {
        await onRefresh?.();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      if (result.workflow_id) {
        await loadWorkflowTimeline(result.workflow_id);
      }
      const blocked = result.status === 'blocked';
      setEmployeeWorkflowState({
        isSaving: false,
        result,
        message: blocked
          ? `${workflowLabel} blocked by validation.${refreshMessage}`
          : `${workflowLabel} submitted: ${result.workflow_id || result.approval_request_id || 'approval request created'}.${refreshMessage}`,
        error: blocked ? (result.blocking_errors || []).join(' ') : '',
      });
    } catch (error) {
      setEmployeeWorkflowState({ isSaving: false, result: null, message: '', error: `${workflowLabel} failed: ${error?.message || 'request failed'}` });
    }
  }

  function renderEmployeeWorkflowFields() {
    if (activeEmployeeWorkflow === 'manager_change') {
      return (
        <>
          <WorkflowInput label="Employee ID" name="employee_id" value={employeeWorkflowForm.employee_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Current manager ID" name="current_manager_id" value={employeeWorkflowForm.current_manager_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Proposed manager ID" name="proposed_manager_id" value={employeeWorkflowForm.proposed_manager_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Effective date" name="effective_date" type="date" value={employeeWorkflowForm.effective_date} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Submitted by" name="submitted_by" value={employeeWorkflowForm.submitted_by} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Business reason" name="business_reason" value={employeeWorkflowForm.business_reason} onChange={handleEmployeeWorkflowField} textarea required />
        </>
      );
    }
    if (activeEmployeeWorkflow === 'promotion') {
      return (
        <>
          <WorkflowInput label="Employee ID" name="employee_id" value={employeeWorkflowForm.employee_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Current job profile ID" name="current_job_id" value={employeeWorkflowForm.current_job_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Proposed job profile ID" name="proposed_job_id" value={employeeWorkflowForm.proposed_job_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Current title" name="current_title" value={employeeWorkflowForm.current_title} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Proposed title" name="proposed_title" value={employeeWorkflowForm.proposed_title} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Current level" name="current_level" value={employeeWorkflowForm.current_level} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Proposed level" name="proposed_level" value={employeeWorkflowForm.proposed_level} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Effective date" name="effective_date" type="date" value={employeeWorkflowForm.effective_date} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Submitted by" name="submitted_by" value={employeeWorkflowForm.submitted_by} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Business reason" name="business_reason" value={employeeWorkflowForm.business_reason} onChange={handleEmployeeWorkflowField} textarea required />
        </>
      );
    }
    if (activeEmployeeWorkflow === 'rehire') {
      return (
        <>
          <WorkflowInput label="Former employee ID" name="former_employee_id" value={employeeWorkflowForm.former_employee_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Rehire date" name="rehire_date" type="date" value={employeeWorkflowForm.rehire_date} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="New position ID" name="new_position" value={employeeWorkflowForm.new_position} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="New manager ID" name="new_manager" value={employeeWorkflowForm.new_manager} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="New department ID" name="new_department" value={employeeWorkflowForm.new_department} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="New location/site ID" name="new_location" value={employeeWorkflowForm.new_location} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Employment type" name="employment_type" value={employeeWorkflowForm.employment_type} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Annual salary" name="annual_salary" type="number" value={employeeWorkflowForm.annual_salary} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Currency" name="currency" value={employeeWorkflowForm.currency} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Pay frequency" name="pay_frequency" value={employeeWorkflowForm.pay_frequency} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Submitted by" name="submitted_by" value={employeeWorkflowForm.submitted_by} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Reason" name="reason" value={employeeWorkflowForm.reason} onChange={handleEmployeeWorkflowField} textarea required />
        </>
      );
    }
    if (activeEmployeeWorkflow === 'leave_of_absence') {
      return (
        <>
          <WorkflowInput label="Employee ID" name="employee_id" value={employeeWorkflowForm.employee_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Leave type" name="leave_type" value={employeeWorkflowForm.leave_type} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Start date" name="start_date" type="date" value={employeeWorkflowForm.start_date} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Expected return date" name="expected_return_date" type="date" value={employeeWorkflowForm.expected_return_date} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Actual return date" name="actual_return_date" type="date" value={employeeWorkflowForm.actual_return_date} onChange={handleEmployeeWorkflowField} />
          <WorkflowInput label="Paid or unpaid" name="paid_or_unpaid" value={employeeWorkflowForm.paid_or_unpaid} onChange={handleEmployeeWorkflowField} required />
          <label>
            <span>Documentation required</span>
            <input
              type="checkbox"
              checked={Boolean(employeeWorkflowForm.documentation_required)}
              onChange={(event) => handleEmployeeWorkflowField('documentation_required', event.target.checked)}
            />
          </label>
          <WorkflowInput label="Submitted by" name="submitted_by" value={employeeWorkflowForm.submitted_by} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Business reason" name="business_reason" value={employeeWorkflowForm.business_reason} onChange={handleEmployeeWorkflowField} textarea required />
        </>
      );
    }
    if (activeEmployeeWorkflow === 'leave_return') {
      return (
        <>
          <WorkflowInput label="Leave ID" name="leave_id" value={employeeWorkflowForm.leave_id} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Actual return date" name="actual_return_date" type="date" value={employeeWorkflowForm.actual_return_date} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Submitted by" name="submitted_by" value={employeeWorkflowForm.submitted_by} onChange={handleEmployeeWorkflowField} required />
          <WorkflowInput label="Business reason" name="business_reason" value={employeeWorkflowForm.business_reason} onChange={handleEmployeeWorkflowField} textarea required />
        </>
      );
    }
    return (
      <>
        <WorkflowInput label="Employee ID" name="employee_id" value={employeeWorkflowForm.employee_id} onChange={handleEmployeeWorkflowField} required />
        <WorkflowInput label="Current compensation" name="current_compensation" type="number" value={employeeWorkflowForm.current_compensation} onChange={handleEmployeeWorkflowField} required />
        <WorkflowInput label="Proposed compensation" name="proposed_compensation" type="number" value={employeeWorkflowForm.proposed_compensation} onChange={handleEmployeeWorkflowField} required />
        <WorkflowInput label="Currency" name="currency" value={employeeWorkflowForm.currency} onChange={handleEmployeeWorkflowField} required />
        <WorkflowInput label="Pay frequency" name="pay_frequency" value={employeeWorkflowForm.pay_frequency} onChange={handleEmployeeWorkflowField} required />
        <WorkflowInput label="Effective date" name="effective_date" type="date" value={employeeWorkflowForm.effective_date} onChange={handleEmployeeWorkflowField} required />
        <WorkflowInput label="Reason code" name="reason_code" value={employeeWorkflowForm.reason_code} onChange={handleEmployeeWorkflowField} required />
        <WorkflowInput label="Submitted by" name="submitted_by" value={employeeWorkflowForm.submitted_by} onChange={handleEmployeeWorkflowField} required />
        <WorkflowInput label="Business justification" name="business_justification" value={employeeWorkflowForm.business_justification} onChange={handleEmployeeWorkflowField} textarea required />
      </>
    );
  }

  function renderAdminSection() {
    if (activeAdminSection === 'Approval Inbox') {
      const taskRows = approvalTasks.map((task) => {
        const request = task.approval_request || {};
        const step = task.current_step || {};
        return {
          approval_request_id: request.approval_request_id,
          workflow_type: request.workflow_type,
          target_id: request.target_id,
          state: request.state,
          current_step: step.step_order || '',
          approvers: (step.approver_user_ids || []).join(', '),
          submitted_at: request.submitted_at || request.created_at,
        };
      });
      return (
        <section className="section-stack">
          <section className="kpi-grid compact">
            <KpiCard label="Pending tasks" value={formatNumber(approvalTasks.length)} note={`Inbox for ${data.approvalInbox?.user_id || 'current user'}`} />
            <KpiCard label="Workflow requests" value={formatNumber(employeeWorkflowRequests.length)} note="Manager, promotion, compensation submissions" />
            <KpiCard label="Notification templates" value={formatNumber(notificationTemplates.length)} note="In-app and email-stub templates" />
            <KpiCard label="Workflow definitions" value={formatNumber(workflowDefinitions.length)} note="Published/draft form configuration" />
          </section>
          <article className="panel">
            <PanelTitle title="Approval Tasks" meta={`${formatNumber(approvalTasks.length)} pending`} />
            {approvalUiState.error && <div className="empty-state error-state">{approvalUiState.error}</div>}
            {approvalUiState.message && <div className="empty-state success-state">{approvalUiState.message}</div>}
            {data.__errors?.approvalInbox ? (
              <div className="empty-state error-state">Unable to load approval inbox: {data.__errors.approvalInbox}</div>
            ) : fallbackFor(data, 'approvalInbox') ? (
              <div className="empty-state warning-state">Offline preview: approval actions are disabled until the FastAPI control plane is connected.</div>
            ) : approvalTasks.length ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>approval request</th>
                      <th>workflow</th>
                      <th>target</th>
                      <th>step</th>
                      <th>comments</th>
                      <th>actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {approvalTasks.map((task) => {
                      const request = task.approval_request || {};
                      const step = task.current_step || {};
                      const approvalRequestId = request.approval_request_id;
                      return (
                        <tr key={approvalRequestId}>
                          <td>{approvalRequestId}</td>
                          <td>{displayFromCode(request.workflow_type)}</td>
                          <td>{request.target_id}</td>
                          <td>{step.step_order || 1} / {(step.approver_user_ids || []).join(', ')}</td>
                          <td>
                            <textarea
                              value={approvalNotes[approvalRequestId] || ''}
                              rows={2}
                              placeholder="Decision comments"
                              onChange={(event) => setApprovalNotes((current) => ({ ...current, [approvalRequestId]: event.target.value }))}
                            />
                          </td>
                          <td>
                            <div className="row-action-buttons">
                              <button type="button" disabled={approvalUiState.isSaving || workflowActionsDisabled} onClick={() => handleApprovalDecision(task, 'approve')}>Approve</button>
                              <button type="button" disabled={approvalUiState.isSaving || workflowActionsDisabled} onClick={() => handleApprovalDecision(task, 'reject')}>Reject</button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-state">No approval tasks are currently assigned to this user.</div>
            )}
          </article>
          <article className="panel">
            <PanelTitle title="Approval Task Summary" meta="read-only" />
            <DataTable
              rows={taskRows}
              columns={['approval_request_id', 'workflow_type', 'target_id', 'state', 'current_step', 'approvers', 'submitted_at']}
              label="approval task summary"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'approvalInbox')}
              error={data.__errors?.approvalInbox}
            />
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'User Management') {
      const normalizedSearch = userSearch.trim().toLowerCase();
      const filteredUsers = controlPlaneUsers.filter((user) => {
        if (!normalizedSearch) return true;
        return ['user_id', 'display_name', 'email', 'employee_id'].some((key) => String(user[key] || '').toLowerCase().includes(normalizedSearch));
      });
      const userRows = filteredUsers.map((user) => ({
        user_id: user.user_id,
        display_name: user.display_name,
        email: user.email,
        status: user.status,
        employee_id: user.employee_id,
        roles: (user.roles || []).map((role) => role.role_name || role.role_id).join(', '),
        permissions: formatNumber((user.effective_permissions || []).length),
      }));
      return (
        <section className="section-stack">
          <article className="panel admin-settings-panel">
            <PanelTitle title="User Management" meta={`${formatNumber(userRows.length)} users`} />
            <p className="section-note panel-note">
              Create/update local control-plane users, link employees, manage statuses, and assign roles. Identity-provider login remains outside this simulator boundary.
            </p>
            {userState.error && <div className="empty-state error-state">{userState.error}</div>}
            {userState.message && <div className="empty-state success-state">{userState.message}</div>}
            <form className="workflow-form action-form-grid" onSubmit={handleUserSave}>
              <WorkflowInput label="User ID" name="user_id" value={userForm.user_id} onChange={handleUserField} />
              <WorkflowInput label="Display name" name="display_name" value={userForm.display_name} onChange={handleUserField} required />
              <WorkflowInput label="Email" name="email" type="email" value={userForm.email} onChange={handleUserField} required />
              <WorkflowInput label="Status" name="status" value={userForm.status} onChange={handleUserField} required />
              <WorkflowInput label="Employee ID" name="employee_id" value={userForm.employee_id} onChange={handleUserField} />
              <WorkflowInput label="Role ID" name="role_id" value={userForm.role_id} onChange={handleUserField} />
              <div className="workflow-actions wide">
                <button type="button" onClick={() => setUserForm(createUserAdminFormDefaults())}>Clear</button>
                <button type="button" disabled={workflowActionsDisabled || userState.isSaving || !userForm.user_id} onClick={handleUserEmployeeLink}>Link employee</button>
                <button type="button" disabled={workflowActionsDisabled || userState.isSaving || !userForm.user_id} onClick={handleUserRoleAssign}>Assign role</button>
                <button type="button" disabled={workflowActionsDisabled || userState.isSaving || !userForm.user_id} onClick={() => handleUserStatus('active')}>Activate</button>
                <button type="button" disabled={workflowActionsDisabled || userState.isSaving || !userForm.user_id} onClick={() => handleUserStatus('suspended')}>Suspend</button>
                <button type="button" disabled={workflowActionsDisabled || userState.isSaving || !userForm.user_id} onClick={() => handleUserStatus('inactive')}>Deactivate</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || userState.isSaving}>{userState.isSaving ? 'Saving' : 'Save user'}</button>
              </div>
            </form>
            <label className="admin-filter-field">
              <span>Search users</span>
              <input value={userSearch} onChange={(event) => setUserSearch(event.target.value)} placeholder="Search ID, name, email, employee" />
            </label>
            <DataTable
              rows={userRows}
              columns={['user_id', 'display_name', 'email', 'status', 'employee_id', 'roles', 'permissions']}
              label="control-plane users"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'controlPlaneUsers')}
              error={data.__errors?.controlPlaneUsers}
            />
            <div className="admin-card-grid">
              {filteredUsers.slice(0, 12).map((user) => (
                <article className="admin-action-card" key={user.user_id}>
                  <strong>{user.display_name}</strong>
                  <span>{user.user_id} / {user.status}</span>
                  <small>{(user.roles || []).map((role) => role.role_id).join(', ') || 'no roles'}</small>
                  <div className="row-action-buttons">
                    <button type="button" onClick={() => editUser(user)}>Edit</button>
                    {(user.roles || []).map((role) => (
                      <button type="button" key={role.role_id} onClick={() => handleUserRoleRemove(role.role_id)} disabled={workflowActionsDisabled || userState.isSaving || userForm.user_id !== user.user_id}>
                        Remove {role.role_id}
                      </button>
                    ))}
                  </div>
                </article>
              ))}
            </div>
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'Roles') {
      const rbacRows = roleRows.map((role) => ({
        role_id: role.role_id,
        role_name: role.role_name,
        description: role.description,
        status: role.status,
        protected: role.protected ? 'yes' : 'no',
        active_users: role.active_user_count || 0,
        permissions: (role.permissions || []).join(', '),
      }));
      return (
        <section className="section-stack">
          <article className="panel admin-settings-panel">
            <PanelTitle title="Roles" meta={`${formatNumber(rbacRows.length)} roles`} />
            <p className="section-note panel-note">
              Manage custom roles and role permissions. Protected system roles remain visible but cannot be deactivated.
            </p>
            {roleState.error && <div className="empty-state error-state">{roleState.error}</div>}
            {roleState.message && <div className="empty-state success-state">{roleState.message}</div>}
            <form className="workflow-form action-form-grid" onSubmit={handleRoleSave}>
              <WorkflowInput label="Role ID" name="role_id" value={roleForm.role_id} onChange={handleRoleField} />
              <WorkflowInput label="Role name" name="role_name" value={roleForm.role_name} onChange={handleRoleField} required />
              <WorkflowInput label="Status" name="status" value={roleForm.status} onChange={handleRoleField} required />
              <WorkflowInput label="Description" name="description" value={roleForm.description} onChange={handleRoleField} textarea />
              <label>
                <span>Permission</span>
                <select name="permission" value={roleForm.permission} onChange={(event) => handleRoleField('permission', event.target.value)}>
                  {permissionOptions.map((permission) => <option key={permission} value={permission}>{permission}</option>)}
                </select>
              </label>
              <div className="workflow-actions wide">
                <button type="button" onClick={() => setRoleForm(createRoleFormDefaults())}>Clear</button>
                <button type="button" disabled={workflowActionsDisabled || roleState.isSaving || !roleForm.role_id} onClick={handleRolePermissionAdd}>Add permission</button>
                <button type="button" disabled={workflowActionsDisabled || roleState.isSaving || !roleForm.role_id} onClick={() => handleRoleDeactivate(roleForm.role_id)}>Deactivate role</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || roleState.isSaving}>{roleState.isSaving ? 'Saving' : 'Save role'}</button>
              </div>
            </form>
            <DataTable
              rows={rbacRows}
              columns={['role_id', 'role_name', 'status', 'protected', 'active_users', 'permissions']}
              label="control-plane roles"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'controlPlaneRoles')}
              error={data.__errors?.controlPlaneRoles}
            />
            <div className="admin-card-grid">
              {roleRows.map((role) => (
                <article className="admin-action-card" key={role.role_id}>
                  <strong>{role.role_name}</strong>
                  <span>{role.role_id} / {role.status}{role.protected ? ' / protected' : ''}</span>
                  <small>{(role.permissions || []).slice(0, 6).join(', ') || 'no active permissions'}</small>
                  <div className="row-action-buttons">
                    <button type="button" onClick={() => editRole(role)}>Edit</button>
                    {(role.permissions || []).slice(0, 3).map((permission) => (
                      <button type="button" key={permission} onClick={() => handleRolePermissionRemove(role.role_id, permission)} disabled={workflowActionsDisabled || roleState.isSaving}>
                        Remove {permission}
                      </button>
                    ))}
                  </div>
                </article>
              ))}
            </div>
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'Security') {
      const settingsRow = data.securitySettings?.settings || data.securitySettings || {};
      const domainList = Array.isArray(settingsRow.allowed_email_domains)
        ? settingsRow.allowed_email_domains.join(', ')
        : settingsRow.allowed_email_domains;
      return (
        <section className="section-stack">
          <article className="panel admin-settings-panel">
            <PanelTitle title="Security Settings" meta="permission-gated" />
            <p className="section-note panel-note">
              Security settings are backed by the control plane and require the elevated security management permission to save.
            </p>
            {securityState.error && <div className="empty-state error-state">{securityState.error}</div>}
            {securityState.message && <div className="empty-state success-state">{securityState.message}</div>}
            <form className="workflow-form action-form-grid" onSubmit={handleSecuritySave}>
              <WorkflowInput label="Session timeout minutes" name="session_timeout_minutes" type="number" value={securityForm.session_timeout_minutes} onChange={handleSecurityField} required />
              <WorkflowInput label="Allowed email domains" name="allowed_email_domains" value={securityForm.allowed_email_domains} onChange={handleSecurityField} />
              <WorkflowInput label="Audit retention days" name="audit_retention_days" type="number" value={securityForm.audit_retention_days} onChange={handleSecurityField} required />
              <label>
                <span>Password policy enabled</span>
                <input name="password_policy_enabled" type="checkbox" checked={Boolean(securityForm.password_policy_enabled)} onChange={(event) => handleSecurityField('password_policy_enabled', event.target.checked)} />
              </label>
              <label>
                <span>MFA required</span>
                <input name="mfa_required" type="checkbox" checked={Boolean(securityForm.mfa_required)} onChange={(event) => handleSecurityField('mfa_required', event.target.checked)} />
              </label>
              <label>
                <span>Approval reauthentication required</span>
                <input name="approval_reauthentication_required" type="checkbox" checked={Boolean(securityForm.approval_reauthentication_required)} onChange={(event) => handleSecurityField('approval_reauthentication_required', event.target.checked)} />
              </label>
              <div className="workflow-actions wide">
                <button type="button" onClick={() => setSecurityForm(createSecuritySettingsDefaults(settingsRow))}>Reset</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || securityState.isSaving}>{securityState.isSaving ? 'Saving' : 'Save security settings'}</button>
              </div>
            </form>
            <div className="admin-settings-grid">
              <AdminSettingField label="Session timeout" value={settingsRow.session_timeout_minutes ? `${settingsRow.session_timeout_minutes} minutes` : 'not configured'} />
              <AdminSettingField label="Password policy" value={settingsRow.password_policy_enabled ? 'Enabled' : 'Disabled'} />
              <AdminSettingField label="MFA required" value={settingsRow.mfa_required ? 'Yes' : 'No'} />
              <AdminSettingField label="Allowed email domains" value={domainList || 'not configured'} wide />
              <AdminSettingField label="Approval reauthentication" value={settingsRow.approval_reauthentication_required ? 'Required' : 'Not required'} />
              <AdminSettingField label="Audit retention" value={settingsRow.audit_retention_days ? `${settingsRow.audit_retention_days} days` : 'not configured'} />
              <AdminSettingField label="Security Event Store" value={`${formatNumber(securityEvents.length)} events`} note="Read-only monitoring endpoint" />
              <AdminSettingField label="User Access Events" value={`${formatNumber(userAccessEvents.length)} events`} note="Read-only monitoring endpoint" />
            </div>
          </article>
          <article className="panel">
            <PanelTitle title="Security Events" meta={`${formatNumber(securityEvents.length)} events`} />
            <DataTable
              rows={securityEvents}
              columns={['timestamp_utc', 'event_type', 'severity', 'user_id', 'route', 'status_code', 'message']}
              label="security events"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'securityEvents')}
              error={data.__errors?.securityEvents}
            />
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'Notifications') {
      const templateRows = notificationTemplates.map((template) => ({
        template_key: template.template_key,
        channel: template.channel,
        status: template.status,
        subject_template: template.subject_template,
        updated_at: template.updated_at,
      }));
      return (
        <section className="section-stack">
          <article className="panel admin-settings-panel">
            <PanelTitle title="Notification Templates" meta={`${formatNumber(templateRows.length)} templates`} />
            <p className="section-note panel-note">
              The notification outbox foundation supports in-app and email-stub channels. Template editing remains guarded by the notification management permission.
            </p>
            <DataTable
              rows={templateRows}
              columns={['template_key', 'channel', 'status', 'subject_template', 'updated_at']}
              label="notification templates"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'notificationTemplates')}
              error={data.__errors?.notificationTemplates}
            />
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'Workflow Forms') {
      const definitionRows = workflowDefinitions.map((definition) => ({
        definition_id: definition.definition_id,
        workflow_type: definition.workflow_type,
        status: definition.status,
        version_count: (definition.versions || []).length,
        published_version: (definition.versions || []).find((version) => version.status === 'published')?.version || '',
      }));
      const requestRows = employeeWorkflowRequests.map((row) => ({
        workflow_id: row.workflow_id,
        workflow_type: row.workflow_type,
        state: row.state,
        employee_id: row.employee_id,
        approval_request_id: row.approval_request_id,
        effective_date: row.effective_date,
        sensitive: row.sensitive ? 'yes' : 'no',
        updated_at: row.updated_at,
      }));
      return (
        <section className="section-stack">
          <article className="panel admin-settings-panel">
            <PanelTitle title="Submit Employee Workflow" meta={displayFromCode(activeEmployeeWorkflow)} />
            <p className="section-note panel-note">
              Manager change, promotion, compensation, rehire, and leave workflows use the shared approval, audit, and notification foundations.
            </p>
            {workflowActionsDisabled && (
              <div className="empty-state warning-state">Connect to real FastAPI control-plane data before submitting employee workflows.</div>
            )}
            {employeeWorkflowState.error && <div className="empty-state error-state">{employeeWorkflowState.error}</div>}
            {employeeWorkflowState.message && <div className={`empty-state ${employeeWorkflowState.error ? 'warning-state' : 'success-state'}`}>{employeeWorkflowState.message}</div>}
            <div className="module-tabs" aria-label="Employee workflow type">
              {['manager_change', 'promotion', 'compensation_change', 'rehire', 'leave_of_absence', 'leave_return'].map((workflowType) => (
                <button
                  type="button"
                  className={workflowType === activeEmployeeWorkflow ? 'active' : ''}
                  key={workflowType}
                  onClick={() => resetEmployeeWorkflowForm(workflowType)}
                >
                  {displayFromCode(workflowType)}
                </button>
              ))}
            </div>
            <form className="workflow-form action-form-grid" onSubmit={handleEmployeeWorkflowSubmit}>
              {renderEmployeeWorkflowFields()}
              <div className="workflow-actions wide">
                <button type="button" onClick={() => resetEmployeeWorkflowForm(activeEmployeeWorkflow)}>Cancel</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || employeeWorkflowState.isSaving}>
                  {employeeWorkflowState.isSaving ? 'Submitting' : 'Submit for approval'}
                </button>
              </div>
            </form>
            {employeeWorkflowState.result?.approval_request_id && (
              <div className="workflow-result success">
                <strong>Approval request</strong>
                <dl className="workflow-proposed-grid">
                  <div><dt>Workflow</dt><dd>{employeeWorkflowState.result.workflow_id}</dd></div>
                  <div><dt>Approval</dt><dd>{employeeWorkflowState.result.approval_request_id}</dd></div>
                  <div><dt>Status</dt><dd>{employeeWorkflowState.result.status}</dd></div>
                </dl>
              </div>
            )}
          </article>
          <article className="panel">
            <PanelTitle title="Workflow Definitions" meta={`${formatNumber(definitionRows.length)} definitions`} />
            <DataTable
              rows={definitionRows}
              columns={['definition_id', 'workflow_type', 'status', 'version_count', 'published_version']}
              label="workflow definitions"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'workflowDefinitions')}
              error={data.__errors?.workflowDefinitions}
            />
          </article>
          <article className="panel">
            <PanelTitle title="Employee Workflow Requests" meta={`${formatNumber(requestRows.length)} requests`} />
            <DataTable
              rows={requestRows}
              columns={['workflow_id', 'workflow_type', 'state', 'employee_id', 'approval_request_id', 'effective_date', 'sensitive', 'updated_at']}
              label="employee workflow requests"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'employeeWorkflowRequests')}
              error={data.__errors?.employeeWorkflowRequests}
            />
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'Workflow Timeline') {
      const timelineRows = employeeWorkflowRequests.map((row) => ({
        workflow_id: row.workflow_id,
        workflow_type: row.workflow_type,
        state: row.state,
        employee_id: row.employee_id,
        approval_request_id: row.approval_request_id,
        updated_at: row.updated_at,
      }));
      return (
        <section className="section-stack">
          <article className="panel">
            <PanelTitle title="Workflow Requests" meta={`${formatNumber(timelineRows.length)} requests`} />
            {timelineRows.length ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>workflow</th>
                      <th>type</th>
                      <th>state</th>
                      <th>employee</th>
                      <th>approval</th>
                      <th>timeline</th>
                    </tr>
                  </thead>
                  <tbody>
                    {timelineRows.map((row) => (
                      <tr key={`${row.workflow_id}-${row.approval_request_id}`}>
                        <td>{row.workflow_id}</td>
                        <td>{displayFromCode(row.workflow_type)}</td>
                        <td><StatusBadge status={row.state} /></td>
                        <td>{row.employee_id}</td>
                        <td>{row.approval_request_id}</td>
                        <td>
                          <button type="button" onClick={() => loadWorkflowTimeline(row.workflow_id)} disabled={workflowActionsDisabled || timelineState.isLoading}>
                            View timeline
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-state">No employee workflow requests are available yet.</div>
            )}
          </article>
          <WorkflowTimeline timeline={timelineState.timeline} isLoading={timelineState.isLoading} error={timelineState.error} />
        </section>
      );
    }

    if (activeAdminSection === 'Schedule Builder') {
      const weekStart = scheduleWeekStart || scheduleForm.date || todayIsoDate();
      const weekDays = Array.from({ length: 7 }, (_item, index) => addDaysIsoDate(weekStart, index));
      const activeBlocks = scheduleBlocks.filter((row) => row.status !== 'cancelled');
      return (
        <section className="section-stack schedule-builder-page">
          <section className="kpi-grid compact">
            <KpiCard label="Schedule blocks" value={formatNumber(scheduleBlocks.length)} note="CSV-backed dated shifts" />
            <KpiCard label="Active blocks" value={formatNumber(activeBlocks.length)} note="Scheduled, confirmed, or draft" />
            <KpiCard label="Employees scheduled" value={formatNumber(new Set(activeBlocks.map((row) => row.employee_id)).size)} note="Visible schedule range" />
            <KpiCard label="Departments" value={formatNumber(new Set(activeBlocks.map((row) => row.department)).size)} note="Scheduled coverage" />
          </section>
          <article className="panel admin-settings-panel">
            <PanelTitle title={scheduleState.editingId ? `Edit Schedule ${scheduleState.editingId}` : 'Create Schedule Block'} meta="guarded action" />
            {workflowActionsDisabled && <div className="empty-state warning-state">Connect to real FastAPI control-plane data before changing schedules.</div>}
            {scheduleState.error && <div className="empty-state error-state">{scheduleState.error}</div>}
            {scheduleState.message && <div className="empty-state success-state">{scheduleState.message}</div>}
            <form className="workflow-form action-form-grid" onSubmit={handleScheduleSubmit}>
              <WorkflowInput label="Employee ID" name="employee_id" value={scheduleForm.employee_id} onChange={handleScheduleField} required />
              <WorkflowInput label="Date" name="date" type="date" value={scheduleForm.date} onChange={handleScheduleField} required />
              <WorkflowInput label="Start time" name="start_time" type="time" value={scheduleForm.start_time} onChange={handleScheduleField} required />
              <WorkflowInput label="End time" name="end_time" type="time" value={scheduleForm.end_time} onChange={handleScheduleField} required />
              <WorkflowInput label="Location/site ID" name="location" value={scheduleForm.location} onChange={handleScheduleField} required />
              <WorkflowInput label="Department ID" name="department" value={scheduleForm.department} onChange={handleScheduleField} required />
              <WorkflowInput label="Role or job" name="role_or_job" value={scheduleForm.role_or_job} onChange={handleScheduleField} required />
              <WorkflowInput label="Status" name="status" value={scheduleForm.status} onChange={handleScheduleField} required />
              <div className="workflow-actions wide">
                <button type="button" onClick={resetScheduleForm}>Cancel</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || scheduleState.isSaving}>
                  {scheduleState.isSaving ? 'Saving' : scheduleState.editingId ? 'Update shift' : 'Create shift'}
                </button>
              </div>
            </form>
          </article>
          <article className="panel">
            <PanelTitle title="Weekly Calendar" meta={`${weekDays[0]} to ${weekDays[6]}`} />
            <div className="schedule-week-grid">
              {weekDays.map((day) => {
                const dayBlocks = scheduleBlocks.filter((row) => row.date === day);
                return (
                  <section className="schedule-day-card" key={day}>
                    <h3>{fullDate(day) || day}</h3>
                    {dayBlocks.length ? dayBlocks.map((row) => (
                      <article className={`schedule-block ${row.status}`} key={row.schedule_id}>
                        <strong>{row.start_time} - {row.end_time}</strong>
                        <span>{row.employee_id}</span>
                        <small>{row.department} · {row.location} · {row.role_or_job}</small>
                        <div className="row-action-buttons">
                          <button type="button" onClick={() => editScheduleBlock(row)} disabled={workflowActionsDisabled || row.status === 'cancelled'}>Edit</button>
                          <button type="button" onClick={() => handleScheduleCancel(row)} disabled={workflowActionsDisabled || row.status === 'cancelled'}>Cancel</button>
                        </div>
                      </article>
                    )) : (
                      <div className="empty-state compact">No shifts</div>
                    )}
                  </section>
                );
              })}
            </div>
          </article>
          <article className="panel">
            <PanelTitle title="Schedule Blocks" meta={`${formatNumber(scheduleBlocks.length)} rows`} />
            <DataTable
              rows={scheduleBlocks}
              columns={['schedule_id', 'employee_id', 'date', 'start_time', 'end_time', 'department', 'location', 'role_or_job', 'status', 'updated_at']}
              label="schedule blocks"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'scheduleBlocks')}
              error={data.__errors?.scheduleBlocks}
            />
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'Reports') {
      const domain = selectedReportDomain();
      const reportFields = domain.fields || [];
      const selectedFieldSet = new Set(reportFieldKeysFromText());
      const previewRows = reportState.preview?.rows || [];
      const previewColumns = (reportState.preview?.fields || []).map((field) => field.key);
      const savedRows = savedReportRows.map((row) => ({
        report_id: row.report_id,
        name: row.name,
        domain: row.query?.domain || '',
        fields: (row.query?.fields || []).join(', '),
        status: row.status,
        updated_at: row.updated_at,
      }));
      const eventRows = dataEventRows.map((row) => ({
        event_id: row.event_id,
        event_type: row.event_type,
        aggregate_type: row.aggregate_type,
        aggregate_id: row.aggregate_id,
        replay_status: row.replay_status,
        sensitivity_classification: row.sensitivity_classification,
        occurred_at: row.occurred_at,
      }));
      return (
        <section className="section-stack report-builder-page">
          <section className="kpi-grid compact">
            <KpiCard label="Report domains" value={formatNumber(reportCatalogDomains.length)} note="Permission-filtered catalog" />
            <KpiCard label="Visible fields" value={formatNumber(data.reportCatalog?.count || 0)} note="Field-level RBAC applied" />
            <KpiCard label="Saved reports" value={formatNumber(savedReportRows.length)} note="Runtime permissions rechecked" />
            <KpiCard label="Data events" value={formatNumber(dataEventRows.length)} note="Outbox rows visible to this user" />
          </section>
          <article className="panel admin-settings-panel">
            <PanelTitle title="Report Builder" meta={domain.domain || 'catalog'} />
            <p className="section-note panel-note">
              The catalog hides fields this user cannot query. Compensation exports require the dedicated compensation export permission.
            </p>
            {workflowActionsDisabled && <div className="empty-state warning-state">Connect to real FastAPI control-plane data before running reports.</div>}
            {data.__errors?.reportCatalog && <div className="empty-state error-state">Report catalog unavailable: {data.__errors.reportCatalog}</div>}
            {reportState.error && <div className="empty-state error-state">{reportState.error}</div>}
            {reportState.message && <div className="empty-state success-state">{reportState.message}</div>}
            <form className="workflow-form action-form-grid" onSubmit={handleReportPreview}>
              <label>
                <span>Report domain</span>
                <select value={reportBuilderForm.domain} onChange={(event) => handleReportBuilderField('domain', event.target.value)}>
                  {reportCatalogDomains.map((item) => (
                    <option value={item.domain} key={item.domain}>{displayFromCode(item.domain)}</option>
                  ))}
                </select>
              </label>
              <WorkflowInput label="Selected fields" name="fieldsText" value={reportBuilderForm.fieldsText} onChange={handleReportBuilderField} textarea required />
              <label>
                <span>Filter field</span>
                <select value={reportBuilderForm.filterField} onChange={(event) => handleReportBuilderField('filterField', event.target.value)}>
                  <option value="">No filter</option>
                  {reportFields.map((field) => <option value={field.key} key={field.key}>{field.label}</option>)}
                </select>
              </label>
              <label>
                <span>Filter operator</span>
                <select value={reportBuilderForm.filterOperator} onChange={(event) => handleReportBuilderField('filterOperator', event.target.value)}>
                  <option value="contains">Contains</option>
                  <option value="eq">Equals</option>
                  <option value="gte">Greater/equal</option>
                  <option value="lte">Less/equal</option>
                </select>
              </label>
              <WorkflowInput label="Filter value" name="filterValue" value={reportBuilderForm.filterValue} onChange={handleReportBuilderField} />
              <label>
                <span>Sort field</span>
                <select value={reportBuilderForm.sortField} onChange={(event) => handleReportBuilderField('sortField', event.target.value)}>
                  <option value="">No sort</option>
                  {reportFields.map((field) => <option value={field.key} key={field.key}>{field.label}</option>)}
                </select>
              </label>
              <label>
                <span>Sort direction</span>
                <select value={reportBuilderForm.sortDirection} onChange={(event) => handleReportBuilderField('sortDirection', event.target.value)}>
                  <option value="asc">Ascending</option>
                  <option value="desc">Descending</option>
                </select>
              </label>
              <WorkflowInput label="Page size" name="pageSize" type="number" value={reportBuilderForm.pageSize} onChange={handleReportBuilderField} required />
              <WorkflowInput label="Saved report name" name="reportName" value={reportBuilderForm.reportName} onChange={handleReportBuilderField} />
              <WorkflowInput label="Description" name="reportDescription" value={reportBuilderForm.reportDescription} onChange={handleReportBuilderField} />
              <div className="workflow-actions wide">
                <button type="button" onClick={() => { setReportBuilderForm(createReportBuilderDefaults()); setReportState({ isSaving: false, preview: null, exportResult: null, message: '', error: '' }); }}>Reset</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || reportState.isSaving || !reportCatalogDomains.length}>{reportState.isSaving ? 'Running' : 'Run preview'}</button>
                <button type="button" disabled={workflowActionsDisabled || reportState.isSaving} onClick={handleSavedReportSave}>Save report</button>
                <button type="button" disabled={workflowActionsDisabled || reportState.isSaving} onClick={handleReportExport}>Export CSV</button>
              </div>
            </form>
            {reportState.exportResult && (
              <div className="workflow-result success">
                <strong>{reportState.exportResult.filename}</strong>
                <p>{formatNumber(reportState.exportResult.row_count)} rows exported. CSV content is returned by the API for controlled download handling.</p>
              </div>
            )}
          </article>
          <article className="panel">
            <PanelTitle title="Visible Field Catalog" meta={`${formatNumber(reportFields.length)} fields`} />
            <div className="report-field-grid">
              {reportFields.map((field) => (
                <button
                  type="button"
                  className={selectedFieldSet.has(field.key) ? 'report-field-chip active' : 'report-field-chip'}
                  key={`${field.domain}-${field.key}`}
                  onClick={() => {
                    const next = new Set(selectedFieldSet);
                    if (next.has(field.key)) next.delete(field.key);
                    else next.add(field.key);
                    setReportBuilderForm((current) => ({ ...current, fieldsText: Array.from(next).join(', ') }));
                  }}
                >
                  <strong>{field.label}</strong>
                  <span>{field.key} / {field.sensitivity}</span>
                </button>
              ))}
            </div>
          </article>
          <article className="panel">
            <PanelTitle title="Preview Results" meta={`${formatNumber(reportState.preview?.total || 0)} matches`} />
            <DataTable
              rows={previewRows}
              columns={previewColumns.length ? previewColumns : reportFieldKeysFromText()}
              label="report preview"
              isLoading={reportState.isSaving}
              isFallback={false}
              error=""
            />
          </article>
          <article className="panel">
            <PanelTitle title="Saved Reports" meta={`${formatNumber(savedRows.length)} definitions`} />
            {savedRows.length ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>report</th>
                      <th>name</th>
                      <th>domain</th>
                      <th>fields</th>
                      <th>status</th>
                      <th>actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {savedRows.map((row) => (
                      <tr key={row.report_id}>
                        <td>{row.report_id}</td>
                        <td>{row.name}</td>
                        <td>{displayFromCode(row.domain)}</td>
                        <td>{row.fields || 'restricted fields hidden'}</td>
                        <td><StatusBadge status={row.status} /></td>
                        <td>
                          <div className="row-action-buttons">
                            <button type="button" disabled={workflowActionsDisabled || row.status !== 'active'} onClick={() => handleSavedReportRun(row.report_id)}>Run</button>
                            <button type="button" disabled={workflowActionsDisabled || row.status !== 'active'} onClick={() => handleSavedReportExport(row.report_id)}>Export</button>
                            <button type="button" disabled={workflowActionsDisabled || row.status !== 'active'} onClick={() => handleSavedReportDeactivate(row.report_id)}>Deactivate</button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-state">No saved reports are available for this user.</div>
            )}
          </article>
          <article className="panel">
            <PanelTitle title="Data Event Outbox" meta={`${formatNumber(eventRows.length)} events`} />
            <DataTable
              rows={eventRows}
              columns={['event_id', 'event_type', 'aggregate_type', 'aggregate_id', 'replay_status', 'sensitivity_classification', 'occurred_at']}
              label="data event outbox"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'dataEvents')}
              error={data.__errors?.dataEvents}
            />
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'Integrations') {
      const connectionRows = integrationRows.map((row) => ({
        connection_id: row.connection_id,
        display_name: row.display_name,
        integration_type: row.integration_type,
        status: row.status,
        credential_reference: Object.values(row.credential_reference || {}).join(', '),
        updated_at: row.updated_at,
      }));
      const syncRows = integrationSyncRuns.map((row) => ({
        sync_run_id: row.sync_run_id,
        job_id: row.job_id,
        connection_id: row.connection_id,
        status: row.status,
        started_at: row.started_at || row.created_at,
        finished_at: row.finished_at,
        records_processed: row.records_processed,
        error_summary: row.error_summary || row.failure_reason || '',
      }));
      const mappingRows = integrationMappingRows.map((row) => ({
        mapping_id: row.mapping_id,
        connection_id: row.connection_id,
        event_type: row.event_type,
        status: row.status,
        updated_at: row.updated_at,
      }));
      const syncJobRows = integrationSyncJobRows.map((row) => ({
        job_id: row.job_id,
        connection_id: row.connection_id,
        job_name: row.job_name,
        job_type: row.job_type,
        status: row.status,
        schedule: row.schedule,
        updated_at: row.updated_at,
      }));
      const eventRows = dataEventRows.map((row) => ({
        event_id: row.event_id,
        event_type: row.event_type,
        aggregate_type: row.aggregate_type,
        aggregate_id: row.aggregate_id,
        replay_status: row.replay_status,
        sensitivity_classification: row.sensitivity_classification,
      }));
      return (
        <section className="section-stack">
          <section className="integration-grid">
            {integrationCards.map((card) => (
              <IntegrationCard {...card} key={card.title} />
            ))}
          </section>
          <article className="panel admin-settings-panel">
            <PanelTitle title="Integration Connections" meta={`${formatNumber(connectionRows.length)} records`} />
            <p className="section-note panel-note">
              Create disabled integration records and store credential references only. No plaintext secrets are accepted or displayed.
            </p>
            {integrationState.error && <div className="empty-state error-state">{integrationState.error}</div>}
            {integrationState.message && <div className="empty-state success-state">{integrationState.message}</div>}
            <form className="workflow-form action-form-grid" onSubmit={handleIntegrationSave}>
              <WorkflowInput label="Connection ID" name="connection_id" value={integrationForm.connection_id} onChange={handleIntegrationField} />
              <WorkflowInput label="Display name" name="display_name" value={integrationForm.display_name} onChange={handleIntegrationField} required />
              <WorkflowInput label="Integration type" name="integration_type" value={integrationForm.integration_type} onChange={handleIntegrationField} required />
              <WorkflowInput label="Status" name="status" value={integrationForm.status} onChange={handleIntegrationField} required />
              <WorkflowInput label="Config metadata JSON" name="config_metadata_json" value={integrationForm.config_metadata_json} onChange={handleIntegrationField} textarea />
              <WorkflowInput label="Credential reference JSON" name="credential_reference_json" value={integrationForm.credential_reference_json} onChange={handleIntegrationField} textarea required />
              <div className="workflow-actions wide">
                <button type="button" onClick={() => setIntegrationForm(createIntegrationFormDefaults())}>Clear</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || integrationState.isSaving}>{integrationState.isSaving ? 'Saving' : 'Save integration'}</button>
              </div>
            </form>
            <DataTable
              rows={connectionRows}
              columns={['connection_id', 'display_name', 'integration_type', 'status', 'credential_reference', 'updated_at']}
              label="integration connections"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'integrations')}
              error={data.__errors?.integrations}
            />
            <div className="admin-card-grid">
              {integrationRows.map((row) => (
                <article className="admin-action-card" key={row.connection_id}>
                  <strong>{row.display_name}</strong>
                  <span>{row.connection_id} / {row.integration_type} / {row.status}</span>
                  <small>{Object.values(row.credential_reference || {}).join(', ') || 'no credential reference'}</small>
                  <div className="row-action-buttons">
                    <button type="button" onClick={() => editIntegration(row)}>Edit</button>
                    <button type="button" disabled={workflowActionsDisabled || integrationState.isSaving || row.status === 'enabled'} onClick={() => handleIntegrationStatus(row, 'enabled')}>Enable</button>
                    <button type="button" disabled={workflowActionsDisabled || integrationState.isSaving || row.status === 'disabled'} onClick={() => handleIntegrationStatus(row, 'disabled')}>Disable</button>
                  </div>
                </article>
              ))}
            </div>
          </article>
          <article className="panel admin-settings-panel">
            <PanelTitle title="Event Mappings" meta={`${formatNumber(mappingRows.length)} mappings`} />
            <p className="section-note panel-note">
              Map domain-event types to enabled integration connections. Disabled connections do not receive delivery attempts.
            </p>
            <form className="workflow-form action-form-grid" onSubmit={handleIntegrationMappingSave}>
              <WorkflowInput label="Mapping ID" name="mapping_id" value={integrationMappingForm.mapping_id} onChange={handleIntegrationMappingField} />
              <WorkflowInput label="Connection ID" name="connection_id" value={integrationMappingForm.connection_id} onChange={handleIntegrationMappingField} required />
              <WorkflowInput label="Event type" name="event_type" value={integrationMappingForm.event_type} onChange={handleIntegrationMappingField} required />
              <WorkflowInput label="Status" name="status" value={integrationMappingForm.status} onChange={handleIntegrationMappingField} required />
              <WorkflowInput label="Config metadata JSON" name="config_metadata_json" value={integrationMappingForm.config_metadata_json} onChange={handleIntegrationMappingField} textarea />
              <div className="workflow-actions wide">
                <button type="button" onClick={() => setIntegrationMappingForm(createIntegrationMappingFormDefaults())}>Clear</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || integrationState.isSaving}>Save mapping</button>
              </div>
            </form>
            {mappingRows.length ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>mapping</th>
                      <th>connection</th>
                      <th>event type</th>
                      <th>status</th>
                      <th>actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {mappingRows.map((row) => (
                      <tr key={row.mapping_id}>
                        <td>{row.mapping_id}</td>
                        <td>{row.connection_id}</td>
                        <td>{row.event_type}</td>
                        <td><StatusBadge status={row.status} /></td>
                        <td>
                          <div className="row-action-buttons">
                            <button type="button" onClick={() => editIntegrationMapping(row)}>Edit</button>
                            <button type="button" disabled={workflowActionsDisabled || row.status === 'enabled'} onClick={() => handleIntegrationMappingStatus(row, 'enabled')}>Enable</button>
                            <button type="button" disabled={workflowActionsDisabled || row.status === 'disabled'} onClick={() => handleIntegrationMappingStatus(row, 'disabled')}>Disable</button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-state">No event mappings are configured yet.</div>
            )}
          </article>
          <article className="panel admin-settings-panel">
            <PanelTitle title="Sync Jobs" meta={`${formatNumber(syncJobRows.length)} jobs`} />
            <form className="workflow-form action-form-grid" onSubmit={handleIntegrationSyncJobSave}>
              <WorkflowInput label="Job ID" name="job_id" value={integrationSyncJobForm.job_id} onChange={handleIntegrationSyncJobField} />
              <WorkflowInput label="Connection ID" name="connection_id" value={integrationSyncJobForm.connection_id} onChange={handleIntegrationSyncJobField} required />
              <WorkflowInput label="Job name" name="job_name" value={integrationSyncJobForm.job_name} onChange={handleIntegrationSyncJobField} required />
              <WorkflowInput label="Job type" name="job_type" value={integrationSyncJobForm.job_type} onChange={handleIntegrationSyncJobField} required />
              <WorkflowInput label="Status" name="status" value={integrationSyncJobForm.status} onChange={handleIntegrationSyncJobField} required />
              <WorkflowInput label="Schedule" name="schedule" value={integrationSyncJobForm.schedule} onChange={handleIntegrationSyncJobField} />
              <WorkflowInput label="Config metadata JSON" name="config_metadata_json" value={integrationSyncJobForm.config_metadata_json} onChange={handleIntegrationSyncJobField} textarea />
              <label>
                <span>Manual run result</span>
                <select value={integrationSyncJobForm.force_status} onChange={(event) => handleIntegrationSyncJobField('force_status', event.target.value)}>
                  <option value="succeeded">Succeeded</option>
                  <option value="failed">Failed</option>
                </select>
              </label>
              <div className="workflow-actions wide">
                <button type="button" onClick={() => setIntegrationSyncJobForm(createIntegrationSyncJobFormDefaults())}>Clear</button>
                <button type="submit" className="primary" disabled={workflowActionsDisabled || integrationState.isSaving}>Save sync job</button>
              </div>
            </form>
            {syncJobRows.length ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>job</th>
                      <th>connection</th>
                      <th>name</th>
                      <th>status</th>
                      <th>actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {syncJobRows.map((row) => (
                      <tr key={row.job_id}>
                        <td>{row.job_id}</td>
                        <td>{row.connection_id}</td>
                        <td>{row.job_name}</td>
                        <td><StatusBadge status={row.status} /></td>
                        <td>
                          <div className="row-action-buttons">
                            <button
                              type="button"
                              onClick={() => {
                                setIntegrationSyncJobForm((current) => ({ ...current, ...row, config_metadata_json: '{}', force_status: current.force_status || 'succeeded' }));
                                setIntegrationState({ isSaving: false, message: `Editing sync job ${row.job_id}`, error: '' });
                              }}
                            >
                              Edit
                            </button>
                            <button type="button" disabled={workflowActionsDisabled || row.status !== 'active'} onClick={() => handleIntegrationSyncRun(row, integrationSyncJobForm.force_status)}>
                              Start run
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-state">No sync jobs are configured yet.</div>
            )}
          </article>
          <article className="panel">
            <PanelTitle title="Integration Sync History" meta={`${formatNumber(syncRows.length)} runs`} />
            {syncRows.length ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>run</th>
                      <th>job</th>
                      <th>connection</th>
                      <th>status</th>
                      <th>started</th>
                      <th>summary</th>
                      <th>actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {syncRows.map((row) => (
                      <tr key={row.sync_run_id}>
                        <td>{row.sync_run_id}</td>
                        <td>{row.job_id}</td>
                        <td>{row.connection_id}</td>
                        <td><StatusBadge status={row.status} /></td>
                        <td>{formatTimestamp(row.started_at)}</td>
                        <td>{row.error_summary || `${formatNumber(row.records_processed || 0)} records`}</td>
                        <td>
                          <button type="button" disabled={workflowActionsDisabled || row.status === 'cancelled'} onClick={() => handleIntegrationSyncRunCancel(row)}>Cancel</button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <DataTable
                rows={syncRows}
                columns={['sync_run_id', 'connection_id', 'status', 'started_at', 'finished_at', 'error_summary']}
                label="integration sync runs"
                isLoading={readiness.isLoading}
                isFallback={fallbackFor(data, 'integrationSyncHistory')}
                error={data.__errors?.integrationSyncHistory}
              />
            )}
          </article>
          <article className="panel">
            <PanelTitle title="Data Event Outbox" meta={`${formatNumber(eventRows.length)} visible`} />
            <DataTable
              rows={eventRows}
              columns={['event_id', 'event_type', 'aggregate_type', 'aggregate_id', 'replay_status', 'sensitivity_classification']}
              label="integration data events"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'dataEvents')}
              error={data.__errors?.dataEvents}
            />
          </article>
        </section>
      );
    }

    if (activeAdminSection === 'Audit Log') {
      const controlPlaneAuditRows = auditEventRows.map((row) => ({
        event_id: row.event_id,
        event_type: row.event_type,
        actor_user_id: row.actor_user_id,
        target_type: row.target_type,
        target_id: row.target_id,
        workflow_id: row.workflow_id,
        request_id: row.request_id,
        correlation_id: row.correlation_id,
        created_at: row.created_at,
      }));
      return (
        <section className="section-stack">
          <section className="kpi-grid compact">
            <KpiCard label="Control-plane events" value={formatNumber(controlPlaneAuditRows.length)} note="Permission-gated audit envelope" />
            <KpiCard label="Run events" value={formatNumber(auditRows.length)} note="Generation, validation, and export metadata" />
            <KpiCard label="Security events" value={formatNumber(securityEvents.length)} note="Read-only monitoring store" />
            <KpiCard label="User access events" value={formatNumber(userAccessEvents.length)} note="Read-only monitoring store" />
          </section>
          <article className="panel admin-settings-panel">
            <PanelTitle title="Audit Event Search" meta="read-only" />
            {auditSearchState.error && <div className="empty-state error-state">{auditSearchState.error}</div>}
            {auditSearchState.message && <div className="empty-state success-state">{auditSearchState.message}</div>}
            <form className="workflow-form action-form-grid" onSubmit={handleAuditSearch}>
              <WorkflowInput label="Actor user ID" name="actor" value={auditFilters.actor} onChange={handleAuditFilter} />
              <WorkflowInput label="Event type" name="event_type" value={auditFilters.event_type} onChange={handleAuditFilter} />
              <WorkflowInput label="Target type" name="target_type" value={auditFilters.target_type} onChange={handleAuditFilter} />
              <WorkflowInput label="Target ID" name="target_id" value={auditFilters.target_id} onChange={handleAuditFilter} />
              <WorkflowInput label="Date from" name="date_from" type="date" value={auditFilters.date_from} onChange={handleAuditFilter} />
              <WorkflowInput label="Date to" name="date_to" type="date" value={auditFilters.date_to} onChange={handleAuditFilter} />
              <WorkflowInput label="Workflow ID" name="workflow_id" value={auditFilters.workflow_id} onChange={handleAuditFilter} />
              <WorkflowInput label="Correlation ID" name="correlation_id" value={auditFilters.correlation_id} onChange={handleAuditFilter} />
              <WorkflowInput label="Request ID" name="request_id" value={auditFilters.request_id} onChange={handleAuditFilter} />
              <div className="workflow-actions wide">
                <button type="button" onClick={() => { setAuditFilters(createAuditFilterDefaults()); setAuditSearchState({ isLoading: false, rows: null, message: '', error: '' }); }}>Clear filters</button>
                <button type="submit" className="primary" disabled={auditSearchState.isLoading}>{auditSearchState.isLoading ? 'Searching' : 'Search audit events'}</button>
              </div>
            </form>
            <DataTable
              rows={controlPlaneAuditRows}
              columns={['event_id', 'event_type', 'actor_user_id', 'target_type', 'target_id', 'workflow_id', 'request_id', 'correlation_id', 'created_at']}
              label="control-plane audit events"
              isLoading={readiness.isLoading || auditSearchState.isLoading}
              isFallback={fallbackFor(data, 'controlPlaneAuditEvents')}
              error={data.__errors?.controlPlaneAuditEvents}
            />
          </article>
          <article className="panel">
            <PanelTitle title="Operation Audit Log" meta={`${formatNumber(auditRows.length)} rows`} />
            <DataTable
              rows={auditRows}
              columns={['source', 'run_id', 'run_type', 'status', 'finished_at', 'rows_affected', 'error_message']}
              label="operation audit log"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'runHistory') && fallbackFor(data, 'runs')}
              error={data.__errors?.runHistory || data.__errors?.runs}
            />
          </article>
          <article className="panel">
            <PanelTitle title="User Access Events" meta={`${formatNumber(userAccessEvents.length)} events`} />
            <DataTable
              rows={userAccessEvents}
              columns={['timestamp_utc', 'auth_event_type', 'username', 'role', 'success', 'failure_reason']}
              label="user access events"
              isLoading={readiness.isLoading}
              isFallback={fallbackFor(data, 'userAccess')}
              error={data.__errors?.userAccess}
            />
          </article>
        </section>
      );
    }

    return (
      <section className="section-stack">
        <article className="panel admin-settings-panel">
          <PanelTitle title="General Settings" meta="read-only" />
          <div className="admin-settings-grid">
            <AdminSettingField label="Company Name" value="Evergen Enterprise HRIS" />
            <AdminSettingField label="Environment" value={data.health?.environment || 'local development'} />
            <AdminSettingField label="API Base URL" value={readiness.apiBaseUrl} wide />
            <AdminSettingField label="Service Status" value={data.health?.status || readiness.connectionLabel} />
            <AdminSettingField label="Storage Backend" value={readiness.storageBackend} />
            <AdminSettingField label="Database Status" value={storage.database_status || 'not_enabled'} />
            <AdminSettingField label="Data Root" value={readiness.dataRoot} wide />
            <AdminSettingField label="Export Root" value={readiness.exportRoot} wide />
            <AdminSettingField label="Latest Generation" value={formatTimestamp(readiness.generationAt)} />
            <AdminSettingField label="Validation" value={`${readiness.validationStatus} / ${freshnessLabel(readiness.validationFreshness)}`} />
            <AdminSettingField label="Latest Export" value={`${readiness.exportBatch} / ${freshnessLabel(readiness.exportFreshness)}`} />
            <AdminSettingField label="Active Warnings" value={formatNumber(readiness.warningCount)} />
          </div>
          <div className="settings-footer">
            <span>Settings are sourced from readiness, health, config, and metadata endpoints. Editing requires a future approved settings plan.</span>
            <button type="button" className="primary" onClick={() => onOpenAction?.('admin.saveSettings')}>
              Save Settings
            </button>
          </div>
        </article>
        <ReadinessOverview readiness={readiness} />
        <section className="section-grid">
          <ExportActionPanel readiness={readiness} actionState={actionState} onExport={() => onAction('export')} />
          <article className="panel">
            <PanelTitle title="API & Storage Details" meta={readiness.storageBackend} />
            <div className="metric-list">
              <div><span>API</span><strong>{readiness.connectionLabel}</strong></div>
              <div><span>Base URL</span><strong>{readiness.apiBaseUrl}</strong></div>
              <div><span>Data root</span><strong>{readiness.dataRoot}</strong></div>
              <div><span>Export root</span><strong>{readiness.exportRoot}</strong></div>
              <div><span>Validation</span><strong>{readiness.validationStatus} / {freshnessLabel(readiness.validationFreshness)}</strong></div>
              <div><span>Export</span><strong>{freshnessLabel(readiness.exportFreshness)}</strong></div>
            </div>
          </article>
        </section>
        <OperationConsole
          data={data}
          readiness={readiness}
          actionState={actionState}
          onAction={onAction}
          onContinuousStart={onContinuousStart}
          onContinuousStop={onContinuousStop}
        />
        <article className="panel">
          <PanelTitle title="Runtime Details" meta={data.health?.status || 'offline'} />
          <DataTable
            rows={healthRows}
            columns={['name', 'value']}
            label="administration runtime details"
            isLoading={readiness.isLoading}
            isFallback={fallbackFor(data, 'health')}
            error={data.__errors?.health}
          />
        </article>
      </section>
    );
  }

  return (
    <section className="section-stack">
      <div className="system-page-header">
        <div>
          <h2>Administration</h2>
          <p>System settings, readiness, guarded operations, integrations, and read-only audit context.</p>
        </div>
        <StatusBadge status={data.health?.status || 'offline'} />
      </div>
      <section className="administration-layout">
        <aside className="admin-subnav" aria-label="Administration sections">
          {adminSections.map((section) => (
            <button
              type="button"
              className={activeAdminSection === section.label ? 'active' : ''}
              key={section.label}
              onClick={() => setActiveAdminSection(section.label)}
            >
              <NavIcon name={section.icon} />
              <span>{section.label}</span>
              {activeAdminSection === section.label && <span>&gt;</span>}
            </button>
          ))}
        </aside>
        <div className="admin-content">{renderAdminSection()}</div>
      </section>
    </section>
  );
}

function AppFooter({ data }) {
  const build = data.health?.build || {};
  return (
    <footer className="app-footer">
      <span>Evergen Enterprise HRIS {data.health?.version || data.config?.version || '0.4.0'}</span>
      <span>{build.build_branch || 'local'} / {build.build_sha || 'unknown'}</span>
      <span>{displayApiBaseUrl()}</span>
    </footer>
  );
}

function renderSection(activeSection, data, readiness, actionState, onAction, onContinuousStart, onContinuousStop, staffingWorkflow, lifecycleWorkflow, onRefresh, onOpenAction) {
  if (activeSection === 'Dashboard') {
    return (
      <Dashboard
        data={data}
        readiness={readiness}
        actionState={actionState}
        onAction={onAction}
        onContinuousStart={onContinuousStart}
        onContinuousStop={onContinuousStop}
      />
    );
  }
  if (activeSection === 'Workers') return <Workers data={data} readiness={readiness} lifecycleWorkflow={lifecycleWorkflow} />;
  if (activeSection === 'Departments') return <Departments data={data} readiness={readiness} />;
  if (activeSection === 'Payroll') return <Payroll data={data} readiness={readiness} onOpenAction={onOpenAction} />;
  if (activeSection === 'Time & Attendance') return <TimeAttendance data={data} readiness={readiness} onOpenAction={onOpenAction} />;
  if (activeSection === 'Benefits') return <Benefits data={data} readiness={readiness} onOpenAction={onOpenAction} />;
  if (activeSection === 'PTO / Absence') return <PtoAbsence data={data} readiness={readiness} onRefresh={onRefresh} />;
  if (activeSection === 'Hiring & Terminations') return <HiringTerminations data={data} readiness={readiness} lifecycleWorkflow={lifecycleWorkflow} onOpenAction={onOpenAction} />;
  if (activeSection === 'Training / Compliance') return <TrainingCompliance data={data} readiness={readiness} onOpenAction={onOpenAction} />;
  if (activeSection === 'Headcount Planning') return <HeadcountPlanning data={data} readiness={readiness} onOpenAction={onOpenAction} />;
  if (activeSection === 'Labor Budget') return <LaborBudget data={data} readiness={readiness} onOpenAction={onOpenAction} />;
  if (activeSection === 'Forecast Scenarios') return <ForecastScenarios data={data} readiness={readiness} onOpenAction={onOpenAction} />;
  if (activeSection === 'Plan vs Actual') return <PlanActual data={data} readiness={readiness} onOpenAction={onOpenAction} />;
  if (activeSection === 'Positions') return <Positions data={data} readiness={readiness} workflow={staffingWorkflow} onOpenAction={onOpenAction} />;
  if (activeSection === 'Reports / Exports') return <Exports data={data} readiness={readiness} actionState={actionState} onExport={() => onAction('export')} onOpenAction={onOpenAction} />;
  if (activeSection === 'Administration') {
    return (
      <Administration
        data={data}
        readiness={readiness}
        actionState={actionState}
        onAction={onAction}
        onContinuousStart={onContinuousStart}
        onContinuousStop={onContinuousStop}
        onRefresh={onRefresh}
        onOpenAction={onOpenAction}
      />
    );
  }

  const config = sectionConfig[activeSection];
  if (config) {
    return (
      <DataSection
        config={config}
        payload={data[config.key]}
        isLoading={readiness.isLoading}
        isFallback={fallbackFor(data, config.key)}
        error={data.__errors?.[config.key]}
      />
    );
  }
  return <Dashboard data={data} readiness={readiness} actionState={actionState} onAction={onAction} onContinuousStart={onContinuousStart} onContinuousStop={onContinuousStop} />;
}

function App() {
  const [activeSection, setActiveSection] = useState(() => sectionFromLocation());
  const [apiData, setApiData] = useState(null);
  const [loadState, setLoadState] = useState('loading');
  const [actionState, setActionState] = useState('');
  const [staffingState, setStaffingState] = useState(() => createDefaultStaffingState());
  const [lifecycleState, setLifecycleState] = useState(() => createDefaultLifecycleState());
  const [benefitPlanState, setBenefitPlanState] = useState(() => createDefaultBenefitPlanState());
  const [enrollmentPeriodState, setEnrollmentPeriodState] = useState(() => createDefaultEnrollmentPeriodState());
  const [employeeEnrollmentState, setEmployeeEnrollmentState] = useState(() => createDefaultEmployeeEnrollmentState());
  const [lifeEventState, setLifeEventState] = useState(() => createDefaultLifeEventState());
  const [lifeEventDecisionState, setLifeEventDecisionState] = useState(() => createDefaultLifeEventDecisionState());
  const [talentState, setTalentState] = useState(() => createDefaultTalentState());
  const [timeState, setTimeState] = useState(() => createDefaultTimeState());
  const [payrollState, setPayrollState] = useState(() => createDefaultPayrollState());
  const [trainingState, setTrainingState] = useState(() => createDefaultTrainingState());
  const [planningState, setPlanningState] = useState(() => createDefaultPlanningState());
  const [notificationOpen, setNotificationOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [actionModal, setActionModal] = useState(null);
  const apiDataRef = useRef(null);
  const latestDataRef = useRef(null);

  function applyApiDataPatch(patch) {
    const nextApiData = { ...(apiDataRef.current || {}), ...patch };
    apiDataRef.current = nextApiData;
    const nextData = mergeData(nextApiData);
    latestDataRef.current = nextData;
    setApiData(nextApiData);
    return nextData;
  }

  function upsertWorkflowRow(payload, row, idField, tableName) {
    if (!row?.[idField]) return payload;
    const existingRows = rowsOf(payload);
    const rowIndex = existingRows.findIndex((item) => item[idField] === row[idField]);
    const nextRows = rowIndex >= 0
      ? existingRows.map((item, index) => (index === rowIndex ? row : item))
      : [row, ...existingRows];
    return {
      ...(payload || {}),
      domain: payload?.domain || 'adp',
      table_name: payload?.table_name || tableName,
      status: 'ok',
      count: Math.max(Number(payload?.count || 0), nextRows.length),
      limit: payload?.limit || 100,
      offset: payload?.offset || 0,
      rows: nextRows,
    };
  }

  function applyBenefitsWorkflowResult(result) {
    if (!result || result.status !== 'completed') return latestDataRef.current || data;
    const current = latestDataRef.current || data;
    const patch = {};
    if (result.created_plan) {
      patch.benefitPlans = upsertWorkflowRow(current.benefitPlans, result.created_plan, 'plan_id', 'benefit_plans');
    }
    if (result.created_enrollment_period) {
      patch.enrollmentPeriods = upsertWorkflowRow(current.enrollmentPeriods, result.created_enrollment_period, 'enrollment_period_id', 'enrollment_periods');
    }
    if (result.created_enrollment) {
      patch.employeeEnrollments = upsertWorkflowRow(current.employeeEnrollments, result.created_enrollment, 'enrollment_id', 'employee_enrollments');
    }
    if (result.created_life_event || result.updated_life_event) {
      patch.lifeEvents = upsertWorkflowRow(current.lifeEvents, result.created_life_event || result.updated_life_event, 'event_id', 'benefit_life_events');
    }
    return Object.keys(patch).length ? applyApiDataPatch(patch) : current;
  }

  function applyTalentWorkflowResult(result) {
    if (!result || !['completed', 'reminder_recorded'].includes(result.status)) return latestDataRef.current || data;
    const current = latestDataRef.current || data;
    const patch = {};
    if (result.created_requisition) {
      patch.talentRequisitions = upsertWorkflowRow(current.talentRequisitions, result.created_requisition, 'requisition_id', 'talent_requisitions');
    }
    if (result.created_candidate || result.updated_candidate) {
      patch.talentCandidates = upsertWorkflowRow(current.talentCandidates, result.created_candidate || result.updated_candidate, 'candidate_id', 'talent_candidates');
    }
    if (result.created_offer || result.updated_offer) {
      patch.talentOffers = upsertWorkflowRow(current.talentOffers, result.created_offer || result.updated_offer, 'offer_id', 'talent_offers');
    }
    if (result.created_onboarding_task || result.updated_onboarding_task || result.onboarding_task) {
      patch.onboardingTasks = upsertWorkflowRow(
        current.onboardingTasks,
        result.created_onboarding_task || result.updated_onboarding_task || result.onboarding_task,
        'task_id',
        'onboarding_tasks',
      );
    }
    return Object.keys(patch).length ? applyApiDataPatch(patch) : current;
  }

  function applyTimeWorkflowResult(result) {
    if (!result || result.status !== 'completed') return latestDataRef.current || data;
    const current = latestDataRef.current || data;
    const patch = {};
    if (result.updated_timecard) {
      patch.timecards = upsertWorkflowRow(current.timecards, result.updated_timecard, 'timecard_id', 'adp_timecards');
    }
    if (result.created_overtime_request || result.updated_overtime_request) {
      patch.overtimeRequests = upsertWorkflowRow(
        current.overtimeRequests,
        result.created_overtime_request || result.updated_overtime_request,
        'request_id',
        'overtime_requests',
      );
    }
    if (result.created_work_schedule) {
      patch.workSchedules = upsertWorkflowRow(current.workSchedules, result.created_work_schedule, 'schedule_id', 'work_schedules');
    }
    if (result.created_schedule_assignment) {
      patch.scheduleAssignments = upsertWorkflowRow(
        current.scheduleAssignments,
        result.created_schedule_assignment,
        'schedule_assignment_id',
        'schedule_assignments',
      );
    }
    return Object.keys(patch).length ? applyApiDataPatch(patch) : current;
  }

  function applyPayrollWorkflowResult(result) {
    if (!result || result.status !== 'completed') return latestDataRef.current || data;
    const current = latestDataRef.current || data;
    const patch = {};
    if (result.created_run || result.updated_run) {
      patch.payrollRuns = upsertWorkflowRow(current.payrollRuns, result.created_run || result.updated_run, 'payroll_run_id', 'payroll_runs');
    }
    if (result.created_adjustment) {
      patch.payrollAdjustments = upsertWorkflowRow(current.payrollAdjustments, result.created_adjustment, 'adjustment_id', 'payroll_adjustments');
    }
    return Object.keys(patch).length ? applyApiDataPatch(patch) : current;
  }

  function applyTrainingWorkflowResult(result) {
    if (!result || !['completed', 'reminder_recorded'].includes(result.status)) return latestDataRef.current || data;
    const current = latestDataRef.current || data;
    const patch = {};
    if (result.created_course) {
      patch.trainingCourses = upsertWorkflowRow(current.trainingCourses, result.created_course, 'course_id', 'training_courses');
    }
    if (result.created_assignments?.length) {
      let nextAssignments = current.trainingAssignments;
      result.created_assignments.forEach((assignment) => {
        nextAssignments = upsertWorkflowRow(nextAssignments, assignment, 'assignment_id', 'training_course_assignments');
      });
      patch.trainingAssignments = nextAssignments;
    }
    if (result.updated_assignment) {
      patch.trainingAssignments = upsertWorkflowRow(patch.trainingAssignments || current.trainingAssignments, result.updated_assignment, 'assignment_id', 'training_course_assignments');
    }
    if (result.created_training_record) {
      patch.training = upsertWorkflowRow(current.training, result.created_training_record, 'training_record_id', 'adp_training_records');
    }
    if (result.created_reminder) {
      patch.trainingReminders = upsertWorkflowRow(current.trainingReminders, result.created_reminder, 'reminder_event_id', 'training_reminder_events');
    }
    if (result.created_certification || result.updated_certification) {
      patch.trainingCertifications = upsertWorkflowRow(
        patch.trainingCertifications || current.trainingCertifications,
        result.created_certification || result.updated_certification,
        'certification_id',
        'employee_certifications',
      );
    }
    return Object.keys(patch).length ? applyApiDataPatch(patch) : current;
  }

  function applyPlanningWorkflowResult(result) {
    if (!result || result.status !== 'completed') return latestDataRef.current || data;
    const current = latestDataRef.current || data;
    const patch = {};
    if (result.created_plan || result.updated_plan) {
      patch.headcountPlans = upsertWorkflowRow(current.headcountPlans, result.created_plan || result.updated_plan, 'plan_id', 'headcount_plans');
    }
    if (result.created_lines?.length) {
      let nextLines = current.headcountPlanLines;
      result.created_lines.forEach((line) => {
        if (line.plan_id) nextLines = upsertWorkflowRow(nextLines, line, 'line_id', 'headcount_plan_lines');
      });
      patch.headcountPlanLines = nextLines;
    }
    if (result.updated_line?.plan_id) {
      patch.headcountPlanLines = upsertWorkflowRow(patch.headcountPlanLines || current.headcountPlanLines, result.updated_line, 'line_id', 'headcount_plan_lines');
    }
    if (result.created_budget || result.updated_budget) {
      patch.laborBudgets = upsertWorkflowRow(current.laborBudgets, result.created_budget || result.updated_budget, 'budget_id', 'labor_budgets');
    }
    if (result.created_lines?.length) {
      let nextBudgetLines = current.laborBudgetLines;
      result.created_lines.forEach((line) => {
        if (line.budget_id) nextBudgetLines = upsertWorkflowRow(nextBudgetLines, line, 'line_id', 'labor_budget_lines');
      });
      patch.laborBudgetLines = nextBudgetLines;
    }
    if (result.updated_line?.budget_id) {
      patch.laborBudgetLines = upsertWorkflowRow(patch.laborBudgetLines || current.laborBudgetLines, result.updated_line, 'line_id', 'labor_budget_lines');
    }
    if (result.created_scenario || result.updated_scenario) {
      patch.forecastWorkflowScenarios = upsertWorkflowRow(current.forecastWorkflowScenarios, result.created_scenario || result.updated_scenario, 'scenario_id', 'forecast_scenarios');
    }
    if (result.created_outputs?.length) {
      let nextOutputs = current.forecastOutputs;
      result.created_outputs.forEach((output) => {
        nextOutputs = upsertWorkflowRow(nextOutputs, output, 'output_id', 'forecast_outputs');
      });
      patch.forecastOutputs = nextOutputs;
    }
    if (result.created_report_request) {
      patch.planningReportRequests = upsertWorkflowRow(current.planningReportRequests, result.created_report_request, 'report_request_id', 'planning_report_requests');
    }
    return Object.keys(patch).length ? applyApiDataPatch(patch) : current;
  }

  useEffect(() => {
    const syncRoute = () => setActiveSection(sectionFromLocation());
    window.addEventListener('popstate', syncRoute);
    return () => window.removeEventListener('popstate', syncRoute);
  }, []);

  useEffect(() => {
    if (routePathFromLocation() === '/') {
      window.history.replaceState({}, '', urlForSection('Dashboard'));
    }
  }, []);

  useEffect(() => {
    let isMounted = true;
    loadCriticalSimulatorData()
      .then((result) => {
        if (!isMounted) return;
        applyApiDataPatch(result);
        setLoadState(hasEndpointData(result) ? 'connected' : 'offline');
        deferHydration(() => {
          loadDashboardDetailData().then((detailResult) => {
            if (isMounted) {
              applyApiDataPatch(detailResult);
            }
          });
        });
      })
      .catch(() => {
        if (!isMounted) return;
        setLoadState('offline');
      });
    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    let isMounted = true;
    loadSectionData(activeSection).then((sectionResult) => {
      if (isMounted) {
        applyApiDataPatch(sectionResult);
      }
    });
    return () => {
      isMounted = false;
    };
  }, [activeSection]);

  const data = useMemo(() => mergeData(apiData), [apiData]);
  apiDataRef.current = apiData;
  latestDataRef.current = data;
  const readiness = useMemo(() => buildReadiness(data, loadState), [data, loadState]);

  async function refreshCurrentView() {
    const [critical, dashboardDetails, sectionDetails] = await Promise.all([
      loadCriticalSimulatorData(),
      loadDashboardDetailData(),
      loadSectionData(activeSection),
    ]);
    const refreshed = { ...critical, ...dashboardDetails, ...sectionDetails };
    const refreshedData = applyApiDataPatch(refreshed);
    setLoadState(hasEndpointData(refreshed) ? 'connected' : 'offline');
    return refreshedData;
  }

  async function refreshBenefitsData() {
    const [critical, benefitsDetails] = await Promise.all([
      loadCriticalSimulatorData(),
      loadSectionData('Benefits'),
    ]);
    const refreshed = { ...critical, ...benefitsDetails };
    const refreshedData = applyApiDataPatch(refreshed);
    setLoadState(hasEndpointData(refreshed) ? 'connected' : 'offline');
    return refreshedData;
  }

  async function refreshTalentData() {
    const [critical, talentDetails] = await Promise.all([
      loadCriticalSimulatorData(),
      loadSectionData('Hiring & Terminations'),
    ]);
    const refreshed = { ...critical, ...talentDetails };
    const refreshedData = applyApiDataPatch(refreshed);
    setLoadState(hasEndpointData(refreshed) ? 'connected' : 'offline');
    return refreshedData;
  }

  async function refreshTimeData() {
    const [critical, timeDetails] = await Promise.all([
      loadCriticalSimulatorData(),
      loadSectionData('Time & Attendance'),
    ]);
    const refreshed = { ...critical, ...timeDetails };
    const refreshedData = applyApiDataPatch(refreshed);
    setLoadState(hasEndpointData(refreshed) ? 'connected' : 'offline');
    return refreshedData;
  }

  async function refreshPayrollData() {
    const [critical, payrollDetails] = await Promise.all([
      loadCriticalSimulatorData(),
      loadSectionData('Payroll'),
    ]);
    const refreshed = { ...critical, ...payrollDetails };
    const refreshedData = applyApiDataPatch(refreshed);
    setLoadState(hasEndpointData(refreshed) ? 'connected' : 'offline');
    return refreshedData;
  }

  async function refreshTrainingData() {
    const [critical, trainingDetails] = await Promise.all([
      loadCriticalSimulatorData(),
      loadSectionData('Training / Compliance'),
    ]);
    const refreshed = { ...critical, ...trainingDetails };
    const refreshedData = applyApiDataPatch(refreshed);
    setLoadState(hasEndpointData(refreshed) ? 'connected' : 'offline');
    return refreshedData;
  }

  async function refreshPlanningData(section = activeSection) {
    const sections = ['Headcount Planning', 'Labor Budget', 'Forecast Scenarios', 'Plan vs Actual'];
    const [critical, ...details] = await Promise.all([
      loadCriticalSimulatorData(),
      ...sections.map((name) => loadSectionData(name === section ? section : name)),
    ]);
    const refreshed = Object.assign({}, critical, ...details);
    const refreshedData = applyApiDataPatch(refreshed);
    setLoadState(hasEndpointData(refreshed) ? 'connected' : 'offline');
    return refreshedData;
  }

  async function handleAction(action) {
    const confirmed = window.confirm(`Confirm ${action} action against local HRIS source data?`);
    if (!confirmed) return;
    setActionState(`${actionLabel(action)} running`);
    try {
      const result = await postGenerationAction(action);
      await refreshCurrentView();
      setActionState(actionSuccessMessage(action, result));
    } catch (error) {
      setActionState(actionFailureMessage(action, error));
    }
  }

  async function handleContinuousStart({ cycles, intervalSeconds }) {
    const confirmed = window.confirm(`Start continuous generation for ${cycles} cycle(s)?`);
    if (!confirmed) return;
    setActionState('continuous start running');
    try {
      await postSimulatorAction(`/api/continuous/start?cycles=${cycles}&interval_seconds=${intervalSeconds}&seed=20260529&scale=1`);
      await refreshCurrentView();
      setActionState('continuous start accepted');
    } catch (error) {
      setActionState('continuous start failed');
    }
  }

  async function handleContinuousStop() {
    const confirmed = window.confirm('Request continuous generation stop?');
    if (!confirmed) return;
    setActionState('continuous stop running');
    try {
      await postSimulatorAction('/api/continuous/stop');
      await refreshCurrentView();
      setActionState('continuous stop requested');
    } catch (error) {
      setActionState('continuous stop failed');
    }
  }

  function handleOpenAction(actionId, context = {}) {
    const latestData = latestDataRef.current || data;
    if (actionId === 'benefits.openEnrollment') {
      setEnrollmentPeriodState({
        ...createDefaultEnrollmentPeriodState(rowsOf(latestData.benefitPlans)),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    if (actionId === 'benefits.addPlan') {
      setBenefitPlanState({
        ...createDefaultBenefitPlanState(),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    if (actionId === 'benefits.enrollEmployee') {
      setEmployeeEnrollmentState({
        ...createDefaultEmployeeEnrollmentState(rowsOf(latestData.workers), rowsOf(latestData.enrollmentPeriods), rowsOf(latestData.benefitPlans)),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    if (actionId === 'benefits.reportLifeEvent') {
      setLifeEventState({
        ...createDefaultLifeEventState(rowsOf(latestData.workers), rowsOf(latestData.benefitPlans)),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    if (actionId === 'benefits.approveLifeEvent' || actionId === 'benefits.denyLifeEvent') {
      const decision = actionId === 'benefits.approveLifeEvent' ? 'approve' : 'deny';
      setLifeEventDecisionState({
        ...createDefaultLifeEventDecisionState(),
        isOpen: true,
        decision,
        event: context.event || null,
        form: {
          decision_notes: '',
          supporting_document_ref: context.event?.supporting_document_ref || '',
        },
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    const talentActionModes = {
      'talent.createRequisition': 'requisition',
      'talent.addCandidate': 'candidate',
      'talent.advanceCandidate': 'candidateAdvance',
      'talent.rejectCandidate': 'candidateReject',
      'talent.extendOffer': 'offer',
      'talent.acceptOffer': 'offerAccept',
      'talent.declineOffer': 'offerDecline',
      'talent.createOnboardingTask': 'onboarding',
      'talent.completeOnboarding': 'onboardingComplete',
      'talent.remindOnboarding': 'onboardingReminder',
    };
    if (talentActionModes[actionId]) {
      setTalentState({
        ...createDefaultTalentState(talentActionModes[actionId], latestData, context),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    const timeActionModes = {
      'time.submitTimecard': 'submitTimecard',
      'time.approveTimecard': 'approveTimecard',
      'time.rejectTimecard': 'rejectTimecard',
      'time.overrideTimecard': 'overrideTimecard',
      'time.addOvertime': 'overtime',
      'time.approveOvertime': 'overtimeApprove',
      'time.denyOvertime': 'overtimeDeny',
      'time.createSchedule': 'schedule',
      'time.assignSchedule': 'scheduleAssign',
    };
    if (timeActionModes[actionId]) {
      setTimeState({
        ...createDefaultTimeState(timeActionModes[actionId], latestData, context),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    const payrollActionModes = {
      'payroll.createRun': 'run',
      'payroll.newAdjustment': 'adjustment',
      'payroll.calculateRun': 'calculate',
      'payroll.submitRun': 'submit',
      'payroll.approveRun': 'approve',
      'payroll.rejectRun': 'reject',
      'payroll.processRun': 'process',
      'payroll.viewRun': 'detail',
    };
    if (payrollActionModes[actionId]) {
      setPayrollState({
        ...createDefaultPayrollState(payrollActionModes[actionId], latestData, context),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    const trainingActionModes = {
      'training.addCourse': 'course',
      'training.assignCourse': 'assignment',
      'training.markComplete': 'completion',
      'training.sendReminder': 'reminder',
      'training.addCertification': 'certification',
      'training.renewCertification': 'renewal',
    };
    if (trainingActionModes[actionId]) {
      setTrainingState({
        ...createDefaultTrainingState(trainingActionModes[actionId], latestData, context),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    const planningActionModes = {
      'headcount.createPlan': 'headcountPlan',
      'headcount.editLine': 'headcountLine',
      'headcount.submit': 'headcountSubmit',
      'headcount.approve': 'headcountApprove',
      'headcount.reject': 'headcountReject',
      'labor.createBudget': 'laborBudget',
      'labor.updateLine': 'laborLine',
      'labor.submit': 'laborSubmit',
      'labor.approve': 'laborApprove',
      'labor.reject': 'laborReject',
      'forecast.newScenario': 'forecastScenario',
      'forecast.compare': 'forecastCompare',
      'forecast.promote': 'forecastPromote',
      'planActual.report': 'planActualReport',
      'planActual.export': 'planActualExport',
    };
    if (planningActionModes[actionId]) {
      setPlanningState({
        ...createDefaultPlanningState(planningActionModes[actionId], latestData, context),
        isOpen: true,
      });
      setActionModal(null);
      setNotificationOpen(false);
      setProfileOpen(false);
      return;
    }
    setActionModal({ actionId, context });
    setNotificationOpen(false);
    setProfileOpen(false);
  }

  function handleCloseAction() {
    setActionModal(null);
  }

  function handleCloseBenefitPlan() {
    setBenefitPlanState(createDefaultBenefitPlanState());
  }

  function handleCloseEnrollmentPeriod() {
    const latestData = latestDataRef.current || data;
    setEnrollmentPeriodState(createDefaultEnrollmentPeriodState(rowsOf(latestData.benefitPlans)));
  }

  function handleCloseEmployeeEnrollment() {
    const latestData = latestDataRef.current || data;
    setEmployeeEnrollmentState(createDefaultEmployeeEnrollmentState(rowsOf(latestData.workers), rowsOf(latestData.enrollmentPeriods), rowsOf(latestData.benefitPlans)));
  }

  function handleCloseLifeEvent() {
    const latestData = latestDataRef.current || data;
    setLifeEventState(createDefaultLifeEventState(rowsOf(latestData.workers), rowsOf(latestData.benefitPlans)));
  }

  function handleCloseLifeEventDecision() {
    setLifeEventDecisionState(createDefaultLifeEventDecisionState());
  }

  function handleBenefitPlanFieldChange(field, value) {
    setBenefitPlanState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      preview: null,
      result: null,
      message: '',
      error: '',
    }));
  }

  function handleEnrollmentPeriodFieldChange(field, value) {
    setEnrollmentPeriodState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      preview: null,
      result: null,
      message: '',
      error: '',
    }));
  }

  function handleEmployeeEnrollmentFieldChange(field, value) {
    setEmployeeEnrollmentState((current) => {
      const latestData = latestDataRef.current || data;
      const planRows = rowsOf(latestData.benefitPlans);
      const periodRows = rowsOf(latestData.enrollmentPeriods);
      let nextForm = { ...current.form, [field]: value };

      if (field === 'enrollment_period_id') {
        const period = periodRows.find((row) => row.enrollment_period_id === value) || {};
        const allowedPlanIds = new Set(planIdsFromPeriod(period));
        const plan = activeOrPendingBenefitPlans(planRows).find((row) => allowedPlanIds.has(row.plan_id))
          || activeOrPendingBenefitPlans(planRows)[0];
        nextForm = {
          ...nextForm,
          plan_id: plan?.plan_id || '',
          effective_date: period.coverage_effective_date || nextForm.effective_date,
          election_status: normalizeText(period.status) === 'open' ? 'Submitted' : 'Draft',
        };
        nextForm.per_paycheck_cost = employeeEnrollmentCostForPlan(plan, nextForm.coverage_tier, nextForm.waiver_selected);
      }

      if (field === 'plan_id' || field === 'coverage_tier' || field === 'waiver_selected') {
        const plan = planRows.find((row) => row.plan_id === nextForm.plan_id);
        nextForm.per_paycheck_cost = employeeEnrollmentCostForPlan(plan, nextForm.coverage_tier, nextForm.waiver_selected);
      }

      return {
        ...current,
        form: nextForm,
        preview: null,
        result: null,
        message: '',
        error: '',
      };
    });
  }

  function handleLifeEventFieldChange(field, value) {
    setLifeEventState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      preview: null,
      result: null,
      message: '',
      error: '',
    }));
  }

  function handleLifeEventDecisionFieldChange(field, value) {
    setLifeEventDecisionState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      result: null,
      message: '',
      error: '',
    }));
  }

  function handleCloseTalentWorkflow() {
    const latestData = latestDataRef.current || data;
    setTalentState(createDefaultTalentState('requisition', latestData));
  }

  function handleTalentFieldChange(field, value) {
    setTalentState((current) => {
      const latestData = latestDataRef.current || data;
      let nextForm = { ...current.form, [field]: value };
      if (current.mode === 'offer' && field === 'candidate_id') {
        const candidate = rowsOf(latestData.talentCandidates).find((row) => row.candidate_id === value) || {};
        const requisition = rowsOf(latestData.talentRequisitions).find((row) => row.requisition_id === candidate.requisition_id) || {};
        nextForm = {
          ...nextForm,
          requisition_id: candidate.requisition_id || nextForm.requisition_id,
          offer_salary: requisition.salary_max || requisition.salary_min || nextForm.offer_salary,
        };
      }
      if (current.mode === 'onboarding' && field === 'offer_id') {
        const offer = rowsOf(latestData.talentOffers).find((row) => row.offer_id === value) || {};
        nextForm = {
          ...nextForm,
          candidate_id: offer.candidate_id || nextForm.candidate_id,
        };
      }
      return {
        ...current,
        form: nextForm,
        preview: null,
        result: null,
        message: '',
        error: '',
      };
    });
  }

  function talentPayloadForState(state) {
    if (state.mode === 'requisition') return makeTalentRequisitionPayload(state.form);
    if (state.mode === 'candidate') return makeTalentCandidatePayload(state.form);
    if (state.mode === 'offer') return makeTalentOfferPayload(state.form);
    if (state.mode === 'onboarding') return makeOnboardingTaskPayload(state.form);
    return { ...state.form, trigger: 'human_admin', source: 'frontend', actor_label: 'local reviewer' };
  }

  async function handleTalentPreview() {
    if (readiness.isOffline || readiness.isLoading) {
      setTalentState((current) => ({
        ...current,
        error: 'Connect to FastAPI real Talent data before previewing this workflow.',
      }));
      return;
    }
    setTalentState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      message: 'Preview running',
      error: '',
    }));
    try {
      const payload = talentPayloadForState(talentState);
      const previewByMode = {
        requisition: postTalentRequisitionPreview,
        candidate: postTalentCandidatePreview,
        offer: postTalentOfferPreview,
        onboarding: postOnboardingTaskPreview,
      };
      const preview = await previewByMode[talentState.mode](payload);
      setTalentState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setTalentState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleTalentCommit() {
    if (readiness.isOffline || readiness.isLoading) {
      setTalentState((current) => ({
        ...current,
        error: 'Offline preview cannot save Talent workflow rows.',
      }));
      return;
    }
    const createModes = new Set(['requisition', 'candidate', 'offer', 'onboarding']);
    if (createModes.has(talentState.mode) && !talentState.preview?.can_commit) return;
    const labelByMode = {
      requisition: 'create requisition',
      candidate: 'add candidate',
      candidateAdvance: 'advance candidate',
      candidateReject: 'reject candidate',
      offer: 'extend offer',
      offerAccept: 'accept offer',
      offerDecline: 'decline offer',
      onboarding: 'create onboarding task',
      onboardingComplete: 'complete onboarding task',
      onboardingReminder: 'record onboarding reminder',
    };
    const confirmed = window.confirm(`Confirm ${labelByMode[talentState.mode] || 'Talent workflow'}? This writes Talent workflow data and operation audit metadata.`);
    if (!confirmed) return;

    setTalentState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Save running',
    }));
    try {
      let result;
      if (talentState.mode === 'requisition') {
        result = await postTalentRequisitionCommit(makeTalentRequisitionPayload(talentState.form));
      } else if (talentState.mode === 'candidate') {
        result = await postTalentCandidateCommit(makeTalentCandidatePayload(talentState.form));
      } else if (talentState.mode === 'candidateAdvance') {
        result = await postTalentCandidateAdvance(talentState.row?.candidate_id || '', {
          ...talentState.form,
          trigger: 'human_admin',
          source: 'frontend',
          actor_label: 'local reviewer',
        });
      } else if (talentState.mode === 'candidateReject') {
        result = await postTalentCandidateReject(talentState.row?.candidate_id || '', {
          ...talentState.form,
          notify_candidate: Boolean(talentState.form.notify_candidate),
          trigger: 'human_admin',
          source: 'frontend',
          actor_label: 'local reviewer',
        });
      } else if (talentState.mode === 'offer') {
        result = await postTalentOfferCommit(makeTalentOfferPayload(talentState.form));
      } else if (talentState.mode === 'offerAccept') {
        result = await postTalentOfferAccept(talentState.row?.offer_id || '', {
          ...talentState.form,
          trigger: 'human_admin',
          source: 'frontend',
          actor_label: 'local reviewer',
        });
      } else if (talentState.mode === 'offerDecline') {
        result = await postTalentOfferDecline(talentState.row?.offer_id || '', {
          ...talentState.form,
          close_candidate: Boolean(talentState.form.close_candidate),
          trigger: 'human_admin',
          source: 'frontend',
          actor_label: 'local reviewer',
        });
      } else if (talentState.mode === 'onboarding') {
        result = await postOnboardingTaskCommit(makeOnboardingTaskPayload(talentState.form));
      } else if (talentState.mode === 'onboardingComplete') {
        result = await postOnboardingTaskComplete(talentState.row?.task_id || '', {
          ...talentState.form,
          trigger: 'human_admin',
          source: 'frontend',
          actor_label: 'local reviewer',
        });
      } else if (talentState.mode === 'onboardingReminder') {
        result = await postOnboardingTaskReminder(talentState.row?.task_id || '', {
          ...talentState.form,
          trigger: 'human_admin',
          source: 'frontend',
          actor_label: 'local reviewer',
        });
      }
      applyTalentWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshTalentData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = ['completed', 'reminder_recorded'].includes(result?.status);
      const entityId = result?.requisition_id || result?.candidate_id || result?.offer_id || result?.task_id || result?.operation_id;
      const message = completed
        ? `Talent workflow saved: ${entityId}.${refreshMessage}`
        : `Talent workflow blocked by backend validation.${refreshMessage}`;
      setTalentState((current) => ({
        ...current,
        result,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result?.blocking_errors || [] },
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result?.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setTalentState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  function handleCloseTimeWorkflow() {
    const latestData = latestDataRef.current || data;
    setTimeState(createDefaultTimeState('overtime', latestData));
  }

  function handleTimeFieldChange(field, value) {
    setTimeState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      preview: null,
      result: null,
      message: '',
      error: '',
    }));
  }

  function timePayloadForState(state) {
    if (state.mode === 'overtime') return makeOvertimeRequestPayload(state.form);
    if (state.mode === 'schedule') return makeWorkSchedulePayload(state.form);
    return { ...state.form, trigger: 'human_admin', source: 'frontend', actor_label: 'local reviewer' };
  }

  async function handleTimePreview() {
    if (readiness.isOffline || readiness.isLoading) {
      setTimeState((current) => ({
        ...current,
        error: 'Connect to FastAPI real Time data before previewing this workflow.',
      }));
      return;
    }
    setTimeState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      message: 'Preview running',
      error: '',
    }));
    try {
      const payload = timePayloadForState(timeState);
      const previewByMode = {
        overtime: postOvertimeRequestPreview,
        schedule: postWorkSchedulePreview,
      };
      const preview = await previewByMode[timeState.mode](payload);
      setTimeState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setTimeState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleTimeCommit() {
    if (readiness.isOffline || readiness.isLoading) {
      setTimeState((current) => ({
        ...current,
        error: 'Offline preview cannot save Time workflow rows.',
      }));
      return;
    }
    const previewModes = new Set(['overtime', 'schedule']);
    if (previewModes.has(timeState.mode) && !timeState.preview?.can_commit) return;
    const labelByMode = {
      submitTimecard: 'submit timecard',
      approveTimecard: 'approve timecard',
      rejectTimecard: 'reject timecard',
      overrideTimecard: 'record timecard override',
      overtime: 'add overtime request',
      overtimeApprove: 'approve overtime request',
      overtimeDeny: 'deny overtime request',
      schedule: 'create schedule',
      scheduleAssign: 'assign schedule',
    };
    const confirmed = window.confirm(`Confirm ${labelByMode[timeState.mode] || 'Time workflow'}? This writes Time workflow data and operation audit metadata.`);
    if (!confirmed) return;
    setTimeState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Save running',
    }));
    try {
      let result;
      const timecardId = timeState.form.timecard_id || timeState.row?.timecard_id || '';
      if (timeState.mode === 'submitTimecard') {
        result = await postTimecardSubmit(timecardId, makeTimecardSubmitPayload(timeState.form));
      } else if (timeState.mode === 'approveTimecard') {
        result = await postTimecardApprove(timecardId, makeTimecardDecisionPayload(timeState.form));
      } else if (timeState.mode === 'rejectTimecard') {
        result = await postTimecardReject(timecardId, makeTimecardDecisionPayload(timeState.form));
      } else if (timeState.mode === 'overrideTimecard') {
        result = await postTimecardOverride(timecardId, makeTimecardOverridePayload(timeState.form));
      } else if (timeState.mode === 'overtime') {
        result = await postOvertimeRequestCommit(makeOvertimeRequestPayload(timeState.form));
      } else if (timeState.mode === 'overtimeApprove') {
        result = await postOvertimeRequestApprove(timeState.form.request_id || timeState.row?.request_id || '', makeOvertimeDecisionPayload(timeState.form));
      } else if (timeState.mode === 'overtimeDeny') {
        result = await postOvertimeRequestDeny(timeState.form.request_id || timeState.row?.request_id || '', makeOvertimeDecisionPayload(timeState.form));
      } else if (timeState.mode === 'schedule') {
        result = await postWorkScheduleCommit(makeWorkSchedulePayload(timeState.form));
      } else if (timeState.mode === 'scheduleAssign') {
        result = await postScheduleAssignmentCommit(makeScheduleAssignmentPayload(timeState.form));
      }
      applyTimeWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshTimeData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result?.status === 'completed';
      const entityId = result?.timecard_id || result?.request_id || result?.schedule_id || result?.schedule_assignment_id || result?.operation_id;
      const message = completed
        ? `Time workflow saved: ${entityId}.${refreshMessage}`
        : `Time workflow blocked by backend validation.${refreshMessage}`;
      setTimeState((current) => ({
        ...current,
        result,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result?.blocking_errors || [] },
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result?.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setTimeState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  function handleClosePayrollWorkflow() {
    const latestData = latestDataRef.current || data;
    setPayrollState(createDefaultPayrollState('run', latestData));
  }

  function handlePayrollFieldChange(field, value) {
    setPayrollState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      preview: null,
      result: null,
      message: '',
      error: '',
    }));
  }

  async function handlePayrollPreview() {
    if (readiness.isOffline || readiness.isLoading) {
      setPayrollState((current) => ({
        ...current,
        error: 'Connect to FastAPI real Payroll data before previewing this workflow.',
      }));
      return;
    }
    setPayrollState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      message: 'Preview running',
      error: '',
    }));
    try {
      const preview = payrollState.mode === 'adjustment'
        ? await postPayrollAdjustmentPreview(makePayrollAdjustmentPayload(payrollState.form))
        : await postPayrollRunPreview(makePayrollRunPayload(payrollState.form));
      setPayrollState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setPayrollState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handlePayrollCommit() {
    if (readiness.isOffline || readiness.isLoading) {
      setPayrollState((current) => ({
        ...current,
        error: 'Offline preview cannot save Payroll workflow rows.',
      }));
      return;
    }
    const previewModes = new Set(['run', 'adjustment']);
    const activePreview = payrollOperationMatchesMode(payrollState.mode, payrollState.preview?.operation_type)
      ? payrollState.preview
      : null;
    if (previewModes.has(payrollState.mode) && !activePreview?.can_commit) return;
    if (payrollState.mode === 'detail') return;
    const labelByMode = {
      run: 'create payroll run',
      adjustment: 'create payroll adjustment',
      calculate: 'calculate payroll run',
      submit: 'submit payroll run',
      approve: 'approve payroll run',
      reject: 'reject payroll run',
      process: 'process payroll run',
    };
    const confirmed = window.confirm(`Confirm ${labelByMode[payrollState.mode] || 'Payroll workflow'}? This writes Payroll workflow data and operation audit metadata.`);
    if (!confirmed) return;
    setPayrollState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Save running',
    }));
    try {
      let result;
      const payrollRunId = payrollState.form.payroll_run_id || payrollState.row?.payroll_run_id || '';
      if (payrollState.mode === 'run') {
        result = await postPayrollRunCommit(makePayrollRunPayload(payrollState.form));
      } else if (payrollState.mode === 'adjustment') {
        result = await postPayrollAdjustmentCommit(makePayrollAdjustmentPayload(payrollState.form));
      } else if (payrollState.mode === 'calculate') {
        result = await postPayrollRunCalculate(payrollRunId, makePayrollRunActionPayload(payrollState.form));
      } else if (payrollState.mode === 'submit') {
        result = await postPayrollRunSubmit(payrollRunId, makePayrollRunActionPayload(payrollState.form));
      } else if (payrollState.mode === 'approve') {
        result = await postPayrollRunApprove(payrollRunId, makePayrollRunActionPayload(payrollState.form));
      } else if (payrollState.mode === 'reject') {
        result = await postPayrollRunReject(payrollRunId, makePayrollRunActionPayload(payrollState.form));
      } else if (payrollState.mode === 'process') {
        result = await postPayrollRunProcess(payrollRunId, makePayrollRunActionPayload(payrollState.form));
      }
      applyPayrollWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshPayrollData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result?.status === 'completed';
      const entityId = result?.payroll_run_id || result?.adjustment_id || result?.operation_id;
      const message = completed
        ? `Payroll workflow saved: ${entityId}.${refreshMessage}`
        : `Payroll workflow blocked by backend validation.${refreshMessage}`;
      setPayrollState((current) => ({
        ...current,
        result,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result?.blocking_errors || [] },
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result?.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setPayrollState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  function handleCloseTrainingWorkflow() {
    const latestData = latestDataRef.current || data;
    setTrainingState(createDefaultTrainingState('course', latestData));
  }

  function handleClosePlanningWorkflow() {
    const latestData = latestDataRef.current || data;
    setPlanningState(createDefaultPlanningState('headcountPlan', latestData));
  }

  function handlePlanningFieldChange(field, value) {
    setPlanningState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      preview: null,
      result: null,
      message: '',
      error: '',
    }));
  }

  async function handlePlanningPreview() {
    if (readiness.isOffline || readiness.isLoading) {
      setPlanningState((current) => ({
        ...current,
        error: 'Connect to FastAPI real Planning data before previewing this workflow.',
      }));
      return;
    }
    setPlanningState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      message: 'Preview running',
      error: '',
    }));
    try {
      let preview;
      if (planningState.mode === 'headcountPlan') {
        preview = await postHeadcountPlanPreview(makeHeadcountPlanPayload(planningState.form));
      } else if (planningState.mode === 'laborBudget') {
        preview = await postLaborBudgetPreview(makeLaborBudgetPayload(planningState.form));
      } else if (planningState.mode === 'forecastScenario') {
        preview = await postForecastScenarioPreview(makeForecastScenarioPayload(planningState.form));
      }
      setPlanningState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview?.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setPlanningState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handlePlanningCommit() {
    if (readiness.isOffline || readiness.isLoading) {
      setPlanningState((current) => ({
        ...current,
        error: 'Offline preview cannot save Planning workflow rows.',
      }));
      return;
    }
    const previewModes = new Set(['headcountPlan', 'laborBudget', 'forecastScenario']);
    const activePreview = planningOperationMatchesMode(planningState.mode, planningState.preview?.operation_type)
      ? planningState.preview
      : null;
    if (previewModes.has(planningState.mode) && !activePreview?.can_commit) return;
    const labelByMode = {
      headcountPlan: 'create headcount plan',
      headcountLine: 'update headcount plan line',
      headcountSubmit: 'submit headcount plan',
      headcountApprove: 'approve headcount plan',
      headcountReject: 'reject headcount plan',
      laborBudget: 'create labor budget',
      laborLine: 'update labor budget line',
      laborSubmit: 'submit labor budget',
      laborApprove: 'approve labor budget',
      laborReject: 'reject labor budget',
      forecastScenario: 'create forecast scenario',
      forecastCompare: 'compare forecast scenarios',
      forecastPromote: 'promote forecast scenario',
      planActualReport: 'run variance report',
      planActualExport: 'export variance report',
    };
    const mutationModes = new Set([
      'headcountPlan',
      'headcountLine',
      'headcountSubmit',
      'headcountApprove',
      'headcountReject',
      'laborBudget',
      'laborLine',
      'laborSubmit',
      'laborApprove',
      'laborReject',
      'forecastScenario',
      'forecastPromote',
      'planActualExport',
    ]);
    if (mutationModes.has(planningState.mode)) {
      const confirmed = window.confirm(`Confirm ${labelByMode[planningState.mode] || 'Planning workflow'}? This writes Planning workflow data and operation audit metadata.`);
      if (!confirmed) return;
    }
    setPlanningState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: ['forecastCompare', 'planActualReport'].includes(planningState.mode) ? 'Run in progress' : 'Save running',
    }));
    try {
      let result;
      const form = planningState.form;
      if (planningState.mode === 'headcountPlan') {
        result = await postHeadcountPlanCommit(makeHeadcountPlanPayload(form));
      } else if (planningState.mode === 'headcountLine') {
        result = await postHeadcountPlanLineUpdate(form.plan_id || planningState.row?.plan_id || '', makeHeadcountLinePayload(form));
      } else if (planningState.mode === 'headcountSubmit') {
        result = await postHeadcountPlanSubmit(form.plan_id || planningState.row?.plan_id || '', makeHeadcountSubmitPayload(form));
      } else if (planningState.mode === 'headcountApprove') {
        result = await postHeadcountPlanApprove(form.plan_id || planningState.row?.plan_id || '', makeHeadcountApprovalPayload(form));
      } else if (planningState.mode === 'headcountReject') {
        result = await postHeadcountPlanReject(form.plan_id || planningState.row?.plan_id || '', makeHeadcountApprovalPayload(form));
      } else if (planningState.mode === 'laborBudget') {
        result = await postLaborBudgetCommit(makeLaborBudgetPayload(form));
      } else if (planningState.mode === 'laborLine') {
        result = await postLaborBudgetLineUpdate(form.budget_id || planningState.row?.budget_id || '', makeLaborLinePayload(form));
      } else if (planningState.mode === 'laborSubmit') {
        result = await postLaborBudgetSubmit(form.budget_id || planningState.row?.budget_id || '', makeLaborSubmitPayload(form));
      } else if (planningState.mode === 'laborApprove') {
        result = await postLaborBudgetApprove(form.budget_id || planningState.row?.budget_id || '', makeLaborApprovalPayload(form));
      } else if (planningState.mode === 'laborReject') {
        result = await postLaborBudgetReject(form.budget_id || planningState.row?.budget_id || '', makeLaborApprovalPayload(form));
      } else if (planningState.mode === 'forecastScenario') {
        result = await postForecastScenarioCommit(makeForecastScenarioPayload(form));
      } else if (planningState.mode === 'forecastCompare') {
        result = await postForecastScenarioCompare(makeForecastComparePayload(form));
      } else if (planningState.mode === 'forecastPromote') {
        result = await postForecastScenarioPromote(form.scenario_id || planningState.row?.scenario_id || '', makeForecastPromotePayload(form));
      } else if (planningState.mode === 'planActualReport') {
        result = await postPlanVsActualReport(makePlanActualPayload(form));
      } else if (planningState.mode === 'planActualExport') {
        result = await postPlanVsActualExport(makePlanActualPayload(form));
      }
      applyPlanningWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshPlanningData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result?.status === 'completed';
      const entityId = result?.plan_id || result?.budget_id || result?.scenario_id || result?.report_request_id || result?.operation_id;
      const message = completed
        ? `Planning workflow saved: ${entityId}.${refreshMessage}`
        : `Planning workflow blocked by backend validation.${refreshMessage}`;
      setPlanningState((current) => ({
        ...current,
        result,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result?.blocking_errors || [] },
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result?.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setPlanningState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  function handleTrainingFieldChange(field, value) {
    setTrainingState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      preview: null,
      result: null,
      message: '',
      error: '',
    }));
  }

  async function handleTrainingPreview() {
    if (readiness.isOffline || readiness.isLoading) {
      setTrainingState((current) => ({
        ...current,
        error: 'Connect to FastAPI real Training data before previewing this workflow.',
      }));
      return;
    }
    setTrainingState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      message: 'Preview running',
      error: '',
    }));
    try {
      let preview;
      if (trainingState.mode === 'course') {
        preview = await postTrainingCoursePreview(makeTrainingCoursePayload(trainingState.form));
      } else if (trainingState.mode === 'assignment') {
        preview = await postTrainingAssignmentPreview(makeTrainingAssignmentPayload(trainingState.form));
      } else if (trainingState.mode === 'certification') {
        preview = await postTrainingCertificationPreview(makeTrainingCertificationPayload(trainingState.form));
      }
      setTrainingState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview?.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setTrainingState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleTrainingCommit() {
    if (readiness.isOffline || readiness.isLoading) {
      setTrainingState((current) => ({
        ...current,
        error: 'Offline preview cannot save Training workflow rows.',
      }));
      return;
    }
    const previewModes = new Set(['course', 'assignment', 'certification']);
    const activePreview = trainingOperationMatchesMode(trainingState.mode, trainingState.preview?.operation_type)
      ? trainingState.preview
      : null;
    if (previewModes.has(trainingState.mode) && !activePreview?.can_commit) return;
    const labelByMode = {
      course: 'add training course',
      assignment: 'assign course',
      completion: 'mark training complete',
      reminder: 'record training reminder',
      certification: 'add employee certification',
      renewal: 'renew employee certification',
    };
    const confirmed = window.confirm(`Confirm ${labelByMode[trainingState.mode] || 'Training workflow'}? This writes Training workflow data and operation audit metadata.`);
    if (!confirmed) return;
    setTrainingState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Save running',
    }));
    try {
      let result;
      const assignmentId = trainingState.form.assignment_id || trainingState.row?.assignment_id || '';
      const certificationId = trainingState.form.certification_id || trainingState.row?.certification_id || '';
      if (trainingState.mode === 'course') {
        result = await postTrainingCourseCommit(makeTrainingCoursePayload(trainingState.form));
      } else if (trainingState.mode === 'assignment') {
        result = await postTrainingAssignmentCommit(makeTrainingAssignmentPayload(trainingState.form));
      } else if (trainingState.mode === 'completion') {
        result = await postTrainingAssignmentComplete(assignmentId, makeTrainingCompletionPayload(trainingState.form));
      } else if (trainingState.mode === 'reminder') {
        result = await postTrainingReminder(assignmentId, makeTrainingReminderPayload(trainingState.form));
      } else if (trainingState.mode === 'certification') {
        result = await postTrainingCertificationCommit(makeTrainingCertificationPayload(trainingState.form));
      } else if (trainingState.mode === 'renewal') {
        result = await postTrainingCertificationRenew(certificationId, makeTrainingRenewalPayload(trainingState.form));
      }
      applyTrainingWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshTrainingData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = ['completed', 'reminder_recorded'].includes(result?.status);
      const entityId = result?.course_id
        || result?.assignment_id
        || result?.certification_id
        || result?.new_certification_id
        || result?.reminder_event_id
        || result?.operation_id;
      const message = completed
        ? `Training workflow saved: ${entityId}.${refreshMessage}`
        : `Training workflow blocked by backend validation.${refreshMessage}`;
      setTrainingState((current) => ({
        ...current,
        result,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result?.blocking_errors || [] },
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result?.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setTrainingState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleBenefitPlanPreview() {
    if (readiness.isOffline || readiness.isLoading) {
      setBenefitPlanState((current) => ({
        ...current,
        error: 'Connect to FastAPI real data before previewing a benefit plan.',
      }));
      return;
    }
    setBenefitPlanState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      error: '',
      message: 'Preview running',
    }));
    try {
      const preview = await postBenefitPlanPreview(makeBenefitPlanPayload(benefitPlanState.form));
      setBenefitPlanState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setBenefitPlanState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleEnrollmentPeriodPreview() {
    if (readiness.isOffline || readiness.isLoading || fallbackFor(data, 'benefitPlans') || data.__errors?.benefitPlans) {
      setEnrollmentPeriodState((current) => ({
        ...current,
        error: 'Connect to FastAPI real benefit plan data before previewing open enrollment.',
      }));
      return;
    }
    setEnrollmentPeriodState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      error: '',
      message: 'Preview running',
    }));
    try {
      const preview = await postEnrollmentPeriodPreview(makeEnrollmentPeriodPayload(enrollmentPeriodState.form));
      setEnrollmentPeriodState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setEnrollmentPeriodState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleEmployeeEnrollmentPreview() {
    const dependenciesUnavailable = Boolean(
      fallbackFor(data, 'benefitPlans')
      || fallbackFor(data, 'enrollmentPeriods')
      || fallbackFor(data, 'workers')
      || data.__errors?.benefitPlans
      || data.__errors?.enrollmentPeriods
      || data.__errors?.workers
    );
    if (readiness.isOffline || readiness.isLoading || dependenciesUnavailable) {
      setEmployeeEnrollmentState((current) => ({
        ...current,
        error: 'Connect to FastAPI real workers, benefit plans, and enrollment periods before previewing employee enrollment.',
      }));
      return;
    }
    setEmployeeEnrollmentState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      error: '',
      message: 'Preview running',
    }));
    try {
      const preview = await postEmployeeEnrollmentPreview(makeEmployeeEnrollmentPayload(employeeEnrollmentState.form));
      setEmployeeEnrollmentState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setEmployeeEnrollmentState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleLifeEventPreview() {
    const dependenciesUnavailable = Boolean(
      fallbackFor(data, 'benefitPlans')
      || fallbackFor(data, 'workers')
      || data.__errors?.benefitPlans
      || data.__errors?.workers
    );
    if (readiness.isOffline || readiness.isLoading || dependenciesUnavailable) {
      setLifeEventState((current) => ({
        ...current,
        error: 'Connect to FastAPI real workers and benefit plans before previewing a life event.',
      }));
      return;
    }
    setLifeEventState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      error: '',
      message: 'Preview running',
    }));
    try {
      const preview = await postLifeEventPreview(makeLifeEventPayload(lifeEventState.form));
      setLifeEventState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to save.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setLifeEventState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleBenefitPlanCommit() {
    if (readiness.isOffline || readiness.isLoading) {
      setBenefitPlanState((current) => ({
        ...current,
        error: 'Offline preview cannot save Benefit Plan Master rows.',
      }));
      return;
    }
    if (!benefitPlanState.preview?.can_commit) return;
    const confirmed = window.confirm(`Save benefit plan ${benefitPlanState.form.plan_name || benefitPlanState.preview.plan_id}? This writes benefit_plans and operation audit metadata.`);
    if (!confirmed) return;

    setBenefitPlanState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Save running',
    }));
    try {
      const result = await postBenefitPlanCommit(makeBenefitPlanPayload(benefitPlanState.form));
      applyBenefitsWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshBenefitsData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result.status === 'completed';
      const message = completed
        ? `Benefit plan saved: ${result.plan_id}.${refreshMessage}`
        : `Save blocked by backend validation.${refreshMessage}`;
      setBenefitPlanState((current) => ({
        ...current,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result.blocking_errors || [] },
        result,
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setBenefitPlanState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleEnrollmentPeriodCommit() {
    if (readiness.isOffline || readiness.isLoading || fallbackFor(data, 'benefitPlans') || data.__errors?.benefitPlans) {
      setEnrollmentPeriodState((current) => ({
        ...current,
        error: 'Offline preview cannot save Enrollment Period rows.',
      }));
      return;
    }
    if (!enrollmentPeriodState.preview?.can_commit) return;
    const confirmed = window.confirm(`Save open enrollment period ${enrollmentPeriodState.form.enrollment_period_name || enrollmentPeriodState.preview.enrollment_period_id}? This writes enrollment_periods and operation audit metadata.`);
    if (!confirmed) return;

    setEnrollmentPeriodState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Save running',
    }));
    try {
      const result = await postEnrollmentPeriodCommit(makeEnrollmentPeriodPayload(enrollmentPeriodState.form));
      applyBenefitsWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshBenefitsData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result.status === 'completed';
      const message = completed
        ? `Enrollment period saved: ${result.enrollment_period_id}.${refreshMessage}`
        : `Save blocked by backend validation.${refreshMessage}`;
      setEnrollmentPeriodState((current) => ({
        ...current,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result.blocking_errors || [] },
        result,
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setEnrollmentPeriodState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleEmployeeEnrollmentCommit() {
    const dependenciesUnavailable = Boolean(
      fallbackFor(data, 'benefitPlans')
      || fallbackFor(data, 'enrollmentPeriods')
      || fallbackFor(data, 'workers')
      || data.__errors?.benefitPlans
      || data.__errors?.enrollmentPeriods
      || data.__errors?.workers
    );
    if (readiness.isOffline || readiness.isLoading || dependenciesUnavailable) {
      setEmployeeEnrollmentState((current) => ({
        ...current,
        error: 'Offline preview cannot save Employee Enrollment rows.',
      }));
      return;
    }
    if (!employeeEnrollmentState.preview?.can_commit) return;
    const confirmed = window.confirm(`Save employee enrollment for ${employeeEnrollmentState.form.worker_id || employeeEnrollmentState.preview.enrollment_id}? This writes employee_enrollments and operation audit metadata.`);
    if (!confirmed) return;

    setEmployeeEnrollmentState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Save running',
    }));
    try {
      const result = await postEmployeeEnrollmentCommit(makeEmployeeEnrollmentPayload(employeeEnrollmentState.form));
      applyBenefitsWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshBenefitsData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result.status === 'completed';
      const message = completed
        ? `Employee enrollment saved: ${result.enrollment_id}.${refreshMessage}`
        : `Save blocked by backend validation.${refreshMessage}`;
      setEmployeeEnrollmentState((current) => ({
        ...current,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result.blocking_errors || [] },
        result,
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setEmployeeEnrollmentState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleLifeEventCommit() {
    const dependenciesUnavailable = Boolean(
      fallbackFor(data, 'benefitPlans')
      || fallbackFor(data, 'workers')
      || data.__errors?.benefitPlans
      || data.__errors?.workers
    );
    if (readiness.isOffline || readiness.isLoading || dependenciesUnavailable) {
      setLifeEventState((current) => ({
        ...current,
        error: 'Offline preview cannot save Life Event rows.',
      }));
      return;
    }
    if (!lifeEventState.preview?.can_commit) return;
    const confirmed = window.confirm(`Report life event for ${lifeEventState.form.worker_id || lifeEventState.preview.event_id}? This writes benefit_life_events and operation audit metadata.`);
    if (!confirmed) return;

    setLifeEventState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Save running',
    }));
    try {
      const result = await postLifeEventCommit(makeLifeEventPayload(lifeEventState.form));
      applyBenefitsWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshBenefitsData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result.status === 'completed';
      const message = completed
        ? `Life event saved: ${result.event_id}.${refreshMessage}`
        : `Save blocked by backend validation.${refreshMessage}`;
      setLifeEventState((current) => ({
        ...current,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result.blocking_errors || [] },
        result,
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setLifeEventState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleLifeEventDecisionSave() {
    if (readiness.isOffline || readiness.isLoading) {
      setLifeEventDecisionState((current) => ({
        ...current,
        error: 'Offline preview cannot save life event decisions.',
      }));
      return;
    }
    const eventId = lifeEventDecisionState.event?.event_id;
    if (!eventId) {
      setLifeEventDecisionState((current) => ({
        ...current,
        error: 'Life event id is missing.',
      }));
      return;
    }
    const decisionLabel = lifeEventDecisionState.decision === 'approve' ? 'Approve' : 'Deny';
    const confirmed = window.confirm(`${decisionLabel} life event ${eventId}? This updates benefit_life_events and operation audit metadata.`);
    if (!confirmed) return;

    setLifeEventDecisionState((current) => ({
      ...current,
      isSaving: true,
      error: '',
      message: 'Decision save running',
    }));
    const payload = {
      ...lifeEventDecisionState.form,
      trigger: 'human_admin',
      source: 'frontend',
      actor_label: 'local reviewer',
    };
    const submitDecision = lifeEventDecisionState.decision === 'approve' ? postLifeEventApprove : postLifeEventDeny;
    try {
      const result = await submitDecision(eventId, payload);
      applyBenefitsWorkflowResult(result);
      let refreshMessage = '';
      try {
        await refreshBenefitsData();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result.status === 'completed';
      const message = completed
        ? `${decisionLabel} saved for ${result.event_id}.${refreshMessage}`
        : `${decisionLabel} blocked by backend validation.${refreshMessage}`;
      setLifeEventDecisionState((current) => ({
        ...current,
        result,
        isSaving: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setLifeEventDecisionState((current) => ({
        ...current,
        isSaving: false,
        message: '',
        error: `Decision save failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  function handleOpenStaffing(position) {
    setStaffingState({
      ...createDefaultStaffingState(),
      selectedPosition: position,
    });
  }

  function handleCloseStaffing() {
    setStaffingState(createDefaultStaffingState());
  }

  function handleStaffingFieldChange(field, value) {
    setStaffingState((current) => ({
      ...current,
      form: { ...current.form, [field]: value },
      preview: null,
      result: null,
      message: '',
      error: '',
    }));
  }

  async function handleStaffingPreview() {
    if (readiness.isOffline || readiness.isLoading || fallbackFor(data, 'positions')) {
      setStaffingState((current) => ({
        ...current,
        error: 'Connect to FastAPI real data before running a staffing preview.',
      }));
      return;
    }
    if (!staffingState.selectedPosition) return;

    setStaffingState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      error: '',
      message: 'Preview running',
    }));
    try {
      const preview = await postPositionStaffingPreview(makePositionStaffingPayload(staffingState));
      setStaffingState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to commit.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setStaffingState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleStaffingCommit() {
    if (readiness.isOffline || readiness.isLoading || fallbackFor(data, 'positions')) {
      setStaffingState((current) => ({
        ...current,
        error: 'Offline preview cannot commit staffing changes.',
      }));
      return;
    }
    if (!staffingState.preview?.can_commit || !staffingState.selectedPosition) return;

    const confirmed = window.confirm(`Commit staffing for position ${staffingState.selectedPosition.position_id}? This writes local CSV rows and operation audit metadata.`);
    if (!confirmed) return;

    setStaffingState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Commit running',
    }));

    try {
      const result = await postPositionStaffingCommit(makePositionStaffingPayload(staffingState));
      let refreshMessage = '';
      try {
        await refreshCurrentView();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result.status === 'completed';
      const message = completed
        ? `Staffing committed: ${result.operation_id}.${refreshMessage}`
        : `Commit blocked by backend validation.${refreshMessage}`;
      setStaffingState((current) => ({
        ...current,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result.blocking_errors || [] },
        result,
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setStaffingState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Commit failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  function handleOpenLifecycle(mode, worker) {
    if (!worker?.worker_id) return;
    setLifecycleState({
      ...createDefaultLifecycleState(mode),
      selectedWorker: worker,
      isLoadingContext: true,
      message: 'Loading current assignment context',
    });
    getWorkerAssignmentContext(worker.worker_id)
      .then((context) => {
        setLifecycleState((current) => {
          if (current.selectedWorker?.worker_id !== worker.worker_id || current.mode !== mode) return current;
          const form = createDefaultLifecycleForm(mode);
          if (mode === 'transfer') {
            form.target_department_id = defaultTargetDepartmentId(data, context);
          }
          return {
            ...current,
            context,
            form,
            isLoadingContext: false,
            message: '',
            error: '',
          };
        });
      })
      .catch((error) => {
        setLifecycleState((current) => {
          if (current.selectedWorker?.worker_id !== worker.worker_id || current.mode !== mode) return current;
          return {
            ...current,
            isLoadingContext: false,
            message: '',
            error: `Context load failed: ${error?.message || 'request failed'}`,
          };
        });
      });
  }

  function handleCloseLifecycle() {
    setLifecycleState(createDefaultLifecycleState());
  }

  function handleLifecycleFieldChange(field, value) {
    setLifecycleState((current) => {
      const form = { ...current.form, [field]: value };
      if (field === 'create_position' && value) {
        form.target_position_id = '';
      }
      if (field === 'target_position_id' && value) {
        form.create_position = false;
      }
      return {
        ...current,
        form,
        preview: null,
        result: null,
        message: '',
        error: '',
      };
    });
  }

  async function handleLifecyclePreview() {
    if (readiness.isOffline || readiness.isLoading || fallbackFor(data, 'workers')) {
      setLifecycleState((current) => ({
        ...current,
        error: 'Connect to FastAPI real data before running a lifecycle preview.',
      }));
      return;
    }
    if (!lifecycleState.selectedWorker) return;

    setLifecycleState((current) => ({
      ...current,
      isPreviewing: true,
      preview: null,
      result: null,
      error: '',
      message: 'Preview running',
    }));
    try {
      const preview = lifecycleState.mode === 'transfer'
        ? await postWorkerTransferPreview(makeWorkerTransferPayload(lifecycleState))
        : await postWorkerTerminationPreview(makeWorkerTerminationPayload(lifecycleState));
      setLifecycleState((current) => ({
        ...current,
        preview,
        result: null,
        isPreviewing: false,
        message: preview.can_commit ? 'Preview ready to commit.' : 'Preview blocked by validation.',
        error: '',
      }));
    } catch (error) {
      setLifecycleState((current) => ({
        ...current,
        isPreviewing: false,
        message: '',
        error: `Preview failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  async function handleLifecycleCommit() {
    if (readiness.isOffline || readiness.isLoading || fallbackFor(data, 'workers')) {
      setLifecycleState((current) => ({
        ...current,
        error: 'Offline preview cannot commit lifecycle changes.',
      }));
      return;
    }
    if (!lifecycleState.preview?.can_commit || !lifecycleState.selectedWorker) return;

    const actionName = lifecycleState.mode === 'transfer' ? 'transfer' : 'termination';
    const confirmed = window.confirm(`Commit worker ${actionName} for ${workerName(lifecycleState.selectedWorker)}? This writes local CSV rows and operation audit metadata.`);
    if (!confirmed) return;

    setLifecycleState((current) => ({
      ...current,
      isCommitting: true,
      error: '',
      message: 'Commit running',
    }));

    try {
      const result = lifecycleState.mode === 'transfer'
        ? await postWorkerTransferCommit(makeWorkerTransferPayload(lifecycleState))
        : await postWorkerTerminationCommit(makeWorkerTerminationPayload(lifecycleState));
      let refreshMessage = '';
      try {
        await refreshCurrentView();
      } catch (refreshError) {
        refreshMessage = ` Refresh failed: ${refreshError?.message || 'request failed'}`;
      }
      const completed = result.status === 'completed';
      const message = completed
        ? `${displayFromCode(actionName)} committed: ${result.operation_id}.${refreshMessage}`
        : `Commit blocked by backend validation.${refreshMessage}`;
      setLifecycleState((current) => ({
        ...current,
        preview: completed ? current.preview : { ...(current.preview || {}), can_commit: false, blocking_errors: result.blocking_errors || [] },
        result,
        isCommitting: false,
        message,
        error: completed ? '' : message,
      }));
      setActionState(`${message} Validation ${result.validation_status || 'not_run'}; readiness refreshed for export freshness.`);
    } catch (error) {
      setLifecycleState((current) => ({
        ...current,
        isCommitting: false,
        message: '',
        error: `Commit failed: ${error?.message || 'request failed'}`,
      }));
    }
  }

  function navigateToSection(section) {
    const targetUrl = urlForSection(section);
    if (window.location.pathname !== targetUrl) {
      window.history.pushState({}, '', targetUrl);
    }
    setNotificationOpen(false);
    setProfileOpen(false);
    setActiveSection(section);
  }

  const staffingWorkflow = {
    state: staffingState,
    onOpen: handleOpenStaffing,
    onClose: handleCloseStaffing,
    onFieldChange: handleStaffingFieldChange,
    onPreview: handleStaffingPreview,
    onCommit: handleStaffingCommit,
  };

  const lifecycleWorkflow = {
    state: lifecycleState,
    onOpen: handleOpenLifecycle,
    onClose: handleCloseLifecycle,
    onFieldChange: handleLifecycleFieldChange,
    onPreview: handleLifecyclePreview,
    onCommit: handleLifecycleCommit,
  };

  const benefitPlanRows = rowsOf(data.benefitPlans);
  const enrollmentPeriodRows = rowsOf(data.enrollmentPeriods);
  const benefitsWorkers = rowsOf(data.workers);
  const employeeEnrollmentDependenciesUnavailable = Boolean(
    data.__errors?.benefitPlans
    || data.__errors?.enrollmentPeriods
    || data.__errors?.workers
    || fallbackFor(data, 'benefitPlans')
    || fallbackFor(data, 'enrollmentPeriods')
    || fallbackFor(data, 'workers')
  );
  const lifeEventDependenciesUnavailable = Boolean(
    data.__errors?.benefitPlans
    || data.__errors?.workers
    || fallbackFor(data, 'benefitPlans')
    || fallbackFor(data, 'workers')
  );

  return (
    <main className="app-shell">
      <AppSidebar activeSection={activeSection} onNavigate={navigateToSection} />

      <section className="workspace">
        <AppTopbar
          activeSection={activeSection}
          loadState={loadState}
          readiness={readiness}
          data={data}
          notificationOpen={notificationOpen}
          profileOpen={profileOpen}
          onToggleNotifications={() => {
            setNotificationOpen((current) => !current);
            setProfileOpen(false);
          }}
          onToggleProfile={() => {
            setProfileOpen((current) => !current);
            setNotificationOpen(false);
          }}
          onOpenAction={handleOpenAction}
        />

        <PageHeading activeSection={activeSection} onNavigate={navigateToSection} onOpenAction={handleOpenAction} />
        <StatusBanner readiness={readiness} actionState={actionState} />
        {renderSection(activeSection, data, readiness, actionState, handleAction, handleContinuousStart, handleContinuousStop, staffingWorkflow, lifecycleWorkflow, refreshCurrentView, handleOpenAction)}
        {actionModal && (
          <ActionFormModal
            key={`${actionModal.actionId}-${JSON.stringify(actionModal.context?.defaultValues || {})}`}
            action={actionModal}
            readiness={readiness}
            onClose={handleCloseAction}
          />
        )}
        <EnrollmentPeriodModal
          state={enrollmentPeriodState}
          readiness={readiness}
          planRows={benefitPlanRows}
          planEndpointError={Boolean(data.__errors?.benefitPlans || fallbackFor(data, 'benefitPlans'))}
          onClose={handleCloseEnrollmentPeriod}
          onFieldChange={handleEnrollmentPeriodFieldChange}
          onPreview={handleEnrollmentPeriodPreview}
          onCommit={handleEnrollmentPeriodCommit}
        />
        <EmployeeEnrollmentModal
          state={employeeEnrollmentState}
          readiness={readiness}
          workers={benefitsWorkers}
          periodRows={enrollmentPeriodRows}
          planRows={benefitPlanRows}
          dependenciesUnavailable={employeeEnrollmentDependenciesUnavailable}
          onClose={handleCloseEmployeeEnrollment}
          onFieldChange={handleEmployeeEnrollmentFieldChange}
          onPreview={handleEmployeeEnrollmentPreview}
          onCommit={handleEmployeeEnrollmentCommit}
        />
        <LifeEventModal
          state={lifeEventState}
          readiness={readiness}
          workers={benefitsWorkers}
          planRows={benefitPlanRows}
          dependenciesUnavailable={lifeEventDependenciesUnavailable}
          onClose={handleCloseLifeEvent}
          onFieldChange={handleLifeEventFieldChange}
          onPreview={handleLifeEventPreview}
          onCommit={handleLifeEventCommit}
        />
        <LifeEventDecisionModal
          state={lifeEventDecisionState}
          readiness={readiness}
          onClose={handleCloseLifeEventDecision}
          onFieldChange={handleLifeEventDecisionFieldChange}
          onSave={handleLifeEventDecisionSave}
        />
        <TalentWorkflowModal
          state={talentState}
          data={data}
          readiness={readiness}
          onClose={handleCloseTalentWorkflow}
          onFieldChange={handleTalentFieldChange}
          onPreview={handleTalentPreview}
          onCommit={handleTalentCommit}
        />
        <TimeWorkflowModal
          state={timeState}
          data={data}
          readiness={readiness}
          onClose={handleCloseTimeWorkflow}
          onFieldChange={handleTimeFieldChange}
          onPreview={handleTimePreview}
          onCommit={handleTimeCommit}
        />
        <PayrollWorkflowModal
          state={payrollState}
          data={data}
          readiness={readiness}
          onClose={handleClosePayrollWorkflow}
          onFieldChange={handlePayrollFieldChange}
          onPreview={handlePayrollPreview}
          onCommit={handlePayrollCommit}
        />
        <TrainingWorkflowModal
          state={trainingState}
          data={data}
          readiness={readiness}
          onClose={handleCloseTrainingWorkflow}
          onFieldChange={handleTrainingFieldChange}
          onPreview={handleTrainingPreview}
          onCommit={handleTrainingCommit}
        />
        <PlanningWorkflowModal
          state={planningState}
          data={data}
          readiness={readiness}
          onClose={handleClosePlanningWorkflow}
          onFieldChange={handlePlanningFieldChange}
          onPreview={handlePlanningPreview}
          onCommit={handlePlanningCommit}
        />
        <BenefitPlanModal
          state={benefitPlanState}
          readiness={readiness}
          onClose={handleCloseBenefitPlan}
          onFieldChange={handleBenefitPlanFieldChange}
          onPreview={handleBenefitPlanPreview}
          onCommit={handleBenefitPlanCommit}
        />
        <AppFooter data={data} />
      </section>
    </main>
  );
}

export default App;
