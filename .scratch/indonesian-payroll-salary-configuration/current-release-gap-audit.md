# Indonesian Payroll current-release gap audit

**Reviewed:** 2026-12-31
**Scope:** the accepted salary-configuration and statutory specs against the two-addon new-install package at `e395ee4`.

This is a static repository audit. It did not rerun Odoo tests. “Missing from the package” means a capability is not present in the current two-addon tree; it does not necessarily mean it was never implemented in a former standalone addon.

## Summary

- The latest release decision is reflected in [the main spec](./spec.md): only new databases are supported, and former addon identities have no compatibility or upgrade promise.
- The generic monthly salary-configuration slice is represented in `l10n_id_payroll`: editable monthly structure/rules, fixed monthly allowance results, employee deductions, employer costs, net pay, and company-selected proration. The related public-flow tests remain in the addon.
- The largest accepted-scope gap is Coretax: the earlier statutory roadmap accepted BPMP, BPA1, and BP21. The current consolidated tree contains only BPMP workflow code, and that workflow blocks production XML generation until a verified official layout is available. BPA1 and BP21 code was present in the former standalone Coretax addon but was not consolidated into the current package.
- Annual statutory values and annual legal reviews are explicit release gates, not missing calculation-engine features. The user confirmed that 2027 BPJS coverage needs reviewed official sources and effective-dated values, and 2027 THR coverage needs an applicable annual-guidance review.

## Status by area

| Area | Previous accepted scope | Current package | Classification |
| --- | --- | --- | --- |
| Monthly company salary setup | Editable Odoo monthly structure, basic wage, fixed allowances, deductions, separate employer costs, net pay, and company-configured proration | Implemented in `l10n_id_payroll`; issue 02–05 evidence and tests cover the public payroll flow | Shipped; static audit only |
| BPJS Kesehatan and Ketenagakerjaan | Contributions, reviews, adjustments, reversals/refunds, manual operations, bill reconciliation, and cross-company reports | Models, views, and tests exist in `l10n_id_payroll` | Shipped; static audit only |
| THR Keagamaan | Eligibility, wage review, snapshots, corrections, event reconciliation, and PPh bridges | Models, views, and tests exist in `l10n_id_payroll` | Shipped with explicit legal/tax gates below |
| PPh 21 | Resident employee workflows for supported permanent/non-permanent payment patterns, snapshots, and final-period reconciliation | Models, data, views, and tests exist in `l10n_id_payroll`; 2026 and 2027 PPh statutory versions are seeded | Shipped for the specified v1 population; other populations remain deferred |
| Coretax BPMP | Import-ready BPMP XML, immutable source batches, preflight, and manual outcomes | BPMP-only models/wizard exist, but the exporter raises a validation error without a verified production layout | Accepted capability is not production-available |
| Coretax BPA1 and BP21 | BPA1 final-period and BP21 non-permanent export were accepted after BPMP in the prior roadmap | Neither export model nor wizard exists in the current `l10n_id_payroll` tree. Their implementation files and tests existed in the former `l10n_id_payroll_pph21_coretax` addon before its removal | Accepted capability missing from consolidated package |
| Indonesian payroll accounting | Optional localized payroll accounting through `l10n_id_payroll_account` | Separate addon depends on core and OCA `payroll_account`; BPJS Kesehatan accounting bridge remains available | Shipped; static audit only |
| Former-addon database migration | Preserve data while consolidating legacy addon identities | User explicitly approved removing former identities and limiting support to new installs | Out of scope; not a pending feature |

The official [DJP XML catalog](https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml) currently lists BPMP, BP21, BPA1, and other Bupot template/converter pairs. Its page says it was updated 20 November 2026; the listed BPMP and BP21 converter dates are 17 April 2025 and their template dates are 7 November 2024, while BPA1's listed pair is dated 7 November 2024. Catalog presence does not independently validate this exporter's field mappings or prove that generated XML passes current Coretax validation. The [DJP upload guide](https://pajak.go.id/id/coretaxpedia/upload-xml-bupot) describes XML import as a manual eBupot step.

## Deferred or gated work from earlier specs

These items were intentionally not completed as automatic product behavior. They should not be mixed with the missing Coretax consolidation work:

1. **Annual BPJS data:** the shipped BPJS Kesehatan/Ketenagakerjaan XML data has no 2027 parameter rows. Review current official sources and add reviewed effective-dated values before claiming 2027 coverage. PPh 21 already has separate 2027 tables.
2. **Annual THR guidance:** the latest recorded legal review in `.scratch/Indonesian-payroll-thr/spec.md` is dated 2026-12-28 and says 2027 guidance was not yet available then. Refresh the source review before 2027 THR use.
3. **Unit-result THR under 12 months:** automatic averaging remains blocked until a current legal method is established. A documented manual exception with HR evidence, legal review reference, named reviewer, and period is supported.
4. **THR tax paths:** monthly-paid non-permanent THR requires a tax-role-reviewed classification. Separately paid THR for non-monthly non-permanent workers and former-employee PPh treatment remain blocked/outside PPh 21 v1 until a supported legal method and scope exist.
5. **BPJS file exchange:** manual portal operation tracking is the v1 decision. File import/export remains deferred until a current employer-specific template and validation path are verified; direct APIs and bank transfer are outside the chosen slice.

## Later roadmap candidates

The earlier statutory roadmap names these as future candidates, not commitments in the current package. The user chose to leave all four for later, after the accepted Coretax gap and annual release checks:

- PPh 26/non-resident taxpayers.
- Other recipient categories such as non-employees, pension recipients, and participants in activities.
- DTP and other special tax facilities.
- Employment termination severance/compensation and associated tax treatment.

The salary-configuration spec also excludes attendance/variable allowances, overtime, non-monthly generic wage calculation, automatic nationwide UMP/UMK import, bank transfers, and legacy database migration. Those are out of scope, not “missing” work, unless the destination is changed.

## Next decisions

The user confirmed that all three Coretax artifact workflows remain target scope, with per-artifact verification before production generation; the user also kept later statutory candidates deferred and made the 2027 BPJS/THR review an explicit release gate. See the [current-release alignment map](../indonesian-payroll-current-release-alignment/map.md) for the ticket record and artifact-verification work.
