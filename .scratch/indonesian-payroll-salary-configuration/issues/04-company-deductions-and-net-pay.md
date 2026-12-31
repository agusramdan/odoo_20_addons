# 04: Configure employee deductions and calculate net pay

**What to build:** A company payroll administrator can configure employee deduction rules and review earnings, deductions, employer costs, and the resulting net pay on a monthly payslip.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Let each company configure employee deductions through Odoo salary rules and company payroll inputs.
- [x] Show basic wage, fixed allowances, employee deductions, and net pay as distinct payslip results.
- [x] Subtract employee deductions from employee net pay.
- [x] Keep employer costs separate so they do not reduce employee net pay.
- [x] Demonstrate the result with a public Payroll Form/ORM workflow that computes and confirms a monthly payslip.

## Answer

The monthly structure setup now creates company-owned salary categories and editable rules for employee deductions, employer costs, and net pay. Company payroll inputs provide the amounts; the setup seeds no company-specific deduction or employer-cost amounts. Net pay is basic wage plus fixed allowances minus employee deductions, while employer costs stay separate. A Payroll Form/ORM workflow computes and confirms the monthly payslip, and coverage also checks company isolation and that rerunning setup preserves edits. Integrated at `fe0d8e3` (feature commit `34fd2c4`). The supplied full Odoo 20/PostgreSQL 16 run passed 337 tests with 0 failures and 0 errors.
