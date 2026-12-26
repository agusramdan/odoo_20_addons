# Odoo Add-ons

## `payroll` - Payroll

Odoo 20 add-on for managing employee payroll records, payslips, payroll structures, and salary rules.

- Add-on version: `20.0.1.0.0`
- License: LGPL-3
- Dependencies: `hr_holidays`, `mail`
- Location: `payroll/`
- Source: [dreispt/payroll, branch `20.0-payroll-model-rename`](https://github.com/dreispt/payroll/tree/20.0-payroll-model-rename/payroll)
- Source commit: `cba6bcb096fea453cac7629c599137bd7851cf75`

This branch uses the `payroll.*` model namespace and includes a pre-migration script for renaming models.

## `payroll_account` - Payroll Accounting

Odoo 20 add-on that connects payroll with accounting. Salary rules can be configured with debit and credit accounts, and payroll results can then be posted to accounting.

- Add-on version: `20.0.1.0.0`
- License: LGPL-3
- Dependencies: `payroll`, `account`
- Location: `payroll_account/`
- Source: [HeliconiaIO/payroll, branch `20.0-mig-payroll_account`](https://github.com/HeliconiaIO/payroll/tree/20.0-mig-payroll_account/payroll_account)
- Source commit: `a2a02286f3fc682071d578203cd090686b1e3325`

## Installation

Update the app list, then install Payroll and its accounting integration:

```bash
~/.agents/skills/odoo-devenv/odoo-ctl.sh update-list
~/.agents/skills/odoo-devenv/odoo-ctl.sh install payroll,payroll_account
```
