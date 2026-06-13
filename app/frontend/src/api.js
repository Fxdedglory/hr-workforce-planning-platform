function detectAppBasePath() {
  if (typeof window === 'undefined') return '';
  return window.location.pathname === '/HR' || window.location.pathname.startsWith('/HR/')
    ? '/HR'
    : '';
}

const configuredApiBaseUrl = import.meta.env.VITE_SIMULATOR_API_BASE_URL;
const API_BASE_URL = configuredApiBaseUrl ? configuredApiBaseUrl.replace(/\/$/, '') : detectAppBasePath();
const HRIS_USER_ID = import.meta.env.VITE_HRIS_USER_ID || 'USR_HR_ADMIN';

function routedApiPath(path) {
  if (API_BASE_URL && path.startsWith(`${API_BASE_URL}/api/`)) {
    return path.slice(API_BASE_URL.length);
  }
  return path;
}

const endpoints = {
  readiness: '/api/readiness',
  health: '/api/health',
  config: '/api/simulator/config',
  dashboard: '/api/dashboard/summary',
  generation: '/api/generation/status',
  runs: '/api/runs',
  validationLatest: '/api/validation/latest',
  exportLatest: '/api/exports/latest',
  continuous: '/api/continuous/status',
  continuousLogs: '/api/continuous/logs?limit=80',
  workers: '/api/adp/workers?limit=25',
  departments: '/api/adp/departments?limit=50',
  positions: '/api/adp/positions?limit=50',
  workforceLookups: '/api/workforce/lookups',
  workforceOpenPositions: '/api/workforce/open-positions?limit=100',
  payroll: '/api/adp/payroll?limit=25',
  payrollRuns: '/api/payroll/runs?limit=100',
  payrollAdjustments: '/api/payroll/adjustments?limit=100',
  timecards: '/api/time/timecards?limit=100',
  attendanceEvents: '/api/time/attendance-events?limit=100',
  overtimeRequests: '/api/time/overtime-requests?limit=100',
  workSchedules: '/api/time/work-schedules?limit=100',
  scheduleAssignments: '/api/time/schedule-assignments?limit=100',
  benefits: '/api/adp/benefits?limit=25',
  benefitPlans: '/api/benefits/plans?limit=100',
  enrollmentPeriods: '/api/benefits/enrollment-periods?limit=100',
  employeeEnrollments: '/api/benefits/employee-enrollments?limit=100',
  lifeEvents: '/api/benefits/life-events?limit=100',
  talentRequisitions: '/api/talent/requisitions?limit=100',
  talentCandidates: '/api/talent/candidates?limit=100',
  talentOffers: '/api/talent/offers?limit=100',
  onboardingTasks: '/api/talent/onboarding-tasks?limit=100',
  pto: '/api/adp/pto?limit=1000',
  absence: '/api/adp/absence?limit=1000',
  lifecycle: '/api/adp/lifecycle?limit=25',
  training: '/api/adp/training?limit=25',
  trainingCourses: '/api/training/courses?limit=500',
  trainingAssignments: '/api/training/course-assignments?limit=500',
  trainingReminders: '/api/training/reminders?limit=500',
  trainingCertifications: '/api/training/certifications?limit=500',
  versions: '/api/adaptive/versions?limit=25',
  headcount: '/api/adaptive/headcount?limit=50',
  headcountPlans: '/api/planning/headcount-plans?limit=100',
  headcountPlanLines: '/api/planning/headcount-plan-lines?limit=500',
  laborBudget: '/api/adaptive/labor-budget?limit=50',
  laborBudgets: '/api/planning/labor-budgets?limit=100',
  laborBudgetLines: '/api/planning/labor-budget-lines?limit=500',
  scenarios: '/api/adaptive/scenarios?limit=25',
  forecastWorkflowScenarios: '/api/planning/forecast-scenarios?limit=100',
  forecastOutputs: '/api/planning/forecast-outputs?limit=500',
  planActual: '/api/adaptive/plan-actual?limit=50',
  planningReportRequests: '/api/planning/report-requests?limit=100',
  exports: '/api/exports',
  freshness: '/api/monitoring/source-freshness',
  runHistory: '/api/monitoring/run-history',
  securityEvents: '/api/monitoring/security-events',
  userAccess: '/api/monitoring/user-access',
  controlPlanePermissions: '/api/control-plane/permissions',
  controlPlaneRoles: '/api/control-plane/roles',
  controlPlaneUsers: '/api/control-plane/users',
  controlPlaneAuditEvents: '/api/control-plane/audit-events?limit=200',
  reportCatalog: '/api/control-plane/reports/catalog',
  savedReports: '/api/control-plane/reports/saved',
  dataEvents: '/api/control-plane/data-events?limit=200',
  integrations: '/api/control-plane/integrations?limit=200',
  integrationEventMappings: '/api/control-plane/integration-event-mappings',
  integrationSyncJobs: '/api/control-plane/integrations/sync-jobs',
  integrationSyncHistory: '/api/control-plane/integrations/sync-history?limit=200',
  approvalInbox: '/api/control-plane/approval-inbox',
  notificationTemplates: '/api/control-plane/notifications/templates',
  workflowDefinitions: '/api/control-plane/workflow-definitions',
  securitySettings: '/api/control-plane/security-settings',
  employeeWorkflowRequests: '/api/workflows/employee-requests',
  scheduleBlocks: '/api/schedules?limit=500',
};

async function getJson(path) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    headers: {
      'X-User-Id': HRIS_USER_ID,
    },
  });
  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function loadEndpointKeys(keys) {
  const entries = keys.map((key) => [key, endpoints[key]]);
  const results = await Promise.allSettled(entries.map(([, path]) => getJson(path)));
  const errors = {};
  const payload = entries.reduce((acc, [key], index) => {
    const result = results[index];
    if (result.status === 'fulfilled') {
      acc[key] = result.value;
    } else {
      acc[key] = null;
      errors[key] = result.reason?.message || 'Request failed';
    }
    return acc;
  }, {});
  payload.__errors = errors;
  return payload;
}

const criticalEndpointKeys = ['readiness', 'health', 'dashboard', 'freshness', 'generation'];

const dashboardDetailEndpointKeys = [
  'runs',
  'validationLatest',
  'exportLatest',
  'continuous',
  'continuousLogs',
  'workers',
  'departments',
  'positions',
  'workforceOpenPositions',
  'payroll',
  'pto',
  'absence',
  'planActual',
];

const sectionEndpointKeys = {
  Dashboard: dashboardDetailEndpointKeys,
  Workers: ['workers'],
  Departments: ['departments', 'positions', 'payroll', 'workforceLookups'],
  Positions: ['positions', 'workforceOpenPositions', 'workforceLookups'],
  Payroll: ['payroll', 'payrollRuns', 'payrollAdjustments', 'workers'],
  'Time & Attendance': ['timecards', 'attendanceEvents', 'overtimeRequests', 'workSchedules', 'scheduleAssignments', 'workers'],
  Benefits: ['benefits', 'benefitPlans', 'enrollmentPeriods', 'employeeEnrollments', 'lifeEvents', 'workers'],
  'PTO / Absence': ['pto', 'absence', 'workers'],
  'Hiring & Terminations': [
    'lifecycle',
    'workers',
    'positions',
    'departments',
    'workforceOpenPositions',
    'talentRequisitions',
    'talentCandidates',
    'talentOffers',
    'onboardingTasks',
  ],
  'Training / Compliance': ['training', 'trainingCourses', 'trainingAssignments', 'trainingReminders', 'trainingCertifications', 'workers'],
  'Headcount Planning': ['headcount', 'headcountPlans', 'headcountPlanLines', 'departments', 'positions'],
  'Labor Budget': ['laborBudget', 'laborBudgets', 'laborBudgetLines', 'headcountPlans', 'headcountPlanLines', 'planActual', 'departments'],
  'Forecast Scenarios': ['versions', 'scenarios', 'forecastWorkflowScenarios', 'forecastOutputs', 'headcount', 'laborBudget', 'laborBudgets', 'planActual', 'departments'],
  'Plan vs Actual': ['planActual', 'planningReportRequests', 'departments'],
  'Reports / Exports': ['exports', 'exportLatest', 'runHistory'],
  Administration: [
    'health',
    'config',
    'continuous',
    'runs',
    'runHistory',
    'validationLatest',
    'exportLatest',
    'continuousLogs',
    'securityEvents',
    'userAccess',
    'controlPlanePermissions',
    'controlPlaneRoles',
    'controlPlaneUsers',
    'controlPlaneAuditEvents',
    'reportCatalog',
    'savedReports',
    'dataEvents',
    'integrations',
    'integrationEventMappings',
    'integrationSyncJobs',
    'integrationSyncHistory',
    'approvalInbox',
    'notificationTemplates',
    'workflowDefinitions',
    'securitySettings',
    'employeeWorkflowRequests',
    'scheduleBlocks',
    'workers',
    'departments',
    'positions',
    'workforceLookups',
    'exports',
  ],
};

export async function loadCriticalSimulatorData() {
  return loadEndpointKeys(criticalEndpointKeys);
}

export async function loadDashboardDetailData() {
  return loadEndpointKeys(dashboardDetailEndpointKeys);
}

export async function loadSectionData(section) {
  return loadEndpointKeys(sectionEndpointKeys[section] || []);
}

export async function loadSimulatorData() {
  return loadEndpointKeys(Object.keys(endpoints));
}

export async function postGenerationAction(action) {
  const pathByAction = {
    seed: '/api/generation/seed',
    incremental: '/api/generation/incremental',
    validate: '/api/generation/validate',
    export: '/api/generation/export',
  };
  const path = pathByAction[action] || `/api/generation/${action}`;
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Confirm-Generation': 'true',
    },
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

export async function postSimulatorAction(path) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Confirm-Generation': 'true',
    },
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

export async function postPositionStaffingPreview(payload) {
  const path = '/api/workforce/position-staffing/preview';
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

export async function postPositionStaffingCommit(payload) {
  const path = '/api/workforce/position-staffing/commit';
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Confirm-Generation': 'true',
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function postWorkflowPreview(path, payload) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function postWorkflowCommit(path, payload) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Confirm-Generation': 'true',
      'X-User-Id': HRIS_USER_ID,
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function postControlPlaneAction(path, payload = {}) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-User-Id': HRIS_USER_ID,
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function putControlPlaneAction(path, payload = {}) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      'X-User-Id': HRIS_USER_ID,
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function deleteControlPlaneAction(path) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`, {
    method: 'DELETE',
    headers: {
      'X-User-Id': HRIS_USER_ID,
    },
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

export async function postControlPlaneRole(payload) {
  return postControlPlaneAction('/api/control-plane/roles', payload);
}

export async function putControlPlaneRole(roleId, payload) {
  return putControlPlaneAction(`/api/control-plane/roles/${encodeURIComponent(roleId)}`, payload);
}

export async function postControlPlaneRolePermission(roleId, payload) {
  return postControlPlaneAction(`/api/control-plane/roles/${encodeURIComponent(roleId)}/permissions`, payload);
}

export async function deleteControlPlaneRolePermission(roleId, permission) {
  return deleteControlPlaneAction(`/api/control-plane/roles/${encodeURIComponent(roleId)}/permissions/${encodeURIComponent(permission)}`);
}

export async function postControlPlaneRoleDeactivate(roleId) {
  return postControlPlaneAction(`/api/control-plane/roles/${encodeURIComponent(roleId)}/deactivate`, {});
}

export async function postControlPlaneUser(payload) {
  return postControlPlaneAction('/api/control-plane/users', payload);
}

export async function putControlPlaneUserStatus(userId, payload) {
  return putControlPlaneAction(`/api/control-plane/users/${encodeURIComponent(userId)}/status`, payload);
}

export async function putControlPlaneUserEmployeeLink(userId, payload) {
  return putControlPlaneAction(`/api/control-plane/users/${encodeURIComponent(userId)}/employee-link`, payload);
}

export async function postControlPlaneUserRole(userId, payload) {
  return postControlPlaneAction(`/api/control-plane/users/${encodeURIComponent(userId)}/roles`, payload);
}

export async function deleteControlPlaneUserRole(userId, roleId) {
  return deleteControlPlaneAction(`/api/control-plane/users/${encodeURIComponent(userId)}/roles/${encodeURIComponent(roleId)}`);
}

export async function putSecuritySettings(payload) {
  return putControlPlaneAction('/api/control-plane/security-settings', payload);
}

export async function postIntegrationConnection(payload) {
  return postControlPlaneAction('/api/control-plane/integrations', payload);
}

export async function putIntegrationConnection(connectionId, payload) {
  return putControlPlaneAction(`/api/control-plane/integrations/${encodeURIComponent(connectionId)}`, payload);
}

export async function postIntegrationStatus(connectionId, status) {
  return postControlPlaneAction(`/api/control-plane/integrations/${encodeURIComponent(connectionId)}/status`, { status });
}

export async function getControlPlaneAuditEvents(filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim()) {
      params.set(key, String(value).trim());
    }
  });
  if (!params.has('limit')) params.set('limit', '200');
  return getJson(`/api/control-plane/audit-events?${params.toString()}`);
}

export async function postReportQuery(payload) {
  return postControlPlaneAction('/api/control-plane/reports/query', payload);
}

export async function postSavedReport(payload) {
  return postControlPlaneAction('/api/control-plane/reports/saved', payload);
}

export async function putSavedReport(reportId, payload) {
  return putControlPlaneAction(`/api/control-plane/reports/saved/${encodeURIComponent(reportId)}`, payload);
}

export async function postSavedReportRun(reportId) {
  return postControlPlaneAction(`/api/control-plane/reports/saved/${encodeURIComponent(reportId)}/run`, {});
}

export async function postSavedReportDeactivate(reportId) {
  return postControlPlaneAction(`/api/control-plane/reports/saved/${encodeURIComponent(reportId)}/deactivate`, {});
}

export async function postReportExport(payload) {
  return postControlPlaneAction('/api/control-plane/reports/export', payload);
}

export async function postSavedReportExport(reportId, maxRows = 1000) {
  return postControlPlaneAction(`/api/control-plane/reports/saved/${encodeURIComponent(reportId)}/export?max_rows=${encodeURIComponent(maxRows)}`, {});
}

export async function postDataEventReplay(payload) {
  return postControlPlaneAction('/api/control-plane/data-events/replay', payload);
}

export async function postDataEventMarkReplayed(eventId) {
  return postControlPlaneAction(`/api/control-plane/data-events/${encodeURIComponent(eventId)}/mark-replayed`, {});
}

export async function postIntegrationEventMapping(payload) {
  return postControlPlaneAction('/api/control-plane/integration-event-mappings', payload);
}

export async function putIntegrationEventMapping(mappingId, payload) {
  return putControlPlaneAction(`/api/control-plane/integration-event-mappings/${encodeURIComponent(mappingId)}`, payload);
}

export async function postIntegrationEventMappingStatus(mappingId, status) {
  return postControlPlaneAction(`/api/control-plane/integration-event-mappings/${encodeURIComponent(mappingId)}/status`, { status });
}

export async function postIntegrationSyncJob(payload) {
  return postControlPlaneAction('/api/control-plane/integrations/sync-jobs', payload);
}

export async function postIntegrationSyncRun(jobId, payload) {
  return postControlPlaneAction(`/api/control-plane/integrations/sync-jobs/${encodeURIComponent(jobId)}/runs`, payload);
}

export async function postIntegrationSyncRunCancel(runId) {
  return postControlPlaneAction(`/api/control-plane/integrations/sync-runs/${encodeURIComponent(runId)}/cancel`, {});
}

export async function postApprovalApprove(approvalRequestId, payload) {
  return postControlPlaneAction(`/api/control-plane/approval-requests/${encodeURIComponent(approvalRequestId)}/approve`, payload);
}

export async function postApprovalReject(approvalRequestId, payload) {
  return postControlPlaneAction(`/api/control-plane/approval-requests/${encodeURIComponent(approvalRequestId)}/reject`, payload);
}

export async function postManagerChangeSubmit(payload) {
  return postControlPlaneAction('/api/workflows/manager-change/submit', payload);
}

export async function postPromotionSubmit(payload) {
  return postControlPlaneAction('/api/workflows/promotion/submit', payload);
}

export async function postCompensationChangeSubmit(payload) {
  return postControlPlaneAction('/api/workflows/compensation-change/submit', payload);
}

export async function postRehireSubmit(payload) {
  return postControlPlaneAction('/api/workflows/rehire/submit', payload);
}

export async function postLeaveOfAbsenceSubmit(payload) {
  return postControlPlaneAction('/api/workflows/leave-of-absence/submit', payload);
}

export async function postLeaveReturn(payload) {
  return postControlPlaneAction('/api/workflows/leave-of-absence/return', payload);
}

export async function getWorkflowTimeline(workflowId) {
  return getJson(`/api/workflows/${encodeURIComponent(workflowId)}/timeline`);
}

export async function postScheduleBlockCreate(payload) {
  return postWorkflowCommit('/api/schedules', payload);
}

export async function postScheduleBlockUpdate(scheduleId, payload) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(`/api/schedules/${encodeURIComponent(scheduleId)}`)}`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      'X-Confirm-Generation': 'true',
      'X-User-Id': HRIS_USER_ID,
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return response.json();
}

export async function postScheduleBlockCancel(scheduleId, payload) {
  return postWorkflowCommit(`/api/schedules/${encodeURIComponent(scheduleId)}/cancel`, payload);
}

export async function postWorkerTransferPreview(payload) {
  return postWorkflowPreview('/api/workforce/worker-transfer/preview', payload);
}

export async function postWorkerTransferCommit(payload) {
  return postWorkflowCommit('/api/workforce/worker-transfer/commit', payload);
}

export async function postWorkerTerminationPreview(payload) {
  return postWorkflowPreview('/api/workforce/worker-termination/preview', payload);
}

export async function postWorkerTerminationCommit(payload) {
  return postWorkflowCommit('/api/workforce/worker-termination/commit', payload);
}

export async function postPtoAbsenceRequest(payload) {
  return postWorkflowCommit('/api/workforce/pto-absence/request', payload);
}

export async function postPtoAbsenceDecision(payload) {
  return postWorkflowCommit('/api/workforce/pto-absence/decision', payload);
}

export async function postBenefitPlanPreview(payload) {
  return postWorkflowPreview('/api/benefits/plans/preview', payload);
}

export async function postBenefitPlanCommit(payload) {
  return postWorkflowCommit('/api/benefits/plans/commit', payload);
}

export async function postEnrollmentPeriodPreview(payload) {
  return postWorkflowPreview('/api/benefits/enrollment-periods/preview', payload);
}

export async function postEnrollmentPeriodCommit(payload) {
  return postWorkflowCommit('/api/benefits/enrollment-periods/commit', payload);
}

export async function postEmployeeEnrollmentPreview(payload) {
  return postWorkflowPreview('/api/benefits/employee-enrollments/preview', payload);
}

export async function postEmployeeEnrollmentCommit(payload) {
  return postWorkflowCommit('/api/benefits/employee-enrollments/commit', payload);
}

export async function postLifeEventPreview(payload) {
  return postWorkflowPreview('/api/benefits/life-events/preview', payload);
}

export async function postLifeEventCommit(payload) {
  return postWorkflowCommit('/api/benefits/life-events/commit', payload);
}

export async function postLifeEventApprove(eventId, payload) {
  return postWorkflowCommit(`/api/benefits/life-events/${encodeURIComponent(eventId)}/approve`, payload);
}

export async function postLifeEventDeny(eventId, payload) {
  return postWorkflowCommit(`/api/benefits/life-events/${encodeURIComponent(eventId)}/deny`, payload);
}

export async function postTalentRequisitionPreview(payload) {
  return postWorkflowPreview('/api/talent/requisitions/preview', payload);
}

export async function postTalentRequisitionCommit(payload) {
  return postWorkflowCommit('/api/talent/requisitions/commit', payload);
}

export async function postTalentCandidatePreview(payload) {
  return postWorkflowPreview('/api/talent/candidates/preview', payload);
}

export async function postTalentCandidateCommit(payload) {
  return postWorkflowCommit('/api/talent/candidates/commit', payload);
}

export async function postTalentCandidateAdvance(candidateId, payload) {
  return postWorkflowCommit(`/api/talent/candidates/${encodeURIComponent(candidateId)}/advance-stage`, payload);
}

export async function postTalentCandidateReject(candidateId, payload) {
  return postWorkflowCommit(`/api/talent/candidates/${encodeURIComponent(candidateId)}/reject`, payload);
}

export async function postTalentOfferPreview(payload) {
  return postWorkflowPreview('/api/talent/offers/preview', payload);
}

export async function postTalentOfferCommit(payload) {
  return postWorkflowCommit('/api/talent/offers/commit', payload);
}

export async function postTalentOfferAccept(offerId, payload) {
  return postWorkflowCommit(`/api/talent/offers/${encodeURIComponent(offerId)}/accept`, payload);
}

export async function postTalentOfferDecline(offerId, payload) {
  return postWorkflowCommit(`/api/talent/offers/${encodeURIComponent(offerId)}/decline`, payload);
}

export async function postOnboardingTaskPreview(payload) {
  return postWorkflowPreview('/api/talent/onboarding-tasks/preview', payload);
}

export async function postOnboardingTaskCommit(payload) {
  return postWorkflowCommit('/api/talent/onboarding-tasks/commit', payload);
}

export async function postOnboardingTaskComplete(taskId, payload) {
  return postWorkflowCommit(`/api/talent/onboarding-tasks/${encodeURIComponent(taskId)}/complete`, payload);
}

export async function postOnboardingTaskReminder(taskId, payload) {
  return postWorkflowCommit(`/api/talent/onboarding-tasks/${encodeURIComponent(taskId)}/send-reminder`, payload);
}

export async function postTimecardSubmit(timecardId, payload) {
  return postWorkflowCommit(`/api/time/timecards/${encodeURIComponent(timecardId)}/submit`, payload);
}

export async function postTimecardApprove(timecardId, payload) {
  return postWorkflowCommit(`/api/time/timecards/${encodeURIComponent(timecardId)}/approve`, payload);
}

export async function postTimecardReject(timecardId, payload) {
  return postWorkflowCommit(`/api/time/timecards/${encodeURIComponent(timecardId)}/reject`, payload);
}

export async function postTimecardOverride(timecardId, payload) {
  return postWorkflowCommit(`/api/time/timecards/${encodeURIComponent(timecardId)}/override`, payload);
}

export async function postOvertimeRequestPreview(payload) {
  return postWorkflowPreview('/api/time/overtime-requests/preview', payload);
}

export async function postOvertimeRequestCommit(payload) {
  return postWorkflowCommit('/api/time/overtime-requests/commit', payload);
}

export async function postOvertimeRequestApprove(requestId, payload) {
  return postWorkflowCommit(`/api/time/overtime-requests/${encodeURIComponent(requestId)}/approve`, payload);
}

export async function postOvertimeRequestDeny(requestId, payload) {
  return postWorkflowCommit(`/api/time/overtime-requests/${encodeURIComponent(requestId)}/deny`, payload);
}

export async function postWorkSchedulePreview(payload) {
  return postWorkflowPreview('/api/time/work-schedules/preview', payload);
}

export async function postWorkScheduleCommit(payload) {
  return postWorkflowCommit('/api/time/work-schedules/commit', payload);
}

export async function postScheduleAssignmentCommit(payload) {
  return postWorkflowCommit('/api/time/schedule-assignments/commit', payload);
}

export async function postPayrollRunPreview(payload) {
  return postWorkflowPreview('/api/payroll/runs/preview', payload);
}

export async function postPayrollRunCommit(payload) {
  return postWorkflowCommit('/api/payroll/runs/commit', payload);
}

export async function postPayrollRunCalculate(payrollRunId, payload) {
  return postWorkflowCommit(`/api/payroll/runs/${encodeURIComponent(payrollRunId)}/calculate`, payload);
}

export async function postPayrollRunSubmit(payrollRunId, payload) {
  return postWorkflowCommit(`/api/payroll/runs/${encodeURIComponent(payrollRunId)}/submit`, payload);
}

export async function postPayrollRunApprove(payrollRunId, payload) {
  return postWorkflowCommit(`/api/payroll/runs/${encodeURIComponent(payrollRunId)}/approve`, payload);
}

export async function postPayrollRunReject(payrollRunId, payload) {
  return postWorkflowCommit(`/api/payroll/runs/${encodeURIComponent(payrollRunId)}/reject`, payload);
}

export async function postPayrollRunProcess(payrollRunId, payload) {
  return postWorkflowCommit(`/api/payroll/runs/${encodeURIComponent(payrollRunId)}/process`, payload);
}

export async function postPayrollAdjustmentPreview(payload) {
  return postWorkflowPreview('/api/payroll/adjustments/preview', payload);
}

export async function postPayrollAdjustmentCommit(payload) {
  return postWorkflowCommit('/api/payroll/adjustments/commit', payload);
}

export async function postTrainingCoursePreview(payload) {
  return postWorkflowPreview('/api/training/courses/preview', payload);
}

export async function postTrainingCourseCommit(payload) {
  return postWorkflowCommit('/api/training/courses/commit', payload);
}

export async function postTrainingAssignmentPreview(payload) {
  return postWorkflowPreview('/api/training/course-assignments/preview', payload);
}

export async function postTrainingAssignmentCommit(payload) {
  return postWorkflowCommit('/api/training/course-assignments/commit', payload);
}

export async function postTrainingAssignmentComplete(assignmentId, payload) {
  return postWorkflowCommit(`/api/training/course-assignments/${encodeURIComponent(assignmentId)}/complete`, payload);
}

export async function postTrainingReminder(assignmentId, payload) {
  return postWorkflowCommit(`/api/training/course-assignments/${encodeURIComponent(assignmentId)}/send-reminder`, payload);
}

export async function postTrainingCertificationPreview(payload) {
  return postWorkflowPreview('/api/training/certifications/preview', payload);
}

export async function postTrainingCertificationCommit(payload) {
  return postWorkflowCommit('/api/training/certifications/commit', payload);
}

export async function postTrainingCertificationRenew(certificationId, payload) {
  return postWorkflowCommit(`/api/training/certifications/${encodeURIComponent(certificationId)}/renew`, payload);
}

export async function postHeadcountPlanPreview(payload) {
  return postWorkflowPreview('/api/planning/headcount-plans/preview', payload);
}

export async function postHeadcountPlanCommit(payload) {
  return postWorkflowCommit('/api/planning/headcount-plans/commit', payload);
}

export async function postHeadcountPlanLineUpdate(planId, payload) {
  return postWorkflowCommit(`/api/planning/headcount-plans/${encodeURIComponent(planId)}/line-update`, payload);
}

export async function postHeadcountPlanSubmit(planId, payload) {
  return postWorkflowCommit(`/api/planning/headcount-plans/${encodeURIComponent(planId)}/submit`, payload);
}

export async function postHeadcountPlanApprove(planId, payload) {
  return postWorkflowCommit(`/api/planning/headcount-plans/${encodeURIComponent(planId)}/approve`, payload);
}

export async function postHeadcountPlanReject(planId, payload) {
  return postWorkflowCommit(`/api/planning/headcount-plans/${encodeURIComponent(planId)}/reject`, payload);
}

export async function postLaborBudgetPreview(payload) {
  return postWorkflowPreview('/api/planning/labor-budgets/preview', payload);
}

export async function postLaborBudgetCommit(payload) {
  return postWorkflowCommit('/api/planning/labor-budgets/commit', payload);
}

export async function postLaborBudgetLineUpdate(budgetId, payload) {
  return postWorkflowCommit(`/api/planning/labor-budgets/${encodeURIComponent(budgetId)}/line-update`, payload);
}

export async function postLaborBudgetSubmit(budgetId, payload) {
  return postWorkflowCommit(`/api/planning/labor-budgets/${encodeURIComponent(budgetId)}/submit`, payload);
}

export async function postLaborBudgetApprove(budgetId, payload) {
  return postWorkflowCommit(`/api/planning/labor-budgets/${encodeURIComponent(budgetId)}/approve`, payload);
}

export async function postLaborBudgetReject(budgetId, payload) {
  return postWorkflowCommit(`/api/planning/labor-budgets/${encodeURIComponent(budgetId)}/reject`, payload);
}

export async function postForecastScenarioPreview(payload) {
  return postWorkflowPreview('/api/planning/forecast-scenarios/preview', payload);
}

export async function postForecastScenarioCommit(payload) {
  return postWorkflowCommit('/api/planning/forecast-scenarios/commit', payload);
}

export async function postForecastScenarioCompare(payload) {
  return postWorkflowPreview('/api/planning/forecast-scenarios/compare', payload);
}

export async function postForecastScenarioPromote(scenarioId, payload) {
  return postWorkflowCommit(`/api/planning/forecast-scenarios/${encodeURIComponent(scenarioId)}/promote-to-budget`, payload);
}

export async function postPlanVsActualReport(payload) {
  return postWorkflowPreview('/api/planning/plan-vs-actual/report', payload);
}

export async function postPlanVsActualExport(payload) {
  return postWorkflowCommit('/api/planning/plan-vs-actual/export', payload);
}

export async function getWorkerAssignmentContext(workerId) {
  return getJson(`/api/workforce/workers/${encodeURIComponent(workerId)}/assignment-context`);
}

export async function getPositionContext(positionId) {
  return getJson(`/api/workforce/positions/${encodeURIComponent(positionId)}/context`);
}

export { API_BASE_URL };
