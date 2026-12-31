# Implement bounded PPh recipient classification

Status: ready-for-agent

Spec: [Indonesian payroll ready slices](../spec.md)

## Scope

Extend the existing PPh 21 capability for the explicitly classified recipient groups and payment patterns in PMK 168/2023: domestic resident permanent and non-permanent workers, non-residents/PPh 26, irregularly compensated commissioners or supervisors, Bukan Pegawai, activity participants, qualifying pension recipients, and former employees. Keep tax residency explicit, never infer it from nationality, and retain existing employer NPWP/NITKU and snapshot boundaries.

Implement withholding only where an explicit method and required inputs exist. Require evidence for treaty-rate treatment. Unsupported or ambiguous methods stop calculation with a clear reason. DTP/special facilities, termination severance/compensation, and separate post-termination THR tax are excluded.

## Acceptance Criteria

- Recipient classification, residency, payment pattern, and supporting evidence are separately reviewable.
- Existing domestic employee routes and final-period reconciliation remain behaviorally stable.
- Each newly supported route uses its own explicit method and recorded inputs; no method is inferred from a neighboring category.
- Non-resident treaty treatment is available only when required evidence is recorded.
- Missing/ambiguous classification or calculation basis blocks the payslip result without presenting a valid withholding amount.
- Confirmed results retain their classification, employer, and rule inputs in the existing immutable snapshot/audit behavior.

## Test Seam

Use public PPh/payroll forms and payslip computation. Assert category-specific visible withholding or explicit blocking and snapshot behavior, including access at the employer-profile boundary.
