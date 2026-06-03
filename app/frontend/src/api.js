function detectAppBasePath() {
  if (typeof window === 'undefined') return '';
  return window.location.pathname === '/HR' || window.location.pathname.startsWith('/HR/')
    ? '/HR'
    : '';
}

const configuredApiBaseUrl = import.meta.env.VITE_SIMULATOR_API_BASE_URL;
const API_BASE_URL = configuredApiBaseUrl ? configuredApiBaseUrl.replace(/\/$/, '') : detectAppBasePath();

function routedApiPath(path) {
  if (API_BASE_URL && path.startsWith(`${API_BASE_URL}/api/`)) {
    return path.slice(API_BASE_URL.length);
  }
  return path;
}

const endpoints = {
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
  payroll: '/api/adp/payroll?limit=25',
  timecards: '/api/adp/timecards?limit=25',
  benefits: '/api/adp/benefits?limit=25',
  pto: '/api/adp/pto?limit=25',
  absence: '/api/adp/absence?limit=25',
  lifecycle: '/api/adp/lifecycle?limit=25',
  training: '/api/adp/training?limit=25',
  versions: '/api/adaptive/versions?limit=25',
  headcount: '/api/adaptive/headcount?limit=50',
  laborBudget: '/api/adaptive/labor-budget?limit=50',
  scenarios: '/api/adaptive/scenarios?limit=25',
  planActual: '/api/adaptive/plan-actual?limit=50',
  exports: '/api/exports',
  freshness: '/api/monitoring/source-freshness',
};

async function getJson(path) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath(path)}`);
  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function loadEndpointKeys(keys) {
  const entries = keys.map((key) => [key, endpoints[key]]);
  const results = await Promise.allSettled(entries.map(([, path]) => getJson(path)));
  return entries.reduce((acc, [key], index) => {
    const result = results[index];
    acc[key] = result.status === 'fulfilled' ? result.value : null;
    return acc;
  }, {});
}

const criticalEndpointKeys = ['health', 'dashboard', 'freshness', 'generation'];

const dashboardDetailEndpointKeys = [
  'runs',
  'validationLatest',
  'exportLatest',
  'continuous',
  'continuousLogs',
];

const sectionEndpointKeys = {
  Dashboard: dashboardDetailEndpointKeys,
  Workers: ['workers'],
  Departments: ['departments'],
  Positions: ['positions'],
  Payroll: ['payroll'],
  'Time & Attendance': ['timecards'],
  Benefits: ['benefits'],
  'PTO / Absence': ['pto', 'absence'],
  'Hiring & Terminations': ['lifecycle'],
  'Training / Compliance': ['training'],
  'Headcount Planning': ['headcount'],
  'Labor Budget': ['laborBudget'],
  'Forecast Scenarios': ['versions', 'scenarios'],
  'Plan vs Actual': ['planActual'],
  Exports: ['exports', 'exportLatest'],
  'Simulator Health': ['health', 'config', 'continuous'],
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

export { API_BASE_URL };
