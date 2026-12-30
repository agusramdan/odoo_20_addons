# 10: Coretax BPMP monthly export

**What to build:** A tax administrator can export BPMP XML for confirmed monthly PPh 21 snapshots of permanent employees, then record the manual Coretax outcome and references in Odoo.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] The exporter uses a validated, current BPMP template and retains its identity and checksum with the generated batch.
- [x] Before generation, it identifies invalid or missing taxpayer and payer identifiers, tax object codes, periods, and source values; blocked rows and partial batches are clearly shown.
- [x] The immutable batch retains its exact confirmed source snapshots, file checksum, generation user and time, and manually entered Coretax import/issuance status and document references.
- [x] A replacement snapshot creates a new batch; correction and cancellation remain manual Coretax actions whose references can be recorded in Odoo.
- [x] The feature uses Community dependencies only and makes no outbound Coretax or PJAP requests.

## Comments

- Enabled BPMP XML generation for the exact DJP catalog pair dated 2024-11-07 and 2025-04-17. Registration computes and pins both artifact hashes; review checks the template row, all workbook mapping paths, and the converter XSD sequence. Each generated file is validated against that XSD and the immutable batch stores both artifact hashes.
- The template sample uses `ETC` while the converter XSD enumerates `ECT`. The supported ordinary monthly workflow emits `N/A` only and validates generated rows against the XSD; other certificate values remain unsupported.
- Fresh Odoo 20/PostgreSQL 16 combined PPh 21 and Coretax install: 89 tests, 0 failures, 0 errors. The final combined addon upgrade run reported 87 tests, 0 failures, 0 errors. Existing PPh 21 documentation-rendering warnings appeared during installation.
- No Coretax or PJAP requests were made.
