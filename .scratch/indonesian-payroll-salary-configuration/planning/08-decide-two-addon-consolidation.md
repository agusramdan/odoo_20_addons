# 08. Decide two-addon consolidation

Status: resolved
Type: grilling
Blocked by: None

## Question

The user requests only two Indonesian addon technical names:
`l10n_id_payroll` and `l10n_id_payroll_account`. How should business-feature
availability and accounting ownership work within that package boundary?

## Existing decision to reopen

ADR-0010 requires BPJS Kesehatan, BPJS Ketenagakerjaan, PPh 21, and THR to be
independently installable. ADR-0011 names separate `l10n_id_*` business addons.
The requested two-addon structure replaces those package boundaries and may
require a technical migration plan for databases already using them.

## Decide

- The impact on existing addon names and installed databases is tracked in
  issues 09 and 10.

## Answer

- The user selected exactly two localization addons: `l10n_id_payroll` and
  `l10n_id_payroll_account`.
- `l10n_id_payroll` contains all non-accounting Indonesian payroll
  capabilities. Companies configure the features they use.
- `l10n_id_payroll_account` contains Indonesian payroll accounting
  integrations.
- This replaces the independent business-addon installation decision in
  ADR-0010. ADR updates and migration planning remain separate work.
