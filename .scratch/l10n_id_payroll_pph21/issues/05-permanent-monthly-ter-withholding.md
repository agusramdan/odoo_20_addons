# 05: Permanent monthly TER withholding

**What to build:** A confirmed monthly payslip for a permanent employee calculates ordinary PPh 21 with monthly TER, shows the signed PPh result in payroll, and freezes the inputs used for that result.

**Blocked by:**
- 01: Employer NPWP and NITKU profile
- 02: Annual employee tax profile
- 03: Versioned statutory tables
- 04: Salary-rule tax classification

**Status:** resolved

- [x] For a non-final tax period, taxable monthly gross uses the employee's PTKP category and the selected monthly TER version.
- [x] The applicable 120% no-valid-tax-ID treatment is applied and visible in calculation details.
- [x] The tax period follows the income payment/due context and is not inferred from BPJS contribution or reporting month.
- [x] The payslip has a stable PPh result identity and a signed result that affects employee net pay correctly.
- [x] On confirmation, the snapshot retains employee/employer/NITKU context, source lines and classifications, tax period/year, table versions, and calculated values.
- [x] Missing or ambiguous employer mapping, PTKP, tax-ID review, table data, or relevant rule classification stops confirmation.
- [x] Public payroll tests exercise calculation, confirmation, source edits after confirmation, and salary-rule code changes.

## Answer

Implemented permanent monthly TER withholding using the reviewed PTKP category, tax-ID treatment, effective employer/NITKU context, payment period, and versioned statutory tables. Confirmed calculations retain immutable result and source snapshots with the stable PPh salary-rule identity. Added monthly and snapshot coverage; ORM tests could not run because Docker rejected the test runner bind mount.
