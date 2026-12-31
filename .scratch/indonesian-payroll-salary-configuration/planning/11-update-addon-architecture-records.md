# 11. Update ADRs and package design

Type: task
Blocked by: 10

## Goal

Record the accepted two-addon architecture and migration contract in the
repository's ADRs and feature specifications.

## Scope

- Supersede ADR-0010's independent business-addon installation decision.
- Update ADR-0011's list of technical addon names while preserving its OCA
  country-prefix rationale.
- Record the responsibility boundary between `l10n_id_payroll` and
  `l10n_id_payroll_account`.
- Include the migration and upgrade commitment selected in issue 10.

## Acceptance

The ADRs, manifests planned by the feature map, and migration policy describe
the same two-addon package boundary.
