# 03: Apply fixed allowance entitlements to monthly payslips

**What to build:** HR can maintain fixed monthly allowance entitlements on a contract version, and payroll can calculate the corresponding payslip lines without changing the full monthly entitlement.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Use the existing contract-version fixed allowance entitlement records as the source for salary rules.
- [x] Calculate an entitlement from either a fixed monthly amount or a percentage of basic wage.
- [x] Show each calculated fixed allowance as a distinct payslip result.
- [x] Keep the full monthly entitlement available independently from any prorated paid amount.
- [x] Preserve earlier contract-version values when a later contract version changes an allowance.

## Answer

The monthly salary structure setup now provides an editable fixed-allowance result rule. It reads entitlements from the payslip's contract version and creates one payslip result for each allowance, preserving the full monthly amount alongside the calculated amount and rate. Updating a later contract version leaves earlier allowance values intact. The combined selector `/l10n_id_payroll:TestFixedAllowance,/l10n_id_payroll:TestMonthlySalaryStructure` passed 11 tests on Odoo 20/PostgreSQL 16 with 0 failures or errors.
