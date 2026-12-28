# 06: Part-time hourly worker wage basis

**What to build:** HR can review a part-time worker's hourly rate and payroll uses that rate to calculate the monthly-equivalent THR wage basis.

**Blocked by:**
- 03: Monthly wage basis and more generous policy
- 04: PKWTT and PKWT eligibility and pro-rata service

**Status:** ready-for-agent

- [ ] HR reviews the worker's part-time status and applicable hourly wage rate for the contract period.
- [ ] The monthly-equivalent wage basis is the reviewed hourly rate multiplied by 126.
- [ ] Missing, conflicting, or unreviewed hourly-rate inputs block THR calculation with an actionable message.
- [ ] The confirmed snapshot preserves the hourly rate, multiplier, source period, and monthly-equivalent result.
- [ ] Public payslip workflow tests cover the calculation, review state, and invalid input paths.
