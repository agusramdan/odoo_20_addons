# 20: BPJS Ketenagakerjaan bill reconciliation and payment evidence

**What to build:** An accountant or BPJS Ketenagakerjaan administrator can reconcile a monthly agency bill against finalized contributions for an NPP/division, resolve visible variances, and record manual payment evidence.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Reconciliation compares the bill with finalized BPJS Ketenagakerjaan results for the NPP/division and contribution month.
- [x] Source result components, adjustments, and reversals remain separately inspectable where applicable.
- [x] Variance amount, reason, and resolution status are recorded without silently changing a confirmed payslip or source result.
- [x] Users can manually record payment date, channel, reference, receipt, and paid status; Odoo does not transfer funds or submit to the agency portal.
- [x] Reconciliation and payment-evidence changes retain user/time audit history and remain independent of BPJS Kesehatan.

## Comments

Implemented in `l10n_id_payroll_bpjs_ket_reconciliation`, commit `b6b5901`, merged into `20.0-statutory-integration` by `60b9e1d`. Odoo 20/PostgreSQL 16 verification ran 6 addon tests and 58 base Ketenagakerjaan tests: 64 total, 0 failures, 0 errors. The addon documents a single NPP/division source population per Odoo company and contribution month because the base snapshots do not contain NPP/division allocation.
