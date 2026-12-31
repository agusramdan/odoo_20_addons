# 08: Keep THR Keagamaan workflows in the payroll addon

**What to build:** HR and payroll can continue to review eligibility, calculate, pay, and report THR Keagamaan after the feature moves into l10n_id_payroll.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Keep THR holiday occurrences, eligibility, wage reviews, policies, calculations, and THR payslips available from l10n_id_payroll.
- [x] Keep cross-company THR reporting connected to the shared statutory employer mapping.
- [x] Preserve THR calculation and payment history through the migration path selected in ticket 01.
- [x] Keep THR calculation distinct from the generic monthly salary template and PPh 21 withholding.
- [x] Verify representative eligibility, payslip, and reporting flows through public Odoo records and forms.

## Answer

Consolidated THR occurrence review, eligibility, wage review, employer policy, calculation snapshots, payslips, corrections, and statutory group reporting in `l10n_id_payroll` at `5fca165`. THR reporting uses the shared statutory employer mapping. The generic monthly salary template remains separate, and legacy addon identities and XML IDs are untouched for the ticket 01 migration path. Odoo 20/PostgreSQL 16 full-suite verification passed: 336 tests, 0 failures, 0 errors.
