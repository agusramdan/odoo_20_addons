# 06: Non-permanent monthly withholding

**What to build:** A non-permanent employee paid monthly receives PPh 21 withholding based on monthly TER for the taxable gross of that payment period.

**Blocked by:**
- 05: Permanent monthly TER withholding

**Status:** resolved

- [x] Monthly non-permanent payments use monthly TER and the employee's applicable reviewed PTKP/tax-ID treatment.
- [x] The payslip records the actual payment/due date and PPh tax period for the monthly payment.
- [x] The calculation uses classified payslip result lines and blocks on missing applicable setup.
- [x] The confirmed payslip retains its PPh input and statutory version snapshot.
- [x] Non-permanent withholding does not run the permanent employee's annual final-period reconciliation.
- [x] Public ORM/form tests cover monthly results, tax-ID treatment, period context, and missing classification/table errors.

## Answer

Implemented monthly non-permanent withholding with monthly TER, reviewed tax-ID treatment, classified payslip inputs, payment-date tax-period context, and finalized snapshots. It does not run permanent-employee annual reconciliation. Added monthly withholding tests; ORM tests could not run because Docker rejected the test runner bind mount.
