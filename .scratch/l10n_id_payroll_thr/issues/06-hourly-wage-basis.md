# 06: Part-time hourly worker wage basis

**What to build:** HR can review a part-time worker's hourly rate and payroll uses that rate to calculate the monthly-equivalent THR wage basis.

**Blocked by:**
- 03: Monthly wage basis and more generous policy
- 04: PKWTT and PKWT eligibility and pro-rata service

**Status:** resolved

- [x] HR reviews the worker's part-time status and applicable hourly wage rate for the selected contract version.
- [x] The monthly-equivalent wage basis is the reviewed hourly rate multiplied by 126.
- [x] Missing, conflicting, or unreviewed hourly-rate inputs block THR calculation with an actionable message.
- [x] The confirmed snapshot preserves the hourly rate, multiplier, contract period, reviewing HR user, and monthly-equivalent result.
- [x] Public payslip workflow tests cover the calculation, review state, and invalid input paths.

## Answer

Added a part-time hourly wage review tied to the selected contract version. An HR manager records whether the worker is part-time and a positive hourly rate; the review stores that version's contract start/end as the rate period and calculates the monthly equivalent with a multiplier of 126. Unreviewed status, a full-time status, a missing rate, a missing/invalid contract period, or a changed period at payslip confirmation stops the workflow with an actionable error. Confirmed snapshots retain the rate, multiplier, period, reviewer, monthly equivalent, and THR result. Public workflow tests cover valid calculation, review state, invalid inputs, snapshot provenance, and changed-period blocking.
