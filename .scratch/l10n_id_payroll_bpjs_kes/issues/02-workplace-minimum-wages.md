# 02. Workplace minimum-wage references

Status: resolved
Type: task
Blocked by: 01

## Goal

Let each company maintain the applicable UMP or UMK reference for its workplaces and effective periods in the shared payroll foundation.

## Scope

- Record the applicable reference by company, workplace, type, value, and effective period. Payroll Managers select whether UMP or UMK applies.
- Store UMP and UMK amounts in IDR and provide their applicable dated values to consuming addons without automatic currency conversion.
- Keep company/workplace selection explicit. Do not infer that UMK is absent merely because a record is missing, and do not require a complete national locality dataset.
- Reject invalid values and prevent an ambiguous applicable selection from being silently used. Preserve the ability to resolve historical periods.

## Acceptance checks

- Two workplaces or companies can select different dated UMP/UMK references without changing one another's applicable values.
- A reference can be resolved for its effective period and does not silently apply to a period for which no value was configured.
- Missing UMK data does not automatically cause an UMP to be treated as applicable.
- References remain denominated in IDR even when the foundation is installed for a company with a different currency.
- Restricted users cannot read or modify another company's workplace configuration through the new records.

## Tests

Use the base-only Odoo test configuration. Cover reference type and period selection, missing and conflicting data, invalid values, IDR denomination, company isolation, and historical resolution.

Reference: [full specification](../spec.md).

## Answer

- Fast-forward merged commit `6ed14c82ecd385a81e3f535d6065926cdb2dce05` into `20.0-bpjs-kesehatan-integration-03d3ncrq`.
- Native isolated Odoo 20/PostgreSQL 16 run: exit 0, 20 tests, zero failures or errors. `payroll` and `l10n_id_payroll` were installed, `account` was uninstalled, and cleanup completed.
- Testcontainers run: 20 tests observed, zero failures or errors, cleanup `PASS`; overall result `UNKNOWN_ERROR`.
- A separate 146-case runner self-test attempt had 8 failures and 2 errors due to missing `uv` and path assumptions. These were runner self-tests, not addon tests.
- The concurrency race passed. The no-op exclusion mutation failed as intended, and its fixtures were cleaned up.
