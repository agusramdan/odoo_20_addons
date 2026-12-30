# Cross-company BPJS Kesehatan report

This optional addon depends on the BPJS Kesehatan payroll addon and the
statutory employer mapping foundation. An assigned Statutory Reporting User
can open **Payroll > Cross-company BPJS Kesehatan Report**, choose the
verified BPJS Kesehatan reporting scope, and select a reporting month.

The report reads only finalized (`done`) payslips for companies in that
verified scope. Each result preserves its source company and reviewed branch
reference, employee name and source ID, reporting and original contribution
months, payslip reference, source result kind, and signed amount. Standard
employee, employer, additional-family, adjustment, and reversal results stay
separate. Adjustments point to their source adjustment ID and retain the
reason; reversals identify the source payslip they reverse.

The report marks its scope partial when a mapped company has no finalized
BPJS Kesehatan result for the selected month, a branch reference is missing,
or an unfinished payslip still contains BPJS results. In those cases the
available rows and totals remain visible with a partial warning. Totals are
withheld when source companies use different currencies. The report never
changes a source payslip, and the statutory assignment does not grant access
to the source payslips or widen ordinary payroll company access.

No accounting module, portal connection, or external API is required.
