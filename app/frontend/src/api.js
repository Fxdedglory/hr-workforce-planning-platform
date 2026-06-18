function detectAppBasePath() {
  if (typeof window === 'undefined') return '';
  return window.location.pathname === '/HR' || window.location.pathname.startsWith('/HR/')
    ? '/HR'
    : '';
}

export const API_BASE_URL = import.meta.env.VITE_SIMULATOR_API_BASE_URL
  ? import.meta.env.VITE_SIMULATOR_API_BASE_URL.replace(/\/$/, '')
  : detectAppBasePath();

export const HRIS_USER_ID = import.meta.env.VITE_HRIS_USER_ID || 'USR_HR_ADMIN';

const endpoints = {
  dashboard: '/api/dashboard/summary',
  workers: '/api/adp/workers?limit=100',
  departments: '/api/adp/departments?limit=100',
  positions: '/api/adp/positions?limit=100',
  workforceLookups: '/api/workforce/lookups',
  openPositions: '/api/workforce/open-positions?limit=100',
  payroll: '/api/adp/payroll?limit=100',
  payrollRuns: '/api/payroll/runs?limit=100',
  benefits: '/api/adp/benefits?limit=100',
  pto: '/api/adp/pto?limit=100',
  absence: '/api/adp/absence?limit=100',
  headcount: '/api/adaptive/headcount?limit=100',
  laborBudget: '/api/adaptive/labor-budget?limit=100',
  reportsCatalog: '/api/control-plane/reports/catalog',
};

function routedApiPath(path) {
  if (API_BASE_URL && path.startsWith(`${API_BASE_URL}/api/`)) {
    return path.slice(API_BASE_URL.length);
  }
  return path;
}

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

async function loadEndpoint(key) {
  try {
    return {
      key,
      data: await getJson(endpoints[key]),
      error: null,
    };
  } catch (error) {
    return {
      key,
      data: null,
      error: error?.message || 'Request failed',
    };
  }
}


export async function postHrEvent(event) {
  const response = await fetch(`${API_BASE_URL}${routedApiPath('/api/hr/events')}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-User-Id': HRIS_USER_ID,
      'X-Correlation-Id': event?.correlationId || event?.correlation_id || crypto.randomUUID?.() || `${Date.now()}`,
    },
    body: JSON.stringify(event),
  });

  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(payload?.error || `${response.status} ${response.statusText}`);
  }

  return payload;
}

export function sendHrEvent(event) {
  postHrEvent(event).catch((error) => {
    console.warn('HR event write failed', error);
  });
}


export async function getHrRecentEvents(limit = 25) {
  return getJson(`/api/hr/events/recent?limit=${encodeURIComponent(limit)}`);
}

export async function loadHrisData() {
  const keys = Object.keys(endpoints);
  const results = await Promise.all(keys.map(loadEndpoint));

  return results.reduce(
    (acc, result) => {
      acc[result.key] = result.data;
      if (result.error) {
        acc.errors[result.key] = result.error;
      }
      return acc;
    },
    { errors: {} },
  );
}
