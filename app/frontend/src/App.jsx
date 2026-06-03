import { useEffect, useMemo, useState } from 'react';
import {
  API_BASE_URL,
  loadCriticalSimulatorData,
  loadDashboardDetailData,
  loadSectionData,
  postGenerationAction,
  postSimulatorAction,
} from './api.js';
import { fallbackData } from './mockData.js';

const navItems = [
  'Dashboard',
  'Workers',
  'Departments',
  'Positions',
  'Payroll',
  'Time & Attendance',
  'Benefits',
  'PTO / Absence',
  'Hiring & Terminations',
  'Training / Compliance',
  'Headcount Planning',
  'Labor Budget',
  'Forecast Scenarios',
  'Plan vs Actual',
  'Exports',
  'Simulator Health',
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
  Exports: '/exports',
  'Simulator Health': '/health',
};

const routeToSection = Object.entries(sectionRoutes).reduce((acc, [section, route]) => {
  acc[route] = section;
  return acc;
}, {});

const portfolioLinks = [
  { label: 'Home', href: 'https://teemails.com' },
  { label: 'ERP', href: '/ERP' },
  { label: 'HR', href: '/HR' },
  { label: 'Clinical', href: '/Clinical' },
  { label: 'Monitor', href: '/Monitor' },
  { label: 'Analytics', href: '/analytics' },
];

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
  return Object.keys(fallbackData).reduce((acc, key) => {
    acc[key] = data?.[key] ?? fallbackData[key];
    return acc;
  }, {});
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
  return routeToSection[routePath] ?? 'Dashboard';
}

function urlForSection(section) {
  return `${appBasePath()}${sectionRoutes[section] ?? sectionRoutes.Dashboard}`;
}

function statusText(loadState, data) {
  if (loadState === 'loading') return 'Loading simulator state from FastAPI.';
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

function KpiCard({ label, value, note }) {
  return (
    <article className="kpi-card">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{note}</small>
    </article>
  );
}

function DataTable({ rows, columns }) {
  if (!rows.length) {
    return <div className="empty-state">No rows available for this view.</div>;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column}>{column.replaceAll('_', ' ')}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row[columns[0]] || index}>
              {columns.map((column) => (
                <td key={column}>{row[column] || ''}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function DataSection({ config, payload }) {
  const rows = rowsOf(payload);
  const columns = tableColumns[config.key] ?? Object.keys(rows[0] ?? {}).slice(0, 6);
  return (
    <section className="section-stack">
      <PanelTitle title={config.title} meta={`${formatNumber(payload?.count ?? rows.length)} rows`} />
      <p className="section-note">{config.description}</p>
      <DataTable rows={rows} columns={columns} />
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

function StatusBanner({ loadState, data, actionState }) {
  return (
    <section className={`status-banner ${loadState}`}>
      <div>
        <strong>{statusText(loadState, data)}</strong>
        <span>{actionState || `Latest validation: ${data.validationLatest?.validation_status || 'not_run'}`}</span>
      </div>
      <div className="status-pills">
        <span>{data.health?.version || data.config?.version || '0.4.0'}</span>
        <span>{data.health?.build?.build_sha || 'unknown'}</span>
        <span>{data.health?.data_status || 'offline'}</span>
      </div>
    </section>
  );
}

function OperationConsole({ data, actionState, onAction, onContinuousStart, onContinuousStop }) {
  const [cycles, setCycles] = useState(1);
  const [intervalSeconds, setIntervalSeconds] = useState(5);
  const latestValidation = data.validationLatest || {};
  const latestExport = data.exportLatest || {};
  const continuous = data.continuous || {};
  const logRows = (data.continuousLogs?.lines || []).slice(-10).map((line, index) => ({ line: index + 1, message: line }));
  const runRows = (data.runs?.runs || []).slice(0, 8);

  return (
    <section className="section-stack">
      <details className="panel wide admin-controls-panel">
        <summary>
          <span>Admin / Simulator Controls</span>
          <small>{actionState || data.generation?.status || 'idle'}</small>
        </summary>
        <div className="admin-controls-body">
          <p className="section-note admin-controls-note">
            Mutation controls remain available for demonstrations but are collapsed away from the public KPI dashboard.
          </p>
          <div className="control-row">
            <button type="button" className="primary" onClick={() => onAction('seed')}>Generate seed</button>
            <button type="button" onClick={() => onAction('incremental')}>Run incremental</button>
            <button type="button" onClick={() => onAction('validate')}>Run validation</button>
            <button type="button" onClick={() => onAction('export')}>Export batch</button>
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
            <button type="button" onClick={() => onContinuousStart({ cycles, intervalSeconds })}>Start continuous</button>
            <button type="button" onClick={onContinuousStop}>Stop continuous</button>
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
          <DataTable rows={runRows} columns={['run_id', 'run_type', 'mode', 'status', 'generated_at', 'row_count']} />
        </article>
        <article className="panel">
          <PanelTitle title="Generation Logs" meta={data.continuousLogs?.status || 'no_data'} />
          <DataTable rows={logRows} columns={['line', 'message']} />
        </article>
      </section>
    </section>
  );
}

function Dashboard({ data, actionState, onAction, onContinuousStart, onContinuousStop }) {
  const dashboard = data.dashboard;
  const kpis = [
    ['Active workers', formatNumber(dashboard.active_workers), 'Current ADP-like status'],
    ['Open positions', formatNumber(dashboard.open_positions), 'Vacancy pressure'],
    ['Plan variance', formatPercent(dashboard.headcount_plan_variance), 'Budget vs actual headcount'],
    ['Payroll cost', formatMoney(dashboard.payroll_cost), 'Latest pay period'],
    ['Overtime hours', formatNumber(dashboard.overtime_hours), 'Latest pay period'],
    ['Turnover rate', formatPercent(dashboard.turnover_rate), 'Terminated workers / total'],
    ['Vacancy rate', formatPercent(dashboard.vacancy_rate), 'Open positions / total'],
    ['PTO liability', formatMoney(dashboard.pto_liability), 'Estimated hourly liability'],
    ['Training compliance', formatPercent(dashboard.training_compliance_rate), 'Valid controlled-role certs'],
    ['Validation', dashboard.latest_validation_status || 'not_run', `${dashboard.validation_error_count || 0} errors`],
  ];

  return (
    <section className="section-stack">
      <section className="kpi-grid" aria-label="Workforce summary">
        {kpis.map(([label, value, note]) => (
          <KpiCard key={label} label={label} value={value} note={note} />
        ))}
      </section>

      <OperationConsole
        data={data}
        actionState={actionState}
        onAction={onAction}
        onContinuousStart={onContinuousStart}
        onContinuousStop={onContinuousStop}
      />

      <section className="content-grid">
        <article className="panel">
          <PanelTitle title="Source Freshness" meta={data.freshness?.status || 'unknown'} />
          <div className="metric-list">
            <div><span>ADP-like rows</span><strong>{formatNumber(data.freshness?.adp_like?.row_count)}</strong></div>
            <div><span>Adaptive-like rows</span><strong>{formatNumber(data.freshness?.workday_adaptive_like?.row_count)}</strong></div>
            <div><span>Tables</span><strong>{formatNumber(data.freshness?.table_count)}</strong></div>
            <div><span>Run</span><strong>{data.freshness?.generation_run_id || 'none'}</strong></div>
          </div>
        </article>
        <article className="panel">
          <PanelTitle title="Latest Validation" meta={data.validationLatest?.validation_status || 'not_run'} />
          <div className="metric-list">
            <div><span>Errors</span><strong>{formatNumber(data.validationLatest?.error_count || 0)}</strong></div>
            <div><span>Warnings</span><strong>{formatNumber(data.validationLatest?.warning_count || 0)}</strong></div>
            <div><span>Issues</span><strong>{formatNumber(data.validationLatest?.issue_count || 0)}</strong></div>
            <div><span>Run</span><strong>{data.validationLatest?.validation_run_id || 'none'}</strong></div>
          </div>
        </article>
      </section>
    </section>
  );
}

function PtoAbsence({ data }) {
  return (
    <section className="section-grid">
      <article className="panel">
        <PanelTitle title="PTO Balances" meta={`${formatNumber(data.pto?.count)} rows`} />
        <DataTable rows={rowsOf(data.pto)} columns={tableColumns.pto} />
      </article>
      <article className="panel">
        <PanelTitle title="Absence Requests" meta={`${formatNumber(data.absence?.count)} rows`} />
        <DataTable rows={rowsOf(data.absence)} columns={tableColumns.absence} />
      </article>
    </section>
  );
}

function Lifecycle({ data }) {
  const lifecycle = data.lifecycle;
  return (
    <section className="section-grid">
      <article className="panel">
        <PanelTitle title="Hiring Events" meta={`${formatNumber(lifecycle.hiring_events?.count)} rows`} />
        <DataTable rows={rowsOf(lifecycle.hiring_events)} columns={['hiring_event_id', 'worker_id', 'event_date', 'hire_type', 'site_id']} />
      </article>
      <article className="panel">
        <PanelTitle title="Termination Events" meta={`${formatNumber(lifecycle.termination_events?.count)} rows`} />
        <DataTable rows={rowsOf(lifecycle.termination_events)} columns={['termination_event_id', 'worker_id', 'event_date', 'termination_type', 'termination_reason']} />
      </article>
      <article className="panel">
        <PanelTitle title="Transfers" meta={`${formatNumber(lifecycle.transfer_events?.count)} rows`} />
        <DataTable rows={rowsOf(lifecycle.transfer_events)} columns={['transfer_event_id', 'worker_id', 'event_date', 'from_site_id', 'to_site_id']} />
      </article>
      <article className="panel">
        <PanelTitle title="Promotions" meta={`${formatNumber(lifecycle.promotion_events?.count)} rows`} />
        <DataTable rows={rowsOf(lifecycle.promotion_events)} columns={['promotion_event_id', 'worker_id', 'event_date', 'compensation_change_pct', 'reason']} />
      </article>
    </section>
  );
}

function ForecastScenarios({ data }) {
  return (
    <section className="section-grid">
      <article className="panel">
        <PanelTitle title="Planning Versions" meta={`${formatNumber(data.versions?.count)} rows`} />
        <DataTable rows={rowsOf(data.versions)} columns={tableColumns.versions} />
      </article>
      <article className="panel">
        <PanelTitle title="Scenarios" meta={`${formatNumber(data.scenarios?.count)} rows`} />
        <DataTable rows={rowsOf(data.scenarios)} columns={tableColumns.scenarios} />
      </article>
    </section>
  );
}

function Exports({ data }) {
  const batches = data.exports?.batches ?? [];
  const manifest = data.exportLatest || data.exports?.latest_manifest || {};
  return (
    <section className="section-stack">
      <PanelTitle title="Exports" meta={data.exports?.status || 'no_data'} />
      <section className="kpi-grid compact">
        <KpiCard label="Latest batch" value={manifest.extraction_batch_id || 'none'} note="Current export manifest" />
        <KpiCard label="Files" value={formatNumber(manifest.file_count || 0)} note="CSV files in latest batch" />
        <KpiCard label="Rows" value={formatNumber(manifest.row_count || 0)} note="Rows in latest batch" />
      </section>
      <DataTable
        rows={batches}
        columns={['extraction_batch_id', 'generated_at', 'file_count', 'row_count', 'batch_path']}
      />
    </section>
  );
}

function Health({ data }) {
  const build = data.health?.build || {};
  const storage = data.health?.storage || {};
  const healthRows = [
    { name: 'API base URL', value: displayApiBaseUrl() },
    { name: 'Service', value: data.health?.service || 'hr-workforce-simulator' },
    { name: 'Version', value: data.health?.version || data.config?.version || '0.4.0' },
    { name: 'Build SHA', value: build.build_sha || 'unknown' },
    { name: 'Build branch', value: build.build_branch || 'unknown' },
    { name: 'Health', value: data.health?.status || 'offline' },
    { name: 'Data status', value: data.health?.data_status || 'offline' },
    { name: 'Storage backend', value: data.health?.active_storage_backend || data.config?.storage_backend || 'csv' },
    { name: 'Database status', value: storage.database_status || 'not_enabled' },
    { name: 'Data root', value: data.config?.data_root || 'data/synthetic' },
    { name: 'Export root', value: data.config?.export_root || 'data/synthetic/exports' },
    { name: 'Continuous status', value: data.continuous?.status || 'stopped' },
    { name: 'Continuous cycles', value: data.continuous?.cycles_completed || 0 },
  ];
  return (
    <section className="section-stack">
      <PanelTitle title="Simulator Health" meta={data.health?.status || 'offline'} />
      <DataTable rows={healthRows} columns={['name', 'value']} />
    </section>
  );
}

function AppFooter({ data }) {
  const build = data.health?.build || {};
  return (
    <footer className="app-footer">
      <span>HR Workforce Simulator {data.health?.version || data.config?.version || '0.4.0'}</span>
      <span>{build.build_branch || 'local'} / {build.build_sha || 'unknown'}</span>
      <span>{displayApiBaseUrl()}</span>
    </footer>
  );
}

function renderSection(activeSection, data, actionState, onAction, onContinuousStart, onContinuousStop) {
  if (activeSection === 'Dashboard') {
    return (
      <Dashboard
        data={data}
        actionState={actionState}
        onAction={onAction}
        onContinuousStart={onContinuousStart}
        onContinuousStop={onContinuousStop}
      />
    );
  }
  if (activeSection === 'PTO / Absence') return <PtoAbsence data={data} />;
  if (activeSection === 'Hiring & Terminations') return <Lifecycle data={data} />;
  if (activeSection === 'Forecast Scenarios') return <ForecastScenarios data={data} />;
  if (activeSection === 'Exports') return <Exports data={data} />;
  if (activeSection === 'Simulator Health') return <Health data={data} />;

  const config = sectionConfig[activeSection];
  if (config) {
    return <DataSection config={config} payload={data[config.key]} />;
  }
  return <Dashboard data={data} actionState={actionState} onAction={onAction} onContinuousStart={onContinuousStart} onContinuousStop={onContinuousStop} />;
}

function App() {
  const [activeSection, setActiveSection] = useState(() => sectionFromLocation());
  const [apiData, setApiData] = useState(null);
  const [loadState, setLoadState] = useState('loading');
  const [actionState, setActionState] = useState('');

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
        setApiData((current) => ({ ...(current || {}), ...result }));
        setLoadState(Object.values(result).some(Boolean) ? 'connected' : 'offline');
        deferHydration(() => {
          loadDashboardDetailData().then((detailResult) => {
            if (isMounted) {
              setApiData((current) => ({ ...(current || {}), ...detailResult }));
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
        setApiData((current) => ({ ...(current || {}), ...sectionResult }));
      }
    });
    return () => {
      isMounted = false;
    };
  }, [activeSection]);

  const data = useMemo(() => mergeData(apiData), [apiData]);

  async function refreshCurrentView() {
    const [critical, dashboardDetails, sectionDetails] = await Promise.all([
      loadCriticalSimulatorData(),
      loadDashboardDetailData(),
      loadSectionData(activeSection),
    ]);
    const refreshed = { ...critical, ...dashboardDetails, ...sectionDetails };
    setApiData((current) => ({ ...(current || {}), ...refreshed }));
    setLoadState(Object.values(refreshed).some(Boolean) ? 'connected' : 'offline');
  }

  async function handleAction(action) {
    const confirmed = window.confirm(`Confirm ${action} action against local simulator data?`);
    if (!confirmed) return;
    setActionState(`${action} running`);
    try {
      await postGenerationAction(action);
      await refreshCurrentView();
      setActionState(`${action} completed`);
    } catch (error) {
      setActionState(`${action} failed`);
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

  function navigateToSection(section) {
    const targetUrl = urlForSection(section);
    if (window.location.pathname !== targetUrl) {
      window.history.pushState({}, '', targetUrl);
    }
    setActiveSection(section);
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">HR</span>
          <div>
            <strong>Workforce Simulator</strong>
            <span>ADP + Adaptive source ops</span>
          </div>
        </div>
        <div className="portfolio-nav" aria-label="Portfolio navigation">
          <span className="portfolio-label">Portfolio</span>
          {portfolioLinks.map((link) => (
            <a
              className={link.label === 'HR' ? 'portfolio-link active' : 'portfolio-link'}
              href={link.href}
              key={link.label}
            >
              {link.label}
            </a>
          ))}
        </div>
        <nav aria-label="Simulator sections">
          {navItems.map((item) => (
            <button
              type="button"
              className={item === activeSection ? 'nav-item active' : 'nav-item'}
              key={item}
              onClick={() => navigateToSection(item)}
            >
              {item}
            </button>
          ))}
        </nav>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <h1>{activeSection}</h1>
            <p>Regenerative medicine CDMO workforce source-system simulator.</p>
          </div>
          <div className="actions">
            <span className={`connection ${loadState}`}>{loadState}</span>
            <span className="public-dashboard-note">Public dashboard first. Simulator write actions are collapsed under Admin controls.</span>
          </div>
        </header>

        <StatusBanner loadState={loadState} data={data} actionState={actionState} />
        {renderSection(activeSection, data, actionState, handleAction, handleContinuousStart, handleContinuousStop)}
        <AppFooter data={data} />
      </section>
    </main>
  );
}

export default App;
