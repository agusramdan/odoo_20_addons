# 12: Keep Indonesian payroll accounting optional

**What to build:** An accountant can install Indonesian payroll accounting integrations through l10n_id_payroll_account, while companies that only run payroll can use l10n_id_payroll without accounting dependencies.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Place Indonesian payroll accounting integrations in l10n_id_payroll_account and keep non-accounting payroll behavior in l10n_id_payroll.
- [x] Depend on the OCA payroll_account engine only from the accounting addon.
- [x] Keep the BPJS Kesehatan accounting integration and its company configuration available through the accounting addon.
- [x] Verify l10n_id_payroll installs and computes payroll without payroll_account or l10n_id_payroll_account.
- [x] Verify l10n_id_payroll_account installs with OCA payroll_account and preserves accounting behavior.

## Answer

Added `l10n_id_payroll_account` with the BPJS Kesehatan account mappings,
company setting, payroll posting and reversal extensions, views, ACLs, and
public ORM tests. It depends on `l10n_id_payroll` and OCA `payroll_account`;
the base addon has no accounting imports, fields, views, or dependency. The
legacy `l10n_id_payroll_bpjs_kes_account` remains available for the ticket 13
migration gate.

Odoo 20/PostgreSQL 16 verification passed. The base-only install ran
`TestMonthlySalaryStructure` with only `l10n_id_payroll` and OCA `payroll`
copied: 4 tests, 0 failures/errors. The standalone accounting install ran 14
`l10n_id_payroll_account` tests and 6 web tests, with 0 failures/errors. Both
runs completed container cleanup. The new combined regular-payroll and BPJS
posting test errored in the isolated pre-implementation addon because the
company accounting-mode field was absent, then passed in the accounting suite.


## Scope update

The user later confirmed that no database or release using former addon identities needs preservation and authorized their removal for a new-install-only release. T13 therefore removes the old accounting addon identity; the earlier statement that it remained for a migration gate is historical and superseded.
