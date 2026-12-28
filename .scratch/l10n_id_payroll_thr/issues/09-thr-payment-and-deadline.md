# 09: Full THR payment, deadline, and status

**What to build:** Payroll can track whether a worker's full THR amount was paid by the due date for the assigned holiday occurrence, without creating installment or bank-payment workflows.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence
- 02: Holiday occurrences and worker assignment

**Status:** resolved

- [x] The applicable event deadline is calculated from the holiday occurrence; for the current supported rule it is no later than seven days before the holiday.
- [x] The full THR amount is tracked as one payment and installments are rejected.
- [x] Payroll manually records the actual date on which the full amount was paid.
- [x] Payment status distinguishes unpaid, paid on time, and paid late using the event deadline and actual payment date.
- [x] No late-fine amount, bank instruction, or accounting entry is calculated or created.
- [x] Public workflow tests cover event-specific deadline, full-payment constraint, status transitions, and missing/late dates.

## Answer

Holiday occurrences default the payment deadline to seven days before the event and reject deadlines later than that. Payroll records one full-payment date only on a confirmed THR payslip; that date cannot be cleared or changed, and the paid payslip cannot be reassigned to another worker, company, or occurrence. The displayed status is unpaid, paid on time, or paid late based on the occurrence deadline, using the frozen snapshot deadline when available. No installment, fine, bank, or accounting workflow was added.

Public workflow tests cover the default and minimum deadline, unpaid status, on-time and late payments, confirmation requirements, and one-time payment recording. Merger static checks passed: Python AST parsing of the changed models and test module, XML parsing of the payslip view, `git diff --check`, and an 88-character scan of added code lines. Ruff was unavailable in the host and installed container images. The full Odoo runtime integration suite remains pending; tests were not run during this merge.

## Comments

- 2026-12-28: Fresh Odoo 20/PostgreSQL 16 integration run passed all 52
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors, covering deadline
  and full-payment status after the compute fields were aligned as stored.
