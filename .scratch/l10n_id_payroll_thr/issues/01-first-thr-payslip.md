# 01: First THR payslip for one holiday occurrence

**What to build:** A payroll administrator can install THR on the Indonesian payroll foundation, define one company holiday occurrence, calculate THR for an eligible monthly-paid worker with at least 12 months of service, and confirm a separate THR payslip with a stable calculation snapshot.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] The Community THR addon depends on `l10n_id_payroll` alone and does not require PPh 21, either BPJS addon, or payroll accounting.
- [x] A payroll user can create a company-owned holiday occurrence and process one eligible monthly-paid worker using an explicitly reviewed monthly wage basis.
- [x] The confirmed THR payslip records one month's reviewed wage basis and keeps its event, employee, source values, formula, amount, and company traceable in a frozen snapshot.
- [x] The calculation rejects a non-IDR company and does not create a second active payslip for the same worker and occurrence.
- [x] Public ORM/form workflow tests cover setup, calculation, confirmation, snapshot values, and company access. Runtime test execution is recorded below.

## Answer

Implemented the Community-only first THR workflow with an IDR guard, reviewed monthly wage basis, company holiday occurrence, separate payslip rule, and frozen confirmation snapshot. Payroll users can create and review event/wage inputs under allowed-company and employee/contract access restrictions. Context defaults cannot preapprove a wage basis. Duplicate active payslips are rejected before create or write; the database unique index remains as a race safeguard.

Static checks passed on the fix branch: `git diff --check`, the 88-character line limit, Python compilation in the Odoo 20 image, parsing of 4 XML files, and validation of 13 ACL CSV rows. The context-default test now calls ORM `create()` directly, and a public ORM test covers moving a draft payslip onto an already assigned occurrence.

Runtime verification uses a direct Odoo 20 CLI container and temporary PostgreSQL 16 container because the Testcontainers runner cannot access the nested Docker socket in this environment. The earlier 11-test run before these fixes had 1 failure and 1 error: the Form test stopped at a readonly field, and duplicate payslip creation reached the SQL unique constraint before application validation. A later fresh run of 21 tests before this fix had those same two T01 issues plus one T04 PKWTT departure/date error. The T01 code and tests have now been corrected; the full suite rerun after integration is pending, and the T04 departure/date case has a separate follow-up fix.

The direct verification command uses `odoo:20.0`, `postgres:16`, the Docker-visible repository mount at `/repo`, and:

```bash
odoo -c /etc/odoo/odoo.conf --db_host=thr-validation-pg \
  --db_user=odoo --db_password=odoo -d thr_validation_final \
  -i l10n_id_payroll_thr --test-enable \
  --test-tags /l10n_id_payroll_thr --stop-after-init \
  --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/repo
```

## Comments

- 2026-12-28: Fresh Odoo 20/PostgreSQL 16 integration run passed all 52
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors. This supersedes the
  pending-runtime note above for the merged T01–T04, T09, and T10 suite.
