# PPh 21 and BPJS Ketenagakerjaan Bridge

This optional addon connects `l10n_id_payroll_pph21` and
`l10n_id_payroll_bpjs_ket`. It auto-installs when both addons are installed and
does not require BPJS Kesehatan.

PPh 21 recognizes BPJS results by semantic result kind, program, and
employee/employer share. Editing a salary-rule code does not change the tax
treatment. Permanent employee employer JKK and JKM results are taxable income;
employer JHT and JP results are non-taxable income; employee JHT and JP results
are permitted annual or part-year deductions. Signed adjustment and refund
results retain the same program/share treatment.

For non-permanent employees, a PPh officer must create and review a mapping for
each BPJS result kind used by the employee's payment method. This includes
adjustment result kinds when the payroll structure uses them. The bridge stops
PPh calculation if a required category, payment method, result kind, program,
and share mapping has not been reviewed. It never applies the permanent
employee treatment to a non-permanent result.

The PPh 21 snapshot keeps each BPJS source employee and company, result kind,
program/share, signed result amount, contribution month, and BPJS reporting
month. For adjustment results it also links the original adjustment record,
including its original contribution month. The PPh tax period continues to
come from the PPh payment or due date on the payslip.
