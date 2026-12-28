# Odoo Add-ons

## `payroll` - Payroll

Odoo 20 add-on for managing employee payroll records, payslips, payroll structures, and salary rules.

- Add-on version: `20.0.1.0.0`
- License: LGPL-3
- Dependencies: `hr_holidays`, `mail`
- Location: `payroll/`
- Source: [OCA/payroll PR #325](https://github.com/OCA/payroll/pull/325), module subdirectory `payroll`; declared in `test-requirements.txt`.

This branch uses the `payroll.*` model namespace and includes a pre-migration script for renaming models.

## `payroll_account` - Payroll Accounting

Odoo 20 add-on that connects payroll with accounting. Salary rules can be configured with debit and credit accounts, and payroll results can then be posted to accounting.

- Add-on version: `20.0.1.0.0`
- License: LGPL-3
- Dependencies: `payroll`, `account`
- Location: `payroll_account/`
- Source: [OCA/payroll PR #319](https://github.com/OCA/payroll/pull/319), module subdirectory `payroll_account`; declared in `test-requirements.txt`.

## OCA-style Python packaging

Each local addon has a `pyproject.toml` using the `whool` build backend, following
the OCA addon packaging pattern. `setup/_metapackage/pyproject.toml` declares a
versioned aggregate package for the local addons. The OCA Payroll dependencies
used by local Odoo testing remain defined in `test-requirements.txt`.

## Installation

Fetch the LGPL test addons referenced by `test-requirements.txt` into the
repository root when preparing a local Odoo environment:

```bash
./getdeps.sh
```

The downloaded `payroll/` and `payroll_account/` directories and `.deps/`
source markers are ignored by Git. The script fetches the PR refs from
`test-requirements.txt`, records their resolved commits, and refuses to
overwrite existing directories if their source or contents differ.

Update the app list, then install Payroll and its accounting integration:

```bash
~/.agents/skills/odoo-devenv/odoo-ctl.sh update-list
~/.agents/skills/odoo-devenv/odoo-ctl.sh install payroll,payroll_account
```
