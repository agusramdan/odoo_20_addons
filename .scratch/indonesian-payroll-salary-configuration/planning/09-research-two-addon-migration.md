# 09. Research two-addon migration impact

Type: research
Blocked by: 08

## Question

What current localized addon identities, dependencies, models, XML identifiers,
and released database states are affected by consolidating the suite into
`l10n_id_payroll` and `l10n_id_payroll_account`?

## Inspect

- Every localized addon manifest and dependency edge in the current repository.
- Which technical names and model/XML identifiers exist in commits, release
  tags, published packages, or documented installations.
- Which payroll/accounting integrations belong in each of the two requested
  module boundaries.
- Odoo upgrade constraints for moving model and XML records between modules.

## Output

Provide a current-to-target module inventory and identify whether existing
installations require compatibility modules, data migration, or a clean
reinstall. Do not rename or move addon code in this research issue.
