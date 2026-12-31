# 11: Keep PPh 21 bridges with BPJS and THR

**What to build:** Payroll users can enable the relevant BPJS or THR feature and have its approved payroll result classified for PPh 21 without changing the underlying program calculation.

**Blocked by:** None. Tickets 07 and 08 are resolved.

**Status:** resolved

- [x] Keep the BPJS Kesehatan to PPh 21 classification workflow available in l10n_id_payroll.
- [x] Keep the BPJS Ketenagakerjaan to PPh 21 mapping workflow available in l10n_id_payroll.
- [x] Keep the THR PPh 21 bridge for same-period withholding available in l10n_id_payroll.
- [x] Keep each program's calculation ownership separate; bridges only provide the relevant result and tax classification.
- [x] Verify each bridge through an end-to-end payroll result and tax-period review.

## Comments

- Implemented and tested on branch `20.0-payroll-pph21-bridges` after merging
  integration commit `6105dd1`. Focused bridge tests passed 3/3 on Odoo 20 and
  PostgreSQL 16. The full `l10n_id_payroll` regression reported 0 failures or
  errors. Its module totals (429 core plus 6 web) conflict with the aggregate
  result line (353 post-tests), so the pass result is recorded without treating
  the aggregate count as reconciled. Both runner jobs reported container and
  network cleanup complete. Integrated at `f77d3cd`.
