# 11: Coretax BPA1 final-period export

**What to build:** A tax administrator can export BPA1 XML for a permanent employee's final tax period from confirmed PPh 21 snapshots and retain the evidence in a distinct immutable batch.

**Blocked by:** 10: Coretax BPMP monthly export.

**Status:** ready-for-agent

- [ ] The exporter creates BPA1 only for supported permanent-employee final-period evidence and uses a validated current BPA1 template.
- [ ] The batch retains its template identity and checksum, exact source snapshots, file checksum, generation user and time, and manual Coretax outcome and document references.
- [ ] Invalid required identifiers, tax object codes, periods, or source values block affected records and are visible to the tax administrator.
- [ ] Replacing a confirmed PPh snapshot creates a new batch while preserving the earlier batch; Coretax correction and cancellation remain manual and traceable.
- [ ] The export remains Community-compatible and does not submit to Coretax or PJAP.
