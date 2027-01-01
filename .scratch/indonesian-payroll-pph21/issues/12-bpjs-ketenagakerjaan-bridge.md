# 12: BPJS Ketenagakerjaan PPh bridge

**What to build:** When PPh 21 and BPJS Ketenagakerjaan are installed together, payroll recognizes each program/share result and applies its PPh treatment without making either addon depend on the other.

**Blocked by:**
- 05: Permanent monthly TER withholding
- 06: Non-permanent monthly withholding
- 07: Non-permanent daily withholding
- 08: Non-permanent weekly, unit, and job-completion withholding
- 09: Permanent employee final-period reconciliation

**Status:** resolved

- [x] The bridge is optional and installs only when PPh 21 and BPJS Ketenagakerjaan are both installed.
- [x] Standard, adjustment, and reversal results use the existing semantic result kind, program, and share metadata; changed salary-rule codes do not break recognition.
- [x] For permanent employees, employer-paid JKK/JKM are taxable income, employer-paid JHT/JP are excluded from taxable gross, and qualifying employee-paid JHT/JP are annual/part-year deductions.
- [x] Treatment for each supported non-permanent category/method is validated and mapped; missing applicable mapping stops calculation.
- [x] Source employee/company, program/share, signed amount, contribution month, and source-payslip reporting month remain traceable while PPh uses its own tax period.
- [x] Public payroll tests cover adjustments/reversals, final-period deductions, changed rule codes, and installation without BPJS Kesehatan.

## Answer

Implemented the optional Ketenagakerjaan bridge as a separate addon. It recognizes stable program/share result metadata, maps taxable and deductible contributions by employee category and method, and retains signed source and contribution/reporting period provenance. Added bridge tests; ORM tests could not run because Docker rejected the test runner bind mount.
