# Preserve and align standard THR baseline

Status: ready-for-human

Spec: [Indonesian payroll ready slices](../spec.md)

## Scope

Use the existing THR spec and shipped workflow as the baseline for direct PKWTT/PKWT workers, service thresholds and proration, supported monthly/daily/hourly/unit-result wage bases, holiday occurrences, calculation snapshots, payment, and reconciliation. Do not duplicate the existing flow. Change behavior only when a verified current legal source conflicts or an explicit PPh classification requirement changes the optional bridge.

Keep separate company-scoped holiday occurrences, event-specific assignment, no permanent religion field, and the optional PPh bridge. Exclude unit/result short-history cases without a settled legal basis and separate post-termination THR tax treatment.

## Acceptance Criteria

- Existing supported THR eligibility, wage-basis, snapshot, payment, and reconciliation outcomes remain intact.
- Each holiday occurrence continues to have separate assignment, calculation, and payment state, including repeated occurrences in one year.
- THR remains usable without PPh 21 or accounting setup; the optional bridge follows ADR-0015 behavior for supported paths and blocks unsupported tax paths.
- Any behavior changed for a legal conflict cites the verified rule and updates the canonical THR spec alongside implementation.
- Assignment and result access remains company-scoped and purpose-limited without adding permanent religion data.

## Test Seam

Use the existing public THR event/payslip and payroll workflow; assert eligibility, visible wage basis/results, repeated occurrences, payment/reconciliation, optional bridge, and access.

## Comments

- Implemented on `20.0-indonesian-payroll-ready-slices-impl` in commit `57e134a`. Added public regression coverage confirming standard THR remains usable without PPh setup and unsupported nonmonthly non-permanent bridge paths block.
- The configured integration test runner could not start because its local PostgreSQL image is unavailable. `git diff --check` passed.
