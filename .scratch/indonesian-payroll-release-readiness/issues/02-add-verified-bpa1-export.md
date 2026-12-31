# 02: Add verified Coretax BPA1 final-period export

**What to build:** A tax administrator can prepare an import-ready BPA1 XML batch from supported confirmed permanent-employee final-period PPh 21 snapshots and record the manual Coretax outcome.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Independently verify the current official DJP BPA1 template/converter pair and the Odoo field mappings for supported final-period snapshots; retain source identity and checksums.
- [x] Keep production generation blocked until the official pair and mappings pass review; synthetic fixtures do not enable compatibility.
- [x] Preflight missing or invalid identifiers, tax object codes, periods, and source values; clearly identify blocked rows and any explicitly approved partial batch.
- [x] Preserve exact source snapshots, XML checksum, template identity, generation user/time, and append-only manual Coretax outcomes and document references.
- [x] Test supported and blocked final-period cases through the public Payroll Form/ORM workflow; make no Coretax or PJAP request.

## Comments

Official-file review (2026-12-31): the current DJP catalog is <https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml>. Its BPA1 links resolve to the template <https://www.pajak.go.id/media/bpa1-9e30156d> and converter workbook <https://www.pajak.go.id/media/bpa1-excel-to-xml-182c0d0f>; both are dated 2024-11-07 in the catalog. The downloaded template is 890 bytes, SHA-256 `8b76a89fa89c1c1d8ded0d37da2d2f0fe8ff937370cf9055bd352a0e9f61d4db`; the converter is 24,485 bytes, SHA-256 `db04e44a78b0f0411b647e2f927665c2e606bc19318e5027268119ce51ff4284`. The files match the historical local BPA1 fixtures byte-for-byte. The template contains the actual `A1Bulk/TIN/ListOfA1/A1` structure; the workbook's XML map, table XPath map and embedded XSD all confirm the same ordered 27-field A1 layout. Rendering is pinned to this pair and validated against that XSD.

The snapshot mapping uses confirmed tax-year, NIK/NPWP, PTKP, position, employer NPWP, paying NITKU, final payment date and annual Article 21 amount. Salary components require an explicitly reviewed mapping for each employer/company/rule code; all other source lines require a reviewed exclusion. The five missing snapshot facts are stored and reviewed per recipient row: withholding status, second employer, annualized months, gross-up and certificate. Only `N/A` certificate output is supported; DTP and ETC rows are blocked.

Test results (2026-12-31): the targeted Odoo 20 `TestBpa1` class on PostgreSQL 16 passed all 5 post-tests with 0 failures and 0 errors using selector `/l10n_id_payroll:TestBpa1`. The earlier full-module run reported 2 BPA1 fixture errors because the test changed the tax ID without preserving `tax_id_state`; the helper now writes both fields, and this targeted rerun passes. The full addon suite was not rerun because 213 MB was available while the earlier full run left 247 MB in three anonymous volumes. No Coretax or PJAP request was made.
