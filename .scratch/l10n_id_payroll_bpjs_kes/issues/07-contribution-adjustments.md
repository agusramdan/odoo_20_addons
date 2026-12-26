# 07. Contribution adjustments

Status: resolved
Type: task
Blocked by: 06

## Goal

Allow authorized payroll users to correct BPJS Kesehatan employee, employer, and additional-family amounts on a later regular payslip.

## Scope

- Accept signed adjustments independently for each share. A positive amount increases the contribution due; a negative amount decreases it.
- Require a reason and the original contribution month. Permit references to periods whose original payroll was outside Odoo.
- Require written authorization covering a positive additional-family deduction adjustment.
- Retain stable BPJS identification, employee/company context, and relevant periods for each adjustment, including any later reversal.
- Represent a negative net contribution as a credit. BPJS offset/refund processing and cases without an available regular payslip remain manual.

## Acceptance checks

- A regular Rp80,000 employee share and Rp320,000 employer share, with a +Rp10,000 employee adjustment and a -Rp5,000 employer adjustment, result in Rp405,000 due.
- An adjustment can reference a prior month even when no original payslip exists in Odoo; its reason and month remain visible.
- A positive additional-family adjustment without the required recorded authorization is blocked.
- A negative result is represented as a credit rather than silently discarded, and no BPJS payment or refund is made automatically.
- A full refund reverses the original signed adjustment amounts even after settings change, while the duplicate and reversal safeguards from issue 06 continue to apply.
- Users can enter adjustments only for payslips they are allowed to access.

## Tests

Use the public Odoo payslip workflow. Cover positive and negative adjustments for each share, authorization, missing reasons or periods, legacy months, credits, reversals, and access boundaries.

The company-wide reconciliation view is delivered by [issue 08](08-reconciliation-summary.md).

Reference: [full specification](../spec.md).

## Answer

- Fast-forward merged commit `dd07db344aad395416ebe704022cfef39c9795b0` into `20.0-bpjs-kesehatan-integration-03d3ncrq`.
- Added signed adjustments for employee, employer, and additional-family shares on a later regular BPJS payslip. Each adjustment stores its original contribution month and reason and carries employee/company context. Positive additional-family adjustments require recorded written authorization for that original period; prior months can be referenced even when the original payroll was outside Odoo.
- Added separate reusable salary rules, checks for required rules and payslip access, and a visible net BPJS amount/credit indicator. Full refunds copy the original signed adjustments, periods, reasons, and authorization context; payment and offset processing remain manual.
- Native Odoo/PostgreSQL run: exit 0, 47 post-tests, zero failures or errors. Retained log: `/tmp/bpjs07_adjustments_full_final2_03d3ncrq.log`.
