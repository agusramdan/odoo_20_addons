# Cross-company BPJS Ketenagakerjaan report

Install this optional addon with the BPJS Ketenagakerjaan payroll addon and
the statutory reporting addon. Open **Payroll > Cross-company BPJS
Ketenagakerjaan Report** as an assigned statutory reporting user.

Choose a verified reporting scope for one exact NPP and division, then set
the reporting month. The report reads finalized payroll results from
verified source companies mapped to that scope. Each row retains its source
company and branch, employee, reporting and contribution months, payslip,
result line or adjustment, and currency amount. Different contribution
months remain separate. Adjustments and reversals keep their source record
and prior reference.

The report marks source scope partial when a mapped company is unavailable
or unverified, a branch reference is missing, a mapped company has no
finalized result for the month, or a BPJS Ketenagakerjaan payslip with a
result remains unfinished. It displays finalized rows that are available;
it does not treat the report as complete in those cases.

This report is read-only with respect to payroll. Assigning a statutory
reporting user does not grant direct payslip access or change ordinary
payroll company access. The addon does not depend on BPJS Kesehatan, Odoo
Enterprise, or accounting modules.
