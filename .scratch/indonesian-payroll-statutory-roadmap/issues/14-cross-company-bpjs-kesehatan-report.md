# 14: Cross-company BPJS Kesehatan report

**What to build:** An assigned statutory user can review BPJS Kesehatan results across verified companies that share the same confirmed employer account, with each source and any incomplete scope visible.

**Blocked by:** 13: Verified statutory employer mappings and access.

**Status:** resolved

- [x] The report includes only companies and branches mapped to the same verified BPJS Kesehatan employer account.
- [x] Each row retains source company and branch, employee, statutory period, and finalized source result; totals do not change source payroll.
- [x] Employee, employer, additional-family, adjustment, and reversal amounts remain distinguishable where present in the source.
- [x] Inaccessible or incomplete source scope is labeled partial and is not presented as a complete employer total.
- [x] Cross-company detail is limited to assigned statutory roles; ordinary payroll users retain their existing company-scoped access.

## Comments

Implemented in the optional `l10n_id_payroll_bpjs_kes_group_report` addon (feature commit `e7fa37b`, integrated at `ca12f11`). The report preserves verified employer mapping scope and source provenance, shows incomplete scope as partial, and leaves payroll source records unchanged. A fresh Odoo 20/PostgreSQL 16 combined run passed 67 tests with 0 failures and 0 errors; the addon has no accounting dependency.
