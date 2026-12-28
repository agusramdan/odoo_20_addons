# 04: PKWTT and PKWT eligibility and pro-rata service

**What to build:** Payroll can determine a worker's entitlement from completed continuous-service months, contract type, event date, and separation date, then calculate the correct full or pro-rata THR amount.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence

**Status:** ready-for-agent

- [ ] Service below one completed month is ineligible; one to fewer than 12 completed months is prorated by completed months divided by 12; 12 or more months receives one month of the reviewed wage basis.
- [ ] The service interval and completed-month count used by the calculation are visible and snapshotted; residual days do not silently create a fractional-month rule.
- [ ] PKWTT termination within 30 days before the holiday remains eligible under the applicable rule.
- [ ] A PKWT contract ending before the holiday does not receive the PKWTT termination exception.
- [ ] Contract and service inputs that are missing or ambiguous stop calculation rather than producing an assumed amount.
- [ ] Public payslip workflow tests cover the one-month and 12-month boundaries, both contract types, and the relevant termination dates.
