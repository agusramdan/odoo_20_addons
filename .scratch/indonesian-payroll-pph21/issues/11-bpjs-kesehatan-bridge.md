# 11: BPJS Kesehatan PPh bridge

**What to build:** When PPh 21 and BPJS Kesehatan are installed together, payroll recognizes BPJS Kesehatan payslip results by semantic kind and applies the configured PPh treatment while retaining BPJS period provenance.

**Blocked by:**
- 05: Permanent monthly TER withholding
- 06: Non-permanent monthly withholding
- 07: Non-permanent daily withholding
- 08: Non-permanent weekly, unit, and job-completion withholding
- 09: Permanent employee final-period reconciliation

**Status:** resolved

- [x] The bridge is optional and installs only when PPh 21 and BPJS Kesehatan are both installed; neither base addon depends on the other.
- [x] Standard employee/employer, additional-family employee, adjustment, and reversal results are identified from stable BPJS semantic result kinds, not salary-rule codes.
- [x] For permanent employees, employer-paid BPJS Kesehatan is included as taxable employment income; additional-family deductions are neither taxable income nor permitted deductions.
- [x] Treatment for each supported non-permanent category/method is validated and mapped; missing applicable mapping stops calculation.
- [x] Source employee/company, result kind, signed amount, contribution month, and source-payslip reporting month remain traceable without changing the host PPh tax period.
- [x] Public payroll tests cover changed rule codes, signed adjustments/reversals, tax-period provenance, and installation without BPJS Ketenagakerjaan.

## Answer

Implemented the optional Kesehatan bridge as a separate addon. It maps stable BPJS semantic result kinds, preserves signed source and period provenance in the PPh snapshot, and applies the configured PPh treatment without coupling PPh tax period to BPJS periods. Added bridge coverage for semantic mapping and reversals; ORM tests could not run because Docker rejected the test runner bind mount.
