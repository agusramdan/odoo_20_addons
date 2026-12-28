# 10: THR snapshot corrections and replacement

**What to build:** Payroll can correct a confirmed THR payslip through an explicit cancellation, refund, or replacement while preserving the original calculation and a traceable history.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence

**Status:** resolved

- [x] Confirmation freezes the holiday event, assignment, service history, wage basis, policy, formula version, and result used by the original payslip.
- [x] Later edits to employee assignment, event, wage source, or employer policy do not rewrite the confirmed snapshot.
- [x] A correction or replacement explicitly links to the original payslip/snapshot and records the reason and reviewer.
- [x] Only one active entitlement for the same worker and holiday occurrence remains after cancellation, refund, or replacement.
- [x] Refund/reversal values retain the original source and do not duplicate the entitlement.
- [x] Public workflow tests cover snapshot immutability, cancellation/refund, replacement, and duplicate prevention.

## Answer

Implemented immutable THR calculation snapshots and append-only correction history for cancellation, refund, and replacement. Confirmed event, assignment, wage review, policy, formula version, currency, service inputs, and result remain traceable; a refund uses the original snapshot amount and does not create another calculation snapshot. Replacements link to the original payslip and snapshot, require a reason, record the reviewer, and are guarded by both workflow validation and the active-entitlement unique index.

Added public ORM lifecycle tests for source and snapshot immutability, cancellation with reason and reviewer, replacement provenance and duplicate prevention, refund amount/provenance and no duplicate snapshot, and direct state-write protection. The T09 alternate-date workflow test now reads the model's `assignment_evidence` field. T09's shared payment compute now stores both fields, avoiding inconsistent compute storage settings.

Static checks passed: `git diff --cached --check`, the 88-character line-length scan, AST parsing of 13 Python files, parsing of 6 XML files, ACL CSV parsing for 24 rows, and a check for unique test names across 50 payslip tests. Ruff itself is unavailable in this checkout. Runtime suite status: the parent ran 48 THR tests and reported one error caused by the stale `assignment.review_evidence` test reference; that reference has been corrected here and the suite has not yet been rerun after the fix.

## Comments

- 2026-12-28: The corrected merged suite passed in Odoo 20/PostgreSQL 16:
  52 `l10n_id_payroll_thr` tests, 0 failures, 0 errors. This includes snapshot
  immutability, cancellation/replacement, refund provenance, direct-state guard,
  T09 payment tracking, and the corrected assignment-evidence assertion.
