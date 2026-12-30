# BPJS Kesehatan bill reconciliation

Install this optional addon with `l10n_id_payroll_bpjs_kes`. Open **Payroll >
BPJS Kesehatan Bill Reconciliation** as a BPJS Kesehatan bill reconciliation
user. The role does not grant payroll record access or accounting access.

For each monthly agency bill, enter the BPJS employer account, the account
evidence, and every Odoo company covered by that account. Mark the account
verified only after matching it to the agency evidence. The addon
captures finalized BPJS Kesehatan results for that account scope and month.
It stores component totals and the count of source payslips, not employee or
payslip details. Contribution month uses the reporting month recorded on each
finalized payslip, falling back to its payroll period when the reporting month
is unset.

Enter the agency bill reference, date and amount. Employee, employer,
additional-family, adjustment and reversal results remain separate. Record a
reason for any difference and track its review. Correct the bill data or
record resolution evidence when the difference has been explained; the source
payslips are unchanged.

After a payment has been completed outside Odoo, enter its date, channel,
reference and receipt, then choose **Record Manual Payment**. This records the
operator's evidence and status only. It does not submit a payment, create an
accounting entry, or connect to BPJS or a bank. Each save appends an
actor-and-time audit snapshot.
