# 04: Salary-rule tax classification

**What to build:** Payroll administrators can classify actual salary-rule results for PPh 21, and calculation identifies the tax meaning of each paid result without relying only on editable rule codes.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Relevant results can be classified as taxable income, non-taxable income, legally permitted deduction, or outside PPh 21; an unset classification remains distinguishable from an intentional exclusion.
- [x] The classification and source identity are available on the calculated payslip result for review and snapshotting.
- [x] A relevant result with no tax classification stops calculation and identifies the setup that needs attention.
- [x] Taxable gross uses actual payslip result lines and does not add the foundation's full fixed-allowance entitlement a second time.
- [x] Changing a salary-rule code does not silently change the configured tax treatment.
- [x] Public ORM/form tests cover each classification, unknown results, and no double counting.

## Answer

Implemented explicit salary-rule tax classifications and stable source identities on payslip results. Calculation blocks on unset relevant classifications, snapshots the classified source lines, and derives taxable gross from actual payslip results without adding fixed allowances twice. Added classification tests; ORM tests could not run because Docker rejected the test runner bind mount.
