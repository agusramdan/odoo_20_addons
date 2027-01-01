# 02: Annual employee tax profile

**What to build:** HR can maintain an annual PPh 21 employee profile with an explicit PTKP code and reviewed NIK/NPWP state, and payroll blocks withholding when required tax identity is unreviewed.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] One tax profile is maintained per employee and tax year with PTKP code, tax ID, residency scope, and review state.
- [x] PTKP is entered as a code and is not inferred from marital status or dependent fields.
- [x] The supported tax-ID states distinguish valid tax ID, no valid tax ID, and not reviewed; missing or unreviewed required data stops calculation.
- [x] A reviewed no-valid-tax-ID profile applies the statutory 120% treatment to applicable withholding.
- [x] HR can review and update future profile data without changing confirmed PPh snapshots.
- [x] Public ORM/form tests cover profile uniqueness, review errors, valid and invalid tax-ID states, and role access.

## Answer

Implemented annual employee tax profiles with explicit PTKP, residency and reviewed tax-ID state; unreviewed required data blocks calculation, and a reviewed no-valid-tax-ID profile applies the 120% factor. Snapshot values remain stable when a later profile is edited. Added profile and access tests; ORM tests could not run because Docker rejected the test runner bind mount.
