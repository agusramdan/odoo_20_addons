# Consolidate Indonesian payroll capabilities into two addons

## Context

The earlier architecture made BPJS Kesehatan, BPJS Ketenagakerjaan, PPh 21, and THR separately installable business addons on a shared foundation. Their optional use by companies remains useful, but the package now has a two-addon technical boundary: one non-accounting localized payroll addon and one optional localized accounting addon. Consolidation must not make every statutory workflow active for every company.

## Decision

The steady-state Indonesian payroll package has exactly two technical addon names:

- `l10n_id_payroll` owns the shared foundation and every Indonesian payroll capability that does not require accounting. This includes salary configuration, BPJS Kesehatan, BPJS Ketenagakerjaan, PPh 21, THR, statutory employer/reporting scope, group reports, operations, reconciliations, exports, and cross-program bridges.
- `l10n_id_payroll_account` owns Indonesian payroll accounting integrations. It depends on `l10n_id_payroll` and OCA `payroll_account`.

The core addon must remain usable without `payroll_account` or `l10n_id_payroll_account`. The localized modules continue to use OCA's `payroll` and `payroll_account` engines; they do not replace or rename those engines. Putting optional bridge code in the core addon does not automatically configure or require those business workflows for every company.

## Migration contract

The current source tree has multiple legacy addon identities and no migration scripts. Its manifests being installable does not establish that an addon was published or installed in a customer database; that external state cannot be determined from this repository.

A new database uses the two-addon package directly. A disposable development database may be recreated only if no payroll history, company setup, or accounting records need to be retained. Any installed legacy database whose data must be retained requires a versioned, tested in-place upgrade migration before legacy addon identities are removed from supported upgrade artifacts. Uninstalling the legacy addons and installing the consolidated addons is not a supported substitute.

The upgrade must preserve payroll records and posted accounting entries and keep the configuration, snapshots, references, and history that point to them usable. Migration tooling and scripts must be validated against a representative database before the legacy names are removed. A temporary compatibility addon is allowed only if the chosen Odoo/OCA upgrade mechanism requires one; compatibility addons are not part of the steady-state two-addon package.

Until release/install state and the migration path have been verified, retain the existing addon identities for supported installations. Ticket 01 records the local inventory and evidence limitation; ticket 13 is the gate for end-to-end upgrade and release verification.

## Consequences

- Companies install the localized non-accounting suite through `l10n_id_payroll` and add `l10n_id_payroll_account` only when they use localized payroll accounting.
- Business setup remains company-selectable even though the non-accounting capabilities share one technical addon.
- Existing installations cannot be migrated by deleting the former addons and relying on a clean install. Their supported transition requires the verified upgrade migration described above.
