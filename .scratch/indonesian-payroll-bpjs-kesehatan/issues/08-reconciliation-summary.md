# 08. BPJS reconciliation summary

Status: resolved
Type: task
Blocked by: 07

## Goal

Provide a company and reporting-month summary that payroll users can compare with BPJS billing.

## Scope

- Summarize confirmed employee, employer, and additional-family shares, signed adjustments, reversals, total due or credit, and original contribution months.
- Default a regular contribution's reporting month to its payslip month. Let payroll users select a reporting month for refunds and backdated replacements while retaining the original contribution month.
- Interpret payroll deduction and employer-cost signs as amounts due; reverse credit-note effects rather than summing copied refund lines as new charges.
- Respect the user's allowed companies and accessible payslips. Clearly label totals based on a partial employee scope.
- Keep BPJS contribution and reporting months distinct from the PPh 21 tax period consumed by the implemented tax integration in `l10n_id_payroll`.

## Acceptance checks

- A Rp80,000 employee deduction and Rp320,000 employer share produce Rp400,000 due, not Rp240,000.
- The adjustment example in issue 07 reports Rp405,000 due and identifies the original contribution month.
- A February contribution refunded in a selected March reporting month appears as a March reversal referring to February.
- Draft or canceled activity is not reported as a confirmed amount; a credit note has the opposite effect of the original contribution.
- Payroll Officers see only permitted employee data, Payroll Managers see their allowed company scope, and partial totals are labeled.
- A net overpayment is visible as a credit; the report does not trigger BPJS payment, offset, or refund processing.

## Tests

Use the public payroll and report workflow with multiple employees and companies. Verify signs, period grouping, refunds, credits, access rules, and partial totals; do not rely on the existing contribution-register report's raw signed sum.

Reference: [full specification](../spec.md).

## Answer

- Fast-forward merged commit `9a511642293402b017fd29229f661bec20bb886c` into `20.0-bpjs-kesehatan-integration-03d3ncrq`.
- Added a company/month reconciliation report that normalizes employee, employer, and additional-family amounts as due, includes signed adjustments and reversals, separates reporting month from original contribution month, and shows net due or credit. It respects company and payslip access, labels partial employee scope, and does not initiate BPJS payment, offset, or refund processing.
- Implementer-reported native merged-base Odoo suite: 56 tests, exit 0, zero failures or errors. The test log was removed, so this result could not be independently re-opened.
