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

**Status:** resolved

- [x] A payroll manager can see assigned workers, eligibility state, complete service interval, wage basis, calculated amount, payslip, deadline, actual paid date, and payment status for one occurrence.
- [x] Missing or blocked calculation inputs show actionable exceptions; blocked row amounts are hidden and the event total is marked incomplete.
- [x] Reconciliation uses confirmed snapshots for finalized amounts and selects a replacement payslip after explicit cancellation/refund history.
- [x] Event totals and worker details remain within the paying Odoo company and authorized THR roles.
- [x] The view adds no CSV/PDF export, tax reporting, bank output, or accounting posting.
- [x] Public workflow tests compare event rows and totals to confirmed snapshots across monthly, daily, hourly, and unit-result wage bases and test access boundaries.

## Answer

Added a company-scoped reconciliation summary to each holiday occurrence. It shows assignment eligibility and exceptions, completed service interval, reviewed wage method and monthly basis, payable amount, active THR payslip, deadline, paid date, and payment status. Ready rows calculate through the same payslip validation and formula methods as confirmation. Finalized rows use their frozen snapshots; cancellation/refund without a replacement is shown as a blocked replacement exception. Hidden row amounts and an incomplete-total notice keep missing inputs from appearing as zero entitlements. All queries use the current user's existing company and employee access rules.

## Comments

- 2026-12-28: A fresh Odoo 20/PostgreSQL 16 integration run passed all 74
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors. Coverage compares
  monthly, daily, hourly, and unit-result rows to snapshots, checks payment
  status and replacement selection, and verifies blocked-input and company
  access behavior.
