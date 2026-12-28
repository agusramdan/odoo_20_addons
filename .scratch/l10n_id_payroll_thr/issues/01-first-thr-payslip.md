# 01: First THR payslip for one holiday occurrence

**What to build:** A payroll administrator can install THR on the Indonesian payroll foundation, define one company holiday occurrence, calculate THR for an eligible monthly-paid worker with at least 12 months of service, and confirm a separate THR payslip with a stable calculation snapshot.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] The Community THR addon installs with `l10n_id_payroll` alone and does not require PPh 21, either BPJS addon, or payroll accounting.
- [ ] A payroll user can create a company-owned holiday occurrence and process one eligible monthly-paid worker using an explicitly reviewed monthly wage basis.
- [ ] The confirmed THR payslip records one month's reviewed wage basis and keeps its event, employee, source values, formula, amount, and company traceable in a frozen snapshot.
- [ ] The calculation rejects a non-IDR company and does not create a second active payslip for the same worker and occurrence.
- [ ] Public ORM/form workflow tests cover addon installation, setup, calculation, confirmation, snapshot values, and company boundary.
