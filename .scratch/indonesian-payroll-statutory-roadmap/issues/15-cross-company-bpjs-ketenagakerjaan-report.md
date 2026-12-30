# 15: Cross-company BPJS Ketenagakerjaan report

**What to build:** An assigned statutory user can review BPJS Ketenagakerjaan results across verified companies grouped by the correct NPP and division, while retaining source provenance.

**Blocked by:** 13: Verified statutory employer mappings and access.

**Status:** resolved

- [x] The report groups only verified source companies under the matching NPP and division; separate agency reporting units remain separate.
- [x] Each row retains source company and branch, employee, contribution period, and finalized source result.
- [x] Inaccessible or incomplete source scope is labeled partial, and the read-only report never adjusts finalized payroll.
- [x] Cross-company employee detail is limited to assigned statutory roles; ordinary payroll users retain their existing company-scoped access.

## Comments

Implemented in `l10n_id_payroll_bpjs_ket_group_report`, commit `8e2d52b`, merged into `20.0-statutory-integration` by `bf49a69`. Odoo 20/PostgreSQL 16 verification ran 4 addon tests with 0 failures or errors (6 total including 2 framework tests).

Security review follow-up (2026-12-30): The report wizard's NPP and division related fields defaulted to sudo computation, allowing an unassigned statutory reporter to read the scope labels over RPC. Fixed in commit `76afac8` by setting `related_sudo=False` on both fields. The regression test confirms an unassigned reporter gets `AccessError`. Fresh Odoo 20/PostgreSQL 16 focused run: 1 T15 test passed, 0 failures, 0 errors (3 total including the two T12 tests).
