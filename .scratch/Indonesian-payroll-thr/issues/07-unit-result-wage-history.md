# 07: Unit-result wage history and short-history gate

**What to build:** Payroll calculates the THR wage basis for unit-result workers from supported confirmed history and blocks an automatic average when the available history is shorter than the legally supported period.

**Blocked by:**
- 03: Monthly wage basis and more generous policy
- 04: PKWTT and PKWT eligibility and pro-rata service

**Status:** resolved

## Comments

- 2026-12-28: A fresh Odoo 20/PostgreSQL 16 integration run passed all 70
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors. The run covers the
  complete 12-month unit-result average, incomplete and short-history blocks,
  approved manual exception provenance, and the prior THR workflows.

- [x] The supported unit-result wage basis uses the average from confirmed payroll history over the 12 complete payroll months before the event month.
- [x] Available history shorter than 12 months does not silently become a shorter statutory averaging window; automatic calculation stops until an applicable annual rule or documented legal interpretation approves the method.
- [x] An HR-entered historical wage basis for an approved exception records its observed period, HR evidence, legal-review reference, and named reviewer.
- [x] Missing, incomplete, or unreviewed history blocks calculation with a useful message.
- [x] The snapshot identifies the required 12-month window, observed period, mapped rules, source IDs and amounts, or approved manual evidence.
- [x] Public workflow tests cover complete 12-month history, the shorter-history block, approved manual history, incomplete history, and snapshot stability.

## Answer

Added an event-linked unit-result wage basis with HR-reviewed salary-rule mapping. Automatic averaging requires non-overlapping confirmed non-THR payslip periods to cover all 12 complete payroll months before the event month; shorter service, a gap, or a boundary-crossing period blocks the automatic path. A manual exception is accepted only when its positive monthly amount, observed period inside the required window, reason, HR evidence, legal-review reference, and named reviewer are recorded. Snapshot JSON retains the canonical 12-month window and observed period along with mapped rules, each source payslip/line/amount, or the manual approval evidence and reviewer.
