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

## Answer

Implemented reviewed monthly wage bases for basic wages without allowances and basic wages plus explicitly selected fixed allowances from the applicable contract. Variable and unrelated salary components are excluded. Effective-dated employer policies can define a higher monthly THR amount; calculation selects the greater of the statutory and reviewed policy amounts. Missing, overlapping, or unreviewed mappings and policies block calculation. Confirmation snapshots the wage basis and source values, reviewers, policy evidence and version, service inputs, and result. Workflow tests cover both wage methods, allowance mapping, effective policy selection, blocking cases, and snapshot values.

The fixed-allowance many-to-many field now declares a short relation table name and explicit columns so its database identifiers stay within PostgreSQL's identifier limit. The existing `test_monthly_basis_includes_only_mapped_fixed_allowances` workflow test exercises the mapped relation.

Merger static checks passed: Python AST parsing of the changed models and test module, XML parsing of the payslip view, `git diff --check`, and an 88-character scan of added code lines. Ruff was unavailable in the host and installed container images. The full Odoo runtime integration suite remains pending; tests were not run during this merge.

## Comments

- 2026-12-28: Fresh Odoo 20/PostgreSQL 16 integration run passed all 52
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors. The run includes the
  explicit fixed-allowance relation schema and monthly wage basis workflows.
