# 01: Enable verified Coretax BPMP export

**What to build:** A tax administrator can prepare an import-ready BPMP XML batch from confirmed ordinary monthly PPh 21 snapshots for permanent employees, review blocked rows, and record the manual Coretax outcome.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Independently verify the current official DJP BPMP template/converter pair and the Odoo field mappings for the supported permanent monthly snapshots; retain source identity and checksums.
- [x] Keep production generation blocked until the official pair and mappings pass review; synthetic fixtures do not enable compatibility.
- [x] Generate XML that passes the reviewed artifact's validation rules, with preflight blockers and explicit partial-batch handling.
- [x] Preserve exact source snapshots, XML checksum, template identity, generation user/time, and append-only manual import/issuance/rejection/correction/cancellation references.
- [x] Test enabled and blocked behavior through the public Payroll Form/ORM workflow; make no Coretax or PJAP request.

## Comments

- Reviewed the current DJP catalog at https://www.pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml and retrieved the linked template (2024-11-07) and converter workbook (2025-04-17). Template URL: https://www.pajak.go.id/media/bpmp-043e3dc2. Converter URL: https://www.pajak.go.id/media/bpmp-excel-to-xml-v-3-0d913cdb.
- SHA-256: template `d4973f18262cef8a0548be1e9b6e7c05fa844ae18360a15c456bc95cd27cbfb3`; converter `2170302c6a210a98ef5edacf32c803d3b4c413a8a18a8abcc0c338e6fdd52b09`. The converter workbook field XPath map and embedded XSD were checked against the template's `bpmp.xml`; generated output is validated against that XSD.
- Supported mappings: `employer_npwp` to `TIN`; tax month/year to `TaxPeriodMonth`/`TaxPeriodYear`; domestic resident status to `CounterpartOpt`; `tax_id_number` to `CounterpartTin`; passport is empty; `ptkp_code` to `StatusTaxExemption`; `bpmp_position` to `Position`; facility `N/A`; object code `21-100-01`; `taxable_gross` to `Gross`; `ter_rate_percent` to `Rate`; `nitku` to `IDPlaceOfBusinessActivity`; `payment_date` to `WithholdingDate`. Snapshot eligibility checks also gate category and calculation method. `withholding_amount` has no XML element in this converter layout. Other residency/facility/object-code combinations remain unsupported; the template's separate `ETC` sample row does not validate against the converter XSD's `ECT` enumeration and is not emitted.
- Targeted Odoo 20 BPMP test class passed on PostgreSQL 16: 13 post-tests, 0 failures, 0 errors. Generation was tested through the Payroll Form/ORM workflow. No Coretax or PJAP request was made.
