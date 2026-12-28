# 11: THR event reconciliation

**What to build:** A payroll manager can review one company's complete THR obligation for a holiday occurrence, including eligibility, basis, amount, payslip, deadline, and full-payment status.

**Blocked by:**
- 02: Holiday occurrences and worker assignment
- 03: Monthly wage basis and more generous policy
- 04: PKWTT and PKWT eligibility and pro-rata service
- 05: Daily-paid worker wage basis
- 06: Part-time hourly worker wage basis
- 07: Unit-result wage history and short-history gate
- 08: Continued-service transfer evidence
- 09: Full THR payment, deadline, and status
- 10: THR snapshot corrections and replacement

**Status:** ready-for-agent

- [ ] A payroll manager can see assigned workers, eligibility state, service basis, wage basis, calculated amount, payslip, deadline, actual paid date, and payment status for one occurrence.
- [ ] Missing or blocked calculation inputs are shown as actionable exceptions and are never represented as zero entitlements.
- [ ] Reconciliation uses confirmed snapshots for finalized amounts and reflects explicit corrections/replacements.
- [ ] Event totals and worker details remain within the paying Odoo company and authorized THR roles.
- [ ] The view does not add CSV/PDF export, tax reporting, bank output, or accounting posting.
- [ ] Public workflow tests compare event rows and totals to confirmed snapshots across supported wage bases and access boundaries.
