# 05: Apply the company-selected proration rule

**What to build:** A payroll manager can edit the proration salary rule on a company salary structure, and monthly payslips apply that rule to mid-period employment and unpaid absence.

**Blocked by:** 04: Configure employee deductions and calculate net pay

**Status:** resolved

- [x] Keep the proration choice with each company salary structure and make its salary-rule behavior editable by an authorized payroll administrator.
- [x] Apply the configured rule when employment starts or ends during the monthly pay period.
- [x] Apply the configured rule to unpaid absence according to the company's rule.
- [x] Keep full monthly fixed allowance entitlements intact as source values when a payslip amount is prorated.
- [x] Verify the configured outcome through computed payslip lines without prescribing a universal Indonesian formula or method list.

## Answer

Monthly structure setup now creates a hidden, editable PRORATION salary rule owned by the company and makes basic wage and fixed-allowance result rules use its percentage. A Payroll Form/ORM test configures one company-specific expression through the salary-rule model and confirms payslip outcomes for mid-period start, mid-period end, and unpaid absence. The test also checks that the contract's full monthly fixed-allowance entitlement remains `310,000` while the payslip result is prorated. The focused selector passed one selected test. The full Odoo 20/PostgreSQL 16 run logged `l10n_id_payroll: 424 tests` and ended with `0 failed, 0 error(s) of 350 tests`; the web stats line reported 6 tests.
