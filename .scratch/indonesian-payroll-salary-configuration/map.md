# Indonesian Payroll Salary Configuration — implementation map

## Accepted direction

- Use Odoo Payroll's existing salary-structure and salary-rule engine.
- Provide an editable Indonesian monthly structure for monthly salaried employees, covering basic wage, fixed monthly allowances, employee deductions, and net pay.
- Let each company select and edit proration behavior on its own salary structure.
- Consolidate non-accounting Indonesian payroll capabilities in `l10n_id_payroll` and accounting integrations in `l10n_id_payroll_account`.
- Keep company-specific setup optional; installing the localized payroll addon does not automatically enable every statutory workflow.
- Use one public Payroll Form/ORM integration seam, as approved by the user.

## Ticket frontier

- None; all implementation tickets 01–13 are resolved for the approved new-install-only scope.

## Planning history

The prior Wayfinder questions and answers are preserved in [planning/](./planning/). The accepted product spec remains [spec.md](./spec.md).

## Decisions so far

- Ticket 01 recorded the original inventory and migration question: [answer](./issues/01-define-addon-migration-path.md#answer). The user later confirmed no former release or database needs preservation and authorized removing legacy identities for a new-install-only release.
- Ticket 02 resolved company-scoped monthly structure setup and reuse: [answer](./issues/02-company-monthly-salary-structure.md#answer). Re-running setup returns the existing company structure without duplicating or overwriting its customized rule and category.
- Ticket 03 resolved fixed allowance results on monthly payslips: [answer](./issues/03-fixed-allowances-on-monthly-payslips.md#answer). Integration is at `c9ece70`; the combined fixed-allowance and monthly-structure selector passed 11 tests on Odoo 20/PostgreSQL 16 with 0 failures or errors.
- Ticket 04 resolved company-configurable employee deductions, separate employer costs, and net pay: [answer](./issues/04-company-deductions-and-net-pay.md#answer). Integrated at `fe0d8e3`; the supplied full Odoo 20/PostgreSQL 16 suite passed 337 tests with 0 failures or errors.
- Ticket 05 resolved company-selected proration for basic wage and fixed allowances: [answer](./issues/05-configured-proration.md#answer). The company owns an editable hidden PRORATION rule; a company-specific expression is configured through the normal salary-rule model in the payslip test. Odoo logged `l10n_id_payroll: 424 tests` and `web: 6 tests`; the overall result line was `0 failed, 0 error(s) of 350 tests`.
- Ticket 06 consolidated BPJS Kesehatan into `l10n_id_payroll`: [answer](./issues/06-consolidate-bpjs-kesehatan.md#answer). The integration is at `6d7573d`; Odoo 20/PostgreSQL 16 verification passed with 142 addon tests and 6 web tests.
- Ticket 07 consolidated BPJS Ketenagakerjaan into `l10n_id_payroll`: [answer](./issues/07-consolidate-bpjs-ketenagakerjaan.md#answer). Merged at `bf06f66`; the full Odoo 20/PostgreSQL 16 suite passed 261 tests without failures or errors.
- Ticket 08 consolidated THR Keagamaan workflows into `l10n_id_payroll`: [answer](./issues/08-consolidate-thr-keagamaan.md#answer). Merged at `d5733c7`; the full Odoo 20/PostgreSQL 16 suite passed 336 tests without failures or errors. This unblocks ticket 11's PPh 21 bridge work.
- Ticket 09 consolidated PPh 21 workflows into `l10n_id_payroll`: [answer](./issues/09-consolidate-pph21.md#answer). Integration is at `b7b3477`; the supplied suite reported 228 core tests and 6 web tests without failures or errors, and the legacy PPh shim install passed at the time. T13 removes that compatibility hook because former identities are outside this release.
- Ticket 10 consolidated the BPMP Coretax audit workflow into `l10n_id_payroll`: [answer](./issues/10-consolidate-coretax-workflow.md#answer). Integrated at `5368eae` (`147ace4` feature commit); production XML stays guarded pending independent verification of official DJP artifacts. The supplied Odoo 20/PostgreSQL 16 evidence reports 349 full-suite tests with 0 failures or errors, plus 12 BPMP-focused tests.
- Ticket 12 kept Indonesian payroll accounting optional by moving the integrations to `l10n_id_payroll_account`: [answer](./issues/12-optional-payroll-accounting.md#answer). Integrated at `4c12f9b`; the Odoo 20/PostgreSQL 16 base-only check passed 4 tests and the accounting addon suite passed 14 addon plus 6 web tests, with 0 failures or errors. Its earlier migration-gate wording is superseded by the user's new-install-only decision.
- Ticket 11 kept the BPJS Kesehatan, BPJS Ketenagakerjaan, and THR PPh 21 bridges in `l10n_id_payroll`: [issue](./issues/11-consolidate-cross-program-bridges.md). Integrated at `f77d3cd`; the focused bridge suite reported 3 tests with 0 failures/errors. The full regression reported 0 failures/errors, but its module counts (429 core plus 6 web) conflict with the final aggregate count (353 post-tests), so the count needs caution.
- Ticket 13 resolved: the user authorized a new-install-only release with the 17 former localized addon identities removed. Fresh Odoo 20/PostgreSQL 16 runs through the skill's documented Docker CLI fallback reported zero failures/errors for core (aggregate 353; module stats 429 core plus 6 web, discrepant) and accounting (aggregate 14; module stats 14 addon plus 6 web). The official Testcontainers runner remained UNKNOWN_ERROR during provisioning/image build; no preserved-database upgrade was run by user-approved scope.

## Release gate

Ship only `l10n_id_payroll` and optional `l10n_id_payroll_account` for new databases. Former identities and their data are outside this release; any future retention request needs a separate migration project.
