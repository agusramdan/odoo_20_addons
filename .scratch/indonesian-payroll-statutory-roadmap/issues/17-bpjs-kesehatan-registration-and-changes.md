# 17: BPJS Kesehatan registration and participant changes

**What to build:** HR and BPJS Kesehatan administrators can track employer/participant registration and participant or wage changes through manual portal work, with owners, evidence, and applicable deadlines visible in Odoo.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Users can record registration and participant/wage changes with effective date, responsible user, source evidence, agency reference, and preparation/submission/validation/finalization status.
- [x] Participant-data changes display the applicable seven-day JKN reporting deadline.
- [x] Portal submission remains a manual action; Odoo does not automate portal activity or initiate payment.
- [x] The operation history is auditable and installable without BPJS Ketenagakerjaan, Enterprise, or payroll accounting dependencies.

## Comments

Implemented in `l10n_id_payroll_bpjs_kes_operations` (commit `0ff1bb7`). Fresh Odoo 20 installation and final module update passed all 10 addon integration tests with 0 failures and 0 errors. The addon depends only on `l10n_id_payroll_bpjs_kes` and records portal outcomes manually.
