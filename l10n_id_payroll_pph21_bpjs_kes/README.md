# Indonesian Payroll: PPh 21 and BPJS Kesehatan Bridge

This optional addon connects `l10n_id_payroll_pph21` and `l10n_id_payroll_bpjs_kes`. It auto-installs when both are installed and does not require BPJS Ketenagakerjaan.

PPh 21 recognizes BPJS Kesehatan result kinds from the BPJS semantic result field rather than the editable salary-rule code. The bridge snapshots the employee, source company, signed result amount, contribution month, reporting month, and adjustment context with the confirmed PPh calculation. The host payslip's payment or due date continues to determine its PPh tax period.

For permanent monthly employees, standard and adjustment employer contributions are taxable income. Standard and adjustment employee shares and additional-family employee deductions are outside PPh 21, so they do not reduce taxable gross or become permitted deductions.

No tax treatment is seeded for non-permanent employees. A PPh officer or Payroll Manager must configure a mapping for each applicable employee category, payment method, and BPJS result kind under Payroll Configuration. Payroll blocks calculation when a required mapping is missing.
