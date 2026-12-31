# BP21 official source and mapping review

Reviewed 2026-12-31 for release-readiness ticket 03. The review used the files linked from the official DJP Coretax XML catalog, not synthetic fixtures.

## Official artifact identity

- Catalog: [DJP Coretax SPT Tahunan XML templates](https://www.pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml)
- BP21 template: `bp21.xml` from the BP21 template archive, catalog entry dated 2024-11-07; linked at [the official BP21 template entry](https://www.pajak.go.id/media/bp21-685e38ad).
- BP21 converter workbook: catalog entry dated 2025-04-17; linked at [the official BP21 converter entry](https://www.pajak.go.id/media/bp21-excel-to-xml-v-4-7c6bca5f).
- Template archive SHA-256: `0cda03753cf7c9985358ed68c302e86c53c88a4e7640db55bc8b5504a1aa6f12`.
- Converter workbook SHA-256: `511bec3d57f61f2273112fdbae66b373be372df12c3ae13146d8373d1ca840cf`.
- The archive's `bp21.xml` has a `Bp21Bulk` root and `ListOfBp21/Bp21` rows. The workbook's `xl/xmlMaps.xml` contains the BP21 XSD; `xl/tables/table1.xml` contains the XML map paths. Review compares those exact ordered fields and mapping paths, then validates the template and generated XML against the embedded XSD.

Only this checksum pair is registered in `VERIFIED_LAYOUTS`. A different or modified upload cannot be reviewed as a compatible layout, and a draft or unmatched pair cannot enable production generation.

## BP21 XML field mapping

| Official BP21 row field | Supported source |
| --- | --- |
| `TaxPeriodMonth` | Confirmed snapshot `tax_period.month` |
| `TaxPeriodYear` | Confirmed snapshot `tax_year` |
| `CounterpartTin` | Reviewed recipient 16-digit NIK/NPWP from the confirmed snapshot; missing/invalid recipient tax IDs block the row |
| `IDPlaceOfBusinessActivityOfIncomeRecipient` | Explicit recipient NITKU from the employee tax profile, copied into the immutable calculation snapshot with its source-record reference and reviewed flag. It is never derived from the tax ID or a suffix. Blank, unreviewed, malformed, or nonmatching NITKU blocks the row. |
| `StatusTaxExemption` | Reviewed snapshot PTKP code (`TK/0` through `TK/3`, `K/0` through `K/3`) |
| `TaxCertificate` | `N/A` for the supported no-facility scope. DTP and other special facilities are outside this release and are not represented as supported rows. |
| `TaxObjectCode` | Monthly: `21-100-35`. Daily, weekly, unit, and job completion: `21-100-24` when daily gross is at most IDR 2,500,000, otherwise `21-100-30`. Weekly, unit, and job-completion rows require valid workday and average-daily-gross context. |
| `Gross` | Confirmed snapshot taxable gross in whole IDR |
| `Deemed` | `50` for a supported Article 17 half-base result; otherwise `100` |
| `Rate` | Effective percentage calculated from snapshot withholding, gross, and deemed basis, with decimal arithmetic |
| `Document` | Per-snapshot document type selected from the converter XSD enumeration |
| `DocumentNumber` | Per-snapshot reference entered in the export form |
| `DocumentDate` | Per-snapshot source document date entered in the export form |
| `IDPlaceOfBusinessActivity` | Confirmed snapshot payer NITKU |
| `WithholdingDate` | Confirmed snapshot payment date |

All 15 required BP21 row schema fields have an explicit mapping for included rows. The row preflight blocks unsupported employee categories, tax IDs, recipient or payer identifiers, periods, payment methods/calculation methods, invalid workday context, and inconsistent tax amounts. The export form requires one complete source-document reference for every included snapshot. Users must opt in to a partial batch before any batch with blocked rows can be generated.

## Supported payment coverage

- Monthly non-permanent monthly TER: `21-100-35`, `Deemed=100`.
- Daily non-permanent daily TER: daily gross determines `21-100-24` versus `21-100-30`, `Deemed=100`.
- Daily non-permanent Article 17 half-base: same daily-gross code boundary, `Deemed=50`.
- Weekly, by-unit, and job-completion daily TER: validated workdays and average daily gross determine the non-monthly code, `Deemed=100`.
- Weekly, by-unit, and job-completion Article 17 half-base: validated workdays and average daily gross determine the non-monthly code, `Deemed=50`.

Permanent employees, invalid/no recipient tax ID, absent recipient NITKU provenance, DTP/special facilities, unsupported calculation methods, non-IDR amounts, missing source documents, and invalid or refunded source snapshots remain blocked. No Coretax or PJAP request is made.
