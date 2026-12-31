# Consolidate Indonesian payroll capabilities into two addons

## Context

BPJS Kesehatan, BPJS Ketenagakerjaan, PPh 21, and THR remain optional business capabilities for a company, but the product has a two-addon technical boundary: one localized payroll addon and one optional localized accounting addon. Consolidation must not make every statutory workflow active for every company.

## Decision

The Indonesian payroll package has exactly two technical addon names:

- `l10n_id_payroll` owns the shared foundation and every Indonesian payroll capability that does not require accounting. This includes salary configuration, BPJS Kesehatan, BPJS Ketenagakerjaan, PPh 21, THR, statutory employer/reporting scope, group reports, operations, reconciliations, exports, and cross-program bridges.
- `l10n_id_payroll_account` owns Indonesian payroll accounting integrations. It depends on `l10n_id_payroll` and OCA `payroll_account`.

The core addon remains usable without `payroll_account` or `l10n_id_payroll_account`. The localized modules use OCA's `payroll` and `payroll_account` engines; they do not replace or rename those engines. Business capabilities remain company-configurable even though they share one technical addon.

## Release and migration scope

The user confirmed that no database or release using the former localized addon identities needs to be preserved. This release supports new databases only. It removes the former localized addon directories and package dependencies and provides no in-place upgrade or compatibility path from those identities.

Any later request to retain data from a database using the former identities requires a separately scoped migration project. That project is outside this release and must not be inferred from a clean installation.

## Consequences

- Companies install non-accounting Indonesian payroll capabilities through `l10n_id_payroll` and add `l10n_id_payroll_account` only when they use localized payroll accounting.
- Company setup remains selective even though non-accounting capabilities share one technical addon.
- Existing databases that installed former addon identities are outside this release's support scope. They need separate migration work if their records later need to be retained.
