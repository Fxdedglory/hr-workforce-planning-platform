# Project OS

## Purpose

Project OS defines how implementation work should start, how decisions should be made, and how the Meridian HRIS product intent stays ahead of repository convenience.

The existing repository is the current implementation. It is not the product definition.

## Product-First Priority

Use this priority order for all planning and implementation:

1. Approved Functional Specifications
2. Approved Figma / Meridian Screenshots
3. Approved Workflow Specifications
4. Approved Data Model Specifications
5. Existing Repository Implementation

When the repository conflicts with the product sources, plan toward the product sources. Do not downgrade product behavior to match current missing endpoints, missing tables, or tactical UI shortcuts.

## Sprint Entry Gate

No development sprint should begin until these are clear:

1. Product alignment
2. Screenshot/button inventory
3. Workflow inventory
4. Data model inventory
5. Gap analysis
6. Explicit implementation scope

The output of this gate should identify:

- Intended product behavior
- Required workflow
- Required tables
- Required API contracts
- Validation rules
- Audit events
- Notification triggers
- Current implementation status
- Implementation gap

## Button And Form Rules

- Screenshot-visible primary actions stay visible unless explicitly approved for removal.
- Visible primary actions must open a modal/form, navigate, export, or execute a real guarded action.
- Missing backend support is a gap, not a reason to hide the action.
- Missing persistence means the modal can open, but Save must be disabled with the exact missing workflow/table reason.
- Safe persistence must be workflow-specific, validated, tested, and audited.
- Do not create generic CRUD as a shortcut.
- Do not write fake data into unrelated tables.

## Implementation Matrix

Use `docs/architecture/meridian_implementation_matrix.md` as the planning baseline for Meridian HRIS scope. Update it whenever a workflow, form, report, table, API, audit event, notification, or approval chain moves from missing or modal-only to implemented.

