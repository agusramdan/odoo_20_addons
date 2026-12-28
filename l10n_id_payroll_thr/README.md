# Indonesian Payroll: THR Keagamaan

This Community addon depends only on l10n_id_payroll. Its first workflow creates a separate payslip for one company holiday occurrence and a monthly-paid worker with at least 12 completed service months. The calculation uses an HR-reviewed monthly wage basis, accepts IDR companies only, and freezes its source values and result when the payslip is confirmed.

Under Payroll, create a holiday occurrence with its name, year, date, payment deadline, and review evidence, then use Review Occurrence. The same named holiday can have separate occurrences on different dates in the same year. For each occurrence, create a worker assignment and enter the assignment review evidence. An alternate date requires a documented employer-worker agreement before the assignment can be reviewed.

Create a dedicated payroll.structure containing the installed THR Keagamaan salary rule, then choose that structure on the THR payslip. Select the reviewed holiday occurrence, the reviewed assignment for that worker, and the reviewed monthly wage basis. Confirm the payslip through the regular payroll flow. A missing or unreviewed occurrence or assignment blocks confirmation.

Event and assignment records are limited to payroll users, payroll managers, and HR managers, and remain scoped to companies the user can access. The addon stores an event-specific worker assignment; it does not add a permanent religion field to the employee.

The addon does not depend on PPh 21, BPJS, or payroll accounting. Later THR tickets add additional worker categories, eligibility methods, payment tracking, and reconciliation.
