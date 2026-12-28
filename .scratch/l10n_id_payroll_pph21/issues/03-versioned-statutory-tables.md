# 03: Versioned statutory tables

**What to build:** PPh managers can maintain and select complete tax-year versions for 2026 and 2027, while payroll stops when the needed statutory table is missing.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Separate versions provide the applicable monthly TER, daily TER, PTKP amounts, and Article 17 progressive brackets for tax years 2026 and 2027.
- [x] A calculation selects data only for its tax year and applicable version; it never falls back to another year or an incomplete table.
- [x] Missing table data stops calculation with a clear setup error.
- [x] PPh role access controls statutory data maintenance, and changes do not rewrite values referenced by confirmed snapshots.
- [x] Public ORM/form tests cover representative category and bracket edges, version selection, missing tables, and historical stability.

## Answer

Implemented versioned 2026 and 2027 TER, PTKP and Article 17 data with explicit year/version selection, completeness checks, and immutable published versions. Missing applicable data stops calculation instead of falling back across years. Added statutory table and access tests; ORM tests could not run because Docker rejected the test runner bind mount.
