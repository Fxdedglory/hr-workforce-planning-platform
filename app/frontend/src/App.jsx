import { useEffect, useMemo, useState } from 'react';
import { API_BASE_URL, HRIS_USER_ID, loadHrisData, sendHrEvent, getHrRecentEvents } from './api';
import HrActionFormController from './hrActionForms.jsx';

const sampleWorkers = [
  {
    id: 'W-1001',
    name: 'Maya Chen',
    email: 'maya.chen@meridian.example',
    department: 'People Operations',
    position: 'HR Business Partner',
    location: 'New York, NY',
    salary: 118000,
    status: 'Active',
    manager: 'Angela Wright',
  },
  {
    id: 'W-1002',
    name: 'Jordan Ellis',
    email: 'jordan.ellis@meridian.example',
    department: 'Finance',
    position: 'Payroll Analyst',
    location: 'Chicago, IL',
    salary: 91000,
    status: 'Active',
    manager: 'Victor Lee',
  },
  {
    id: 'W-1003',
    name: 'Priya Nair',
    email: 'priya.nair@meridian.example',
    department: 'Technology',
    position: 'Data Engineer',
    location: 'Austin, TX',
    salary: 132000,
    status: 'Active',
    manager: 'Nolan Brooks',
  },
  {
    id: 'W-1004',
    name: 'Marcus Hill',
    email: 'marcus.hill@meridian.example',
    department: 'Operations',
    position: 'Workforce Planner',
    location: 'Atlanta, GA',
    salary: 104000,
    status: 'Leave',
    manager: 'Sarah Kim',
  },
  {
    id: 'W-1005',
    name: 'Elena Garcia',
    email: 'elena.garcia@meridian.example',
    department: 'Sales',
    position: 'Regional Sales Manager',
    location: 'Denver, CO',
    salary: 126000,
    status: 'Active',
    manager: 'Grace Miller',
  },
];

const samplePositions = [
  { id: 'P-201', title: 'Senior Payroll Specialist', department: 'Finance', location: 'Chicago, IL', status: 'Open', targetStart: '2026-07-15' },
  { id: 'P-202', title: 'Benefits Coordinator', department: 'People Operations', location: 'New York, NY', status: 'Approved', targetStart: '2026-08-01' },
  { id: 'P-203', title: 'Data Platform Analyst', department: 'Technology', location: 'Austin, TX', status: 'Recruiting', targetStart: '2026-07-29' },
  { id: 'P-204', title: 'Operations Scheduler', department: 'Operations', location: 'Atlanta, GA', status: 'Draft', targetStart: '2026-09-03' },
];

const samplePto = [
  { employee: 'Marcus Hill', type: 'Medical Leave', dates: 'Jun 24 - Jul 12', status: 'Approved', balance: '86 hrs' },
  { employee: 'Maya Chen', type: 'Vacation', dates: 'Jul 3 - Jul 8', status: 'Pending', balance: '112 hrs' },
  { employee: 'Elena Garcia', type: 'Personal', dates: 'Jul 18', status: 'Pending', balance: '64 hrs' },
];

const samplePayroll = [
  { period: 'Jun 1 - Jun 15', gross: 842500, net: 612880, status: 'Ready for approval' },
  { period: 'May 16 - May 31', gross: 835920, net: 607410, status: 'Processed' },
  { period: 'May 1 - May 15', gross: 828240, net: 601775, status: 'Processed' },
];

const sampleBenefits = [
  { plan: 'Meridian PPO 500', type: 'Medical', enrolled: 184, status: 'Open Enrollment Ready' },
  { plan: 'Dental Plus', type: 'Dental', enrolled: 156, status: 'Active' },
  { plan: 'Vision Select', type: 'Vision', enrolled: 143, status: 'Active' },
];

const sampleApprovals = [
  { title: 'Payroll run approval', owner: 'Finance Operations', due: 'Due today', status: 'High Priority' },
  { title: 'Manager change request', owner: 'People Operations', due: 'Due tomorrow', status: 'Ready' },
  { title: 'Compensation adjustment', owner: 'HR Business Partner', due: 'Jun 21', status: 'Review' },
  { title: 'Leave return confirmation', owner: 'Absence Management', due: 'Jun 24', status: 'Pending' },
];

const sampleActivity = [
  { title: 'Promotion workflow completed', meta: 'Technology · Data Engineering', status: 'Approved' },
  { title: 'Open position added to plan', meta: 'Finance · Payroll Specialist', status: 'Recruiting' },
  { title: 'Benefits enrollment window prepared', meta: 'Medical, dental, and vision plans', status: 'Ready' },
  { title: 'PTO policy review scheduled', meta: 'People Operations · July readiness', status: 'Pending' },
];

const portfolioNavItems = [
  { label: 'Home', href: 'https://teemails.com/' },
  { label: 'ERP', href: 'https://teemails.com/ERP' },
  { label: 'HR', href: 'https://teemails.com/HR' },
  { label: 'Clinical', href: 'https://teemails.com/Clinical' },
  { label: 'Monitor', href: 'https://teemails.com/Monitor' },
  { label: 'Analytics', href: 'https://teemails.com/Analytics' },
  { label: 'About-me', href: 'https://teemails.com/about-me' },
];

const navItems = [
  { path: '/dashboard', label: 'Dashboard' },
  { path: '/workers', label: 'Workers' },
  { path: '/headcount', label: 'Headcount Planning' },
  { path: '/positions', label: 'Positions' },
  { path: '/pto', label: 'PTO & Leave' },
  { path: '/payroll', label: 'Payroll' },
  { path: '/benefits', label: 'Benefits' },
  { path: '/reports', label: 'Reports' },
  { path: '/administration', label: 'Administration' },
];

function eventTypeForInteraction(path, label) {
  const normalizedLabel = String(label || '').trim().toLowerCase();
  const normalizedPath = String(path || '').trim().toLowerCase();

  if (normalizedLabel.includes('sign in')) return 'hr.login.submitted';
  if (normalizedLabel.includes('export')) return 'hr.report.exported';

  if (normalizedPath.includes('/workers')) {
    if (normalizedLabel.includes('create worker')) return 'hr.worker.created';
    if (normalizedLabel.includes('add worker')) return 'hr.worker.create.opened';
    if (normalizedLabel.includes('view')) return 'hr.worker.viewed';
  }

  if (normalizedPath.includes('/positions')) {
    if (normalizedLabel.includes('create position')) return 'hr.position.created';
    if (normalizedLabel.includes('review')) return 'hr.position.viewed';
  }

  if (normalizedPath.includes('/pto')) {
    if (normalizedLabel.includes('create request')) return 'hr.pto.request.created';
    if (normalizedLabel.includes('request pto')) return 'hr.pto.request.opened';
    if (normalizedLabel.includes('approve')) return 'hr.pto.request.approved';
  }

  if (normalizedPath.includes('/payroll')) {
    if (normalizedLabel.includes('create run')) return 'hr.payroll.run.created';
    if (normalizedLabel.includes('new payroll')) return 'hr.payroll.run.opened';
    if (normalizedLabel.includes('approve')) return 'hr.payroll.run.approved';
    if (normalizedLabel.includes('process')) return 'hr.payroll.run.processed';
  }

  if (normalizedPath.includes('/benefits')) {
    if (normalizedLabel.includes('create plan')) return 'hr.benefit.plan.created';
    if (normalizedLabel.includes('new benefit')) return 'hr.benefit.plan.opened';
  }

  if (normalizedPath.includes('/reports')) {
    if (normalizedLabel.includes('save report')) return 'hr.report.saved';
    if (normalizedLabel.includes('run report')) return 'hr.report.run';
    if (normalizedLabel.includes('export')) return 'hr.report.exported';
  }

  if (normalizedPath.includes('/administration')) {
    if (normalizedLabel.includes('create user') || normalizedLabel.includes('add user')) return 'hr.admin.user.created';
    if (normalizedLabel.includes('create integration') || normalizedLabel.includes('add integration')) return 'hr.admin.integration.created';
  }

  return 'hr.ui.interaction';
}

function emitHrUiEvent(eventType, path, payload = {}) {
  sendHrEvent({
    eventType,
    aggregateType: 'ui',
    aggregateId: path || 'unknown',
    actorUserId: HRIS_USER_ID,
    sensitivityClassification: 'public_internal',
    payload: {
      path,
      ...payload,
      emittedAt: new Date().toISOString(),
    },
  });
}

function PortfolioRibbon() {
  return (
    <header className="portfolio-ribbon">
      <a className="portfolio-ribbon-brand" href="https://teemails.com/">
        <span className="portfolio-ribbon-mark">T</span>
        <span>
          <strong>teemails</strong>
          <small>Portfolio workspace</small>
        </span>
      </a>

      <nav className="portfolio-ribbon-nav" aria-label="Portfolio navigation">
        {portfolioNavItems.map((item) => (
          <a
            key={item.label}
            className={item.label === 'HR' ? 'active' : ''}
            href={item.href}
            onClick={() => emitHrUiEvent('hr.portfolio.nav_clicked', getCurrentPath(), { label: item.label, href: item.href })}
          >
            {item.label}
          </a>
        ))}
      </nav>
    </header>
  );
}

function getAppBase() {
  if (typeof window === 'undefined') return '';
  return window.location.pathname === '/HR' || window.location.pathname.startsWith('/HR/')
    ? '/HR'
    : '';
}

function getCurrentPath() {
  if (typeof window === 'undefined') return '/dashboard';

  const base = getAppBase();
  const pathname = window.location.pathname;
  const withoutBase = base && pathname.startsWith(base) ? pathname.slice(base.length) : pathname;

  if (!withoutBase || withoutBase === '/') return '/dashboard';
  return withoutBase;
}

function normalizeRows(payload, fallback = []) {
  if (!payload) return fallback;
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload.items)) return payload.items;
  if (Array.isArray(payload.data)) return payload.data;
  if (Array.isArray(payload.records)) return payload.records;
  if (Array.isArray(payload.workers)) return payload.workers;
  if (Array.isArray(payload.results)) return payload.results;
  return fallback;
}

function firstValue(row, keys, fallback = '—') {
  for (const key of keys) {
    if (row && row[key] !== undefined && row[key] !== null && row[key] !== '') {
      return row[key];
    }
  }
  return fallback;
}

function money(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return '—';
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(number);
}

function number(value) {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) return '0';
  return new Intl.NumberFormat('en-US').format(parsed);
}

function statusClass(status) {
  const normalized = String(status || '').toLowerCase();

  if (
    normalized.includes('active') ||
    normalized.includes('processed') ||
    normalized.includes('approved') ||
    normalized.includes('healthy') ||
    normalized.includes('enabled') ||
    normalized.includes('connected') ||
    normalized.includes('passed') ||
    normalized.includes('allowed')
  ) return 'good';

  if (
    normalized.includes('pending') ||
    normalized.includes('ready') ||
    normalized.includes('recruiting') ||
    normalized.includes('review') ||
    normalized.includes('due') ||
    normalized.includes('high') ||
    normalized.includes('restricted') ||
    normalized.includes('blocked')
  ) return 'warn';

  if (
    normalized.includes('leave') ||
    normalized.includes('draft') ||
    normalized.includes('stub') ||
    normalized.includes('local')
  ) return 'info';

  return 'neutral';
}

function App() {
  const [path, setPath] = useState(getCurrentPath);
  const [signedIn, setSignedIn] = useState(() => localStorage.getItem('hr-demo-session') === 'true');
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState({ errors: {} });
  const [workerSearch, setWorkerSearch] = useState('');
  const [workerDepartmentFilter, setWorkerDepartmentFilter] = useState('All departments');
  const [workerStatusFilter, setWorkerStatusFilter] = useState('All statuses');
  const [selectedWorker, setSelectedWorker] = useState(null);
  const [workerModalOpen, setWorkerModalOpen] = useState(false);
  const [localWorkers, setLocalWorkers] = useState([]);

  useEffect(() => {
    const onPopState = () => setPath(getCurrentPath());
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    emitHrUiEvent('hr.page.viewed', path, {
      title: path === '/login' ? 'Login' : path.replace('/', '') || 'dashboard',
    });
  }, [path]);

  useEffect(() => {
    function handleHrInteractionClick(event) {
      const target = event.target.closest('button, a');
      if (!target) return;

      const label = target.innerText || target.textContent || target.getAttribute('aria-label') || target.getAttribute('href') || 'unknown';
      const href = target.getAttribute('href');

      emitHrUiEvent(eventTypeForInteraction(getCurrentPath(), label), getCurrentPath(), {
        label: String(label).trim().slice(0, 120),
        href,
        tagName: target.tagName,
      });
    }

    function handleHrFormSubmit(event) {
      const form = event.target;
      const label = form.getAttribute('aria-label') || form.closest('section')?.getAttribute('aria-label') || 'form';

      emitHrUiEvent('hr.form.submitted', getCurrentPath(), {
        form: label,
      });
    }

    document.addEventListener('click', handleHrInteractionClick);
    document.addEventListener('submit', handleHrFormSubmit, true);

    return () => {
      document.removeEventListener('click', handleHrInteractionClick);
      document.removeEventListener('submit', handleHrFormSubmit, true);
    };
  }, []);

  useEffect(() => {
    let alive = true;

    loadHrisData()
      .then((payload) => {
        if (alive) setData(payload);
      })
      .finally(() => {
        if (alive) setLoading(false);
      });

    return () => {
      alive = false;
    };
  }, []);

  function navigate(nextPath) {
    const base = getAppBase();
    const normalized = nextPath === '/dashboard' ? '/dashboard' : nextPath;
    window.history.pushState({}, '', `${base}${normalized}`);
    setPath(normalized);
  }

  function signIn(event) {
    event.preventDefault();
    localStorage.setItem('hr-demo-session', 'true');
    setSignedIn(true);
    navigate('/dashboard');
  }

  function signOut() {
    localStorage.removeItem('hr-demo-session');
    setSignedIn(false);
    const base = getAppBase();
    window.history.pushState({}, '', `${base}/login`);
    setPath('/login');
  }

  const workers = useMemo(() => {
    const sourceWorkers = [...localWorkers, ...normalizeRows(data.workers, sampleWorkers)];

    return sourceWorkers.map((worker, index) => ({
      id: firstValue(worker, ['worker_id', 'id', 'employee_id'], `W-${1000 + index}`),
      name: firstValue(worker, ['worker_name', 'name', 'full_name', 'employee_name'], sampleWorkers[index % sampleWorkers.length]?.name),
      email: firstValue(worker, ['email', 'work_email'], sampleWorkers[index % sampleWorkers.length]?.email),
      department: firstValue(worker, ['department', 'department_name', 'home_department'], sampleWorkers[index % sampleWorkers.length]?.department),
      position: firstValue(worker, ['position', 'position_title', 'job_title', 'title'], sampleWorkers[index % sampleWorkers.length]?.position),
      location: firstValue(worker, ['location', 'location_name', 'work_location'], sampleWorkers[index % sampleWorkers.length]?.location),
      salary: firstValue(worker, ['salary', 'annual_salary', 'base_pay'], sampleWorkers[index % sampleWorkers.length]?.salary),
      status: firstValue(worker, ['status', 'worker_status', 'employment_status'], sampleWorkers[index % sampleWorkers.length]?.status),
      manager: firstValue(worker, ['manager', 'manager_name', 'supervisor'], sampleWorkers[index % sampleWorkers.length]?.manager),
    }));
  }, [data.workers, localWorkers]);

  const positions = useMemo(() => normalizeRows(data.openPositions, samplePositions), [data.openPositions]);
  const ptoRows = useMemo(() => normalizeRows(data.pto, samplePto), [data.pto]);
  const payrollRows = useMemo(() => normalizeRows(data.payrollRuns, samplePayroll), [data.payrollRuns]);
  const benefitsRows = useMemo(() => normalizeRows(data.benefits, sampleBenefits), [data.benefits]);

  const filteredWorkers = useMemo(() => {
    const term = workerSearch.trim().toLowerCase();

    return workers.filter((worker) => {
      const matchesSearch = !term || [worker.name, worker.email, worker.department, worker.position, worker.location, worker.status, worker.manager]
        .join(' ')
        .toLowerCase()
        .includes(term);

      const matchesDepartment = workerDepartmentFilter === 'All departments' || worker.department === workerDepartmentFilter;
      const matchesStatus = workerStatusFilter === 'All statuses' || worker.status === workerStatusFilter;

      return matchesSearch && matchesDepartment && matchesStatus;
    });
  }, [workerSearch, workers, workerDepartmentFilter, workerStatusFilter]);

  const metrics = useMemo(() => {
    const activeWorkers = workers.filter((worker) => String(worker.status).toLowerCase().includes('active')).length;
    const salaryTotal = workers.reduce((sum, worker) => {
      const salary = Number(worker.salary);
      return Number.isFinite(salary) ? sum + salary : sum;
    }, 0);

    return {
      totalWorkers: workers.length,
      activeWorkers,
      openPositions: positions.length,
      payrollGross: payrollRows.reduce((sum, row) => sum + (Number(row.gross) || 0), 0),
      salaryAverage: workers.length ? salaryTotal / workers.length : 0,
    };
  }, [workers, positions, payrollRows]);

  const isKnownPath = useMemo(() => navItems.some((item) => item.path === path), [path]);

  const routePath = useMemo(() => {
    if (navItems.some((item) => item.path === path)) return path;
    return '/dashboard';
  }, [path]);

  useEffect(() => {
    if (typeof document === 'undefined') return;

    const label = path === '/login'
      ? 'Sign In'
      : navItems.find((item) => item.path === routePath)?.label || 'Dashboard';

    document.title = `${label} | Meridian HRIS`;
  }, [path, routePath]);

  const workerDepartments = useMemo(() => {
    return ['All departments', ...Array.from(new Set(workers.map((worker) => worker.department).filter(Boolean))).sort()];
  }, [workers]);

  const workerStatuses = useMemo(() => {
    return ['All statuses', ...Array.from(new Set(workers.map((worker) => worker.status).filter(Boolean))).sort()];
  }, [workers]);

  function handleCreateWorker(worker) {
    setLocalWorkers((current) => [worker, ...current]);
    setSelectedWorker(worker);
  }

  if (!signedIn || path === '/login') {
    return (
      <>
        <PortfolioRibbon />
        <HrActionFormController />
        <LoginScreen onSubmit={signIn} />
      </>
    );
  }

  return (
    <>
      <PortfolioRibbon />
      <HrActionFormController />
      <div className="hr-shell">
      <Sidebar path={routePath} navigate={navigate} signOut={signOut} />

      <main className="main-area">
        <TopBar path={routePath} loading={loading} />

        {path !== routePath && (
          <div className="notice">
            <strong>Route fallback active.</strong>
            <span>The requested page was not found, so Meridian HRIS returned to the Dashboard.</span>
          </div>
        )}

        {routePath === '/dashboard' && (
          <Dashboard
            metrics={metrics}
            workers={workers}
            positions={positions}
            payrollRows={payrollRows}
            errors={data.errors}
            navigate={navigate}
          />
        )}
        {routePath === '/workers' && (
          <WorkersPage
            workers={filteredWorkers}
            search={workerSearch}
            setSearch={setWorkerSearch}
            departments={workerDepartments}
            statuses={workerStatuses}
            departmentFilter={workerDepartmentFilter}
            setDepartmentFilter={setWorkerDepartmentFilter}
            statusFilter={workerStatusFilter}
            setStatusFilter={setWorkerStatusFilter}
            onSelectWorker={setSelectedWorker}
            onOpenAddWorker={() => setWorkerModalOpen(true)}
          />
        )}
        {routePath === '/headcount' && <HeadcountPage metrics={metrics} positions={positions} />}
        {routePath === '/positions' && <PositionsPage positions={positions} />}
        {routePath === '/pto' && <PtoPage rows={ptoRows} />}
        {routePath === '/payroll' && <PayrollPage rows={payrollRows} />}
        {routePath === '/benefits' && <BenefitsPage rows={benefitsRows} />}
        {routePath === '/reports' && <ReportsPage metrics={metrics} />}
        {routePath === '/administration' && <AdministrationPage errors={data.errors} />}

        {!isKnownPath && <NotFoundPage path={path} navigate={navigate} />}
      </main>

      {selectedWorker && (
        <WorkerDrawer worker={selectedWorker} onClose={() => setSelectedWorker(null)} />
      )}

      {workerModalOpen && (
        <AddWorkerModal
          onClose={() => setWorkerModalOpen(false)}
          onCreateWorker={handleCreateWorker}
        />
      )}
      </div>
    </>
  );
}

function LoginScreen({ onSubmit }) {
  return (
    <div className="login-page">
      <section className="login-card">
        <div className="login-brand">
          <div className="brand-icon">M</div>
          <div>
            <strong>Meridian HRIS</strong>
            <span>Workforce Planning Platform</span>
          </div>
        </div>

        <div className="login-copy">
          <p className="eyebrow">Secure employee operations</p>
          <h1>Sign in to Meridian HRIS</h1>
          <p>Manage workers, positions, headcount plans, payroll, benefits, PTO, and HR administration from one workspace.</p>
        </div>

        <form className="login-form" onSubmit={onSubmit}>
          <label>
            Email
            <input type="email" defaultValue="hr.admin@meridian.example" />
          </label>

          <label>
            Password
            <input type="password" defaultValue="MeridianDemo2026!" />
          </label>

          <div className="login-row">
            <label className="check-row">
              <input type="checkbox" defaultChecked />
              Remember this device
            </label>
            <a href="#forgot">Forgot password?</a>
          </div>

          <button className="primary wide" type="submit">Sign in</button>

          <div className="demo-box">
            <strong>Demo credentials</strong>
            <span>hr.admin@meridian.example / MeridianDemo2026!</span>
          </div>
        </form>
      </section>

      <aside className="login-aside">
        <div className="aside-panel">
          <p className="eyebrow">Today</p>
          <h2>12 approvals waiting</h2>
          <p>Payroll, PTO, position requests, and compensation actions are ready for review.</p>
        </div>
      </aside>
    </div>
  );
}

function Sidebar({ path, navigate, signOut }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">M</div>
        <div>
          <strong>Meridian</strong>
          <span>HRIS</span>
        </div>
      </div>

      <nav className="nav-list" aria-label="HR navigation">
        {navItems.map((item) => (
          <button
            key={item.path}
            className={path === item.path ? 'nav-item active' : 'nav-item'}
            type="button"
            onClick={() => navigate(item.path)}
          >
            {item.label}
          </button>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div>
          <strong>HR Admin</strong>
          <span>{HRIS_USER_ID}</span>
        </div>
        <button type="button" onClick={signOut}>Sign out</button>
      </div>
    </aside>
  );
}

function TopBar({ path, loading }) {
  const item = navItems.find((nav) => nav.path === path);
  const title = item?.label || 'Dashboard';

  return (
    <header className="topbar">
      <div>
        <p className="eyebrow">Meridian workforce suite</p>
        <h1>{title}</h1>
      </div>

      <div className="topbar-actions">
        <span className={loading ? 'sync-pill loading' : 'sync-pill'}>{loading ? 'Loading data' : 'Live demo data'}</span>
        <span className="api-pill">{API_BASE_URL || 'same-origin API'}</span>
      </div>
    </header>
  );
}

function Dashboard({ metrics, workers, positions, payrollRows, errors, navigate }) {
  const activePercent = metrics.totalWorkers
    ? Math.round((metrics.activeWorkers / metrics.totalWorkers) * 100)
    : 0;

  const projectedHeadcount = metrics.totalWorkers + positions.length;
  const payrollPeriod = firstValue(payrollRows[0] || {}, ['period', 'pay_period'], 'Current period');

  const departmentCounts = Object.entries(
    workers.reduce((acc, worker) => {
      const department = worker.department || 'Unassigned';
      acc[department] = (acc[department] || 0) + 1;
      return acc;
    }, {}),
  )
    .map(([department, count]) => ({ department, count }))
    .sort((left, right) => right.count - left.count)
    .slice(0, 6);

  return (
    <section className="page-stack dashboard-page">
      <div className="dashboard-hero">
        <div className="hero-copy">
          <p className="eyebrow">Executive workforce command center</p>
          <h2>Good morning, HR Admin</h2>
          <p>
            Meridian HRIS is tracking workforce movement, headcount demand, payroll readiness,
            benefits activity, and employee operations in one HR workspace.
          </p>

          <div className="hero-actions">
            <button className="primary" type="button" onClick={() => navigate('/workers')}>Review Workers</button>
            <button type="button" onClick={() => navigate('/headcount')}>Open Headcount Plan</button>
            <button type="button" onClick={() => navigate('/reports')}>Run Reports</button>
          </div>
        </div>

        <div className="hero-stat-panel">
          <div className="hero-stat">
            <span>Active workforce</span>
            <strong>{activePercent}%</strong>
            <small>{number(metrics.activeWorkers)} of {number(metrics.totalWorkers)} workers active</small>
          </div>

          <div className="hero-stat">
            <span>Projected headcount</span>
            <strong>{number(projectedHeadcount)}</strong>
            <small>Current workers plus planned openings</small>
          </div>

          <div className="hero-stat">
            <span>Current pay cycle</span>
            <strong>{payrollPeriod}</strong>
            <small>Payroll readiness checkpoint</small>
          </div>
        </div>
      </div>

      <div className="metric-grid dashboard-metrics">
        <MetricCard label="Total workers" value={number(metrics.totalWorkers)} helper={`${number(metrics.activeWorkers)} active employees`} />
        <MetricCard label="Open positions" value={number(metrics.openPositions)} helper="Approved and planned roles" />
        <MetricCard label="Average salary" value={money(metrics.salaryAverage)} helper="Current base pay estimate" />
        <MetricCard label="Payroll gross" value={money(metrics.payrollGross)} helper="Recent payroll cycles" />
      </div>

      {Object.keys(errors || {}).length > 0 && (
        <div className="notice">
          <strong>Demo fallback active.</strong>
          <span>Some modules are using polished demo records while the API data is unavailable.</span>
        </div>
      )}

      <div className="dashboard-grid">
        <Card title="Approval Queue">
          <ApprovalQueue approvals={sampleApprovals} />
        </Card>

        <Card title="Headcount Distribution">
          <DepartmentDistribution departments={departmentCounts} totalWorkers={metrics.totalWorkers} />
        </Card>
      </div>

      <div className="dashboard-grid lower">
        <Card title="Recent Workforce Activity">
          <RecentActivity workers={workers} />
        </Card>

        <Card title="Operational Readiness">
          <ReadinessPanel
            payrollPeriod={payrollPeriod}
            positions={positions}
            metrics={metrics}
            navigate={navigate}
          />
        </Card>
      </div>
    </section>
  );
}

function ApprovalQueue({ approvals }) {
  return (
    <div className="approval-list">
      {approvals.map((approval) => (
        <div className="approval-item" key={approval.title}>
          <div className="approval-main">
            <strong>{approval.title}</strong>
            <span>{approval.owner}</span>
          </div>

          <div className="approval-side">
            <StatusPill status={approval.status} />
            <small>{approval.due}</small>
          </div>
        </div>
      ))}
    </div>
  );
}

function DepartmentDistribution({ departments, totalWorkers }) {
  if (!departments.length) {
    return <p className="muted">No department records available yet.</p>;
  }

  return (
    <div className="department-list">
      {departments.map(({ department, count }) => {
        const width = totalWorkers ? Math.max(8, Math.round((count / totalWorkers) * 100)) : 8;

        return (
          <div className="department-row" key={department}>
            <div className="department-label">
              <strong>{department}</strong>
              <span>{number(count)} workers</span>
            </div>

            <div className="department-bar">
              <div style={{ width: `${width}%` }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function RecentActivity({ workers }) {
  const workerActivity = workers.slice(0, 2).map((worker) => ({
    title: 'Worker profile reviewed',
    meta: `${worker.name} · ${worker.department}`,
    status: worker.status,
  }));

  const activity = [...sampleActivity, ...workerActivity].slice(0, 6);

  return (
    <div className="activity-list">
      {activity.map((item) => (
        <div className="activity-item" key={`${item.title}-${item.meta}`}>
          <div className="timeline-dot" />
          <div>
            <strong>{item.title}</strong>
            <span>{item.meta}</span>
          </div>
          <StatusPill status={item.status} />
        </div>
      ))}
    </div>
  );
}

function ReadinessPanel({ payrollPeriod, positions, metrics, navigate }) {
  const readinessItems = [
    { label: 'Payroll', value: payrollPeriod, helper: 'Current cycle ready for review', status: 'Ready' },
    { label: 'Headcount plan', value: `${number(positions.length)} openings`, helper: 'Approved and planned demand', status: 'Review' },
    { label: 'Benefits', value: '3 active plans', helper: 'Enrollment configuration prepared', status: 'Approved' },
    { label: 'Reports', value: `${number(metrics.totalWorkers)} workers`, helper: 'Roster and planning data available', status: 'Ready' },
  ];

  return (
    <div className="readiness-panel">
      <div className="readiness-grid">
        {readinessItems.map((item) => (
          <div className="readiness-card" key={item.label}>
            <span>{item.label}</span>
            <strong>{item.value}</strong>
            <small>{item.helper}</small>
            <StatusPill status={item.status} />
          </div>
        ))}
      </div>

      <div className="readiness-actions">
        <button type="button" onClick={() => navigate('/payroll')}>Payroll</button>
        <button type="button" onClick={() => navigate('/benefits')}>Benefits</button>
        <button type="button" onClick={() => navigate('/reports')}>Reports</button>
      </div>
    </div>
  );
}

function exportWorkersCsv(workers) {
  const headers = ['Worker ID', 'Name', 'Email', 'Department', 'Position', 'Manager', 'Location', 'Salary', 'Status'];
  const rows = workers.map((worker) => [
    worker.id,
    worker.name,
    worker.email,
    worker.department,
    worker.position,
    worker.manager,
    worker.location,
    worker.salary,
    worker.status,
  ]);

  const csv = [headers, ...rows]
    .map((row) => row.map((value) => `"${String(value ?? '').replaceAll('"', '""')}"`).join(','))
    .join('\n');

  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'meridian-workers.csv';
  link.click();
  URL.revokeObjectURL(url);
}

function WorkersPage({
  workers,
  search,
  setSearch,
  departments,
  statuses,
  departmentFilter,
  setDepartmentFilter,
  statusFilter,
  setStatusFilter,
  onSelectWorker,
  onOpenAddWorker,
}) {
  return (
    <section className="page-stack">
      <PageHeader
        eyebrow="Employee master"
        title="Workers"
        description="Search, review, and manage employee records, assignments, departments, locations, and employment status."
        actions={[
          { label: 'Add Worker', onClick: onOpenAddWorker, primary: true },
          { label: 'Export CSV', onClick: () => exportWorkersCsv(workers) },
        ]}
      />

      <Card>
        <div className="table-toolbar workers-toolbar">
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search workers, managers, departments, positions..."
          />

          <select value={departmentFilter} onChange={(event) => setDepartmentFilter(event.target.value)}>
            {departments.map((department) => (
              <option key={department} value={department}>{department}</option>
            ))}
          </select>

          <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
            {statuses.map((status) => (
              <option key={status} value={status}>{status}</option>
            ))}
          </select>

          <span>{workers.length} workers</span>
        </div>

        <DataTable
          columns={['Worker', 'Department', 'Position', 'Manager', 'Location', 'Salary', 'Status', 'Actions']}
          rows={workers.map((worker) => [
            <WorkerCell worker={worker} />,
            worker.department,
            worker.position,
            worker.manager,
            worker.location,
            money(worker.salary),
            <StatusPill status={worker.status} />,
            <button className="text-button" type="button" onClick={() => onSelectWorker(worker)}>View</button>,
          ])}
        />
      </Card>
    </section>
  );
}

function HeadcountPage({ metrics, positions }) {
  const [scenario, setScenario] = useState('FY26 Operating Plan');

  const projectedHeadcount = metrics.totalWorkers + positions.length;
  const currentRunRate = metrics.salaryAverage * metrics.totalWorkers;
  const plannedRunRate = metrics.salaryAverage * projectedHeadcount;
  const incrementalBudget = plannedRunRate - currentRunRate;

  const planLines = positions.map((position, index) => ({
    id: firstValue(position, ['id', 'position_id'], `HP-${index + 101}`),
    title: firstValue(position, ['title', 'position_title'], samplePositions[index % samplePositions.length].title),
    department: firstValue(position, ['department', 'department_name'], samplePositions[index % samplePositions.length].department),
    location: firstValue(position, ['location', 'location_name'], samplePositions[index % samplePositions.length].location),
    status: firstValue(position, ['status'], samplePositions[index % samplePositions.length].status),
    targetStart: firstValue(position, ['targetStart', 'target_start_date', 'target_start'], samplePositions[index % samplePositions.length].targetStart),
    budget: metrics.salaryAverage || 95000,
  }));

  const departmentDemand = Object.entries(
    planLines.reduce((acc, line) => {
      acc[line.department] = (acc[line.department] || 0) + 1;
      return acc;
    }, {}),
  )
    .map(([department, count]) => ({ department, count }))
    .sort((left, right) => right.count - left.count);

  const approvalSteps = [
    { label: 'Draft created', owner: 'People Operations', status: 'Approved' },
    { label: 'Finance review', owner: 'Finance Planning', status: 'Ready' },
    { label: 'Executive approval', owner: 'CHRO / CFO', status: 'Pending' },
    { label: 'Recruiting release', owner: 'Talent Acquisition', status: 'Draft' },
  ];

  return (
    <section className="page-stack headcount-page">
      <div className="headcount-hero">
        <div>
          <p className="eyebrow">Adaptive workforce planning</p>
          <h2>Headcount Planning</h2>
          <p>
            Build, review, and approve hiring plans using current workforce data,
            open positions, salary assumptions, and department demand.
          </p>
        </div>

        <div className="scenario-card">
          <label>
            Planning scenario
            <select value={scenario} onChange={(event) => setScenario(event.target.value)}>
              <option>FY26 Operating Plan</option>
              <option>Q3 Hiring Acceleration</option>
              <option>Finance Constraint Case</option>
              <option>Technology Growth Case</option>
            </select>
          </label>

          <div className="scenario-meta">
            <StatusPill status="Ready" />
            <span>Last updated today</span>
          </div>
        </div>
      </div>

      <div className="metric-grid">
        <MetricCard label="Current headcount" value={number(metrics.totalWorkers)} helper="Workers in active population" />
        <MetricCard label="Planned openings" value={number(positions.length)} helper="Open and approved positions" />
        <MetricCard label="Projected headcount" value={number(projectedHeadcount)} helper="After planned hiring" />
        <MetricCard label="Incremental budget" value={money(incrementalBudget)} helper="Estimated annualized impact" />
      </div>

      <div className="headcount-layout">
        <Card title="Plan Status">
          <div className="plan-status-grid">
            <PlanStatusCard label="Scenario" value={scenario} helper="Active planning case" status="Ready" />
            <PlanStatusCard label="Approval state" value="Finance Review" helper="Pending budget validation" status="Review" />
            <PlanStatusCard label="Hiring release" value={`${number(positions.length)} roles`} helper="Staged by priority" status="Pending" />
            <PlanStatusCard label="Forecast method" value="Run-rate" helper="Salary average model" status="Approved" />
          </div>
        </Card>

        <Card title="Department Demand">
          <HeadcountDemandChart departments={departmentDemand} total={positions.length} />
        </Card>
      </div>

      <div className="headcount-layout lower">
        <Card title="Headcount Plan Lines">
          <DataTable
            columns={['Plan ID', 'Position', 'Department', 'Location', 'Budget', 'Target Start', 'Status', 'Actions']}
            rows={planLines.map((line) => [
              line.id,
              line.title,
              line.department,
              line.location,
              money(line.budget),
              line.targetStart,
              <StatusPill status={line.status} />,
              <button className="text-button" type="button">Review</button>,
            ])}
          />
        </Card>

        <div className="side-stack">
          <Card title="Budget Impact">
            <div className="budget-panel">
              <BudgetRow label="Current salary run rate" value={money(currentRunRate)} />
              <BudgetRow label="Projected salary run rate" value={money(plannedRunRate)} />
              <BudgetRow label="Incremental impact" value={money(incrementalBudget)} strong />
              <BudgetRow label="Average salary assumption" value={money(metrics.salaryAverage)} />
            </div>
          </Card>

          <Card title="Approval Timeline">
            <div className="approval-timeline">
              {approvalSteps.map((step) => (
                <div className="approval-step" key={step.label}>
                  <div className="timeline-dot" />
                  <div>
                    <strong>{step.label}</strong>
                    <span>{step.owner}</span>
                  </div>
                  <StatusPill status={step.status} />
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>

      <div className="headcount-actions-panel">
        <div>
          <strong>Ready to submit this plan?</strong>
          <span>Submit the selected scenario for Finance and Executive review when plan lines are final.</span>
        </div>

        <div className="button-row">
          <button type="button">Save Draft</button>
          <button type="button">Compare Scenario</button>
          <button className="primary" type="button">Submit Plan</button>
        </div>
      </div>
    </section>
  );
}

function PlanStatusCard({ label, value, helper, status }) {
  return (
    <div className="plan-status-card">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{helper}</small>
      <StatusPill status={status} />
    </div>
  );
}

function HeadcountDemandChart({ departments, total }) {
  if (!departments.length) {
    return <p className="muted">No planned positions are available yet.</p>;
  }

  return (
    <div className="headcount-demand">
      {departments.map(({ department, count }) => {
        const width = total ? Math.max(10, Math.round((count / total) * 100)) : 10;

        return (
          <div className="headcount-demand-row" key={department}>
            <div>
              <strong>{department}</strong>
              <span>{number(count)} planned roles</span>
            </div>

            <div className="headcount-demand-bar">
              <div style={{ width: `${width}%` }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function BudgetRow({ label, value, strong = false }) {
  return (
    <div className={strong ? 'budget-row strong' : 'budget-row'}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function PositionsPage({ positions }) {
  const [search, setSearch] = useState('');
  const [departmentFilter, setDepartmentFilter] = useState('All departments');
  const [statusFilter, setStatusFilter] = useState('All statuses');
  const [selectedPosition, setSelectedPosition] = useState(null);
  const [positionModalOpen, setPositionModalOpen] = useState(false);
  const [localPositions, setLocalPositions] = useState([]);

  const positionRows = useMemo(() => {
    const combined = [...localPositions, ...positions];

    return combined.map((position, index) => ({
      id: firstValue(position, ['id', 'position_id'], `POS-${index + 200}`),
      title: firstValue(position, ['title', 'position_title'], samplePositions[index % samplePositions.length].title),
      department: firstValue(position, ['department', 'department_name'], samplePositions[index % samplePositions.length].department),
      location: firstValue(position, ['location', 'location_name'], samplePositions[index % samplePositions.length].location),
      status: firstValue(position, ['status'], samplePositions[index % samplePositions.length].status),
      targetStart: firstValue(position, ['targetStart', 'target_start_date', 'target_start'], samplePositions[index % samplePositions.length].targetStart),
      hiringManager: firstValue(position, ['hiring_manager', 'manager', 'manager_name'], ['Angela Wright', 'Victor Lee', 'Nolan Brooks', 'Sarah Kim'][index % 4]),
      budget: firstValue(position, ['budget', 'salary_budget', 'target_salary'], [98000, 112000, 128000, 86000][index % 4]),
      plan: firstValue(position, ['plan', 'headcount_plan', 'scenario'], 'FY26 Operating Plan'),
      priority: firstValue(position, ['priority'], ['High', 'Medium', 'High', 'Low'][index % 4]),
    }));
  }, [positions, localPositions]);

  const departments = useMemo(() => {
    return ['All departments', ...Array.from(new Set(positionRows.map((position) => position.department).filter(Boolean))).sort()];
  }, [positionRows]);

  const statuses = useMemo(() => {
    return ['All statuses', ...Array.from(new Set(positionRows.map((position) => position.status).filter(Boolean))).sort()];
  }, [positionRows]);

  const filteredPositions = useMemo(() => {
    const term = search.trim().toLowerCase();

    return positionRows.filter((position) => {
      const matchesSearch = !term || [
        position.id,
        position.title,
        position.department,
        position.location,
        position.status,
        position.hiringManager,
        position.plan,
        position.priority,
      ].join(' ').toLowerCase().includes(term);

      const matchesDepartment = departmentFilter === 'All departments' || position.department === departmentFilter;
      const matchesStatus = statusFilter === 'All statuses' || position.status === statusFilter;

      return matchesSearch && matchesDepartment && matchesStatus;
    });
  }, [positionRows, search, departmentFilter, statusFilter]);

  const pipeline = useMemo(() => {
    return ['Draft', 'Approved', 'Recruiting', 'Open', 'Staffed'].map((status) => ({
      status,
      count: positionRows.filter((position) => String(position.status).toLowerCase().includes(status.toLowerCase())).length,
    }));
  }, [positionRows]);

  const totalBudget = filteredPositions.reduce((sum, position) => sum + (Number(position.budget) || 0), 0);
  const recruitingCount = positionRows.filter((position) => String(position.status).toLowerCase().includes('recruiting')).length;
  const approvedCount = positionRows.filter((position) => String(position.status).toLowerCase().includes('approved')).length;

  function createPosition(position) {
    setLocalPositions((current) => [position, ...current]);
    setSelectedPosition(position);
  }

  return (
    <section className="page-stack positions-page">
      <div className="positions-hero">
        <div>
          <p className="eyebrow">Position control</p>
          <h2>Positions</h2>
          <p>
            Control approved roles from headcount planning through recruiting, staffing,
            budget review, and worker assignment.
          </p>

          <div className="hero-actions">
            <button className="primary" type="button" onClick={() => setPositionModalOpen(true)}>Create Position</button>
            <button type="button">Import from Headcount Plan</button>
            <button type="button">Export Position List</button>
          </div>
        </div>

        <div className="position-summary-panel">
          <MetricCard label="Controlled positions" value={number(positionRows.length)} helper="Open, planned, and active roles" compact />
          <MetricCard label="Recruiting" value={number(recruitingCount)} helper="Currently with Talent Acquisition" compact />
          <MetricCard label="Approved" value={number(approvedCount)} helper="Ready for staffing action" compact />
        </div>
      </div>

      <div className="position-pipeline-grid">
        {pipeline.map((item) => (
          <div className="pipeline-card" key={item.status}>
            <span>{item.status}</span>
            <strong>{number(item.count)}</strong>
            <small>{item.count === 1 ? 'position' : 'positions'}</small>
          </div>
        ))}
      </div>

      <div className="positions-layout">
        <Card title="Position Register">
          <div className="table-toolbar positions-toolbar">
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search positions, managers, plans, departments..."
            />

            <select value={departmentFilter} onChange={(event) => setDepartmentFilter(event.target.value)}>
              {departments.map((department) => (
                <option key={department} value={department}>{department}</option>
              ))}
            </select>

            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
              {statuses.map((status) => (
                <option key={status} value={status}>{status}</option>
              ))}
            </select>

            <span>{filteredPositions.length} positions</span>
          </div>

          <DataTable
            columns={['Position', 'Department', 'Manager', 'Location', 'Budget', 'Plan', 'Status', 'Actions']}
            rows={filteredPositions.map((position) => [
              <PositionTitleCell position={position} />,
              position.department,
              position.hiringManager,
              position.location,
              money(position.budget),
              position.plan,
              <StatusPill status={position.status} />,
              <button className="text-button" type="button" onClick={() => setSelectedPosition(position)}>Review</button>,
            ])}
          />
        </Card>

        <div className="side-stack">
          <Card title="Staffing Readiness">
            <div className="readiness-list">
              <ReadinessItem label="Budget validated" value={money(totalBudget)} status="Approved" />
              <ReadinessItem label="Recruiting intake" value={`${number(recruitingCount)} active`} status="Ready" />
              <ReadinessItem label="Headcount alignment" value="FY26 plan" status="Approved" />
              <ReadinessItem label="Offer approvals" value="2 pending" status="Pending" />
            </div>
          </Card>

          <Card title="Position Actions">
            <div className="position-action-list">
              <button className="primary" type="button" onClick={() => setPositionModalOpen(true)}>Create Position</button>
              <button type="button">Submit Staffing Request</button>
              <button type="button">Open Recruiting Intake</button>
              <button type="button">Review Budget Impact</button>
            </div>
          </Card>
        </div>
      </div>

      {selectedPosition && (
        <PositionDrawer position={selectedPosition} onClose={() => setSelectedPosition(null)} />
      )}

      {positionModalOpen && (
        <AddPositionModal
          onClose={() => setPositionModalOpen(false)}
          onCreatePosition={createPosition}
        />
      )}
    </section>
  );
}

function PositionTitleCell({ position }) {
  return (
    <div className="position-title-cell">
      <strong>{position.title}</strong>
      <span>{position.id} · {position.priority} priority</span>
    </div>
  );
}

function ReadinessItem({ label, value, status }) {
  return (
    <div className="readiness-item">
      <div>
        <strong>{label}</strong>
        <span>{value}</span>
      </div>
      <StatusPill status={status} />
    </div>
  );
}

function PositionDrawer({ position, onClose }) {
  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="worker-drawer position-drawer" onClick={(event) => event.stopPropagation()} aria-label="Position detail">
        <div className="drawer-header">
          <div>
            <p className="eyebrow">Position detail</p>
            <h2>{position.title}</h2>
            <span className="drawer-subtitle">{position.id} · {position.department}</span>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <div className="drawer-section">
          <h3>Control Details</h3>
          <div className="detail-grid">
            <DetailItem label="Status" value={<StatusPill status={position.status} />} />
            <DetailItem label="Priority" value={position.priority} />
            <DetailItem label="Plan" value={position.plan} />
            <DetailItem label="Budget" value={money(position.budget)} />
            <DetailItem label="Target Start" value={position.targetStart} />
            <DetailItem label="Location" value={position.location} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Ownership</h3>
          <div className="detail-grid one-column">
            <DetailItem label="Hiring Manager" value={position.hiringManager} />
            <DetailItem label="Department" value={position.department} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Workflow</h3>
          <div className="mini-timeline">
            <div><span />Position created</div>
            <div><span />Budget reviewed</div>
            <div><span />Recruiting intake prepared</div>
            <div><span />Ready for staffing</div>
          </div>
        </div>

        <div className="drawer-actions">
          <button className="primary" type="button">Edit Position</button>
          <button type="button">Staff Position</button>
          <button type="button">Recruiting Intake</button>
          <button type="button">Budget Review</button>
        </div>
      </aside>
    </div>
  );
}

function AddPositionModal({ onClose, onCreatePosition }) {
  function submit(event) {
    event.preventDefault();

    const values = Object.fromEntries(new FormData(event.currentTarget).entries());

    onCreatePosition({
      id: `POS-${Date.now().toString().slice(-6)}`,
      title: values.title,
      department: values.department,
      location: values.location,
      status: values.status,
      targetStart: values.targetStart,
      hiringManager: values.hiringManager,
      budget: Number(values.budget || 0),
      plan: values.plan,
      priority: values.priority,
    });

    onClose();
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section className="modal-card" onClick={(event) => event.stopPropagation()} aria-label="Add position">
        <div className="modal-header">
          <div>
            <p className="eyebrow">Position control</p>
            <h2>Create Position</h2>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <form className="worker-form" onSubmit={submit}>
          <label>
            Position title
            <input name="title" required placeholder="HR Operations Analyst" />
          </label>

          <label>
            Department
            <input name="department" required placeholder="People Operations" />
          </label>

          <label>
            Location
            <input name="location" required placeholder="New York, NY" />
          </label>

          <label>
            Hiring manager
            <input name="hiringManager" required placeholder="Maya Chen" />
          </label>

          <label>
            Budget
            <input name="budget" required type="number" min="0" step="1000" defaultValue="95000" />
          </label>

          <label>
            Target start
            <input name="targetStart" required type="date" defaultValue="2026-08-01" />
          </label>

          <label>
            Plan
            <select name="plan" defaultValue="FY26 Operating Plan">
              <option>FY26 Operating Plan</option>
              <option>Q3 Hiring Acceleration</option>
              <option>Finance Constraint Case</option>
              <option>Technology Growth Case</option>
            </select>
          </label>

          <label>
            Status
            <select name="status" defaultValue="Draft">
              <option>Draft</option>
              <option>Approved</option>
              <option>Open</option>
              <option>Recruiting</option>
              <option>Staffed</option>
            </select>
          </label>

          <label>
            Priority
            <select name="priority" defaultValue="Medium">
              <option>High</option>
              <option>Medium</option>
              <option>Low</option>
            </select>
          </label>

          <div className="form-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button className="primary" type="submit">Create Position</button>
          </div>
        </form>
      </section>
    </div>
  );
}

function PtoPage({ rows }) {
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('All types');
  const [statusFilter, setStatusFilter] = useState('All statuses');
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [requestModalOpen, setRequestModalOpen] = useState(false);
  const [localRequests, setLocalRequests] = useState([]);

  const requests = useMemo(() => {
    const combined = [...localRequests, ...rows];

    return combined.map((row, index) => ({
      id: firstValue(row, ['id', 'request_id', 'absence_id'], `ABS-${index + 300}`),
      employee: firstValue(row, ['employee', 'employee_name', 'worker_name', 'name'], samplePto[index % samplePto.length].employee),
      type: firstValue(row, ['type', 'absence_type', 'leave_type'], samplePto[index % samplePto.length].type),
      dates: firstValue(row, ['dates', 'date_range'], samplePto[index % samplePto.length].dates),
      startDate: firstValue(row, ['startDate', 'start_date'], '2026-07-01'),
      endDate: firstValue(row, ['endDate', 'end_date', 'expected_return_date'], '2026-07-05'),
      status: firstValue(row, ['status', 'request_status'], samplePto[index % samplePto.length].status),
      balance: firstValue(row, ['balance', 'pto_balance'], samplePto[index % samplePto.length].balance),
      hours: firstValue(row, ['hours', 'requested_hours', 'duration_hours'], [40, 16, 8, 24][index % 4]),
      submitted: firstValue(row, ['submitted', 'submitted_at', 'request_date'], ['Today', 'Yesterday', 'Jun 14', 'Jun 10'][index % 4]),
      approver: firstValue(row, ['approver', 'manager', 'manager_name'], ['Maya Chen', 'Angela Wright', 'Victor Lee', 'Sarah Kim'][index % 4]),
      reason: firstValue(row, ['reason', 'business_reason', 'notes'], ['Time away request', 'Medical leave event', 'Family commitment', 'Personal leave'][index % 4]),
    }));
  }, [rows, localRequests]);

  const types = useMemo(() => {
    return ['All types', ...Array.from(new Set(requests.map((request) => request.type).filter(Boolean))).sort()];
  }, [requests]);

  const statuses = useMemo(() => {
    return ['All statuses', ...Array.from(new Set(requests.map((request) => request.status).filter(Boolean))).sort()];
  }, [requests]);

  const filteredRequests = useMemo(() => {
    const term = search.trim().toLowerCase();

    return requests.filter((request) => {
      const matchesSearch = !term || [
        request.id,
        request.employee,
        request.type,
        request.status,
        request.approver,
        request.reason,
      ].join(' ').toLowerCase().includes(term);

      const matchesType = typeFilter === 'All types' || request.type === typeFilter;
      const matchesStatus = statusFilter === 'All statuses' || request.status === statusFilter;

      return matchesSearch && matchesType && matchesStatus;
    });
  }, [requests, search, typeFilter, statusFilter]);

  const pendingCount = requests.filter((request) => String(request.status).toLowerCase().includes('pending')).length;
  const approvedCount = requests.filter((request) => String(request.status).toLowerCase().includes('approved')).length;
  const leaveCount = requests.filter((request) => String(request.type).toLowerCase().includes('leave')).length;
  const totalHours = requests.reduce((sum, request) => sum + (Number(request.hours) || 0), 0);

  function createRequest(request) {
    setLocalRequests((current) => [request, ...current]);
    setSelectedRequest(request);
  }

  return (
    <section className="page-stack pto-page">
      <div className="pto-hero">
        <div>
          <p className="eyebrow">Absence management</p>
          <h2>PTO & Leave</h2>
          <p>
            Review time-off requests, leave events, balances, approvals, and return-to-work
            readiness from a single HR absence workspace.
          </p>

          <div className="hero-actions">
            <button className="primary" type="button" onClick={() => setRequestModalOpen(true)}>Request PTO</button>
            <button type="button">Approve Selected</button>
            <button type="button">Export Absence Report</button>
          </div>
        </div>

        <div className="pto-summary-panel">
          <MetricCard label="Pending requests" value={number(pendingCount)} helper="Awaiting manager or HR review" compact />
          <MetricCard label="Approved events" value={number(approvedCount)} helper="Scheduled time away" compact />
          <MetricCard label="Leave cases" value={number(leaveCount)} helper="Tracked LOA records" compact />
        </div>
      </div>

      <div className="metric-grid">
        <MetricCard label="Total requests" value={number(requests.length)} helper="PTO and leave records" />
        <MetricCard label="Pending approval" value={number(pendingCount)} helper="Needs action" />
        <MetricCard label="Scheduled hours" value={number(totalHours)} helper="Requested absence hours" />
        <MetricCard label="Leave cases" value={number(leaveCount)} helper="Medical, personal, or extended leave" />
      </div>

      <div className="pto-layout">
        <Card title="PTO and Leave Requests">
          <div className="table-toolbar pto-toolbar">
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search employee, type, approver, reason..."
            />

            <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}>
              {types.map((type) => (
                <option key={type} value={type}>{type}</option>
              ))}
            </select>

            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
              {statuses.map((status) => (
                <option key={status} value={status}>{status}</option>
              ))}
            </select>

            <span>{filteredRequests.length} requests</span>
          </div>

          <DataTable
            columns={['Employee', 'Type', 'Dates', 'Hours', 'Balance', 'Approver', 'Status', 'Actions']}
            rows={filteredRequests.map((request) => [
              <AbsenceEmployeeCell request={request} />,
              request.type,
              request.dates || `${request.startDate} - ${request.endDate}`,
              number(request.hours),
              request.balance,
              request.approver,
              <StatusPill status={request.status} />,
              <button className="text-button" type="button" onClick={() => setSelectedRequest(request)}>Review</button>,
            ])}
          />
        </Card>

        <div className="side-stack">
          <Card title="Approval Queue">
            <div className="absence-approval-list">
              {requests.filter((request) => String(request.status).toLowerCase().includes('pending')).slice(0, 5).map((request) => (
                <div className="absence-approval-item" key={request.id}>
                  <div>
                    <strong>{request.employee}</strong>
                    <span>{request.type} · {request.dates}</span>
                  </div>
                  <button type="button" onClick={() => setSelectedRequest(request)}>Review</button>
                </div>
              ))}

              {pendingCount === 0 && <p className="muted">No pending absence approvals.</p>}
            </div>
          </Card>

          <Card title="Balance Overview">
            <div className="balance-list">
              <BalanceItem label="Average PTO balance" value="82 hrs" status="Healthy" />
              <BalanceItem label="Upcoming leave coverage" value="4 teams" status="Review" />
              <BalanceItem label="Policy exceptions" value="1 case" status="Pending" />
              <BalanceItem label="Return-to-work items" value="2 tasks" status="Ready" />
            </div>
          </Card>

          <Card title="Leave Calendar">
            <div className="leave-calendar-preview">
              {requests.slice(0, 4).map((request) => (
                <div className="calendar-event" key={`${request.id}-calendar`}>
                  <span>{request.startDate}</span>
                  <strong>{request.employee}</strong>
                  <small>{request.type}</small>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>

      {selectedRequest && (
        <AbsenceDrawer request={selectedRequest} onClose={() => setSelectedRequest(null)} />
      )}

      {requestModalOpen && (
        <AddAbsenceModal
          onClose={() => setRequestModalOpen(false)}
          onCreateRequest={createRequest}
        />
      )}
    </section>
  );
}

function AbsenceEmployeeCell({ request }) {
  return (
    <div className="position-title-cell">
      <strong>{request.employee}</strong>
      <span>{request.id} · submitted {request.submitted}</span>
    </div>
  );
}

function BalanceItem({ label, value, status }) {
  return (
    <div className="readiness-item">
      <div>
        <strong>{label}</strong>
        <span>{value}</span>
      </div>
      <StatusPill status={status} />
    </div>
  );
}

function AbsenceDrawer({ request, onClose }) {
  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="worker-drawer absence-drawer" onClick={(event) => event.stopPropagation()} aria-label="Absence detail">
        <div className="drawer-header">
          <div>
            <p className="eyebrow">Absence request</p>
            <h2>{request.employee}</h2>
            <span className="drawer-subtitle">{request.type} · {request.dates}</span>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <div className="drawer-section">
          <h3>Request Details</h3>
          <div className="detail-grid">
            <DetailItem label="Status" value={<StatusPill status={request.status} />} />
            <DetailItem label="Hours" value={number(request.hours)} />
            <DetailItem label="Start Date" value={request.startDate} />
            <DetailItem label="End Date" value={request.endDate} />
            <DetailItem label="Balance" value={request.balance} />
            <DetailItem label="Approver" value={request.approver} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Reason</h3>
          <div className="detail-grid one-column">
            <DetailItem label="Employee note" value={request.reason} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Workflow</h3>
          <div className="mini-timeline">
            <div><span />Request submitted</div>
            <div><span />Manager review</div>
            <div><span />HR policy check</div>
            <div><span />Schedule coverage confirmed</div>
          </div>
        </div>

        <div className="drawer-actions">
          <button className="primary" type="button">Approve</button>
          <button type="button">Deny</button>
          <button type="button">Request Info</button>
          <button type="button">Return Plan</button>
        </div>
      </aside>
    </div>
  );
}

function AddAbsenceModal({ onClose, onCreateRequest }) {
  function submit(event) {
    event.preventDefault();

    const values = Object.fromEntries(new FormData(event.currentTarget).entries());

    onCreateRequest({
      id: `ABS-${Date.now().toString().slice(-6)}`,
      employee: values.employee,
      type: values.type,
      startDate: values.startDate,
      endDate: values.endDate,
      dates: `${values.startDate} - ${values.endDate}`,
      hours: Number(values.hours || 0),
      balance: values.balance,
      status: values.status,
      approver: values.approver,
      submitted: 'Today',
      reason: values.reason,
    });

    onClose();
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section className="modal-card" onClick={(event) => event.stopPropagation()} aria-label="Add PTO request">
        <div className="modal-header">
          <div>
            <p className="eyebrow">Absence management</p>
            <h2>New PTO / Leave Request</h2>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <form className="worker-form" onSubmit={submit}>
          <label>
            Employee
            <input name="employee" required placeholder="Maya Chen" />
          </label>

          <label>
            Absence type
            <select name="type" defaultValue="Vacation">
              <option>Vacation</option>
              <option>Personal</option>
              <option>Sick</option>
              <option>Medical Leave</option>
              <option>Family Leave</option>
              <option>Bereavement</option>
            </select>
          </label>

          <label>
            Start date
            <input name="startDate" required type="date" defaultValue="2026-07-01" />
          </label>

          <label>
            End date
            <input name="endDate" required type="date" defaultValue="2026-07-05" />
          </label>

          <label>
            Requested hours
            <input name="hours" required type="number" min="1" step="1" defaultValue="40" />
          </label>

          <label>
            PTO balance
            <input name="balance" required placeholder="96 hrs" defaultValue="96 hrs" />
          </label>

          <label>
            Approver
            <input name="approver" required placeholder="Angela Wright" />
          </label>

          <label>
            Status
            <select name="status" defaultValue="Pending">
              <option>Pending</option>
              <option>Approved</option>
              <option>Denied</option>
              <option>Review</option>
              <option>Draft</option>
            </select>
          </label>

          <label className="full-span">
            Reason
            <textarea name="reason" required placeholder="Brief reason or coverage note..." />
          </label>

          <div className="form-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button className="primary" type="submit">Create Request</button>
          </div>
        </form>
      </section>
    </div>
  );
}

function PayrollPage({ rows }) {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('All statuses');
  const [selectedRun, setSelectedRun] = useState(null);
  const [runModalOpen, setRunModalOpen] = useState(false);
  const [localRuns, setLocalRuns] = useState([]);

  const payrollRuns = useMemo(() => {
    const combined = [...localRuns, ...rows];

    return combined.map((row, index) => ({
      id: firstValue(row, ['id', 'run_id', 'payroll_run_id'], `PAY-${index + 400}`),
      period: firstValue(row, ['period', 'pay_period', 'period_name'], samplePayroll[index % samplePayroll.length].period),
      gross: firstValue(row, ['gross', 'gross_pay', 'gross_amount'], samplePayroll[index % samplePayroll.length].gross),
      net: firstValue(row, ['net', 'net_pay', 'net_amount'], samplePayroll[index % samplePayroll.length].net),
      status: firstValue(row, ['status', 'run_status'], samplePayroll[index % samplePayroll.length].status),
      employees: firstValue(row, ['employees', 'employee_count', 'worker_count'], [184, 181, 179, 176][index % 4]),
      adjustments: firstValue(row, ['adjustments', 'adjustment_count'], [8, 3, 5, 2][index % 4]),
      exceptions: firstValue(row, ['exceptions', 'exception_count'], [2, 0, 1, 0][index % 4]),
      submittedBy: firstValue(row, ['submitted_by', 'owner'], ['Jordan Ellis', 'Victor Lee', 'Maya Chen', 'Finance Operations'][index % 4]),
      approvalDue: firstValue(row, ['approval_due', 'due_date'], ['Today', 'Jun 21', 'Jun 28', 'Jul 5'][index % 4]),
      fundingDate: firstValue(row, ['funding_date', 'pay_date'], ['Jun 18', 'Jun 30', 'Jul 15', 'Jul 31'][index % 4]),
    }));
  }, [rows, localRuns]);

  const statuses = useMemo(() => {
    return ['All statuses', ...Array.from(new Set(payrollRuns.map((run) => run.status).filter(Boolean))).sort()];
  }, [payrollRuns]);

  const filteredRuns = useMemo(() => {
    const term = search.trim().toLowerCase();

    return payrollRuns.filter((run) => {
      const matchesSearch = !term || [
        run.id,
        run.period,
        run.status,
        run.submittedBy,
        run.approvalDue,
        run.fundingDate,
      ].join(' ').toLowerCase().includes(term);

      const matchesStatus = statusFilter === 'All statuses' || run.status === statusFilter;

      return matchesSearch && matchesStatus;
    });
  }, [payrollRuns, search, statusFilter]);

  const currentRun = payrollRuns[0];
  const totalGross = payrollRuns.reduce((sum, run) => sum + (Number(run.gross) || 0), 0);
  const totalNet = payrollRuns.reduce((sum, run) => sum + (Number(run.net) || 0), 0);
  const totalExceptions = payrollRuns.reduce((sum, run) => sum + (Number(run.exceptions) || 0), 0);
  const readyRuns = payrollRuns.filter((run) => String(run.status).toLowerCase().includes('ready')).length;

  function createRun(run) {
    setLocalRuns((current) => [run, ...current]);
    setSelectedRun(run);
  }

  return (
    <section className="page-stack payroll-page">
      <div className="payroll-hero">
        <div>
          <p className="eyebrow">Payroll operations</p>
          <h2>Payroll</h2>
          <p>
            Preview payroll, validate adjustments, resolve exceptions, route approvals,
            and prepare pay-cycle processing from a controlled payroll workspace.
          </p>

          <div className="hero-actions">
            <button className="primary" type="button" onClick={() => setRunModalOpen(true)}>New Payroll Run</button>
            <button type="button">Preview Payroll</button>
            <button type="button">Submit Approval</button>
            <button type="button">Process</button>
          </div>
        </div>

        <div className="payroll-current-card">
          <p className="eyebrow">Current run</p>
          <h3>{currentRun?.period || 'Current period'}</h3>
          <StatusPill status={currentRun?.status || 'Ready'} />

          <div className="current-payroll-grid">
            <DetailItem label="Gross pay" value={money(currentRun?.gross || 0)} />
            <DetailItem label="Net pay" value={money(currentRun?.net || 0)} />
            <DetailItem label="Employees" value={number(currentRun?.employees || 0)} />
            <DetailItem label="Exceptions" value={number(currentRun?.exceptions || 0)} />
          </div>
        </div>
      </div>

      <div className="metric-grid">
        <MetricCard label="Payroll gross" value={money(totalGross)} helper="Visible pay cycles" />
        <MetricCard label="Payroll net" value={money(totalNet)} helper="Estimated employee payments" />
        <MetricCard label="Ready runs" value={number(readyRuns)} helper="Awaiting final approval" />
        <MetricCard label="Exceptions" value={number(totalExceptions)} helper="Needs payroll review" />
      </div>

      <div className="payroll-layout">
        <Card title="Payroll Runs">
          <div className="table-toolbar payroll-toolbar">
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search period, owner, status, funding date..."
            />

            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
              {statuses.map((status) => (
                <option key={status} value={status}>{status}</option>
              ))}
            </select>

            <span>{filteredRuns.length} runs</span>
          </div>

          <DataTable
            columns={['Run', 'Employees', 'Gross Pay', 'Net Pay', 'Adjustments', 'Exceptions', 'Funding', 'Status', 'Actions']}
            rows={filteredRuns.map((run) => [
              <PayrollRunCell run={run} />,
              number(run.employees),
              money(run.gross),
              money(run.net),
              number(run.adjustments),
              number(run.exceptions),
              run.fundingDate,
              <StatusPill status={run.status} />,
              <button className="text-button" type="button" onClick={() => setSelectedRun(run)}>Review</button>,
            ])}
          />
        </Card>

        <div className="side-stack">
          <Card title="Payroll Readiness">
            <div className="readiness-list">
              <ReadinessItem label="Timecards imported" value="184 workers" status="Approved" />
              <ReadinessItem label="Adjustments reviewed" value="8 items" status="Review" />
              <ReadinessItem label="Exceptions cleared" value={`${number(totalExceptions)} open`} status={totalExceptions ? 'Pending' : 'Approved'} />
              <ReadinessItem label="Funding file" value="Ready after approval" status="Ready" />
            </div>
          </Card>

          <Card title="Adjustment Queue">
            <div className="payroll-adjustment-list">
              <PayrollAdjustment title="Retro pay correction" employee="Elena Garcia" amount={1250} status="Review" />
              <PayrollAdjustment title="Overtime adjustment" employee="Marcus Hill" amount={640} status="Ready" />
              <PayrollAdjustment title="Benefits deduction correction" employee="Jordan Ellis" amount={-118} status="Pending" />
            </div>
          </Card>

          <Card title="Processing Timeline">
            <div className="mini-timeline">
              <div><span />Preview payroll</div>
              <div><span />Resolve exceptions</div>
              <div><span />Submit approval</div>
              <div><span />Process funding file</div>
            </div>
          </Card>
        </div>
      </div>

      {selectedRun && (
        <PayrollRunDrawer run={selectedRun} onClose={() => setSelectedRun(null)} />
      )}

      {runModalOpen && (
        <AddPayrollRunModal
          onClose={() => setRunModalOpen(false)}
          onCreateRun={createRun}
        />
      )}
    </section>
  );
}

function PayrollRunCell({ run }) {
  return (
    <div className="position-title-cell">
      <strong>{run.period}</strong>
      <span>{run.id} · submitted by {run.submittedBy}</span>
    </div>
  );
}

function PayrollAdjustment({ title, employee, amount, status }) {
  return (
    <div className="payroll-adjustment">
      <div>
        <strong>{title}</strong>
        <span>{employee} · {money(amount)}</span>
      </div>
      <StatusPill status={status} />
    </div>
  );
}

function PayrollRunDrawer({ run, onClose }) {
  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="worker-drawer payroll-drawer" onClick={(event) => event.stopPropagation()} aria-label="Payroll run detail">
        <div className="drawer-header">
          <div>
            <p className="eyebrow">Payroll run</p>
            <h2>{run.period}</h2>
            <span className="drawer-subtitle">{run.id} · funding {run.fundingDate}</span>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <div className="drawer-section">
          <h3>Run Summary</h3>
          <div className="detail-grid">
            <DetailItem label="Status" value={<StatusPill status={run.status} />} />
            <DetailItem label="Employees" value={number(run.employees)} />
            <DetailItem label="Gross Pay" value={money(run.gross)} />
            <DetailItem label="Net Pay" value={money(run.net)} />
            <DetailItem label="Adjustments" value={number(run.adjustments)} />
            <DetailItem label="Exceptions" value={number(run.exceptions)} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Ownership</h3>
          <div className="detail-grid one-column">
            <DetailItem label="Submitted By" value={run.submittedBy} />
            <DetailItem label="Approval Due" value={run.approvalDue} />
            <DetailItem label="Funding Date" value={run.fundingDate} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Workflow</h3>
          <div className="mini-timeline">
            <div><span />Payroll calculated</div>
            <div><span />Adjustments validated</div>
            <div><span />Approval submitted</div>
            <div><span />Funding file generated</div>
          </div>
        </div>

        <div className="drawer-actions">
          <button className="primary" type="button">Approve Run</button>
          <button type="button">Reject</button>
          <button type="button">Recalculate</button>
          <button type="button">Process</button>
        </div>
      </aside>
    </div>
  );
}

function AddPayrollRunModal({ onClose, onCreateRun }) {
  function submit(event) {
    event.preventDefault();

    const values = Object.fromEntries(new FormData(event.currentTarget).entries());

    onCreateRun({
      id: `PAY-${Date.now().toString().slice(-6)}`,
      period: values.period,
      gross: Number(values.gross || 0),
      net: Number(values.net || 0),
      status: values.status,
      employees: Number(values.employees || 0),
      adjustments: Number(values.adjustments || 0),
      exceptions: Number(values.exceptions || 0),
      submittedBy: values.submittedBy,
      approvalDue: values.approvalDue,
      fundingDate: values.fundingDate,
    });

    onClose();
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section className="modal-card" onClick={(event) => event.stopPropagation()} aria-label="Add payroll run">
        <div className="modal-header">
          <div>
            <p className="eyebrow">Payroll operations</p>
            <h2>New Payroll Run</h2>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <form className="worker-form" onSubmit={submit}>
          <label>
            Pay period
            <input name="period" required placeholder="Jul 1 - Jul 15" />
          </label>

          <label>
            Status
            <select name="status" defaultValue="Ready for approval">
              <option>Draft</option>
              <option>Calculated</option>
              <option>Ready for approval</option>
              <option>Submitted</option>
              <option>Processed</option>
            </select>
          </label>

          <label>
            Gross pay
            <input name="gross" required type="number" min="0" step="100" defaultValue="850000" />
          </label>

          <label>
            Net pay
            <input name="net" required type="number" min="0" step="100" defaultValue="620000" />
          </label>

          <label>
            Employees
            <input name="employees" required type="number" min="1" step="1" defaultValue="184" />
          </label>

          <label>
            Adjustments
            <input name="adjustments" required type="number" min="0" step="1" defaultValue="4" />
          </label>

          <label>
            Exceptions
            <input name="exceptions" required type="number" min="0" step="1" defaultValue="1" />
          </label>

          <label>
            Submitted by
            <input name="submittedBy" required placeholder="Jordan Ellis" />
          </label>

          <label>
            Approval due
            <input name="approvalDue" required placeholder="Today" />
          </label>

          <label>
            Funding date
            <input name="fundingDate" required placeholder="Jul 15" />
          </label>

          <div className="form-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button className="primary" type="submit">Create Run</button>
          </div>
        </form>
      </section>
    </div>
  );
}

function BenefitsPage({ rows }) {
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('All types');
  const [statusFilter, setStatusFilter] = useState('All statuses');
  const [selectedPlan, setSelectedPlan] = useState(null);
  const [planModalOpen, setPlanModalOpen] = useState(false);
  const [localPlans, setLocalPlans] = useState([]);

  const plans = useMemo(() => {
    const combined = [...localPlans, ...rows];

    return combined.map((row, index) => ({
      id: firstValue(row, ['id', 'plan_id', 'benefit_plan_id'], `BEN-${index + 500}`),
      plan: firstValue(row, ['plan', 'plan_name', 'name'], sampleBenefits[index % sampleBenefits.length].plan),
      type: firstValue(row, ['type', 'plan_type', 'benefit_type'], sampleBenefits[index % sampleBenefits.length].type),
      enrolled: firstValue(row, ['enrolled', 'enrolled_count', 'participant_count'], sampleBenefits[index % sampleBenefits.length].enrolled),
      eligible: firstValue(row, ['eligible', 'eligible_count'], [210, 198, 205, 184][index % 4]),
      status: firstValue(row, ['status', 'plan_status'], sampleBenefits[index % sampleBenefits.length].status),
      carrier: firstValue(row, ['carrier', 'provider', 'vendor'], ['Aetna', 'Delta Dental', 'VSP', 'Fidelity'][index % 4]),
      employeeCost: firstValue(row, ['employeeCost', 'employee_cost', 'monthly_employee_cost'], [164, 22, 8, 0][index % 4]),
      employerCost: firstValue(row, ['employerCost', 'employer_cost', 'monthly_employer_cost'], [520, 38, 12, 72][index % 4]),
      effectiveDate: firstValue(row, ['effectiveDate', 'effective_date'], ['2026-01-01', '2026-01-01', '2026-01-01', '2026-07-01'][index % 4]),
      enrollmentWindow: firstValue(row, ['enrollmentWindow', 'enrollment_window'], ['Nov 1 - Nov 18', 'Nov 1 - Nov 18', 'Nov 1 - Nov 18', 'Life events only'][index % 4]),
      owner: firstValue(row, ['owner', 'plan_owner'], ['Benefits Admin', 'People Operations', 'HR Shared Services', 'Payroll Benefits'][index % 4]),
    }));
  }, [rows, localPlans]);

  const types = useMemo(() => {
    return ['All types', ...Array.from(new Set(plans.map((plan) => plan.type).filter(Boolean))).sort()];
  }, [plans]);

  const statuses = useMemo(() => {
    return ['All statuses', ...Array.from(new Set(plans.map((plan) => plan.status).filter(Boolean))).sort()];
  }, [plans]);

  const filteredPlans = useMemo(() => {
    const term = search.trim().toLowerCase();

    return plans.filter((plan) => {
      const matchesSearch = !term || [
        plan.id,
        plan.plan,
        plan.type,
        plan.status,
        plan.carrier,
        plan.owner,
        plan.enrollmentWindow,
      ].join(' ').toLowerCase().includes(term);

      const matchesType = typeFilter === 'All types' || plan.type === typeFilter;
      const matchesStatus = statusFilter === 'All statuses' || plan.status === statusFilter;

      return matchesSearch && matchesType && matchesStatus;
    });
  }, [plans, search, typeFilter, statusFilter]);

  const totalEnrolled = plans.reduce((sum, plan) => sum + (Number(plan.enrolled) || 0), 0);
  const totalEligible = plans.reduce((sum, plan) => sum + (Number(plan.eligible) || 0), 0);
  const activePlans = plans.filter((plan) => String(plan.status).toLowerCase().includes('active')).length;
  const readyPlans = plans.filter((plan) => String(plan.status).toLowerCase().includes('ready')).length;
  const monthlyEmployerCost = plans.reduce((sum, plan) => {
    return sum + ((Number(plan.employerCost) || 0) * (Number(plan.enrolled) || 0));
  }, 0);

  function createPlan(plan) {
    setLocalPlans((current) => [plan, ...current]);
    setSelectedPlan(plan);
  }

  return (
    <section className="page-stack benefits-page">
      <div className="benefits-hero">
        <div>
          <p className="eyebrow">Benefits administration</p>
          <h2>Benefits</h2>
          <p>
            Manage medical, dental, vision, retirement, enrollment readiness,
            life events, and plan-cost visibility from a controlled benefits workspace.
          </p>

          <div className="hero-actions">
            <button className="primary" type="button" onClick={() => setPlanModalOpen(true)}>New Benefit Plan</button>
            <button type="button">Open Enrollment</button>
            <button type="button">Preview Change</button>
            <button type="button">Export Elections</button>
          </div>
        </div>

        <div className="benefits-summary-panel">
          <MetricCard label="Active plans" value={number(activePlans)} helper="Currently available benefits" compact />
          <MetricCard label="Enrollment ready" value={number(readyPlans)} helper="Prepared for employee election" compact />
          <MetricCard label="Total enrolled" value={number(totalEnrolled)} helper="Plan participation count" compact />
        </div>
      </div>

      <div className="metric-grid">
        <MetricCard label="Benefit plans" value={number(plans.length)} helper="Configured plan records" />
        <MetricCard label="Eligible employees" value={number(totalEligible)} helper="Across visible plans" />
        <MetricCard label="Employee elections" value={number(totalEnrolled)} helper="Current enrollments" />
        <MetricCard label="Monthly employer cost" value={money(monthlyEmployerCost)} helper="Estimated contribution run rate" />
      </div>

      <div className="benefits-layout">
        <Card title="Benefit Plan Register">
          <div className="table-toolbar benefits-toolbar">
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search plan, carrier, owner, status..."
            />

            <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}>
              {types.map((type) => (
                <option key={type} value={type}>{type}</option>
              ))}
            </select>

            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
              {statuses.map((status) => (
                <option key={status} value={status}>{status}</option>
              ))}
            </select>

            <span>{filteredPlans.length} plans</span>
          </div>

          <DataTable
            columns={['Plan', 'Type', 'Carrier', 'Enrolled', 'Employee Cost', 'Employer Cost', 'Status', 'Actions']}
            rows={filteredPlans.map((plan) => [
              <BenefitPlanCell plan={plan} />,
              plan.type,
              plan.carrier,
              `${number(plan.enrolled)} / ${number(plan.eligible)}`,
              money(plan.employeeCost),
              money(plan.employerCost),
              <StatusPill status={plan.status} />,
              <button className="text-button" type="button" onClick={() => setSelectedPlan(plan)}>Review</button>,
            ])}
          />
        </Card>

        <div className="side-stack">
          <Card title="Enrollment Readiness">
            <div className="readiness-list">
              <ReadinessItem label="Plan configuration" value={`${number(plans.length)} plans`} status="Approved" />
              <ReadinessItem label="Carrier files" value="3 integrations" status="Ready" />
              <ReadinessItem label="Employee communications" value="Draft prepared" status="Review" />
              <ReadinessItem label="Open enrollment" value="Nov 1 launch" status="Pending" />
            </div>
          </Card>

          <Card title="Life Event Queue">
            <div className="life-event-list">
              <LifeEventItem employee="Maya Chen" event="Marriage" due="Due today" status="Pending" />
              <LifeEventItem employee="Jordan Ellis" event="New dependent" due="Jun 22" status="Review" />
              <LifeEventItem employee="Elena Garcia" event="Coverage change" due="Jun 25" status="Ready" />
            </div>
          </Card>

          <Card title="Cost Summary">
            <div className="benefit-cost-panel">
              <BenefitCostRow label="Monthly employer contribution" value={money(monthlyEmployerCost)} strong />
              <BenefitCostRow label="Annualized estimate" value={money(monthlyEmployerCost * 12)} />
              <BenefitCostRow label="Average employer cost" value={money(plans.length ? monthlyEmployerCost / plans.length : 0)} />
              <BenefitCostRow label="Employee monthly average" value={money(totalEnrolled ? plans.reduce((sum, plan) => sum + ((Number(plan.employeeCost) || 0) * (Number(plan.enrolled) || 0)), 0) / totalEnrolled : 0)} />
            </div>
          </Card>

          <Card title="Enrollment Timeline">
            <div className="mini-timeline">
              <div><span />Plan configuration</div>
              <div><span />Carrier file validation</div>
              <div><span />Employee communication</div>
              <div><span />Open enrollment launch</div>
            </div>
          </Card>
        </div>
      </div>

      {selectedPlan && (
        <BenefitPlanDrawer plan={selectedPlan} onClose={() => setSelectedPlan(null)} />
      )}

      {planModalOpen && (
        <AddBenefitPlanModal
          onClose={() => setPlanModalOpen(false)}
          onCreatePlan={createPlan}
        />
      )}
    </section>
  );
}

function BenefitPlanCell({ plan }) {
  return (
    <div className="position-title-cell">
      <strong>{plan.plan}</strong>
      <span>{plan.id} · {plan.enrollmentWindow}</span>
    </div>
  );
}

function LifeEventItem({ employee, event, due, status }) {
  return (
    <div className="life-event-item">
      <div>
        <strong>{employee}</strong>
        <span>{event} · {due}</span>
      </div>
      <StatusPill status={status} />
    </div>
  );
}

function BenefitCostRow({ label, value, strong = false }) {
  return (
    <div className={strong ? 'benefit-cost-row strong' : 'benefit-cost-row'}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function BenefitPlanDrawer({ plan, onClose }) {
  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="worker-drawer benefit-drawer" onClick={(event) => event.stopPropagation()} aria-label="Benefit plan detail">
        <div className="drawer-header">
          <div>
            <p className="eyebrow">Benefit plan</p>
            <h2>{plan.plan}</h2>
            <span className="drawer-subtitle">{plan.id} · {plan.type}</span>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <div className="drawer-section">
          <h3>Plan Details</h3>
          <div className="detail-grid">
            <DetailItem label="Status" value={<StatusPill status={plan.status} />} />
            <DetailItem label="Carrier" value={plan.carrier} />
            <DetailItem label="Effective Date" value={plan.effectiveDate} />
            <DetailItem label="Enrollment Window" value={plan.enrollmentWindow} />
            <DetailItem label="Owner" value={plan.owner} />
            <DetailItem label="Eligible" value={number(plan.eligible)} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Enrollment and Cost</h3>
          <div className="detail-grid">
            <DetailItem label="Enrolled" value={number(plan.enrolled)} />
            <DetailItem label="Employee Cost" value={money(plan.employeeCost)} />
            <DetailItem label="Employer Cost" value={money(plan.employerCost)} />
            <DetailItem label="Monthly Employer Total" value={money((Number(plan.employerCost) || 0) * (Number(plan.enrolled) || 0))} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Workflow</h3>
          <div className="mini-timeline">
            <div><span />Plan configured</div>
            <div><span />Carrier validation</div>
            <div><span />Enrollment rules reviewed</div>
            <div><span />Employee communication ready</div>
          </div>
        </div>

        <div className="drawer-actions">
          <button className="primary" type="button">Edit Plan</button>
          <button type="button">Preview Enrollment</button>
          <button type="button">Carrier Sync</button>
          <button type="button">Audit Changes</button>
        </div>
      </aside>
    </div>
  );
}

function AddBenefitPlanModal({ onClose, onCreatePlan }) {
  function submit(event) {
    event.preventDefault();

    const values = Object.fromEntries(new FormData(event.currentTarget).entries());

    onCreatePlan({
      id: `BEN-${Date.now().toString().slice(-6)}`,
      plan: values.plan,
      type: values.type,
      carrier: values.carrier,
      enrolled: Number(values.enrolled || 0),
      eligible: Number(values.eligible || 0),
      status: values.status,
      employeeCost: Number(values.employeeCost || 0),
      employerCost: Number(values.employerCost || 0),
      effectiveDate: values.effectiveDate,
      enrollmentWindow: values.enrollmentWindow,
      owner: values.owner,
    });

    onClose();
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section className="modal-card" onClick={(event) => event.stopPropagation()} aria-label="Add benefit plan">
        <div className="modal-header">
          <div>
            <p className="eyebrow">Benefits administration</p>
            <h2>New Benefit Plan</h2>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <form className="worker-form" onSubmit={submit}>
          <label>
            Plan name
            <input name="plan" required placeholder="Meridian PPO 1000" />
          </label>

          <label>
            Plan type
            <select name="type" defaultValue="Medical">
              <option>Medical</option>
              <option>Dental</option>
              <option>Vision</option>
              <option>Retirement</option>
              <option>Life Insurance</option>
              <option>Disability</option>
            </select>
          </label>

          <label>
            Carrier
            <input name="carrier" required placeholder="Aetna" />
          </label>

          <label>
            Status
            <select name="status" defaultValue="Draft">
              <option>Draft</option>
              <option>Active</option>
              <option>Open Enrollment Ready</option>
              <option>Pending</option>
              <option>Review</option>
            </select>
          </label>

          <label>
            Eligible employees
            <input name="eligible" required type="number" min="0" step="1" defaultValue="200" />
          </label>

          <label>
            Enrolled employees
            <input name="enrolled" required type="number" min="0" step="1" defaultValue="0" />
          </label>

          <label>
            Employee monthly cost
            <input name="employeeCost" required type="number" min="0" step="1" defaultValue="125" />
          </label>

          <label>
            Employer monthly cost
            <input name="employerCost" required type="number" min="0" step="1" defaultValue="450" />
          </label>

          <label>
            Effective date
            <input name="effectiveDate" required type="date" defaultValue="2026-01-01" />
          </label>

          <label>
            Enrollment window
            <input name="enrollmentWindow" required placeholder="Nov 1 - Nov 18" />
          </label>

          <label>
            Plan owner
            <input name="owner" required placeholder="Benefits Admin" />
          </label>

          <div className="form-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button className="primary" type="submit">Create Plan</button>
          </div>
        </form>
      </section>
    </div>
  );
}

function ReportsPage({ metrics }) {
  const reportDomains = [
    {
      key: 'workforce',
      label: 'Workforce Roster',
      description: 'Employee, department, position, manager, location, and status reporting.',
      fields: ['Worker', 'Department', 'Position', 'Manager', 'Location', 'Status'],
      sensitivity: 'Employee PII',
      status: 'Ready',
    },
    {
      key: 'headcount',
      label: 'Headcount Plan vs Actual',
      description: 'Compare active workforce against planned positions and approved headcount.',
      fields: ['Department', 'Current HC', 'Open Roles', 'Projected HC', 'Variance'],
      sensitivity: 'Internal',
      status: 'Ready',
    },
    {
      key: 'payroll',
      label: 'Payroll Summary',
      description: 'Payroll run totals, exceptions, adjustment counts, and approval status.',
      fields: ['Pay Period', 'Gross Pay', 'Net Pay', 'Exceptions', 'Status'],
      sensitivity: 'Payroll Sensitive',
      status: 'Restricted',
    },
    {
      key: 'benefits',
      label: 'Benefits Enrollment',
      description: 'Plan participation, enrollment readiness, carrier status, and cost summary.',
      fields: ['Plan', 'Type', 'Carrier', 'Enrolled', 'Status'],
      sensitivity: 'Benefits Sensitive',
      status: 'Ready',
    },
    {
      key: 'pto',
      label: 'PTO & Leave',
      description: 'Absence requests, leave cases, balances, approvers, and return-to-work tasks.',
      fields: ['Employee', 'Type', 'Dates', 'Hours', 'Approver', 'Status'],
      sensitivity: 'Employee PII',
      status: 'Ready',
    },
    {
      key: 'audit',
      label: 'Audit Events',
      description: 'Administrative activity, workflow approvals, exports, and integration events.',
      fields: ['Event', 'Actor', 'Target', 'Timestamp', 'Result'],
      sensitivity: 'Audit Sensitive',
      status: 'Restricted',
    },
  ];

  const [selectedDomainKey, setSelectedDomainKey] = useState('workforce');
  const [selectedReport, setSelectedReport] = useState(null);
  const [savedModalOpen, setSavedModalOpen] = useState(false);
  const [localSavedReports, setLocalSavedReports] = useState([]);

  const selectedDomain = reportDomains.find((domain) => domain.key === selectedDomainKey) || reportDomains[0];

  const previewRows = useMemo(() => {
    const baseRows = {
      workforce: [
        ['Maya Chen', 'People Operations', 'HR Business Partner', 'Angela Wright', 'New York, NY', 'Active'],
        ['Jordan Ellis', 'Finance', 'Payroll Analyst', 'Victor Lee', 'Chicago, IL', 'Active'],
        ['Priya Nair', 'Technology', 'Data Engineer', 'Nolan Brooks', 'Austin, TX', 'Active'],
        ['Marcus Hill', 'Operations', 'Workforce Planner', 'Sarah Kim', 'Atlanta, GA', 'Leave'],
      ],
      headcount: [
        ['People Operations', metrics.totalWorkers > 0 ? 1 : 0, 1, 2, '+1'],
        ['Finance', 1, 1, 2, '+1'],
        ['Technology', 1, 1, 2, '+1'],
        ['Operations', 1, 1, 2, '+1'],
      ],
      payroll: [
        ['Jun 1 - Jun 15', money(842500), money(612880), 2, 'Ready for approval'],
        ['May 16 - May 31', money(835920), money(607410), 0, 'Processed'],
        ['May 1 - May 15', money(828240), money(601775), 1, 'Processed'],
      ],
      benefits: [
        ['Meridian PPO 500', 'Medical', 'Aetna', 184, 'Open Enrollment Ready'],
        ['Dental Plus', 'Dental', 'Delta Dental', 156, 'Active'],
        ['Vision Select', 'Vision', 'VSP', 143, 'Active'],
      ],
      pto: [
        ['Marcus Hill', 'Medical Leave', 'Jun 24 - Jul 12', 86, 'Sarah Kim', 'Approved'],
        ['Maya Chen', 'Vacation', 'Jul 3 - Jul 8', 40, 'Angela Wright', 'Pending'],
        ['Elena Garcia', 'Personal', 'Jul 18', 8, 'Grace Miller', 'Pending'],
      ],
      audit: [
        ['report.exported', 'USR_HR_ADMIN', 'Workforce Roster', 'Today 9:24 AM', 'Allowed'],
        ['role.changed', 'USR_SYSTEM_ADMIN', 'Payroll Admin', 'Yesterday', 'Allowed'],
        ['permission.denied', 'USR_MANAGER', 'Compensation Export', 'Yesterday', 'Blocked'],
      ],
    };

    return baseRows[selectedDomain.key] || baseRows.workforce;
  }, [selectedDomain.key, metrics.totalWorkers]);

  const savedReports = useMemo(() => {
    return [
      ...localSavedReports,
      {
        id: 'RPT-001',
        name: 'Weekly Workforce Roster',
        domain: 'Workforce Roster',
        owner: 'People Operations',
        cadence: 'Weekly',
        lastRun: 'Today',
        status: 'Ready',
      },
      {
        id: 'RPT-002',
        name: 'Payroll Approval Summary',
        domain: 'Payroll Summary',
        owner: 'Finance Operations',
        cadence: 'Biweekly',
        lastRun: 'Jun 15',
        status: 'Restricted',
      },
      {
        id: 'RPT-003',
        name: 'Headcount Plan vs Actual',
        domain: 'Headcount Plan vs Actual',
        owner: 'Workforce Planning',
        cadence: 'Monthly',
        lastRun: 'Jun 12',
        status: 'Ready',
      },
    ];
  }, [localSavedReports]);

  function exportPreviewCsv() {
    const csv = [selectedDomain.fields, ...previewRows]
      .map((row) => row.map((value) => `"${String(value ?? '').replaceAll('"', '""')}"`).join(','))
      .join('\n');

    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${selectedDomain.key}-report-preview.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function createSavedReport(report) {
    setLocalSavedReports((current) => [report, ...current]);
    setSelectedReport(report);
  }

  return (
    <section className="page-stack reports-page">
      <div className="reports-hero">
        <div>
          <p className="eyebrow">HR analytics</p>
          <h2>Reports</h2>
          <p>
            Build operational HR reports, preview governed datasets, save recurring report
            definitions, and export workforce analytics with permission-aware controls.
          </p>

          <div className="hero-actions">
            <button className="primary" type="button" onClick={() => setSavedModalOpen(true)}>Save Report</button>
            <button type="button" onClick={exportPreviewCsv}>Export CSV</button>
            <button type="button">Schedule Delivery</button>
          </div>
        </div>

        <div className="reports-summary-panel">
          <MetricCard label="Report domains" value={number(reportDomains.length)} helper="Governed HR datasets" compact />
          <MetricCard label="Saved reports" value={number(savedReports.length)} helper="Reusable report definitions" compact />
          <MetricCard label="Visible workers" value={number(metrics.totalWorkers)} helper="Current reporting population" compact />
        </div>
      </div>

      <div className="metric-grid">
        <MetricCard label="Workers" value={number(metrics.totalWorkers)} helper="Available roster records" />
        <MetricCard label="Open roles" value={number(metrics.openPositions)} helper="Planning and position demand" />
        <MetricCard label="Payroll gross" value={money(metrics.payrollGross)} helper="Visible payroll run totals" />
        <MetricCard label="Average salary" value={money(metrics.salaryAverage)} helper="Permission-gated comp basis" />
      </div>

      <div className="reports-layout">
        <div className="reports-main-stack">
          <Card title="Report Catalog">
            <div className="report-catalog-grid">
              {reportDomains.map((domain) => (
                <button
                  key={domain.key}
                  className={selectedDomain.key === domain.key ? 'report-domain-card active' : 'report-domain-card'}
                  type="button"
                  onClick={() => setSelectedDomainKey(domain.key)}
                >
                  <div>
                    <strong>{domain.label}</strong>
                    <span>{domain.description}</span>
                  </div>

                  <div className="report-domain-meta">
                    <StatusPill status={domain.status} />
                    <small>{domain.sensitivity}</small>
                  </div>
                </button>
              ))}
            </div>
          </Card>

          <Card title="Query Builder">
            <div className="query-builder">
              <label>
                Report domain
                <select value={selectedDomainKey} onChange={(event) => setSelectedDomainKey(event.target.value)}>
                  {reportDomains.map((domain) => (
                    <option key={domain.key} value={domain.key}>{domain.label}</option>
                  ))}
                </select>
              </label>

              <label>
                Date range
                <select defaultValue="Current month">
                  <option>Current month</option>
                  <option>Current quarter</option>
                  <option>Year to date</option>
                  <option>Trailing 12 months</option>
                </select>
              </label>

              <label>
                Department
                <select defaultValue="All departments">
                  <option>All departments</option>
                  <option>People Operations</option>
                  <option>Finance</option>
                  <option>Technology</option>
                  <option>Operations</option>
                  <option>Sales</option>
                </select>
              </label>

              <label>
                Status
                <select defaultValue="All statuses">
                  <option>All statuses</option>
                  <option>Active</option>
                  <option>Pending</option>
                  <option>Approved</option>
                  <option>Processed</option>
                  <option>Restricted</option>
                </select>
              </label>
            </div>

            <div className="field-chip-row">
              {selectedDomain.fields.map((field) => (
                <span className="field-chip" key={field}>{field}</span>
              ))}
            </div>
          </Card>

          <Card title={`${selectedDomain.label} Preview`}>
            <DataTable
              columns={selectedDomain.fields}
              rows={previewRows}
            />
          </Card>
        </div>

        <div className="side-stack">
          <Card title="Saved Reports">
            <div className="saved-report-list">
              {savedReports.map((report) => (
                <div className="saved-report-item" key={report.id}>
                  <div>
                    <strong>{report.name}</strong>
                    <span>{report.domain} · {report.cadence}</span>
                  </div>

                  <div className="saved-report-actions">
                    <StatusPill status={report.status} />
                    <button type="button" onClick={() => setSelectedReport(report)}>Open</button>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card title="Data Governance">
            <div className="readiness-list">
              <ReadinessItem label="Field permissions" value="Enabled" status="Approved" />
              <ReadinessItem label="Compensation exports" value="Restricted" status="Restricted" />
              <ReadinessItem label="Audit logging" value="Exports tracked" status="Ready" />
              <ReadinessItem label="Data freshness" value="Demo source connected" status="Ready" />
            </div>
          </Card>

          <Card title="Export Readiness">
            <div className="benefit-cost-panel">
              <BenefitCostRow label="Selected domain" value={selectedDomain.label} strong />
              <BenefitCostRow label="Visible fields" value={number(selectedDomain.fields.length)} />
              <BenefitCostRow label="Preview rows" value={number(previewRows.length)} />
              <BenefitCostRow label="Sensitivity" value={selectedDomain.sensitivity} />
            </div>
          </Card>
        </div>
      </div>

      {selectedReport && (
        <ReportDrawer report={selectedReport} onClose={() => setSelectedReport(null)} />
      )}

      {savedModalOpen && (
        <AddSavedReportModal
          domains={reportDomains}
          selectedDomain={selectedDomain}
          onClose={() => setSavedModalOpen(false)}
          onCreateReport={createSavedReport}
        />
      )}
    </section>
  );
}

function ReportDrawer({ report, onClose }) {
  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="worker-drawer report-drawer" onClick={(event) => event.stopPropagation()} aria-label="Report detail">
        <div className="drawer-header">
          <div>
            <p className="eyebrow">Saved report</p>
            <h2>{report.name}</h2>
            <span className="drawer-subtitle">{report.id} · {report.domain}</span>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <div className="drawer-section">
          <h3>Report Details</h3>
          <div className="detail-grid">
            <DetailItem label="Status" value={<StatusPill status={report.status} />} />
            <DetailItem label="Owner" value={report.owner} />
            <DetailItem label="Cadence" value={report.cadence} />
            <DetailItem label="Last Run" value={report.lastRun} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Governance</h3>
          <div className="detail-grid one-column">
            <DetailItem label="Runtime Permissions" value="Checked on each run" />
            <DetailItem label="Export Audit" value="Enabled" />
            <DetailItem label="Sensitive Fields" value={report.status === 'Restricted' ? 'Restricted access required' : 'No restricted fields selected'} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Workflow</h3>
          <div className="mini-timeline">
            <div><span />Report definition saved</div>
            <div><span />Permissions validated</div>
            <div><span />Preview generated</div>
            <div><span />Export audited</div>
          </div>
        </div>

        <div className="drawer-actions">
          <button className="primary" type="button">Run Report</button>
          <button type="button">Export CSV</button>
          <button type="button">Schedule</button>
          <button type="button">Audit History</button>
        </div>
      </aside>
    </div>
  );
}

function AddSavedReportModal({ domains, selectedDomain, onClose, onCreateReport }) {
  function submit(event) {
    event.preventDefault();

    const values = Object.fromEntries(new FormData(event.currentTarget).entries());
    const domain = domains.find((item) => item.key === values.domain) || selectedDomain;

    onCreateReport({
      id: `RPT-${Date.now().toString().slice(-6)}`,
      name: values.name,
      domain: domain.label,
      owner: values.owner,
      cadence: values.cadence,
      lastRun: 'Not run yet',
      status: domain.status,
    });

    onClose();
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section className="modal-card" onClick={(event) => event.stopPropagation()} aria-label="Save report">
        <div className="modal-header">
          <div>
            <p className="eyebrow">HR reporting</p>
            <h2>Save Report</h2>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <form className="worker-form" onSubmit={submit}>
          <label>
            Report name
            <input name="name" required placeholder="Monthly Workforce Summary" />
          </label>

          <label>
            Domain
            <select name="domain" defaultValue={selectedDomain.key}>
              {domains.map((domain) => (
                <option key={domain.key} value={domain.key}>{domain.label}</option>
              ))}
            </select>
          </label>

          <label>
            Owner
            <input name="owner" required placeholder="People Operations" />
          </label>

          <label>
            Cadence
            <select name="cadence" defaultValue="Monthly">
              <option>One-time</option>
              <option>Weekly</option>
              <option>Biweekly</option>
              <option>Monthly</option>
              <option>Quarterly</option>
            </select>
          </label>

          <div className="form-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button className="primary" type="submit">Save Report</button>
          </div>
        </form>
      </section>
    </div>
  );
}

function AdministrationPage({ errors }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [lakeEvents, setLakeEvents] = useState([]);
  const [lakeEventsStatus, setLakeEventsStatus] = useState('Loading data lake events');

  function loadRecentLakeEvents() {
    setLakeEventsStatus('Loading data lake events');

    getHrRecentEvents(20)
      .then((payload) => {
        setLakeEvents(Array.isArray(payload?.events) ? payload.events : []);
        setLakeEventsStatus('Loaded');
      })
      .catch((error) => {
        setLakeEventsStatus(error?.message || 'Could not load recent events');
      });
  }

  useEffect(() => {
    loadRecentLakeEvents();
  }, []);
  const [userSearch, setUserSearch] = useState('');
  const [auditSearch, setAuditSearch] = useState('');
  const [selectedUser, setSelectedUser] = useState(null);
  const [selectedIntegration, setSelectedIntegration] = useState(null);
  const [userModalOpen, setUserModalOpen] = useState(false);
  const [integrationModalOpen, setIntegrationModalOpen] = useState(false);
  const [localUsers, setLocalUsers] = useState([]);
  const [localIntegrations, setLocalIntegrations] = useState([]);

  const errorCount = Object.keys(errors || {}).length;

  const users = useMemo(() => {
    const baseUsers = [
      {
        id: 'USR_HR_ADMIN',
        name: 'HR Admin',
        email: 'hr.admin@meridian.example',
        employee: 'Maya Chen',
        department: 'People Operations',
        roles: ['HR Admin', 'Benefits Admin'],
        status: 'Active',
        lastLogin: 'Today 9:12 AM',
      },
      {
        id: 'USR_PAYROLL',
        name: 'Payroll Admin',
        email: 'payroll.admin@meridian.example',
        employee: 'Jordan Ellis',
        department: 'Finance',
        roles: ['Payroll Admin'],
        status: 'Active',
        lastLogin: 'Today 8:44 AM',
      },
      {
        id: 'USR_MANAGER',
        name: 'Manager Demo',
        email: 'manager@meridian.example',
        employee: 'Angela Wright',
        department: 'Operations',
        roles: ['Manager'],
        status: 'Active',
        lastLogin: 'Yesterday',
      },
      {
        id: 'USR_AUDITOR',
        name: 'Audit Reviewer',
        email: 'audit@meridian.example',
        employee: 'Grace Miller',
        department: 'Compliance',
        roles: ['Auditor'],
        status: 'Suspended',
        lastLogin: 'Jun 12',
      },
    ];

    return [...localUsers, ...baseUsers];
  }, [localUsers]);

  const roles = useMemo(() => {
    return [
      {
        name: 'HR Admin',
        description: 'Full HR operations access across workers, workflows, benefits, reports, and administration.',
        users: users.filter((user) => user.roles.includes('HR Admin')).length,
        permissions: ['workers.manage', 'workflows.approve', 'reports.export', 'security.read'],
        status: 'Enabled',
      },
      {
        name: 'Payroll Admin',
        description: 'Payroll run, adjustment, compensation, and pay-cycle approval access.',
        users: users.filter((user) => user.roles.includes('Payroll Admin')).length,
        permissions: ['payroll.manage', 'compensation.read', 'reports.export'],
        status: 'Enabled',
      },
      {
        name: 'Manager',
        description: 'Manager self-service access for direct reports, PTO approvals, and staffing actions.',
        users: users.filter((user) => user.roles.includes('Manager')).length,
        permissions: ['workers.read', 'pto.approve', 'schedule.read'],
        status: 'Enabled',
      },
      {
        name: 'Auditor',
        description: 'Read-only access to audit events, exports, integration events, and control evidence.',
        users: users.filter((user) => user.roles.includes('Auditor')).length,
        permissions: ['audit.read', 'reports.read', 'security.read'],
        status: 'Restricted',
      },
    ];
  }, [users]);

  const integrations = useMemo(() => {
    const baseIntegrations = [
      {
        id: 'INT-ADP',
        name: 'ADP Workforce Feed',
        type: 'Payroll / HRIS',
        owner: 'People Operations',
        status: 'Connected',
        mode: 'Daily file sync',
        lastSync: 'Today 6:00 AM',
        records: 184,
      },
      {
        id: 'INT-WA',
        name: 'Workday Adaptive Planning',
        type: 'Planning',
        owner: 'Workforce Planning',
        status: 'Connected',
        mode: 'Scenario export',
        lastSync: 'Yesterday',
        records: 12,
      },
      {
        id: 'INT-SNOW',
        name: 'Snowflake Reporting Warehouse',
        type: 'Data Warehouse',
        owner: 'Data Engineering',
        status: 'Stub',
        mode: 'Outbound event feed',
        lastSync: 'Demo only',
        records: 240,
      },
      {
        id: 'INT-IDP',
        name: 'Microsoft Entra ID',
        type: 'Identity Provider',
        owner: 'IT Security',
        status: 'Local Demo',
        mode: 'Header actor model',
        lastSync: 'Not connected',
        records: users.length,
      },
    ];

    return [...localIntegrations, ...baseIntegrations];
  }, [localIntegrations, users.length]);

  const auditEvents = useMemo(() => {
    return [
      {
        id: 'AUD-1001',
        event: 'report.exported',
        actor: 'USR_HR_ADMIN',
        target: 'Workforce Roster',
        module: 'Reports',
        result: 'Allowed',
        timestamp: 'Today 9:24 AM',
      },
      {
        id: 'AUD-1002',
        event: 'user.role_assigned',
        actor: 'USR_HR_ADMIN',
        target: 'Payroll Admin',
        module: 'User Management',
        result: 'Allowed',
        timestamp: 'Today 8:58 AM',
      },
      {
        id: 'AUD-1003',
        event: 'permission.denied',
        actor: 'USR_MANAGER',
        target: 'Compensation Export',
        module: 'Reports',
        result: 'Blocked',
        timestamp: 'Yesterday',
      },
      {
        id: 'AUD-1004',
        event: 'integration.sync.completed',
        actor: 'SYSTEM',
        target: 'ADP Workforce Feed',
        module: 'Integrations',
        result: 'Passed',
        timestamp: 'Today 6:00 AM',
      },
      {
        id: 'AUD-1005',
        event: 'security.setting.updated',
        actor: 'USR_HR_ADMIN',
        target: 'Session timeout',
        module: 'Security',
        result: 'Allowed',
        timestamp: 'Jun 15',
      },
    ];
  }, []);

  const filteredUsers = useMemo(() => {
    const term = userSearch.trim().toLowerCase();
    if (!term) return users;

    return users.filter((user) => [
      user.id,
      user.name,
      user.email,
      user.employee,
      user.department,
      user.roles.join(' '),
      user.status,
    ].join(' ').toLowerCase().includes(term));
  }, [users, userSearch]);

  const filteredAuditEvents = useMemo(() => {
    const term = auditSearch.trim().toLowerCase();
    if (!term) return auditEvents;

    return auditEvents.filter((event) => [
      event.id,
      event.event,
      event.actor,
      event.target,
      event.module,
      event.result,
      event.timestamp,
    ].join(' ').toLowerCase().includes(term));
  }, [auditEvents, auditSearch]);

  function createUser(user) {
    setLocalUsers((current) => [user, ...current]);
    setSelectedUser(user);
  }

  function createIntegration(integration) {
    setLocalIntegrations((current) => [integration, ...current]);
    setSelectedIntegration(integration);
  }

  return (
    <section className="page-stack administration-page">
      <div className="admin-hero">
        <div>
          <p className="eyebrow">System administration</p>
          <h2>Administration</h2>
          <p>
            Manage HR users, roles, security settings, integrations, audit evidence,
            and system readiness for the Meridian HRIS demo workspace.
          </p>

          <div className="hero-actions">
            <button className="primary" type="button" onClick={() => setUserModalOpen(true)}>Add User</button>
            <button type="button" onClick={() => setIntegrationModalOpen(true)}>Add Integration</button>
            <button type="button" onClick={() => setActiveTab('audit')}>Open Audit Log</button>
          </div>
        </div>

        <div className="admin-summary-panel">
          <MetricCard label="Users" value={number(users.length)} helper="Local demo accounts" compact />
          <MetricCard label="Roles" value={number(roles.length)} helper="Permission groups" compact />
          <MetricCard label="Integrations" value={number(integrations.length)} helper="Configured connections" compact />
        </div>
      </div>

      <div className="admin-tabbar">
        {[
          ['overview', 'Overview'],
          ['users', 'Users'],
          ['roles', 'Roles'],
          ['security', 'Security'],
          ['integrations', 'Integrations'],
          ['audit', 'Audit Log'],
        ].map(([key, label]) => (
          <button
            key={key}
            className={activeTab === key ? 'admin-tab active' : 'admin-tab'}
            type="button"
            onClick={() => setActiveTab(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === 'overview' && (
        <>
          <AdminOverview
            users={users}
            roles={roles}
            integrations={integrations}
            auditEvents={auditEvents}
            errorCount={errorCount}
            setActiveTab={setActiveTab}
          />

          <HrDataLakeEventsPanel
            events={lakeEvents}
            status={lakeEventsStatus}
            onRefresh={loadRecentLakeEvents}
          />
        </>
      )}

      {activeTab === 'users' && (
        <UserManagementSection
          users={filteredUsers}
          search={userSearch}
          setSearch={setUserSearch}
          onSelectUser={setSelectedUser}
          onAddUser={() => setUserModalOpen(true)}
        />
      )}

      {activeTab === 'roles' && <RolesSection roles={roles} />}

      {activeTab === 'security' && <SecuritySettingsSection />}

      {activeTab === 'integrations' && (
        <IntegrationsSection
          integrations={integrations}
          onSelectIntegration={setSelectedIntegration}
          onAddIntegration={() => setIntegrationModalOpen(true)}
        />
      )}

      {activeTab === 'audit' && (
        <AuditLogSection
          auditEvents={filteredAuditEvents}
          search={auditSearch}
          setSearch={setAuditSearch}
        />
      )}

      {selectedUser && (
        <AdminUserDrawer user={selectedUser} onClose={() => setSelectedUser(null)} />
      )}

      {selectedIntegration && (
        <IntegrationDrawer integration={selectedIntegration} onClose={() => setSelectedIntegration(null)} />
      )}

      {userModalOpen && (
        <AddAdminUserModal onClose={() => setUserModalOpen(false)} onCreateUser={createUser} />
      )}

      {integrationModalOpen && (
        <AddIntegrationModal
          onClose={() => setIntegrationModalOpen(false)}
          onCreateIntegration={createIntegration}
        />
      )}
    </section>
  );
}

function HrDataLakeEventsPanel({ events, status, onRefresh }) {
  return (
    <Card title="Data Lake Events">
      <div className="lake-events-header">
        <div>
          <p className="muted">
            Recent HR domain events written to the Azure data lake through the HR App Service managed identity.
          </p>
          <span className="status-pill info">{status}</span>
        </div>

        <button type="button" onClick={onRefresh}>Refresh Events</button>
      </div>

      {events.length === 0 ? (
        <div className="empty-state">
          <strong>No recent events returned yet.</strong>
          <span>Interact with Workers, Positions, PTO, Payroll, Benefits, Reports, or Administration to generate events.</span>
        </div>
      ) : (
        <div className="lake-events-list">
          {events.slice(0, 10).map((event, index) => (
            <div className="lake-event-row" key={event.event_id || event.blob_name || index}>
              <div>
                <strong>{event.event_type || 'hr.event'}</strong>
                <span>{event.blob_name || event.aggregate_id || event.event_id}</span>
              </div>

              <div className="lake-event-meta">
                <StatusPill status={event.sensitivity_classification || 'public_internal'} />
                <small>{event.received_at || event.occurred_at || 'recent'}</small>
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}

function AdminOverview({ users, roles, integrations, auditEvents, errorCount, setActiveTab }) {
  return (
    <div className="admin-overview-grid">
      <Card title="Access Control">
        <div className="admin-overview-list">
          <OverviewStat label="Active users" value={users.filter((user) => user.status === 'Active').length} status="Enabled" />
          <OverviewStat label="Suspended users" value={users.filter((user) => user.status === 'Suspended').length} status="Review" />
          <OverviewStat label="Admin roles" value={roles.length} status="Enabled" />
        </div>

        <div className="admin-card-actions">
          <button type="button" onClick={() => setActiveTab('users')}>Manage Users</button>
          <button type="button" onClick={() => setActiveTab('roles')}>Manage Roles</button>
        </div>
      </Card>

      <Card title="System Readiness">
        <div className="readiness-list">
          <ReadinessItem label="Frontend route base" value="/HR/" status="Passed" />
          <ReadinessItem label="API connectivity" value={errorCount ? `${errorCount} fallbacks` : 'Connected'} status={errorCount ? 'Review' : 'Connected'} />
          <ReadinessItem label="Auth mode" value="Header demo actor" status="Local Demo" />
          <ReadinessItem label="Audit evidence" value={`${auditEvents.length} recent events`} status="Enabled" />
        </div>
      </Card>

      <Card title="Integration Health">
        <DataTable
          columns={['Integration', 'Type', 'Last Sync', 'Status']}
          rows={integrations.slice(0, 4).map((integration) => [
            integration.name,
            integration.type,
            integration.lastSync,
            <StatusPill status={integration.status} />,
          ])}
        />
      </Card>

      <Card title="Recent Audit Activity">
        <DataTable
          columns={['Event', 'Actor', 'Target', 'Result']}
          rows={auditEvents.slice(0, 5).map((event) => [
            event.event,
            event.actor,
            event.target,
            <StatusPill status={event.result} />,
          ])}
        />
      </Card>
    </div>
  );
}

function OverviewStat({ label, value, status }) {
  return (
    <div className="overview-stat">
      <div>
        <span>{label}</span>
        <strong>{number(value)}</strong>
      </div>
      <StatusPill status={status} />
    </div>
  );
}

function UserManagementSection({ users, search, setSearch, onSelectUser, onAddUser }) {
  return (
    <Card title="User Management">
      <div className="table-toolbar admin-toolbar">
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search users, emails, roles, departments..."
        />
        <span>{users.length} users</span>
        <button className="primary" type="button" onClick={onAddUser}>Add User</button>
      </div>

      <DataTable
        columns={['User', 'Employee Link', 'Department', 'Roles', 'Last Login', 'Status', 'Actions']}
        rows={users.map((user) => [
          <AdminUserCell user={user} />,
          user.employee,
          user.department,
          user.roles.join(', '),
          user.lastLogin,
          <StatusPill status={user.status} />,
          <button className="text-button" type="button" onClick={() => onSelectUser(user)}>Open</button>,
        ])}
      />
    </Card>
  );
}

function AdminUserCell({ user }) {
  return (
    <div className="worker-cell">
      <div className="avatar">{String(user.name || 'U').slice(0, 1)}</div>
      <div>
        <strong>{user.name}</strong>
        <span>{user.email}</span>
      </div>
    </div>
  );
}

function RolesSection({ roles }) {
  return (
    <div className="admin-role-grid">
      {roles.map((role) => (
        <Card key={role.name} title={role.name}>
          <div className="role-card-body">
            <p>{role.description}</p>

            <div className="role-meta">
              <DetailItem label="Assigned Users" value={number(role.users)} />
              <DetailItem label="Status" value={<StatusPill status={role.status} />} />
            </div>

            <div className="permission-chip-list">
              {role.permissions.map((permission) => (
                <span className="field-chip" key={permission}>{permission}</span>
              ))}
            </div>

            <div className="admin-card-actions">
              <button className="primary" type="button">Edit Role</button>
              <button type="button">Review Permissions</button>
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}

function SecuritySettingsSection() {
  return (
    <div className="security-layout">
      <Card title="Security Settings">
        <div className="security-settings-grid">
          <SecuritySettingToggle label="MFA required" helper="Require multi-factor authentication for admin users." defaultChecked />
          <SecuritySettingToggle label="Session timeout" helper="Expire inactive sessions after 60 minutes." defaultChecked />
          <SecuritySettingToggle label="Export audit logging" helper="Record CSV exports and report runs." defaultChecked />
          <SecuritySettingToggle label="Compensation masking" helper="Hide sensitive compensation values from unauthorized roles." defaultChecked />
          <SecuritySettingToggle label="Integration secret safety" helper="Store references only; never plaintext secrets." defaultChecked />
          <SecuritySettingToggle label="Self-service enabled" helper="Allow employee self-service demo routes." />
        </div>
      </Card>

      <Card title="Policy Values">
        <div className="benefit-cost-panel">
          <BenefitCostRow label="Session timeout" value="60 minutes" strong />
          <BenefitCostRow label="Audit retention" value="7 years" />
          <BenefitCostRow label="Allowed email domain" value="meridian.example" />
          <BenefitCostRow label="Approval re-authentication" value="Required for compensation" />
          <BenefitCostRow label="Data classification" value="PII / Payroll / Audit" />
        </div>
      </Card>
    </div>
  );
}

function SecuritySettingToggle({ label, helper, defaultChecked = false }) {
  return (
    <label className="security-toggle">
      <input type="checkbox" defaultChecked={defaultChecked} />
      <div>
        <strong>{label}</strong>
        <span>{helper}</span>
      </div>
    </label>
  );
}

function IntegrationsSection({ integrations, onSelectIntegration, onAddIntegration }) {
  return (
    <Card title="Integration Management">
      <div className="table-toolbar admin-toolbar">
        <input placeholder="Search integrations..." />
        <span>{integrations.length} integrations</span>
        <button className="primary" type="button" onClick={onAddIntegration}>Add Integration</button>
      </div>

      <DataTable
        columns={['Connection', 'Type', 'Owner', 'Mode', 'Records', 'Last Sync', 'Status', 'Actions']}
        rows={integrations.map((integration) => [
          <IntegrationConnectionCell integration={integration} />,
          integration.type,
          integration.owner,
          integration.mode,
          number(integration.records),
          integration.lastSync,
          <StatusPill status={integration.status} />,
          <button className="text-button" type="button" onClick={() => onSelectIntegration(integration)}>Open</button>,
        ])}
      />
    </Card>
  );
}

function IntegrationConnectionCell({ integration }) {
  return (
    <div className="position-title-cell">
      <strong>{integration.name}</strong>
      <span>{integration.id}</span>
    </div>
  );
}

function AuditLogSection({ auditEvents, search, setSearch }) {
  return (
    <Card title="Audit Log">
      <div className="table-toolbar admin-toolbar">
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search event, actor, target, module, result..."
        />
        <span>{auditEvents.length} events</span>
        <button type="button">Export Audit</button>
      </div>

      <DataTable
        columns={['Event', 'Actor', 'Target', 'Module', 'Timestamp', 'Result']}
        rows={auditEvents.map((event) => [
          <AuditEventCell event={event} />,
          event.actor,
          event.target,
          event.module,
          event.timestamp,
          <StatusPill status={event.result} />,
        ])}
      />
    </Card>
  );
}

function AuditEventCell({ event }) {
  return (
    <div className="position-title-cell">
      <strong>{event.event}</strong>
      <span>{event.id}</span>
    </div>
  );
}

function AdminUserDrawer({ user, onClose }) {
  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="worker-drawer admin-drawer" onClick={(event) => event.stopPropagation()} aria-label="User detail">
        <div className="drawer-header">
          <div className="worker-heading">
            <div className="avatar large">{String(user.name || 'U').slice(0, 1)}</div>
            <div>
              <p className="eyebrow">User account</p>
              <h2>{user.name}</h2>
              <span>{user.email}</span>
            </div>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <div className="drawer-section">
          <h3>Account</h3>
          <div className="detail-grid">
            <DetailItem label="User ID" value={user.id} />
            <DetailItem label="Status" value={<StatusPill status={user.status} />} />
            <DetailItem label="Employee Link" value={user.employee} />
            <DetailItem label="Department" value={user.department} />
            <DetailItem label="Last Login" value={user.lastLogin} />
            <DetailItem label="Roles" value={user.roles.join(', ')} />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Effective Permissions</h3>
          <div className="permission-chip-list">
            {user.roles.flatMap((role) => {
              if (role.includes('Payroll')) return ['payroll.manage', 'compensation.read', 'reports.export'];
              if (role.includes('Auditor')) return ['audit.read', 'reports.read'];
              if (role.includes('Manager')) return ['workers.read', 'pto.approve'];
              return ['workers.manage', 'workflow.admin', 'reports.manage', 'security.read'];
            }).map((permission, index) => (
              <span className="field-chip" key={`${permission}-${index}`}>{permission}</span>
            ))}
          </div>
        </div>

        <div className="drawer-actions">
          <button className="primary" type="button">Edit User</button>
          <button type="button">Reset Access</button>
          <button type="button">Suspend</button>
          <button type="button">Audit History</button>
        </div>
      </aside>
    </div>
  );
}

function IntegrationDrawer({ integration, onClose }) {
  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="worker-drawer admin-drawer" onClick={(event) => event.stopPropagation()} aria-label="Integration detail">
        <div className="drawer-header">
          <div>
            <p className="eyebrow">Integration connection</p>
            <h2>{integration.name}</h2>
            <span className="drawer-subtitle">{integration.id} · {integration.type}</span>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <div className="drawer-section">
          <h3>Connection</h3>
          <div className="detail-grid">
            <DetailItem label="Status" value={<StatusPill status={integration.status} />} />
            <DetailItem label="Owner" value={integration.owner} />
            <DetailItem label="Mode" value={integration.mode} />
            <DetailItem label="Last Sync" value={integration.lastSync} />
            <DetailItem label="Records" value={number(integration.records)} />
            <DetailItem label="Secret Storage" value="Reference only" />
          </div>
        </div>

        <div className="drawer-section">
          <h3>Sync Workflow</h3>
          <div className="mini-timeline">
            <div><span />Connection configured</div>
            <div><span />Credential reference validated</div>
            <div><span />Sync job executed</div>
            <div><span />Audit event recorded</div>
          </div>
        </div>

        <div className="drawer-actions">
          <button className="primary" type="button">Run Sync</button>
          <button type="button">Disable</button>
          <button type="button">View Runs</button>
          <button type="button">Audit Events</button>
        </div>
      </aside>
    </div>
  );
}

function AddAdminUserModal({ onClose, onCreateUser }) {
  function submit(event) {
    event.preventDefault();

    const values = Object.fromEntries(new FormData(event.currentTarget).entries());

    onCreateUser({
      id: `USR-${Date.now().toString().slice(-6)}`,
      name: values.name,
      email: values.email,
      employee: values.employee,
      department: values.department,
      roles: [values.role],
      status: values.status,
      lastLogin: 'Not yet',
    });

    onClose();
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section className="modal-card" onClick={(event) => event.stopPropagation()} aria-label="Add admin user">
        <div className="modal-header">
          <div>
            <p className="eyebrow">User management</p>
            <h2>Add User</h2>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <form className="worker-form" onSubmit={submit}>
          <label>
            Display name
            <input name="name" required placeholder="Taylor Reed" />
          </label>

          <label>
            Email
            <input name="email" required type="email" placeholder="taylor.reed@meridian.example" />
          </label>

          <label>
            Employee link
            <input name="employee" required placeholder="Taylor Reed" />
          </label>

          <label>
            Department
            <input name="department" required placeholder="People Operations" />
          </label>

          <label>
            Role
            <select name="role" defaultValue="Manager">
              <option>HR Admin</option>
              <option>Payroll Admin</option>
              <option>Manager</option>
              <option>Auditor</option>
              <option>Benefits Admin</option>
            </select>
          </label>

          <label>
            Status
            <select name="status" defaultValue="Active">
              <option>Active</option>
              <option>Suspended</option>
              <option>Inactive</option>
            </select>
          </label>

          <div className="form-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button className="primary" type="submit">Create User</button>
          </div>
        </form>
      </section>
    </div>
  );
}

function AddIntegrationModal({ onClose, onCreateIntegration }) {
  function submit(event) {
    event.preventDefault();

    const values = Object.fromEntries(new FormData(event.currentTarget).entries());

    onCreateIntegration({
      id: `INT-${Date.now().toString().slice(-6)}`,
      name: values.name,
      type: values.type,
      owner: values.owner,
      status: values.status,
      mode: values.mode,
      lastSync: 'Not run yet',
      records: Number(values.records || 0),
    });

    onClose();
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section className="modal-card" onClick={(event) => event.stopPropagation()} aria-label="Add integration">
        <div className="modal-header">
          <div>
            <p className="eyebrow">Integration management</p>
            <h2>Add Integration</h2>
          </div>
          <button type="button" onClick={onClose}>Close</button>
        </div>

        <form className="worker-form" onSubmit={submit}>
          <label>
            Integration name
            <input name="name" required placeholder="Benefits Carrier Export" />
          </label>

          <label>
            Type
            <select name="type" defaultValue="Benefits">
              <option>Payroll / HRIS</option>
              <option>Planning</option>
              <option>Benefits</option>
              <option>Data Warehouse</option>
              <option>Identity Provider</option>
              <option>Webhook</option>
            </select>
          </label>

          <label>
            Owner
            <input name="owner" required placeholder="People Operations" />
          </label>

          <label>
            Mode
            <input name="mode" required placeholder="Daily file sync" />
          </label>

          <label>
            Records
            <input name="records" required type="number" min="0" step="1" defaultValue="0" />
          </label>

          <label>
            Status
            <select name="status" defaultValue="Stub">
              <option>Connected</option>
              <option>Stub</option>
              <option>Local Demo</option>
              <option>Disabled</option>
              <option>Review</option>
            </select>
          </label>

          <div className="form-actions">
            <button type="button" onClick={onClose}>Cancel</button>
            <button className="primary" type="submit">Create Integration</button>
          </div>
        </form>
      </section>
    </div>
  );
}


function NotFoundPage({ path, navigate }) {
  return (
    <section className="page-stack">
      <div className="not-found-card">
        <p className="eyebrow">Route not found</p>
        <h2>That HR page does not exist.</h2>
        <p>
          The requested path <strong>{path}</strong> is not part of the Meridian HRIS demo.
          Return to the dashboard or use the HR navigation menu.
        </p>

        <div className="button-row">
          <button className="primary" type="button" onClick={() => navigate('/dashboard')}>Go to Dashboard</button>
          <button type="button" onClick={() => navigate('/workers')}>Open Workers</button>
        </div>
      </div>
    </section>
  );
}


function DetailItem({ label, value }) {
  return (
    <div className="detail-item">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function PageHeader({ eyebrow, title, description, actions = [] }) {
  return (
    <div className="page-header">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h2>{title}</h2>
        <p>{description}</p>
      </div>

      <div className="button-row">
        {actions.map((action, index) => {
          const config = typeof action === 'string' ? { label: action } : action;

          return (
            <button
              key={config.label}
              className={config.primary || index === 0 ? 'primary' : ''}
              type="button"
              onClick={config.onClick}
            >
              {config.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}

function MetricCard({ label, value, helper, compact = false }) {
  return (
    <div className={compact ? 'metric-card compact' : 'metric-card'}>
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{helper}</small>
    </div>
  );
}

function Card({ title, action, children }) {
  return (
    <section className="card">
      {(title || action) && (
        <div className="card-header">
          {title && <h3>{title}</h3>}
          {action && <button type="button">{action}</button>}
        </div>
      )}
      {children}
    </section>
  );
}

function DataTable({ columns, rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((column) => <th key={column}>{column}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={`row-${rowIndex}`}>
              {row.map((cell, cellIndex) => <td key={`cell-${rowIndex}-${cellIndex}`}>{cell}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function WorkerCell({ worker }) {
  return (
    <div className="worker-cell">
      <div className="avatar">{String(worker.name || 'W').slice(0, 1)}</div>
      <div>
        <strong>{worker.name}</strong>
        <span>{worker.email}</span>
      </div>
    </div>
  );
}

function StatusPill({ status }) {
  return <span className={`status-pill ${statusClass(status)}`}>{status}</span>;
}

function ActionItem({ title, meta, status }) {
  return (
    <div className="action-item">
      <div>
        <strong>{title}</strong>
        <span>{meta}</span>
      </div>
      <StatusPill status={status} />
    </div>
  );
}

function AdminPanel({ title, items }) {
  return (
    <Card title={title}>
      <ul className="admin-list">
        {items.map((item) => <li key={item}>{item}</li>)}
      </ul>
    </Card>
  );
}

export default App;
