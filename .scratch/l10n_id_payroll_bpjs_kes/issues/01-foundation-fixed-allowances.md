# 01. Shared payroll foundation and fixed allowances

Status: resolved
Type: task

## Goal

Introduce **l10n_id_payroll** as an independently installable Indonesian payroll foundation and make full monthly fixed-allowance entitlements reusable by company salary rules.

## Scope

- Depend on the existing payroll addon without requiring payroll accounting or the Indonesian accounting localization.
- Store named fixed-allowance entitlements on employee contract versions. Support a fixed monetary amount and a percentage of the contract's monthly basic wage.
- Expose full monthly entitlement values to salary-rule configurations, with effective contract-version history and appropriate company access.
- Treat the existing contract wage as the basic wage for this agreed workflow. Do not create a complete payroll structure or automatic basic-salary, allowance-payment, proration, or net-pay rules.
- Support companies with different currencies; the foundation itself must not impose the BPJS IDR restriction.

## Acceptance checks

- The addon installs and its allowance data and helpers work with payroll installed and accounting absent.
- A contract with an Rp8,000,000 basic wage, a 10% fixed allowance, and an Rp200,000 fixed allowance exposes full monthly allowances totaling Rp1,000,000.
- A later contract version can hold different entitlements without rewriting the earlier version's values.
- A company can use the foundation with its own currency and payroll structure. Installing it does not create an unintended wage payment.
- Payroll users cannot access another company's restricted employee or allowance data through the new records or helpers.

## Tests

Use the confirmed Odoo workflow and an isolated test database. Exercise fixed and percentage values, version history, company access, currency independence, and installation without accounting. Do not rely on demo salary structures.

Reference: [full specification](../spec.md).

## Answer

- Merged commit `d5fb8ce40150f096ee1cb45652a916c1914f612e` into `20.0-bpjs-kesehatan-integration-03d3ncrq` by fast-forward.
- Native isolated Odoo 20/PostgreSQL 16 run: 10 observed tests, zero failures or errors, exit 0. `payroll` and `l10n_id_payroll` were installed; `account` was uninstalled.
- Testcontainers run: 10 observed tests, zero errors, and cleanup `PASS`; the overall result was `UNKNOWN_ERROR`.
