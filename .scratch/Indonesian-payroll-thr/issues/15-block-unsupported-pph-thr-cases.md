# 15: Block unsupported non-monthly and former-employee THR tax cases

**What to build:** Payroll clearly stops optional PPh 21 integration for separately paid THR to non-monthly non-permanent employees and former employees until a legally supported method is available, while leaving the base THR workflow usable.

**Blocked by:**
- 12: THR PPh 21 bridge for permanent employees

**Status:** resolved

- [x] Non-monthly non-permanent THR does not use monthly TER, fabricate workdays, or silently omit its taxable source.
- [x] When no reviewed legal method exists, PPh calculation stops with a clear actionable message and the user can still calculate and pay base THR without automatic PPh integration.
- [x] A THR payment classified by the PPh bridge as former-employee income remains blocked until the THR-specific tax method is validated. The separate former-employee PPh 21 payment workflow is in scope; this THR case does not inherit it automatically.
- [x] The error identifies which unsupported tax path needs review without exposing unrelated payroll or cross-company data.
- [x] Public integration tests cover non-monthly and post-termination cases and confirm no monthly TER or fabricated workdays are used.

## Answer

The optional bridge blocks non-monthly non-permanent and former-employee THR
paths with actionable validation. It does not apply monthly TER or invent
workdays, and the base THR calculation remains independently available.

## Comments

- 2026-12-28: Final combined Odoo 20 suite passed 150 selected tests, 0 failed
  and 0 errors, including the unsupported tax-path blocking cases.
