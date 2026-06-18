import React, { useEffect, useMemo, useState } from "react";

const HR_USER_ID = "USR_HR_ADMIN";

const pageAliases = {
  workers: ["workers", "worker"],
  headcount: ["headcount", "planning", "scenario"],
  positions: ["positions", "position"],
  pto: ["pto", "leave", "absence"],
  payroll: ["payroll"],
  benefits: ["benefits", "benefit", "enrollment"],
  reports: ["reports", "report"],
  administration: ["administration", "admin", "security", "audit"]
};

function field(name, label, type = "text", defaultValue = "", options = [], required = true) {
  return { name, label, type, defaultValue, options, required };
}

function action(page, label, eventType, table, idPrefix, rowDescription, rowStatus, owner, fields, options = {}) {
  return {
    page,
    label,
    eventType,
    table,
    idPrefix,
    rowDescription,
    rowStatus,
    owner,
    fields,
    idField: options.idField,
    descriptionField: options.descriptionField,
    statusField: options.statusField,
    ownerField: options.ownerField
  };
}

const actions = [
  action("workers", "Add Worker", "hr.worker.created", "workers", "WRK", "Worker record", "Active", "HR Operations", [
    field("workerId", "Worker ID", "text", "WRK-AUTO"),
    field("fullName", "Full Name", "text", "Jordan Rivera"),
    field("email", "Email", "email", "jordan.rivera@meridian.example"),
    field("department", "Department", "select", "Operations", ["Operations", "Finance", "Clinical", "Technology", "HR"]),
    field("jobTitle", "Job Title", "text", "Operations Analyst"),
    field("manager", "Manager", "text", "Maya Chen"),
    field("location", "Location", "select", "West Central US", ["West Central US", "Remote", "Gainesville", "Jacksonville", "Austin"]),
    field("startDate", "Start Date", "date"),
    field("status", "Status", "select", "Active", ["Draft", "Active", "Pending Start"])
  ], { idField: "workerId", descriptionField: "fullName", statusField: "status", ownerField: "department" }),

  action("workers", "Export CSV", "hr.workers.exported", "exports", "EXP", "Worker CSV export", "Exported", "HR Operations", [
    field("exportId", "Export ID", "text", "EXP-AUTO"),
    field("scope", "Export Scope", "select", "Active Workers", ["Active Workers", "All Workers", "New Hires", "Terminations"]),
    field("format", "Format", "select", "CSV", ["CSV", "XLSX"]),
    field("includeSensitiveFields", "Include Sensitive Fields", "select", "No", ["No", "Masked Only", "Yes"]),
    field("requestedBy", "Requested By", "text", HR_USER_ID),
    field("status", "Status", "select", "Exported", ["Prepared", "Exported", "Failed"])
  ], { idField: "exportId", descriptionField: "scope", statusField: "status", ownerField: "requestedBy" }),

  action("headcount", "Save Draft", "hr.headcount_plan.draft_saved", "headcount_plans", "HCP", "Headcount plan draft", "Draft", "Workforce Planning", [
    field("planId", "Plan ID", "text", "HCP-AUTO"),
    field("planName", "Plan Name", "text", "FY2026 Workforce Plan"),
    field("scenario", "Scenario", "select", "Base Case", ["Base Case", "Growth Case", "Cost Control", "Backfill Only"]),
    field("planningPeriod", "Planning Period", "text", "FY2026"),
    field("plannedAdds", "Planned Adds", "number", "12"),
    field("plannedReductions", "Planned Reductions", "number", "2"),
    field("notes", "Notes", "textarea", "Draft saved for leadership review"),
    field("status", "Status", "select", "Draft", ["Draft", "Manager Review", "Submitted"])
  ], { idField: "planId", descriptionField: "planName", statusField: "status", ownerField: "scenario" }),

  action("headcount", "Compare Scenario", "hr.headcount_plan.scenario_compared", "headcount_scenarios", "SCN", "Headcount scenario comparison", "Compared", "Workforce Planning", [
    field("comparisonId", "Comparison ID", "text", "SCN-AUTO"),
    field("baseScenario", "Base Scenario", "select", "Base Case", ["Base Case", "Growth Case", "Cost Control", "Backfill Only"]),
    field("compareScenario", "Compare Scenario", "select", "Growth Case", ["Base Case", "Growth Case", "Cost Control", "Backfill Only"]),
    field("varianceMetric", "Variance Metric", "select", "Headcount", ["Headcount", "Compensation", "Open Positions", "Department Mix"]),
    field("varianceNotes", "Variance Notes", "textarea", "Compare planned adds and compensation impact"),
    field("status", "Status", "select", "Compared", ["Compared", "Needs Review"])
  ], { idField: "comparisonId", descriptionField: "varianceMetric", statusField: "status", ownerField: "compareScenario" }),

  action("headcount", "Submit Plan", "hr.headcount_plan.submitted", "headcount_plans", "HCP", "Submitted headcount plan", "Submitted", "Workforce Planning", [
    field("planId", "Plan ID", "text", "HCP-AUTO"),
    field("planName", "Plan Name", "text", "FY2026 Workforce Plan"),
    field("submittedTo", "Submitted To", "text", "Operations Manager"),
    field("approvalGroup", "Approval Group", "select", "Executive Review", ["Executive Review", "Finance Review", "HR Review"]),
    field("notes", "Submission Notes", "textarea", "Plan submitted for approval"),
    field("status", "Status", "select", "Submitted", ["Submitted", "Approved", "Rejected"])
  ], { idField: "planId", descriptionField: "planName", statusField: "status", ownerField: "submittedTo" }),

  action("positions", "Create Position", "hr.position.created", "positions", "POS", "Position record", "Open", "HR Operations", [
    field("positionId", "Position ID", "text", "POS-AUTO"),
    field("positionTitle", "Position Title", "text", "Workforce Analyst"),
    field("department", "Department", "select", "HR", ["HR", "Finance", "Clinical", "Operations", "Technology"]),
    field("location", "Location", "select", "Remote", ["Remote", "West Central US", "Gainesville", "Jacksonville"]),
    field("employmentType", "Employment Type", "select", "Full-time", ["Full-time", "Part-time", "Contract"]),
    field("budgetedSalary", "Budgeted Salary", "number", "85000"),
    field("status", "Status", "select", "Open", ["Draft", "Open", "On Hold"])
  ], { idField: "positionId", descriptionField: "positionTitle", statusField: "status", ownerField: "department" }),

  action("positions", "Import from Headcount Plan", "hr.position.imported_from_headcount_plan", "positions", "IMP", "Imported position", "Imported", "Workforce Planning", [
    field("importId", "Import ID", "text", "IMP-AUTO"),
    field("planId", "Headcount Plan ID", "text", "HCP-FY2026"),
    field("scenario", "Scenario", "select", "Base Case", ["Base Case", "Growth Case", "Cost Control"]),
    field("positionsToImport", "Positions to Import", "number", "4"),
    field("targetDepartment", "Target Department", "select", "Operations", ["Operations", "Finance", "Clinical", "Technology", "HR"]),
    field("status", "Status", "select", "Imported", ["Imported", "Needs Review", "Failed"])
  ], { idField: "importId", descriptionField: "targetDepartment", statusField: "status", ownerField: "scenario" }),

  action("positions", "Export Position List", "hr.positions.exported", "exports", "EXP", "Position list export", "Exported", "HR Operations", [
    field("exportId", "Export ID", "text", "EXP-AUTO"),
    field("scope", "Scope", "select", "Open Positions", ["Open Positions", "All Positions", "Budgeted Positions", "Filled Positions"]),
    field("format", "Format", "select", "CSV", ["CSV", "XLSX"]),
    field("includeCompensation", "Include Compensation", "select", "Masked", ["No", "Masked", "Yes"]),
    field("status", "Status", "select", "Exported", ["Prepared", "Exported"])
  ], { idField: "exportId", descriptionField: "scope", statusField: "status", ownerField: "format" }),

  action("pto", "Request PTO", "hr.pto.request.created", "pto_requests", "PTO", "PTO request", "Requested", "Employee Self-Service", [
    field("requestId", "Request ID", "text", "PTO-AUTO"),
    field("worker", "Worker", "text", "Jordan Rivera"),
    field("leaveType", "Leave Type", "select", "Vacation", ["Vacation", "Sick", "Personal", "Bereavement", "Jury Duty"]),
    field("startDate", "Start Date", "date"),
    field("endDate", "End Date", "date"),
    field("hours", "Hours", "number", "8"),
    field("reason", "Reason", "textarea", "PTO request"),
    field("status", "Status", "select", "Requested", ["Requested", "Manager Review", "Approved"])
  ], { idField: "requestId", descriptionField: "worker", statusField: "status", ownerField: "leaveType" }),

  action("pto", "Approve Selected", "hr.pto.request.approved", "pto_requests", "PTO", "Approved PTO request", "Approved", "Manager", [
    field("approvalId", "Approval ID", "text", "PTO-APP-AUTO"),
    field("requestId", "Request ID", "text", "PTO-REQUEST"),
    field("worker", "Worker", "text", "Jordan Rivera"),
    field("approver", "Approver", "text", "Maya Chen"),
    field("decision", "Decision", "select", "Approved", ["Approved", "Rejected", "Needs More Info"]),
    field("approvalNotes", "Approval Notes", "textarea", "Approved based on available balance"),
    field("status", "Status", "select", "Approved", ["Approved", "Rejected", "Needs More Info"])
  ], { idField: "approvalId", descriptionField: "worker", statusField: "status", ownerField: "approver" }),

  action("pto", "Export Absence Report", "hr.absence_report.exported", "exports", "EXP", "Absence report export", "Exported", "HR Operations", [
    field("exportId", "Export ID", "text", "EXP-AUTO"),
    field("dateRange", "Date Range", "text", "Current Month"),
    field("leaveTypes", "Leave Types", "select", "All Leave Types", ["All Leave Types", "Vacation", "Sick", "Personal"]),
    field("format", "Format", "select", "CSV", ["CSV", "XLSX", "PDF"]),
    field("status", "Status", "select", "Exported", ["Prepared", "Exported"])
  ], { idField: "exportId", descriptionField: "dateRange", statusField: "status", ownerField: "format" }),

  action("payroll", "New Payroll Run", "hr.payroll.run.created", "payroll_runs", "PAY", "Payroll run", "Draft", "Payroll Manager", [
    field("payrollRunId", "Payroll Run ID", "text", "PAY-AUTO"),
    field("payGroup", "Pay Group", "select", "US Salaried", ["US Salaried", "US Hourly", "Contractors"]),
    field("periodStart", "Period Start", "date"),
    field("periodEnd", "Period End", "date"),
    field("payDate", "Pay Date", "date"),
    field("employeeCount", "Employee Count", "number", "248"),
    field("grossPay", "Gross Pay", "number", "1840000"),
    field("status", "Status", "select", "Draft", ["Draft", "Preview", "Approval", "Processed"])
  ], { idField: "payrollRunId", descriptionField: "payGroup", statusField: "status", ownerField: "employeeCount" }),

  action("payroll", "Preview Payroll", "hr.payroll.previewed", "payroll_runs", "PAY", "Payroll preview", "Preview", "Payroll Manager", [
    field("previewId", "Preview ID", "text", "PAY-PREV-AUTO"),
    field("payrollRunId", "Payroll Run ID", "text", "PAY-RUN"),
    field("varianceThreshold", "Variance Threshold", "number", "5"),
    field("exceptionCount", "Exception Count", "number", "3"),
    field("previewNotes", "Preview Notes", "textarea", "Preview generated for payroll validation"),
    field("status", "Status", "select", "Preview", ["Preview", "Exceptions Found", "Ready for Approval"])
  ], { idField: "previewId", descriptionField: "payrollRunId", statusField: "status", ownerField: "exceptionCount" }),

  action("payroll", "Submit Approval", "hr.payroll.approval_submitted", "payroll_runs", "PAY", "Payroll approval submission", "Approval", "Payroll Manager", [
    field("approvalId", "Approval ID", "text", "PAY-APP-AUTO"),
    field("payrollRunId", "Payroll Run ID", "text", "PAY-RUN"),
    field("submittedTo", "Submitted To", "text", "Finance Controller"),
    field("approvalNotes", "Approval Notes", "textarea", "Payroll submitted for approval"),
    field("status", "Status", "select", "Approval", ["Approval", "Approved", "Rejected"])
  ], { idField: "approvalId", descriptionField: "payrollRunId", statusField: "status", ownerField: "submittedTo" }),

  action("payroll", "Process", "hr.payroll.processed", "payroll_runs", "PAY", "Payroll processed", "Processed", "Payroll Manager", [
    field("processId", "Process ID", "text", "PAY-PROC-AUTO"),
    field("payrollRunId", "Payroll Run ID", "text", "PAY-RUN"),
    field("processDate", "Process Date", "date"),
    field("grossPay", "Gross Pay", "number", "1840000"),
    field("netPay", "Net Pay", "number", "1290000"),
    field("status", "Status", "select", "Processed", ["Processed", "Failed", "Needs Review"])
  ], { idField: "processId", descriptionField: "payrollRunId", statusField: "status", ownerField: "grossPay" }),

  action("benefits", "New Benefit Plan", "hr.benefit.plan.created", "benefit_plans", "BEN", "Benefit plan", "Draft", "Benefits Admin", [
    field("planId", "Plan ID", "text", "BEN-AUTO"),
    field("planName", "Plan Name", "text", "Meridian Health PPO"),
    field("planType", "Plan Type", "select", "Medical", ["Medical", "Dental", "Vision", "Life", "Disability"]),
    field("carrier", "Carrier", "text", "Meridian Benefits"),
    field("effectiveDate", "Effective Date", "date"),
    field("employerContribution", "Employer Contribution %", "number", "75"),
    field("status", "Status", "select", "Draft", ["Draft", "Active", "Retired"])
  ], { idField: "planId", descriptionField: "planName", statusField: "status", ownerField: "planType" }),

  action("benefits", "Open Enrollment", "hr.benefit.enrollment.opened", "benefit_enrollments", "ENR", "Open enrollment event", "Open", "Benefits Admin", [
    field("enrollmentId", "Enrollment ID", "text", "ENR-AUTO"),
    field("enrollmentName", "Enrollment Name", "text", "2026 Open Enrollment"),
    field("startDate", "Start Date", "date"),
    field("endDate", "End Date", "date"),
    field("eligiblePopulation", "Eligible Population", "select", "All Active Employees", ["All Active Employees", "Full-time Only", "US Employees"]),
    field("status", "Status", "select", "Open", ["Scheduled", "Open", "Closed"])
  ], { idField: "enrollmentId", descriptionField: "enrollmentName", statusField: "status", ownerField: "eligiblePopulation" }),

  action("benefits", "Preview Change", "hr.benefit.change.previewed", "benefit_changes", "CHG", "Benefit change preview", "Previewed", "Benefits Admin", [
    field("changeId", "Change ID", "text", "CHG-AUTO"),
    field("planId", "Plan ID", "text", "BEN-PLAN"),
    field("changeType", "Change Type", "select", "Contribution Update", ["Contribution Update", "Carrier Update", "Eligibility Update"]),
    field("effectiveDate", "Effective Date", "date"),
    field("impactSummary", "Impact Summary", "textarea", "Preview benefit plan change impact"),
    field("status", "Status", "select", "Previewed", ["Previewed", "Ready", "Needs Review"])
  ], { idField: "changeId", descriptionField: "changeType", statusField: "status", ownerField: "planId" }),

  action("benefits", "Export Elections", "hr.benefit.elections.exported", "exports", "EXP", "Benefit elections export", "Exported", "Benefits Admin", [
    field("exportId", "Export ID", "text", "EXP-AUTO"),
    field("enrollmentId", "Enrollment ID", "text", "ENR-2026"),
    field("format", "Format", "select", "CSV", ["CSV", "XLSX"]),
    field("includeDependents", "Include Dependents", "select", "Masked", ["No", "Masked", "Yes"]),
    field("status", "Status", "select", "Exported", ["Prepared", "Exported"])
  ], { idField: "exportId", descriptionField: "enrollmentId", statusField: "status", ownerField: "format" }),

  action("reports", "Save Report", "hr.report.saved", "reports", "RPT", "Saved HR report", "Saved", "HR Analytics", [
    field("reportId", "Report ID", "text", "RPT-AUTO"),
    field("reportName", "Report Name", "text", "Workforce Summary"),
    field("subjectArea", "Subject Area", "select", "Workforce", ["Workforce", "Payroll", "Benefits", "PTO", "Headcount"]),
    field("filters", "Filters", "textarea", "Active employees, current period"),
    field("visibility", "Visibility", "select", "Private", ["Private", "Shared", "Executive"]),
    field("status", "Status", "select", "Saved", ["Saved", "Draft"])
  ], { idField: "reportId", descriptionField: "reportName", statusField: "status", ownerField: "subjectArea" }),

  action("reports", "Export CSV", "hr.report.exported", "exports", "EXP", "HR report CSV export", "Exported", "HR Analytics", [
    field("exportId", "Export ID", "text", "EXP-AUTO"),
    field("reportName", "Report Name", "text", "Workforce Summary"),
    field("format", "Format", "select", "CSV", ["CSV", "XLSX"]),
    field("destination", "Destination", "select", "Download", ["Download", "SharePoint", "Data Lake"]),
    field("status", "Status", "select", "Exported", ["Prepared", "Exported"])
  ], { idField: "exportId", descriptionField: "reportName", statusField: "status", ownerField: "destination" }),

  action("reports", "Schedule Delivery", "hr.report.delivery_scheduled", "report_deliveries", "SCH", "Scheduled report delivery", "Scheduled", "HR Analytics", [
    field("scheduleId", "Schedule ID", "text", "SCH-AUTO"),
    field("reportName", "Report Name", "text", "Workforce Summary"),
    field("frequency", "Frequency", "select", "Weekly", ["Daily", "Weekly", "Monthly"]),
    field("recipients", "Recipients", "text", "hr.leaders@meridian.example"),
    field("deliveryTime", "Delivery Time", "text", "08:00"),
    field("status", "Status", "select", "Scheduled", ["Scheduled", "Paused"])
  ], { idField: "scheduleId", descriptionField: "reportName", statusField: "status", ownerField: "frequency" }),

  action("administration", "Add User", "hr.admin.user.created", "admin_users", "USR", "HR user account", "Created", "System Administrator", [
    field("userId", "User ID", "text", "USR-AUTO"),
    field("fullName", "Full Name", "text", "HR Analyst"),
    field("email", "Email", "email", "hr.analyst@meridian.example"),
    field("role", "Role", "select", "HR Analyst", ["HR Admin", "HR Analyst", "Payroll Manager", "Benefits Admin", "Manager"]),
    field("department", "Department", "select", "HR", ["HR", "Payroll", "Benefits", "Finance"]),
    field("status", "Status", "select", "Created", ["Created", "Active", "Disabled"])
  ], { idField: "userId", descriptionField: "fullName", statusField: "status", ownerField: "role" }),

  action("administration", "Add Integration", "hr.admin.integration.created", "admin_integrations", "INT", "HR integration", "Created", "System Administrator", [
    field("integrationId", "Integration ID", "text", "INT-AUTO"),
    field("systemName", "System Name", "select", "Azure Data Lake", ["Azure Data Lake", "Snowflake", "Power BI", "ADP", "Workday"]),
    field("integrationType", "Integration Type", "select", "Event Stream", ["Event Stream", "API", "File Export", "Analytics Feed"]),
    field("endpoint", "Endpoint/Target", "text", "raw/apps/hr/events"),
    field("owner", "Owner", "text", "Data Engineering"),
    field("status", "Status", "select", "Created", ["Created", "Testing", "Active"])
  ], { idField: "integrationId", descriptionField: "systemName", statusField: "status", ownerField: "owner" }),

  action("administration", "Open Audit Log", "hr.admin.audit_log.opened", "audit_log", "AUD", "Audit log view", "Opened", "System Administrator", [
    field("auditViewId", "Audit View ID", "text", "AUD-AUTO"),
    field("scope", "Scope", "select", "All HR Events", ["All HR Events", "Workers", "Payroll", "Benefits", "Administration"]),
    field("dateRange", "Date Range", "text", "Last 30 Days"),
    field("filter", "Filter", "textarea", "event_type starts with hr."),
    field("status", "Status", "select", "Opened", ["Opened", "Exported"])
  ], { idField: "auditViewId", descriptionField: "scope", statusField: "status", ownerField: "dateRange" })
];

function normalizeLabel(value) {
  return String(value || "").replace(/\s+/g, " ").trim();
}

function currentPageKey() {
  const path = window.location.pathname.toLowerCase();
  const title = document.title.toLowerCase();
  const bodyText = document.body?.innerText?.slice(0, 5000).toLowerCase() || "";
  const haystack = `${path} ${title} ${bodyText}`;

  for (const [page, aliases] of Object.entries(pageAliases)) {
    if (aliases.some((alias) => haystack.includes(alias))) {
      return page;
    }
  }

  return "unknown";
}

function resolveAction(label) {
  const normalized = normalizeLabel(label);
  const page = currentPageKey();

  const pageMatch = actions.find((candidate) => candidate.page === page && candidate.label === normalized);

  if (pageMatch) {
    return pageMatch;
  }

  const globalMatches = actions.filter((candidate) => candidate.label === normalized);

  if (globalMatches.length === 1) {
    return globalMatches[0];
  }

  return null;
}

function makeId(prefix) {
  return `${prefix}-${Date.now().toString().slice(-6)}-${Math.random().toString(16).slice(2, 6)}`.toUpperCase();
}

function today() {
  return new Date().toISOString().slice(0, 10);
}

function initialValues(actionDef) {
  return Object.fromEntries(
    actionDef.fields.map((item) => [
      item.name,
      item.type === "date" && !item.defaultValue ? today() : item.defaultValue
    ])
  );
}

function primaryId(values, actionDef) {
  const raw = actionDef.idField ? values[actionDef.idField] : "";

  if (raw && !String(raw).includes("AUTO")) {
    return String(raw).trim();
  }

  return makeId(actionDef.idPrefix);
}

function createRow(values, actionDef) {
  return {
    id: primaryId(values, actionDef),
    description: values[actionDef.descriptionField] || actionDef.rowDescription,
    status: values[actionDef.statusField] || actionDef.rowStatus,
    owner: values[actionDef.ownerField] || actionDef.owner,
    table: actionDef.table,
    action: actionDef.label,
    eventType: actionDef.eventType,
    createdAt: new Date().toISOString(),
    formData: values
  };
}

async function postHrEvent(eventType, actionDef, row, values) {
  const response = await fetch("/HR/api/hr/events", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-User-Id": HR_USER_ID,
      "X-Correlation-Id": globalThis.crypto?.randomUUID?.() || `${Date.now()}`
    },
    body: JSON.stringify({
      eventType,
      aggregateType: actionDef.table,
      aggregateId: row.id,
      actorUserId: HR_USER_ID,
      sensitivityClassification: "public_internal",
      payload: {
        module: "HR",
        page: actionDef.page,
        table: actionDef.table,
        action: actionDef.label,
        row,
        formData: values,
        schemaVersion: "hr-forms-v1",
        emittedAt: new Date().toISOString()
      }
    })
  });

  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(payload?.error || `${response.status} ${response.statusText}`);
  }

  return payload;
}

function ModalField({ fieldDef, value, onChange }) {
  const fieldId = `hr-action-${fieldDef.name}`;

  if (fieldDef.type === "textarea") {
    return (
      <label className="hr-action-field" htmlFor={fieldId}>
        <span>{fieldDef.label}</span>
        <textarea
          id={fieldId}
          required={fieldDef.required}
          value={value}
          onChange={(event) => onChange(fieldDef.name, event.target.value)}
        />
      </label>
    );
  }

  if (fieldDef.type === "select") {
    return (
      <label className="hr-action-field" htmlFor={fieldId}>
        <span>{fieldDef.label}</span>
        <select
          id={fieldId}
          required={fieldDef.required}
          value={value}
          onChange={(event) => onChange(fieldDef.name, event.target.value)}
        >
          {fieldDef.options.map((option) => (
            <option key={option} value={option}>{option}</option>
          ))}
        </select>
      </label>
    );
  }

  return (
    <label className="hr-action-field" htmlFor={fieldId}>
      <span>{fieldDef.label}</span>
      <input
        id={fieldId}
        type={fieldDef.type || "text"}
        required={fieldDef.required}
        value={value}
        onChange={(event) => onChange(fieldDef.name, event.target.value)}
      />
    </label>
  );
}

function HrActionModal({ actionDef, onClose, onSubmit }) {
  const [values, setValues] = useState(() => initialValues(actionDef));

  function updateValue(name, value) {
    setValues((current) => ({
      ...current,
      [name]: value
    }));
  }

  function submit(event) {
    event.preventDefault();
    onSubmit(values);
  }

  return (
    <div className="hr-action-modal-backdrop" role="presentation">
      <section className="hr-action-modal-card" role="dialog" aria-modal="true" aria-label={actionDef.label}>
        <div className="hr-action-modal-header">
          <div>
            <p className="hr-action-eyebrow">Meridian HRIS · {actionDef.page}</p>
            <h2>{actionDef.label}</h2>
            <span>Edit the HR data before submitting the worklist row and data lake event.</span>
          </div>

          <button className="hr-action-ghost-button" type="button" onClick={onClose}>Close</button>
        </div>

        <form onSubmit={submit}>
          <div className="hr-action-modal-grid">
            {actionDef.fields.map((fieldDef) => (
              <ModalField
                key={fieldDef.name}
                fieldDef={fieldDef}
                value={values[fieldDef.name] || ""}
                onChange={updateValue}
              />
            ))}
          </div>

          <div className="hr-action-modal-actions">
            <button className="hr-action-ghost-button" type="button" onClick={onClose}>Cancel</button>
            <button type="submit">Submit {actionDef.label}</button>
          </div>
        </form>
      </section>
    </div>
  );
}

export default function HrActionFormController() {
  const [activeAction, setActiveAction] = useState(null);
  const [lastSubmission, setLastSubmission] = useState(null);
  const [eventStatus, setEventStatus] = useState("");

  useEffect(() => {
    function onClick(event) {
      const target = event.target.closest("button, a");

      if (!target) return;
      if (target.closest(".hr-action-modal-card")) return;

      const label = normalizeLabel(target.innerText || target.textContent || target.getAttribute("aria-label"));
      const actionDef = resolveAction(label);

      if (!actionDef) return;

      event.preventDefault();
      event.stopPropagation();

      setEventStatus("");
      setActiveAction(actionDef);
    }

    document.addEventListener("click", onClick, true);

    return () => {
      document.removeEventListener("click", onClick, true);
    };
  }, []);

  async function submitAction(values) {
    if (!activeAction) return;

    const row = createRow(values, activeAction);

    setLastSubmission({
      action: activeAction.label,
      row,
      table: activeAction.table,
      page: activeAction.page
    });

    setActiveAction(null);
    setEventStatus("Writing HR data lake events...");

    try {
      await postHrEvent(activeAction.eventType, activeAction, row, values);
      await postHrEvent("hr.table.row.created", activeAction, row, values);

      window.dispatchEvent(new CustomEvent("hr:action-submitted", {
        detail: {
          action: activeAction,
          row,
          formData: values
        }
      }));

      setEventStatus("Submitted and written to HR data lake events.");
    } catch (error) {
      console.warn("HR action event write failed", error);
      setEventStatus(`Saved in UI. Event write failed: ${error.message}`);
    }
  }

  return (
    <>
      {lastSubmission && (
        <div className="hr-action-toast">
          <strong>{lastSubmission.action} submitted</strong>
          <span>
            {lastSubmission.row.id} was prepared for {lastSubmission.table}. {eventStatus}
          </span>
        </div>
      )}

      {activeAction && (
        <HrActionModal
          actionDef={activeAction}
          onClose={() => setActiveAction(null)}
          onSubmit={submitAction}
        />
      )}
    </>
  );
}
