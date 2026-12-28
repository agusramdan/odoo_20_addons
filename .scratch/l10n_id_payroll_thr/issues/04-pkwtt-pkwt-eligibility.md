# 04: PKWTT and PKWT eligibility and pro-rata service

**What to build:** Payroll can determine a worker's entitlement from completed continuous-service months, contract type, event date, and separation date, then calculate the correct full or pro-rata THR amount.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence

**Status:** resolved

- [x] Service below one completed month is ineligible; one to fewer than 12 completed months is prorated by completed months divided by 12; 12 or more months receives one month of the reviewed wage basis.
- [x] The service interval and completed-month count used by the calculation are visible and snapshotted; residual days do not silently create a fractional-month rule.
- [x] PKWTT termination within 30 days before the holiday remains eligible under the applicable rule.
- [x] A PKWT contract ending before the holiday does not receive the PKWTT termination exception.
- [x] Contract and service inputs that are missing or ambiguous stop calculation rather than producing an assumed amount.
- [x] Public payslip workflow tests cover the one-month and 12-month boundaries, both contract types, and the relevant termination dates.

## Answer

Added completed-month service calculation and proration to the separate THR payslip. The payslip displays contract type, contract dates, termination date, service interval, and completed months. Confirmation snapshots retain those inputs and use formula version `thr-service-month-v2`. PKWTT termination within 30 days before the event remains eligible; PKWT ending before the event is rejected. Missing or conflicting contract dates stop confirmation.

Added public payslip workflow tests for the one-month and 12-month boundaries, residual days, PKWTT and PKWT contract cases, termination windows, and missing or conflicting dates. Static checks passed: `git diff --check`, 88-character line-length check, compilation of 10 Python files, and parsing of 4 XML files. Runtime integration tests for this ticket were not run: the test runner could not access the Docker socket from the isolated `/tmp` clone (`PermissionError: 13`).
