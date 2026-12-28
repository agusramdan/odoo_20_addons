# 12: THR PPh 21 bridge for permanent employees

**What to build:** When both Community THR and PPh 21 addons are installed, taxable THR for a permanent employee is included in the same PPh 21 tax-period aggregation as ordinary income, regardless of which payslip is confirmed first.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence
- 02: Holiday occurrences and worker assignment
- 09: Full THR payment, deadline, and status
- 10: THR snapshot corrections and replacement

**Status:** ready-for-agent

- [ ] The separate Community bridge installs only when the Community THR and PPh 21 addons are installed; the base THR addon remains usable without PPh 21.
- [ ] The THR result has stable semantic source metadata owned by the THR addon, including employee, paying company, holiday occurrence, calculation snapshot, and amount.
- [ ] For a permanent employee, same-period cumulative taxable gross is calculated under one employee and PPh 21 employer profile/NPWP, then prior same-period withholding is subtracted to determine the current payslip delta.
- [ ] Confirming ordinary pay before THR or THR before ordinary pay produces the same total same-period withholding.
- [ ] The host payslip's payment/due date determines the PPh 21 tax period; THR event context remains source provenance.
- [ ] PPh snapshots retain the THR source company, event, payslip, snapshot, and amount; editable salary-rule codes are not the integration identity.
- [ ] Public integration tests cover install combinations, both confirmation orders, same-period delta, source provenance, cancellation, and replacement.
- [ ] The bridge depends only on Community addons and Community payroll APIs; it has no Odoo Enterprise dependency.
