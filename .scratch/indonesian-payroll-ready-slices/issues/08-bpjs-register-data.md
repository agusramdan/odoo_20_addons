# Implement bounded BPJS register data

Status: ready-for-human

Spec: [Indonesian payroll ready slices](../spec.md)

## Scope

Use existing statutory employer mappings and BPJS operations records as the source of truth. Before adding a new field, produce a program-specific matrix naming the data item, official source and reporting obligation, effective period, provenance, responsible update, access scope, and retention need. Provide required current/effective data through existing records, adding an effective-dated value only when the matrix shows a verified obligation not already represented. Keep family data limited to the relevant BPJS program and obligation. Retain responsible owner, verified due date, status, agency reference, and evidence of manual portal follow-up.

Do not create a parallel master register, vendor API/file connector, portal automation, or inter-agency exchange. Preserve existing contribution-period, reporting-period, snapshot, and reconciliation behavior.

## Acceptance Criteria

- Employer and program mappings remain authoritative and company-scoped.
- Every new employer, worker, or family field maps to a specific BPJS program and cited official obligation, and the matrix records its effective period, provenance, responsible update, access scope, and retention need.
- Required employer, worker, and program-specific family data can be reviewed with its effective period and provenance; fields not required for a verified obligation are not added.
- An operational update retains its owner, due date, state, reference, and manual evidence through its lifecycle.
- Access is limited to the appropriate company/program roles; updates do not rewrite confirmed contribution or reconciliation history.
- No API, file exchange, or automated portal behavior is introduced.

## Test Seam

Exercise existing public BPJS mapping and operations workflows; assert visible current/effective data, update lifecycle, preserved payroll snapshots, and access boundaries.

## Comments

- Implemented on `20.0-indonesian-payroll-ready-slices-impl` in commits `452c17c` and `227b5c9`. Added an official-source data matrix and optional KPJ evidence on the dated participant-registration operation; no durable worker or family field was added.
- The BPJS regression test could not run because the local Odoo test image is unavailable. `git diff --check` passed.
