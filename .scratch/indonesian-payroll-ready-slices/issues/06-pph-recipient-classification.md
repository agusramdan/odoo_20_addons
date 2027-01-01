# Extend PPh 26 coverage and preserve shipped recipient workflows

Status: ready-for-human

Spec: [Indonesian payroll ready slices](../spec.md)

## Scope

Treat the shipped domestic employee, irregular commissioner/supervisor, Bukan Pegawai, activity-participant, pension, former-employee, and monthly non-resident employee workflows as baselines. Extend PPh 26 beyond the monthly employee route to non-resident recipients in the other PMK 168/2023 categories where the rule and required inputs are explicit. Cover non-permanent employee daily, weekly, unit, and job-completion payments, irregular commissioners or supervisors, Bukan Pegawai, activity participants, periodic pension recipients, employees making partial pension-benefit withdrawals, and former employees. Use their existing category-specific payment workflows where present; do not force standalone recipient payments through an employee payslip. Keep tax residency separate from category and payment pattern, never infer it from nationality, and retain employer NPWP/NITKU and snapshot boundaries.

For non-resident individuals, apply the PMK 168/2023 gross-income basis and 20% final PPh 26 rate or a supported treaty rate. Require reviewed treaty-eligibility evidence. Do not apply resident TER or Article 17 methods to a non-resident route. Unsupported or ambiguous classification, basis, or treaty evidence stops calculation with a clear reason. DTP/special facilities, termination severance/compensation, and separate post-termination THR tax are excluded.

If residency changes from non-resident to domestic resident during a tax year, retain prior confirmed PPh 26 snapshots and require tax-role review. Do not automatically carry prior PPh 26 withholding into the employer's PPh 21 final reconciliation; individual-return creditability remains separate.

## Acceptance Criteria

- Recipient classification, residency, payment pattern, and supporting evidence are separately reviewable.
- Shipped domestic recipient workflows, the monthly non-resident employee route, and domestic employee final-period reconciliation remain behaviorally stable.
- Non-resident PPh 26 is available for the other explicitly covered PMK 168/2023 recipient/payment categories, with the gross basis and rate preserved in the result.
- Each route records recipient category, tax residency, payment pattern, supporting evidence, and employer context separately; no method is inferred from a neighboring category.
- Non-resident treaty treatment is available only with reviewed, valid evidence for the applicable period.
- Missing or ambiguous classification or calculation basis blocks the relevant payslip or recipient-payment result without presenting a valid withholding amount.
- Confirmed results retain classification, employer, residency, gross basis, treaty evidence when applicable, and rule inputs in immutable snapshot/audit data.
- A mid-year residency change preserves prior PPh 26 snapshots and blocks automatic cross-status employer reconciliation until a reviewed transition path exists.

## Test Seam

Use public PPh/payroll forms and payslip computation for employee routes, and the existing public recipient-payment workflows for standalone categories. Assert category-specific visible withholding or explicit blocking and snapshot behavior, including access at the employer-profile boundary.

## Comments

- Implemented on `20.0-indonesian-payroll-ready-slices-impl` in commits `91b0c45` and `cc4f4e6`, including the nonmonthly employee and standalone PPh 26 routes, residency transition handling, gross-basis correction, and regression coverage.
- Standalone recipient workflows currently apply the 20% domestic-law rate; treaty rate/evidence inputs are not available on those records. Adding persistent structured inputs would require a stored-column change, which `.agents/skills/odoo-stable-policy/SKILL.md` prohibits on this Odoo 20.0 `FINAL` branch. The user selected development-branch work; see the [separate treaty-input ticket](../../indonesian-payroll-pph26-standalone-treaty/issues/01-standalone-treaty-inputs.md).
- Integration tests could not start because local `postgres:15` is unavailable, and host Python is not installed. `git diff --check` passed.
