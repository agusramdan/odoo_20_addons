# Coretax PPh 21 bulk-import XML: findings

**Checked:** 2026-12-29  
**Scope:** DJP's public Coretax XML workflow for the repository's existing PPh 21 populations: permanent employees and non-permanent employees. This is source reconnaissance only; it does not specify an Odoo export.

## Executive findings

- For an ordinary monthly permanent-employee slip, the matching Coretax artifact is **BPMP** (Bukti Pemotongan Bulanan Pegawai Tetap). For an employee's final tax period, Coretax has a distinct **BPA1** artifact. The relevant non-permanent employee artifact is **BP21**. BP21 is broader than non-permanent employees: the regulation applies it to domestic recipients other than the BPA1 and BPA2 classes. [DJP's list of proof types](https://pajak.go.id/id/coretaxpedia/jenis-jenis-bukti-potong), [PER-12/PJ/2026, amending PER-11/PJ/2025](https://stats.pajak.go.id/id/peraturan/yNdK4DJlB8-per-12-pj-2026), Articles 6–7.
- DJP's current public catalog, updated **20 November 2026**, lists both the BPMP and BP21 Excel-to-XML converters as updated **17 April 2025** and both XML templates as updated **7 November 2024**. BPA1 is listed separately, with its converter and template both dated 7 November 2024. The catalog exposes date stamps, not a semantic schema version or XSD version. [DJP template and converter catalog](https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml).
- DJP describes XML as a bulk creation workflow: select the matching eBupot type, import the file, inspect successfully imported records, then issue them. The public material does not establish an XML operation for correcting or cancelling an already-issued slip. [DJP XML-upload instructions](https://pajak.go.id/id/coretaxpedia/upload-xml-bupot), [DJP BPMP/BP21 import walkthrough](https://pajak.go.id/sites/default/files/2025-11/PMK%2072%20Tahun%202025%20Perluasan%20PPh%2021%20DTP.pdf).
- DJP separately recognizes bulk creation through a **Coretax-connected PJAP**. That is an official integration route, but the public sources reviewed do not publish a direct taxpayer-to-DJP API contract, endpoint, authentication method, or onboarding process. An open direct API for an Odoo addon therefore remains unverified. [DJP's three creation schemes](https://pajak.go.id/id/coretaxpedia/skema-pembuatan-bupot).

## Population and artifact mapping

| Population / period | DJP artifact | Source-backed boundary |
| --- | --- | --- |
| Permanent employees, regular monthly evidence | **BPMP** | The Coretax menu names a distinct monthly permanent-employee proof and publishes its own converter and XML template. |
| Permanent employees, final tax period | **BPA1** | BPA1 is a separate year-end/final-period proof; the final period can be December or the period employment ends. This is not the monthly BPMP artifact. |
| Non-permanent domestic employees | **BP21** | The Coretax menu and import walkthrough direct non-permanent employees to BP21. In the regulation, BP21 also covers other domestic recipients outside BPA1/BPA2, and one BP21 slip is for one recipient, one object code, and one tax month. |

The regulation permits BP21 to be made for each transaction or for one tax month, consistent with the applicable tax rules. BPA1 is for one recipient, one object code, and one tax year or part-year. These are document-granularity rules, not XML row limits. PER-12/PJ/2026 restates these form classes and grain rules. [PER-12/PJ/2026](https://stats.pajak.go.id/id/peraturan/yNdK4DJlB8-per-12-pj-2026).

## Fields and data requirements

The DJP public material does **not** provide a complete machine-readable BPMP/BP21 XML schema or a full current field-by-field required/conditional matrix. The following points are supported by the regulation and DJP's published templates/forms:

- **Withholding party:** the PPh 21/26 withholding party uses its NPWP and NITKU to create the slip; for separate business locations, the NITKU corresponds to the location that administers the income payment. [PER-11/PJ/2025, Article 5](https://www.pajak.go.id/sites/default/files/lampiran/PER-11_PJ_2025_0.pdf).
- **Domestic payee identity:** the legal identity input is NPWP or NIK. The BP21 import workbook example additionally shows an ID TKU/NITKU recipient column. Exact conditions for recipient-location fields should be taken from the current downloaded converter/template. [PER-11/PJ/2025, Article 9](https://www.pajak.go.id/sites/default/files/lampiran/PER-11_PJ_2025_0.pdf), [DJP BP21 import walkthrough](https://pajak.go.id/sites/default/files/2025-11/PMK%2072%20Tahun%202025%20Perluasan%20PPh%2021%20DTP.pdf).
- **BPMP workbook inputs visible in DJP's walkthrough:** withholding-party NPWP, tax month and year, employee status, recipient NPWP/NIK/TIN, passport number, PTKP status, position, facility, and tax-object code. The same walkthrough's BPMP form marks tax-object name/type/code, gross income, rate, withholding amount, KAP, and payer NITKU as required in its example. [DJP BPMP import walkthrough](https://pajak.go.id/sites/default/files/2025-11/PMK%2072%20Tahun%202025%20Perluasan%20PPh%2021%20DTP.pdf).
- **BP21 workbook/form fields visible in DJP's walkthrough:** tax month/year, recipient identity, recipient ID TKU/NITKU, PTKP status, facility, object code, gross income, DPP percentage, rate, and reference-document type. The corresponding form example also marks tax-object name, PPh type and nature, PPh amount, KAP, and reference-document number/date with asterisks. The example is a special DTP scenario, so the reference-document requirements shown there must not be generalized to every BP21 slip. [DJP BP21 import walkthrough](https://pajak.go.id/sites/default/files/2025-11/PMK%2072%20Tahun%202025%20Perluasan%20PPh%2021%20DTP.pdf).
- DJP's official sample BP21 output also shows payee identity, payee NITKU, the object code, gross amount, DPP percentage, tax rate and withheld PPh, plus withholding-party identity. [DJP sample BPA1/BP21 documents](https://pajak.go.id/media/panduan-lengkap-spt-tahunan-orang-pribadi-karyawan-v24082026-861eeb5f).

The walk-throughs are screenshots of specific examples, not a substitute for reading the live downloadable workbook. In particular, the current converter is date-stamped later than some walkthrough screenshots.

## Versions, validation, and feedback

The XML catalog says Coretax uses XML imports and flags validation of NPWP, NITKU, reference tax-object codes, rates corresponding to the selected code, and document-specific elements. It specifically notes NITKU as a data-structure addition. Use the matching document type's current template and converter: DJP reports that an XML with the wrong type/format can fail to upload, and directs users to **XML Monitoring** for the error cause. [DJP XML template and converter catalog](https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml), [DJP upload-error guidance](https://stats.pajak.go.id/id/berita/terkendala-upload-xml-di-coretax-djp-pajak-sidrap-berikan-solusi).

The eBupot screens distinguish **Belum Terbit**, **Telah Terbit**, and **Tidak Valid**. The documented bulk sequence is import, select successfully imported records, and click **Terbitkan**. This indicates that importing a file and issuing a slip are distinct workflow steps. Public DJP material reviewed does not specify batch row/file-size limits, stable XML element names, an XSD download, or a semantic schema-version policy.

## Correction and cancellation

PER-11/PJ/2025, as amended by PER-12/PJ/2026, defines the actions: **pembetulan** is for an error in a slip; **pembatalan** is for a slip that should not have been made, including cancellation of the underlying transaction. It also allows additional slips. Corrections/cancellations and additional slips must be reflected in the PPh 21/26 monthly return; the statutory conditions include the relevant return not being under an open examination, with additional restrictions for slips under objection. [PER-11/PJ/2025, Article 10](https://www.pajak.go.id/sites/default/files/lampiran/PER-11_PJ_2025_0.pdf).

DJP says Coretax eBupot supports making, correcting, and cancelling slips. The recipient is notified of a correction/cancellation; if the recipient already filed their annual return, the recipient must amend that return to match the corrected slip. [DJP eBupot guidance](https://www.pajak.go.id/en/taxpayer/government-agency/pelaporan/ebupot), [DJP correction FAQ](https://pajak.go.id/id/coretaxpedia/pembetulan-bupot). The public XML-upload instructions describe creating slips, not correction/cancellation payloads; whether a current BPMP/BP21 XML file can encode those actions is unresolved.

## API / integration boundary

DJP documents three creation routes: manual entry in Coretax, bulk XML upload in Coretax, and bulk creation via a PJAP connected to Coretax. Regulations likewise describe eBupot in the taxpayer portal **or another page/application integrated with DJP's administration system**. These support an integrated-provider route, not evidence of an open direct API for an ERP addon. No public DJP API endpoint/specification or direct-access terms were found in the sources reviewed. [DJP's three creation schemes](https://pajak.go.id/id/coretaxpedia/skema-pembuatan-bupot), [PER-12/PJ/2026, Article 6(3)](https://stats.pajak.go.id/id/peraturan/yNdK4DJlB8-per-12-pj-2026).

## Unresolved technical details

- Current exact XML tags, nesting, encodings, and every conditional required field for BPMP and BP21.
- Whether corrected or cancelled slips are supported through any XML action in the latest converters, or only through the Coretax/PJAP workflow.
- Batch size limits, per-file limits, and stable schema/version identifiers.
- Whether direct API access is available to taxpayers outside the PJAP channel, and its endpoint, credentials, and onboarding requirements.
