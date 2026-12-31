# Use OCA country prefixes for Indonesian payroll add-ons

## Context

OCA localization add-ons use the `l10n_CC_` country-code prefix. Indonesian payroll technical names retain the `l10n_id_` prefix. The two-addon product boundary is set by [ADR 0010](./0010-keep-indonesian-payroll-features-independent.md).

## Decision

The only localized technical addon names in this release are:

- `l10n_id_payroll` for Indonesian payroll capabilities that do not require accounting.
- `l10n_id_payroll_account` for optional Indonesian payroll accounting integrations.

The user explicitly scoped this release to new databases and authorized removal of the former localized addon identities. No upgrade or compatibility path for databases using the former identities is provided. If an installed database later needs its records retained, that work must be separately planned and validated as a migration project.

## Consequences

- The package metadata and addon directories expose only the two target localized names.
- The `l10n_id_` country prefix remains consistent with OCA localization naming.
- Removing legacy identities is safe only within the user-approved new-install-only scope; it does not claim to migrate or preserve data from a former addon installation.

## Reference

[OCA Contribution Guidelines, module naming and migration](https://github.com/OCA/odoo-community.org/blob/master/website/Contribution/CONTRIBUTING.rst).
