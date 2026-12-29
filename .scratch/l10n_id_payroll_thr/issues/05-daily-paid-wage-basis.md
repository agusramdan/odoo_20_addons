# 05: Daily-paid worker wage basis

**What to build:** Payroll calculates a daily-paid worker's monthly THR wage basis from confirmed wage history, using the appropriate 12-month or shorter-service observation period.

**Blocked by:**
- 03: Monthly wage basis and more generous policy
- 04: PKWTT and PKWT eligibility and pro-rata service

**Status:** resolved

- [x] Daily-paid workers with at least 12 months of continuous service use the average monthly wages from the 12 calendar months before the event month.
- [x] Daily-paid workers with less than 12 months of service use the contract-start payroll month through the last full month before the event month; the average uses source-month bucket count while THR pro-rata keeps the T04 completed-month count.
- [x] HR can enter a reviewed historical amount with its observation period, reason, and evidence when confirmed payslips are unavailable.
- [x] Incomplete or overlapping source history, including periods that cross observation boundaries, blocks calculation; missing periods are never treated as zero.
- [x] The payslip snapshot identifies the legal service interval, source-period interval, mapped salary rules, source payslips, wage lines, amounts, or reviewed manual evidence.
- [x] Public workflow tests cover full-year and shorter-service averages, manual history, incomplete history, and snapshot stability.

## Answer

Added an event-linked daily wage review with an HR-reviewed salary-rule mapping and an optional manual historical monthly average. For workers with at least 12 months of service, source history covers the 12 complete calendar months before the event month. For shorter service, source history covers the contract-start payroll month through the last full month before the event month. Confirmed non-THR payslip periods must cover that source window continuously without overlap or boundary-crossing periods; otherwise the review blocks and payroll can use an evidenced manual basis. The average divides by observed payroll-month buckets, separately from the completed-service-month divisor used for THR proration. Snapshots retain both intervals and the mapped rule, payslip, line, and amount provenance. Public workflow tests cover full-year, short-service, manual, incomplete, and stable snapshot behavior.

Odoo 20's `payroll.group_payroll_user` implies both `hr.group_hr_user` and `hr.group_hr_manager`, so the previous test user was not actually a non-HR user. The role test now uses `base.group_user`, asserts that the test user lacks the HR manager group, and calls the review action with `sudo()` to exercise the workflow-level authorization guard.

Merger static checks passed: `git diff --check`, the 88-character scan of added Python lines, Python AST parsing for 13 addon files, XML parsing for 6 views/data files, ACL CSV parsing for 24 entries, and uniqueness across 57 test names. Ruff is unavailable in the installed environment. The full Odoo runtime suite rerun after this fixture correction is pending.

## Comments

- 2026-12-28: Fresh Odoo 20/PostgreSQL 16 run passed all 59
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors. The run includes the
  non-HR workflow guard test and daily wage-history source coverage.
- 2026-12-28: Final T05 decision uses 12 complete payroll-month buckets before
  the holiday month for service of 12 or more months. Shorter service uses the
  available complete payroll-month buckets during employment through the last
  full month before the holiday month. The event-month partial bucket is not
  included; THR proration still uses completed service months. Final standalone
  THR verification passed 74 tests with 0 failures and 0 errors.
