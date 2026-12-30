# 19: BPJS Ketenagakerjaan registration and participant changes

**What to build:** HR and BPJS Ketenagakerjaan administrators can track employer/participant registration and participant or wage changes through manual portal work, with verified deadlines, owners, and evidence visible in Odoo.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Users can record registration and participant/wage changes with effective date, responsible user, source evidence, agency reference, and preparation/submission/validation/finalization status.
- [x] A deadline is applied only when supported by a verified current BPJS Ketenagakerjaan rule or agency workflow; the JKN seven-day deadline is not copied here.
- [x] Portal submission remains manual; Odoo does not automate portal activity or initiate payment.
- [x] The operation history is auditable and installable without BPJS Kesehatan, Enterprise, or payroll accounting dependencies.

## Comments

Implemented in `l10n_id_payroll_bpjs_ket_operations` (feature commit `8765199`) and merged into `20.0-statutory-integration`. The implementer reported 68 fresh-install Odoo 20/PostgreSQL 16 tests passing (10 addon and 58 existing Ketenagakerjaan tests), with 0 failures and 0 errors. Portal work and payment remain manual; deadlines require a verified BPJS Ketenagakerjaan basis.
