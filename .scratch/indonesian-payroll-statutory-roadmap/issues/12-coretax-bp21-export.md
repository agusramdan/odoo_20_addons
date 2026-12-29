# 12: Coretax BP21 non-permanent employee export

**What to build:** A tax administrator can export BP21 XML from confirmed PPh 21 snapshots for supported non-permanent employees, covering the supported monthly and non-monthly payment methods.

**Blocked by:** 10: Coretax BPMP monthly export.

**Status:** ready-for-agent

- [ ] The exporter selects BP21 only for supported non-permanent employee evidence and uses a validated current BP21 template.
- [ ] Monthly and non-monthly PPh 21 results retain the source snapshot and the period/payment context needed by the BP21 export.
- [ ] The immutable batch retains template identity and checksum, exact source snapshots, file checksum, generation user and time, and manually entered Coretax outcome and document references.
- [ ] Missing or invalid required identifiers, tax object codes, periods, or source values block affected records and make partial batches explicit.
- [ ] Replacement snapshots create new batches; Coretax correction and cancellation stay manual, and the feature makes no outbound Coretax or PJAP request.
