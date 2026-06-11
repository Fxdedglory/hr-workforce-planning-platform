Enterprise HRIS Design Spec

Navigation Groups:
- Workforce
- Compensation & Time
- Talent
- Planning & Analytics
- System

Administration replaces System Health.

Preserve existing backend APIs and staffing workflow.
Use Meridian HRIS screenshots as visual reference.

Portfolio Shell and Login Boundary:
- The HRIS app is hosted inside the existing portfolio experience.
- Preserve the portfolio-level ribbon with Home, ERP, HR, Analytics, About Me, and the top-right Sign in button.
- Do not implement the standalone Meridian HRIS login screen from screenshots/login.png.
- Ignore screenshots/login.png for implementation unless a future approved auth plan explicitly says otherwise.
- HRIS-specific auth, RBAC, role management, permissions, password flows, and security administration are out of scope.
- The HRIS profile menu is a visual shell only unless future auth/RBAC work is explicitly planned.
