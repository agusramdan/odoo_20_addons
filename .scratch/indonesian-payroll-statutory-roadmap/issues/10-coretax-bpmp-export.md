# 10: Coretax BPMP monthly export

**What to build:** A tax administrator can export BPMP XML for confirmed monthly PPh 21 snapshots of permanent employees, then record the manual Coretax outcome and references in Odoo.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] The exporter uses a validated, current BPMP template and retains its identity and checksum with the generated batch.
- [ ] Before generation, it identifies invalid or missing taxpayer and payer identifiers, tax object codes, periods, and source values; blocked rows and partial batches are clearly shown.
- [ ] The immutable batch retains its exact confirmed source snapshots, file checksum, generation user and time, and manually entered Coretax import/issuance status and document references.
- [ ] A replacement snapshot creates a new batch; correction and cancellation remain manual Coretax actions whose references can be recorded in Odoo.
- [ ] The feature uses Community dependencies only and makes no outbound Coretax or PJAP requests.
