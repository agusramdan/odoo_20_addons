# Use OCA country prefixes for Indonesian payroll add-ons

## Context

OCA localization add-ons use the `l10n_CC_` country-code prefix. Indonesian payroll technical names retain the `l10n_id_` prefix. The two-addon product boundary is set by [ADR 0010](./0010-keep-indonesian-payroll-features-independent.md).

## Decision

The target package's only localized technical addon names are:

- `l10n_id_payroll` for Indonesian payroll capabilities that do not require accounting.
- `l10n_id_payroll_account` for optional Indonesian payroll accounting integrations.

The current repository still contains legacy feature-specific names. Their mapping into the two target addons is recorded in [ticket 01](../../.scratch/indonesian-payroll-salary-configuration/issues/01-define-addon-migration-path.md). The prefix rationale does not make those existing names safe to remove.

## Migration contract

The local repository has no release tags or addon migration scripts, and it does not contain a customer database inventory or package publication record. Some feature docs describe individual development addons as unreleased; this does not determine the publication or installation state of the whole package.

A fresh database uses the target names. A database with installed legacy addons and data to retain must use a tested, versioned in-place upgrade migration before the old identities are removed from supported upgrade artifacts. Do not uninstall the legacy addons and reinstall the target package as a data-preserving upgrade. A temporary compatibility addon may be used only if the selected upgrade mechanism requires it; it is not part of the final two-addon boundary. Keep legacy names available to supported installations until release/install state and the migration have been verified through ticket 13.

## Reference

[OCA Contribution Guidelines, module naming and migration](https://github.com/OCA/odoo-community.org/blob/master/website/Contribution/CONTRIBUTING.rst).
