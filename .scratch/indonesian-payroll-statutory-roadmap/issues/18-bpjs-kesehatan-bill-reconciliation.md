# 18: BPJS Kesehatan bill reconciliation and payment evidence

**What to build:** An accountant or BPJS Kesehatan administrator can reconcile a monthly agency bill against finalized BPJS Kesehatan results, resolve visible variances, and record manual payment evidence.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Reconciliation compares the bill with finalized results for the employer account and contribution month.
- [x] Employee, employer, additional-family, adjustment, and reversal amounts remain separately inspectable where applicable.
- [x] Variance amount, reason, and resolution status are recorded without silently changing a confirmed payslip or source result.
- [x] Users can manually record payment date, channel, reference, receipt, and paid status; Odoo does not transfer funds or submit to the agency portal.
- [x] Reconciliation and payment-evidence changes retain user/time audit history and remain independent of BPJS Ketenagakerjaan.

## Comments

Implemented in `l10n_id_payroll_bpjs_kes_reconciliation` and merged into `20.0-statutory-integration` at `f252214`. Fresh Odoo 20 / PostgreSQL 16 verification passed: 72 tests in the combined source-and-ticket run and 12 ticket-only tests, with 0 failures and 0 errors; the `account` addon remained uninstalled.
