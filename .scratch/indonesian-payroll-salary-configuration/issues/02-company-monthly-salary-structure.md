# 02: Provide a company-owned monthly salary structure

**What to build:** A payroll administrator can start from an editable Indonesian monthly salary structure, assign it to a monthly salaried contract, and compute a payslip that shows basic wage.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Provide an editable starter structure using Odoo Payroll's existing salary-structure and salary-rule engine.
- [x] Let an authorized company payroll user assign the structure and calculate a monthly payslip using the contract's monthly basic wage.
- [x] Show the basic wage as a distinct, reviewable payslip result.
- [x] Keep company customization isolated so edits in one company do not change another company's structure or payroll results.
- [x] Keep statutory rules out of the generic starter unless the company configures those features separately.

## Answer

The setup action now searches within the selected company for its `ID_MONTHLY` structure and reuses it, preserving company edits. It creates the starter structure, basic-wage rule, and category only when that company has no matching structure. The regression test confirmed a second setup returns the same structure, creates no duplicate rule or category, and preserves edited names and rule logic. Before the fix, the idempotency test failed by creating duplicates; after the fix, the full `TestMonthlySalaryStructure` suite passed 3/3 on Odoo 20 with PostgreSQL 16.
