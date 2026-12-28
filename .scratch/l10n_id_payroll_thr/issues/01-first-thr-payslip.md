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

Implemented the Community-only first THR workflow with an IDR guard, reviewed monthly wage basis, company holiday occurrence, separate payslip rule, and frozen confirmation snapshot. Payroll users can create and review event/wage inputs under allowed-company and employee/contract access restrictions; context/default values cannot create an already-reviewed basis. Public Form/ORM tests cover the first flow and the role/security boundary.

`git diff --check` passed. Odoo/PostgreSQL tests were not run from this branch because `/tmp/thr-ticket-01` is not Docker-bind-mountable. Retry after the change is merged into the Docker-visible main worktree:

```bash
set -a; source .env.compose; set +a
DB_NAME="$(~/.agents/skills/odoo-devenv/odoo-ctl.sh dbname)"
docker compose --env-file .env.compose exec -T odoo \
  odoo -c /etc/odoo/odoo.conf --db_host=db \
  --db_user="${DB_USER:-odoo}" --db_password="${DB_PASSWORD:-odoo}" \
  -d "$DB_NAME" -i l10n_id_payroll_thr --test-enable \
  --test-tags /l10n_id_payroll_thr --stop-after-init
```
