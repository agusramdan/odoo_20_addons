# Indonesian Payroll: THR Keagamaan

This Community addon depends only on `l10n_id_payroll`. Its first workflow creates a separate payslip for one company holiday occurrence and a monthly-paid worker with at least 12 completed service months. The calculation uses an HR-reviewed monthly wage basis, accepts IDR companies only, and freezes its source values and result when the payslip is confirmed.

For this first slice, create a dedicated `payroll.structure` containing the installed **THR Keagamaan** salary rule, then choose that structure on the THR payslip. Create the holiday occurrence and review the worker's monthly wage basis under Payroll. On the payslip, select both records and confirm it through the regular payroll flow.

The addon does not depend on PPh 21, BPJS, or payroll accounting. Later THR tickets add additional worker categories, eligibility methods, payment tracking, and reconciliation.
