# 12: Coretax BP21 non-permanent employee export

**What to build:** A tax administrator can export BP21 XML from confirmed PPh 21 snapshots for supported non-permanent employees, covering the supported monthly and non-monthly payment methods.

**Blocked by:** 10: Coretax BPMP monthly export.

**Status:** resolved

- [x] The exporter selects BP21 only for supported non-permanent employee evidence and uses the validated DJP BP21 template/converter pair.
- [x] Monthly, daily, weekly, unit, and job-completion source snapshots retain their source ID, tax period, and payment context in the BP21 export.
- [x] Immutable BP21 batches retain the template identity and both artifact checksums, exact source snapshot set, XML checksum, generation user and time. Manual Coretax outcomes retain document IDs and action references as append-only records.
- [x] Missing or invalid recipient/payer identifiers, NITKU, payment methods, periods, workday context, PTKP/gross/withholding values, and document inputs block affected records; partial batches require an explicit user choice and retain blocker details.
- [x] Later exports create new immutable batches; Coretax correction/cancellation remains manual, and BP21 generation makes no outbound Coretax or PJAP request.

**Implementation evidence:** `l10n_id_payroll_pph21_coretax` now has BP21-specific release, validation, export wizard, immutable batch, and manual outcome models. It uses the DJP catalog pair dated 2024-11-07 (template) and 2025-04-17 (converter), pinned to template SHA-256 `0cda03753cf7c9985358ed68c302e86c53c88a4e7640db55bc8b5504a1aa6f12` and converter SHA-256 `511bec3d57f61f2273112fdbae66b373be372df12c3ae13146d8373d1ca840cf`. BP21 remains a distinct document workflow from BPMP and BPA1. The implementation only enables the verified pair and the supported non-permanent employee cases; it does not claim support for DTP/special facilities or other unverified cases.

**Test evidence:** Installed `l10n_id_payroll_pph21_coretax` in an isolated PostgreSQL 16 / Odoo 20.0-20261223 Docker harness and ran `/l10n_id_payroll_pph21_coretax:TestBp21`. Result: 6 BP21 test methods, 0 failures, 0 errors; module test summary: 8 tests. Coverage includes official-pair schema validation, monthly/daily/weekly tax-object mapping, invalid-identity blocking, explicit partial export, manual outcome/document references, batch immutability, and a patched socket connect that proves generation makes no network request. Both test containers and their internal network were removed by the harness cleanup trap.

## Comments

Security review follow-up (2026-12-30): The BP21 line ACL allowed an assigned user to create or repoint a line to an unrelated snapshot by RPC, and the `employee_id`, `payment_method`, and `payment_date` related fields were computed with sudo. Fixed in commit `76afac8`: related fields now use caller access, and line create/write requires a snapshot returned by the wizard's preflight. The regression test verifies the unrelated snapshot is unreadable and cannot be attached, while a source from the assigned employer remains readable across its linked company. Fresh Odoo 20/PostgreSQL 16 focused run: 2 BP21 tests passed, 0 failures, 0 errors (3 total including the T15 test).
