# BPJS Ketenagakerjaan implementation plan

Status: ready-for-agent

This plan orders the nine implementation tickets and records the current code boundary so the work completes verified gaps instead of recreating capabilities already in the repository.

## Technical home and existing implementation

BPJS Ketenagakerjaan is a business workflow in the shared **l10n_id_payroll** addon. Do not create **l10n_id_payroll_bpjs_ket** or any other separately installable Ketenagakerjaan addon. **l10n_id_payroll_account** remains the optional addon for localized accounting integration. Company setup can select workflows independently even though non-accounting features share the core addon; see ADR 0010 and ADR 0011.

The current core already contains Ketenagakerjaan configuration, participation, JKN evidence, wage reviews, contribution calculation, snapshots, adjustments, refunds/replacements, operations, bill reconciliation, reports, and PPh 21 mapping. Relevant code and public workflow tests include:

- Models under ../../l10n_id_payroll/models/: l10n_id_bpjs_ket_*, bpjs_ket_*, pph21_bpjs_ket_*, and l10n_id_payroll_pph21_bpjs_ket_mapping.py.
- Tests under ../../l10n_id_payroll/tests/: test_bpjs_ket_configuration.py, test_bpjs_ket_employee_enrollment_wage_review.py, test_bpjs_ket_standard_contribution.py, test_bpjs_ket_month_reviews_and_snapshots.py, test_bpjs_ket_contribution_adjustments.py, test_bpjs_ket_refunds_and_replacements.py, test_bpjs_ket_operations.py, test_bpjs_ket_bill_reconciliation.py, test_bpjs_ket_reconciliation.py, and test_bpjs_ket_group_report.py.
- Shared salary configuration and fixed-allowance entitlements are owned by the [salary configuration spec](../indonesian-payroll-salary-configuration/spec.md).
- PPh 21 classification and tax-period calculations are owned by the [PPh 21 spec](../indonesian-payroll-pph21/spec.md). The existing core bridge consumes Ketenagakerjaan result metadata; do not move tax calculation into this feature.
- THR calculations are owned by the [THR spec](../Indonesian-payroll-thr/spec.md).
- BPJS Kesehatan is another independently configurable business workflow in the shared core. Keep Ketenagakerjaan's JKN PPU evidence separate and do not infer it from Kesehatan records, as recorded in [ADR 0012](../../docs/adr/0012-store-independent-jkn-evidence-for-bpjs-ketenagakerjaan.md).
- Ketenagakerjaan-specific accounting mappings, postings, and reversals are outside this plan; the optional accounting addon stays separate.

The source inventory establishes that implementations and tests exist, not that every acceptance criterion is satisfied. The first implementation action is to compare each ticket against current public workflows and tests. Change code only for a concrete, documented gap; keep the matching tests beside the behavior. Do not mark a ticket complete solely because a model or test file exists.

## Ticket order and gates

| Order | Ticket | Execution gate |
| --- | --- | --- |
| 1 | [01 Employer setup and statutory parameters](./issues/01-employer-setup-and-statutory-parameters.md) | Verify company scope, effective dates, parameter audit, historical gaps, and access through public setup workflows. No dependency. |
| 2 | [02 Employee enrollment and wage review](./issues/02-employee-enrollment-and-wage-review.md) | Verify participation periods, independent same-employer JKN evidence, wage reviews, fixed allowances, and daily/hourly reviewed wage. Requires 01. |
| 3 | [03 Standard program contributions](./issues/03-standard-program-contributions.md) | Verify separate employee/employer results, bases, caps, rounding, duplicate prevention, and public payslip behavior. Requires 01 and 02. |
| 4 | [04 JKP eligibility and adjusted rates](./issues/04-jkp-eligibility-and-adjusted-rates.md) | Verify eligibility inputs, employer-size program requirements, JKP-adjusted JKK/JKM rates, and no JKP payable result. Requires 02 and 03. |
| 5 | [05 Mid-month reviews and historical snapshots](./issues/05-mid-month-reviews-and-snapshots.md) | Verify conflict review, full-month selection without proration, audit evidence, and immutable finalized snapshots. Requires 03 and 04. |
| 6 | [06 Contribution adjustments](./issues/06-contribution-adjustments.md) | Verify signed, reasoned adjustments against an earlier contribution on a regular later payslip. Requires 05. |
| 7 | [07 Refunds and replacements](./issues/07-refunds-and-replacements.md) | Verify exact reversals, one-time refund, cancellation safeguards, and replacement lifecycle. Requires 05 and 06. |
| 8 | [08 Reconciliation](./issues/08-reconciliation.md) | Verify company/reporting-month totals, transaction provenance, adjustments/reversals, partial visibility, and exclusion of drafts/cancellations. Requires 06 and 07. |
| 9 | [09 Documentation and release verification](./issues/09-documentation-and-release-verification.md) | Document verified behavior and run the release verification matrix after tickets 01–08. |

Do not start a dependent ticket until its listed prerequisites are reviewed and the public workflow is stable. If the audit finds that an acceptance criterion is already covered, retain its test evidence and narrow the code change rather than rebuilding it.

## Verification matrix

- Use the agreed public Odoo 20 workflow with synthetic records through ORM and form interactions in an isolated database.
- Verify the capability on **l10n_id_payroll** without **l10n_id_payroll_account**. Do not require BPJS Kesehatan setup or participation data; JKP must use Ketenagakerjaan-owned same-employer JKN evidence.
- Cover setup and access, enrollment and wage review, all standard and JKP-adjusted rates, effective-date conflicts, snapshots, adjustments, exact refunds, replacements, reconciliation, company visibility, and concurrent duplicate confirmation.
- Confirm PPh 21 consumes the existing Ketenagakerjaan result bridge at the PPh feature boundary; do not duplicate PPh calculations in this plan.
- Run focused tests for each ticket's confirmed gaps and the relevant regression tests before release. This documentation update did not run runtime tests.

## Scope notes

- This plan covers private-sector PPU employees, monthly JHT/JKK/JKM/JP contributions, JKP eligibility/rate effects, payroll corrections, and internal reconciliation as defined by the spec.
- External e-SIPP/e-Dabu registration or submission, bill import, bank payment, BPJS-side refund processing, automatic cross-employer wage aggregation, and Ketenagakerjaan accounting entries remain out of scope.
- Government employees, BPU, construction workers, migrant workers, non-IDR companies, non-calendar periods, inferred daily/hourly wage conversion, and unseeded historical parameter generation remain out of scope.
- Government regulations remain the authority for statutory behavior; retain the regulatory references and effective dates in spec.md.
