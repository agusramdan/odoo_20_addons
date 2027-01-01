# 14: THR PPh 21 bridge for monthly-paid non-permanent employees

**What to build:** Payroll can include THR for a monthly-paid non-permanent employee in same-period PPh 21 only after a tax-role-reviewed taxable classification is configured.

**Blocked by:**
- 12: THR PPh 21 bridge for permanent employees

**Status:** resolved

- [x] A tax-role-reviewed classification is required before monthly-paid non-permanent THR is included in PPh 21 gross.
- [x] When the classification is approved, the applicable monthly method uses same-period taxable gross and subtracts PPh already withheld for that employee and employer profile.
- [x] Missing, ambiguous, or unreviewed classification blocks calculation with a clear message; the system does not silently omit THR or apply an assumed treatment.
- [x] The base THR payslip and payment tracking remain available when the optional PPh bridge blocks this tax path.
- [x] Public integration tests cover reviewed and unreviewed classification, same-period delta, and source snapshot provenance.

## Answer

Added effective-dated, tax-role-reviewed THR classification for monthly-paid
non-permanent workers. Reviewed taxable classification enables the same-period
monthly method and delta; missing or reviewed non-taxable classification blocks
the bridge with an actionable error while the base THR flow remains usable.

## Comments

- 2026-12-28: Final combined Odoo 20 suite passed 150 selected tests, 0 failed
  and 0 errors, including reviewed, unreviewed, and non-taxable configuration.
