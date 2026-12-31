# Indonesian Payroll current-release alignment

## Destination

Keep the current spec accurate for the two-addon, new-install-only release and establish a reviewable next-step backlog for accepted-scope gaps and deferred statutory work.

## Notes

- Odoo Community 20.0; the localized package is `l10n_id_payroll` plus optional `l10n_id_payroll_account`.
- Planning only: do not implement feature code in this map.
- Use the local specs, issues, ADRs, glossary, and current official agency sources. Distinguish missing package capabilities from legal release gates and deliberately deferred candidates.
- No legacy addon identity or existing-database migration is in scope.

## Decisions so far

- [Verify the two-addon new-install release](../indonesian-payroll-salary-configuration/issues/13-verify-upgrade-and-two-addon-release.md): the user authorized removal of former addon identities and scoped the release to new databases; no preserved-database upgrade is promised.
- [Decide the first Coretax export artifacts](../indonesian-payroll-statutory-roadmap/issues/03-decide-coretax-export-scope.md): the earlier statutory roadmap selected BPMP, BPA1, and BP21 for the first export tranche.
- [Keep the accepted Coretax export artifacts in the two-addon package](./issues/01-coretax-artifacts-in-current-package.md): retain all three outputs; independently validate each official artifact and mapping before enabling production generation.
- [Prioritize later statutory candidates](./issues/02-prioritize-later-statutory-candidates.md): keep all four candidate families for later; close the Coretax gap and annual release checks first.
- The [current-release gap audit](../indonesian-payroll-salary-configuration/current-release-gap-audit.md) compares those decisions with the present two-addon tree.

## Not yet specified

- If the artifact verification task exposes unsupported fields or population limits, turn those findings into artifact-specific decisions before implementation.

## Out of scope

- Migration or compatibility for databases using former localized addon identities; the user approved new-install-only support.
- Direct Coretax/PJAP submission, BPJS portal automation, bank transfers, and general-purpose payroll-engine replacement.
- [Later statutory candidates](./issues/02-prioritize-later-statutory-candidates.md): PPh 26/non-residents, other PPh recipient categories, DTP/special facilities, and termination severance/compensation are not part of this current-release alignment effort.
