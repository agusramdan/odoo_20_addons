# BPJS Ketenagakerjaan bill reconciliation

Install `l10n_id_payroll_bpjs_ket_reconciliation` with the Community
`l10n_id_payroll_bpjs_ket` addon. Assign the **BPJS Ketenagakerjaan Bill
Reconciliation** group to finance staff or BPJS administrators who need this
workflow. The role can read aggregate contribution results and cannot read
employee payslips. Company record rules restrict reconciliations to companies
assigned to the user.

1. Confirm the agency bill's NPP, division, and contribution month. Provide
   evidence for the reporting unit and for why the finalized payroll source
   population is included in that unit.
2. Enter the bill reference, issue date, and amount. On save, Odoo captures
   finalized BPJS Ketenagakerjaan components for the company and contribution
   month. Draft, cancelled, and refund payslips are excluded from the ordinary
   component total. Adjustments and reversals for the original contribution
   month are itemized separately. Refunds reverse the original finalized
   component snapshot.
3. Review the source detail and variance. A nonzero variance needs a reason
   and a status. A resolved variance also needs evidence of its resolution.
   Source payroll results and captured source detail cannot be edited here.
4. After payment occurs outside Odoo, enter its date, channel, reference, and
   receipt, then choose **Record Manual Payment**. The payment record becomes
   immutable after it is marked paid. Odoo does not transfer funds or connect
   to the BPJS portal.
5. Review **Audit History** for the operator, timestamp, bill, variance,
   resolution, and payment evidence as it was recorded.

The source payroll addon stores finalized contributions by Odoo company and
month. It does not store NPP or division on payroll results. This addon
therefore requires the operator to verify and explain how the selected
company/month source population belongs to the entered NPP/division. It does
not infer or redistribute payroll amounts across reporting units. Use one
Odoo company for each independently reconciled source population until the
payroll source model carries a verified employee reporting-unit assignment.
The database permits only one reconciliation per company and contribution
month so the same company-level source results cannot be attributed to two
units. A company with more than one independently reported unit needs a
verified employee-to-unit mapping in the payroll source model first.

This addon is independent of BPJS Kesehatan, T19 operation tracking, and
accounting. It records payment evidence only.
