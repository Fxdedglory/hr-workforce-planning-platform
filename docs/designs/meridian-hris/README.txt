Meridian HRIS Design Package

Place the provided screenshots into the screenshots folder using these exact names:

dashboard.png
workers.png
departments.png
positions.png
payroll.png
time-attendance.png
benefits.png
pto-absence.png
hiring-terminations.png
training-compliance.png
headcount-planning.png
labor-budget.png
forecast-scenarios.png
plan-vs-actual.png
exports.png
administration.png
login.png
profile-menu.png

Use these files as the visual source of truth for Sprint 4 frontend alignment, with one exception:
login.png is a reference-only Meridian standalone login concept and must not be implemented for this portfolio-hosted HR app.

Portfolio shell and login boundary:
- Preserve the existing portfolio-level navigation/sign-in ribbon outside the HRIS shell.
- The portfolio ribbon owns: Home, ERP, HR, Analytics, About Me, and the top-right Sign in button.
- Do not replace the portfolio-level ribbon or sign-in control with the standalone Meridian HRIS login screen.
- HRIS-specific authentication, RBAC, roles, permissions, and account security flows are out of scope until explicitly planned.
- The HRIS profile menu may be styled from profile-menu.png, but it remains visual-only unless future auth work is approved.
