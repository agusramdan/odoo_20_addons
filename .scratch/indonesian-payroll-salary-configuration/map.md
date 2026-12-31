# Indonesian Payroll Salary Configuration — implementation map

## Accepted direction

- Use Odoo Payroll's existing salary-structure and salary-rule engine.
- Provide an editable Indonesian monthly structure for monthly salaried employees, covering basic wage, fixed monthly allowances, employee deductions, and net pay.
- Let each company select and edit proration behavior on its own salary structure.
- Consolidate non-accounting Indonesian payroll capabilities in l10n_id_payroll and accounting integrations in l10n_id_payroll_account.
- Keep company-specific setup optional; installing the localized payroll addon does not automatically enable every statutory workflow.
- Use one public Payroll Form/ORM integration seam, as approved by the user.

## Ticket frontier

- [01: Define the supported two-addon migration path](./issues/01-define-addon-migration-path.md) — can start immediately.
- [02: Provide a company-owned monthly salary structure](./issues/02-company-monthly-salary-structure.md) — can start immediately.

## Later tickets

- [03: Apply fixed allowance entitlements to monthly payslips](./issues/03-fixed-allowances-on-monthly-payslips.md) — blocked by 02.
- [04: Configure employee deductions and calculate net pay](./issues/04-company-deductions-and-net-pay.md) — blocked by 03.
- [05: Apply the company-selected proration rule](./issues/05-configured-proration.md) — blocked by 04.
- [06: Keep BPJS Kesehatan workflows in the payroll addon](./issues/06-consolidate-bpjs-kesehatan.md) — blocked by 01.
- [07: Keep BPJS Ketenagakerjaan workflows in the payroll addon](./issues/07-consolidate-bpjs-ketenagakerjaan.md) — blocked by 01 and 06.
- [08: Keep THR Keagamaan workflows in the payroll addon](./issues/08-consolidate-thr-keagamaan.md) — blocked by 01 and 06.
- [09: Keep PPh 21 workflows in the payroll addon](./issues/09-consolidate-pph21.md) — blocked by 01.
- [10: Keep the manual Coretax export workflow available](./issues/10-consolidate-coretax-workflow.md) — blocked by 09.
- [11: Keep PPh 21 bridges with BPJS and THR](./issues/11-consolidate-cross-program-bridges.md) — blocked by 06, 07, 08, and 09.
- [12: Keep Indonesian payroll accounting optional](./issues/12-optional-payroll-accounting.md) — blocked by 06.
- [13: Verify the upgrade path and two-addon release](./issues/13-verify-upgrade-and-two-addon-release.md) — blocked by 01–12.

## Planning history

The prior Wayfinder questions and answers are preserved in [planning/](./planning/). The accepted product spec remains [spec.md](./spec.md).

## Release gate

Do not remove or rename the current localized addon identities from supported installations until ticket 01 establishes the installed/released state and ticket 13 verifies the selected migration path.
