# Group PPh 21 history by employer NPWP

Status: accepted

## Context

An Indonesian legal employer can pay payroll through several branches identified by NITKU. In Odoo, those branches may be represented by different `res.company` records. PPh 21 annual and final-period calculations need the employee's complete history for the same withholding employer, while each payslip must retain the company and branch that paid the income.

Treating each Odoo company as a separate tax employer would restart the employee's PPh 21 history when the employee moves between branches under the same NPWP. Sharing payroll records without a tax-specific access boundary would also expose more company data than the calculation needs.

## Decision

The PPh 21 capability in `l10n_id_payroll` owns an employer profile identified by one NPWP. The profile links the Odoo companies and NITKU branches that pay income for that employer. A PPh 21 payslip result retains its paying company, paying NITKU, employee, tax period, and tax year.

The employer NPWP is normalized before profile lookup, uniqueness checks, and employer comparisons. An accepted legacy 15-digit badan NPWP and its equivalent 16-digit form (a leading `0` followed by the legacy digits) represent one employer identity. The canonical 16-digit value is the identity key. A 15-digit NPWP issued before 1 July 2024 remains valid on its original records; normalization is for internal identity matching and does not require changing the source document. The entered or displayed form may be retained for audit and presentation, but it does not create a second employer profile. NITKU identifies the paying branch or location for a period and is not part of the employer identity key.

The initial addon release has no previously persisted PPh 21 employer or prior-certificate records to convert. Store the canonical identity when those records are created or changed; this release does not include a backfill migration.

PPh 21 final-period reconciliation combines the employee's eligible income and prior withholding across companies linked to the same employer profile. A change to another NITKU under that NPWP does not start a new employer history. A different NPWP is a different employer profile; previous-employer data is entered from the employee's prior BPA1/BPA2 when the employee chooses to combine it.

NPWP values supplied for prior-employer BPA1/BPA2 inputs use the same normalization before comparison. If the prior and current employer NPWPs resolve to the same canonical identity, the input is same-employer history and must not be treated as a different prior employer.

Once a confirmed PPh 21 calculation snapshot references an employer profile, that profile's canonical NPWP identity is immutable. A 15-to-16-digit representation change resolves to the same canonical identity. A correction that identifies a genuinely different employer requires a separate profile and an explicit correction or recalculation flow; it must not reassign finalized history by editing the referenced profile.

A PPh-specific access group can aggregate tax history only for employer profiles and linked companies within its assigned scope. Existing company access continues to control ordinary payslip access. The employer profile and cross-company aggregation remain PPh 21-specific behavior within `l10n_id_payroll`; generic foundation models do not acquire tax-specific behavior.

PPh 21 is part of `l10n_id_payroll` and has no dependency on BPJS or THR workflows being configured for a company. It identifies tax-relevant result lines through stable semantic result kinds and maps them to tax treatment.

## Consequences

- A company and branch must be linked to exactly one applicable PPh 21 employer profile and NITKU for a payroll period before PPh 21 calculation can proceed.
- Employer profiles are unique by canonical NPWP, so legacy and 16-digit representations of the same NPWP cannot split an employee's history across profiles.
- Company mapping errors must stop calculation instead of silently omitting another branch's history.
- Cross-company PPh access must be explicit, auditable, and limited to linked employer profiles.
- The same-NPWP model supports branch moves without transferring or duplicating employee tax history.
- Confirmed snapshots keep their employer identity stable; NITKU remains period-specific paying-branch context and never partitions employer history.
- Different-NPWP transfers require explicit prior-employer certificate inputs and remain separate from same-employer aggregation.
- Optional BPJS integrations can expose tax-relevant results without making any BPJS addon a dependency of PPh 21.

## Alternatives considered

- **Use each `res.company` as the tax employer.** This cannot represent one legal employer across multiple Odoo companies and would split the employee's tax-year history by branch.
- **Manually carry year-to-date values between companies.** This duplicates data and makes it difficult to preserve the source company, NITKU, and calculation history.
- **Put NPWP grouping in generic foundation models.** This would make the shared foundation own PPh-specific identity and access behavior, contrary to ADR 0010.

## References

These sources establish the NPWP formats and branch identifiers used by this decision. Canonical profile-key normalization and snapshot immutability are design decisions of this ADR.

- [PMK 112/PMK.03/2022, as amended by PMK 136/2023 (official consolidated text)](https://jdih.kemenkeu.go.id/download/b0704e44-4871-4180-a453-ad3246d7a8bd/PMK%20112%202022.pdf) — Pasal 7 ayat (1)–(2) maps legacy 15-digit badan NPWP to the 16-digit form by adding a leading `0`; Pasal 9 and Pasal 11 address NITKU for branch locations; Pasal 13 preserves the validity of qualifying 15-digit NPWP entries issued before 1 July 2024.
- [DJP Coretaxpedia: Apa itu TKU](https://www.pajak.go.id/id/coretaxpedia/apa-itu-tku) — explains the central NPWP and branch NITKU model, including their use on PPh 21 withholding certificates.
- [DJP Coretaxpedia: Pencantuman NITKU pada bukti potong](https://pajak.go.id/id/coretaxpedia/pencantuman-nitku-pada-bukti-potong) — explains that the paying branch's NITKU is recorded on the PPh 21 withholding certificate.
