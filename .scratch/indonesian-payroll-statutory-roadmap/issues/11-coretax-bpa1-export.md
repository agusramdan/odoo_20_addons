# 11: Coretax BPA1 final-period export

**What to build:** A tax administrator can export BPA1 XML for a permanent employee's final tax period from confirmed PPh 21 snapshots and retain the evidence in a distinct immutable batch.

**Blocked by:** 10: Coretax BPMP monthly export.

**Status:** resolved

- [x] The exporter creates BPA1 only for supported permanent-employee final-period evidence and uses a validated current BPA1 template.
- [x] The batch retains its template identity and checksum, exact source snapshots, file checksum, generation user and time, and manual Coretax outcome and document references.
- [x] Invalid required identifiers, tax object codes, periods, or source values block affected records and are visible to the tax administrator.
- [x] Replacing a confirmed PPh snapshot creates a new batch while preserving the earlier batch; Coretax correction and cancellation remain manual and traceable.
- [x] The export remains Community-compatible and does not submit to Coretax or PJAP.

## Comments

- Added the BPA1 final-period exporter, reviewed DJP template/converter release dated 2024-11-07, XML schema validation, audited rule mappings, immutable batches, and manual Coretax outcome history.
- Implementer-reported PPh 21 and Coretax regression: 84 tests passed, 0 failures, 0 errors. BPA1 tests cover the official artifact pair, rejected changed pairs, blocked inputs, snapshot replacement, and manual outcomes.
- The exporter is Community-compatible and makes no Coretax or PJAP requests.
