# 06: Keep BPJS Kesehatan workflows in the payroll addon

**What to build:** A company can continue to configure and run its BPJS Kesehatan payroll, employer reporting, operations, and reconciliation workflows after the non-accounting capabilities move into l10n_id_payroll.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Keep BPJS Kesehatan contribution, adjustment, review, and reconciliation behavior available from l10n_id_payroll.
- [x] Keep statutory employer mapping and cross-company BPJS Kesehatan reporting available in the consolidated payroll addon.
- [x] Keep employer and participant operations and manual bill reconciliation usable through their existing user workflows.
- [x] Preserve company access rules and existing records through the migration path selected in ticket 01.
- [x] Keep accounting integration optional and outside l10n_id_payroll.
- [x] Verify the BPJS Kesehatan workflows through public payroll and business-record flows.

## Answer

Consolidated the non-accounting BPJS Kesehatan workflows in `l10n_id_payroll` at `6d7573d`, preserving company-scoped payroll and keeping accounting optional. Odoo 20/PostgreSQL 16 verification passed: 142 `l10n_id_payroll` tests and 6 web tests.
