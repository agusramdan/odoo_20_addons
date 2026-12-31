# 07: Keep BPJS Ketenagakerjaan workflows in the payroll addon

**What to build:** A company can continue to calculate and review BPJS Ketenagakerjaan payroll, track manual agency operations, and reconcile bills after the capabilities move into l10n_id_payroll.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Keep BPJS Ketenagakerjaan contribution, adjustment, review, and reconciliation behavior available from l10n_id_payroll.
- [x] Keep manual employer and participant operation workflows, evidence, and operation history available in the consolidated payroll addon.
- [x] Keep statutory employer mapping and cross-company reporting compatible with the shared mapping workflow delivered in ticket 06.
- [x] Preserve company access rules and existing records through the migration path selected in ticket 01.
- [x] Verify representative contribution, operations, and reconciliation flows through public Odoo records and forms.

## Answer

Merged at `bf06f66` (implementation `def8742`, refund guard follow-up `cd035c5`). The full Odoo 20/PostgreSQL 16 suite passed: 261 tests, with no failures or errors.
