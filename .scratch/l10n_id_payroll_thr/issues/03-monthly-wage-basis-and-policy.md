# 03: Monthly wage basis and more generous policy

**What to build:** HR can review which monthly wage components form the THR wage basis, and payroll applies a documented employer policy when it provides a higher amount than the statutory minimum.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence

**Status:** resolved

- [x] HR can select reviewed monthly wages without allowances or basic wages plus fixed allowances for the employee and applicable contract period.
- [x] Salary components are explicitly mapped; variable or unrelated payroll results are not included by default.
- [x] An effective-dated contract, company regulation, collective agreement, or established-practice policy can raise the THR result above the statutory minimum.
- [x] Missing, conflicting, or unreviewed wage mapping or policy stops calculation with a useful message.
- [x] The confirmed payslip snapshot preserves selected components, source values, policy evidence/version, and the resulting amount.
- [x] Public payslip workflow tests cover both monthly wage structures, effective dates, higher-policy selection, and blocking cases.
