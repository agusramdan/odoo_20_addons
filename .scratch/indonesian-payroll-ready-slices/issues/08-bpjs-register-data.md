# Implement bounded BPJS register data

Status: ready-for-agent

Spec: [Indonesian payroll ready slices](../spec.md)

## Scope

Use existing statutory employer mappings and BPJS operations records as the source of truth. Provide the required current/effective BPJS data through those records, adding an effective-dated value only when a verified reporting obligation requires data not already represented. Retain responsible owner, verified due date, status, agency reference, and evidence of manual portal follow-up.

Do not create a parallel master register, vendor API/file connector, portal automation, or inter-agency exchange. Preserve existing contribution-period, reporting-period, snapshot, and reconciliation behavior.

## Acceptance Criteria

- Employer and program mappings remain authoritative and company-scoped.
- Required employer, worker, and relevant family data can be reviewed with its effective period and provenance; fields not required for a verified obligation are not added.
- An operational update retains its owner, due date, state, reference, and manual evidence through its lifecycle.
- Access is limited to the appropriate company/program roles; updates do not rewrite confirmed contribution or reconciliation history.
- No API, file exchange, or automated portal behavior is introduced.

## Test Seam

Exercise existing public BPJS mapping and operations workflows; assert visible current/effective data, update lifecycle, preserved payroll snapshots, and access boundaries.
