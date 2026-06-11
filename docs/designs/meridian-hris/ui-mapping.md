UI Mapping

Dashboard -> Existing Dashboard
Workers -> Existing Workers
Departments -> Existing Departments
Positions -> Existing Positions + Staffing Workflow
Payroll -> Payroll Module
Time & Attendance -> Time Module
Benefits -> Benefits Module
PTO / Absence -> PTO Module
Hiring & Terminations -> Talent Module
Training / Compliance -> Compliance Module
Headcount Planning -> Planning Module
Labor Budget -> Budget Module
Forecast Scenarios -> Forecast Module
Plan vs Actual -> Variance Module
Exports -> Export Center
Administration -> Readiness, Simulator Controls, Audit Log, Integrations

Portfolio and auth mapping:
- Portfolio ribbon -> Existing portfolio-level shell only; preserve Home, ERP, HR, Analytics, About Me, and top-right Sign in.
- login.png -> Reference-only; do not implement as an HRIS route, modal, or replacement for portfolio sign-in.
- profile-menu.png -> Visual-only HRIS shell menu; do not add profile, account, auth, RBAC, or session behavior.
- Administration security/user-management concepts -> Out of scope until an approved auth/RBAC plan exists.
