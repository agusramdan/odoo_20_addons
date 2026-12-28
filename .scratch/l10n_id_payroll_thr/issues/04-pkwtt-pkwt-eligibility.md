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

Added completed-month service calculation and proration to the separate THR payslip. The payslip displays contract type, contract dates, termination date, service interval, and completed months. Confirmation snapshots retain those inputs and use formula version `thr-service-policy-v3`. PKWTT termination within 30 days before the event remains eligible; PKWT ending before the event is rejected. Missing or conflicting contract dates stop confirmation.

Odoo 20 sets the active contract version's end date to the recorded HR departure date. The PKWTT check now accepts that end date when it matches the departure date, while still rejecting a conflicting end date. The regression test `test_pkwtt_termination_within_thirty_days_remains_eligible` asserts the Odoo-generated end date and confirms the eligible payslip and its termination-date snapshot; the more-than-30-day exclusion remains covered.

Public payslip workflow tests cover the one-month and 12-month boundaries, residual days, PKWTT and PKWT contract cases, termination windows, and missing or conflicting dates. Static checks passed on the T04 follow-up branch: `git diff --check`, changed-file 88-character line-length check, Python compilation with the Odoo image, and addon XML parsing. The integrated runtime suite remains pending.

## Comments

- 2026-12-28: Fresh Odoo 20/PostgreSQL 16 integration run passed all 52
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors, including the Odoo
  20 PKWTT departure-date regression.
