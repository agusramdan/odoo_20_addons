# 03: Add verified Coretax BP21 export

**What to build:** A tax administrator can prepare an import-ready BP21 XML batch from supported confirmed non-permanent PPh 21 snapshots and record the manual Coretax outcome.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Independently verify the current official DJP BP21 template/converter pair and the Odoo field mappings for each supported non-permanent payment pattern; retain source identity and checksums.
- [x] Keep production generation blocked until the official pair and mappings pass review; synthetic fixtures do not enable compatibility.
- [x] Preflight recipient/payer identifiers, NITKU, payment method, period, workday context, and source values; make blocked rows and explicitly approved partial batches visible.
- [x] Preserve exact source snapshots, XML checksum, template identity, generation user/time, and append-only manual Coretax outcomes and document references.
- [x] Test supported and blocked payment patterns through the public Payroll Form/ORM workflow; make no Coretax or PJAP request.

## Comments

- Reviewed the official DJP BP21 template/converter pair and pinned the exact SHA-256 checksums and 15-field mapping in [the source review](../research/03-bp21-official-source-review.md). Generation accepts only that reviewed pair. Recipient NITKU is explicit, source-referenced, and reviewed on the employee profile; it is copied into the immutable snapshot and never derived.
- The export supports monthly non-permanent TER, daily TER and Article 17 half-base, and weekly/unit/job-completion TER and Article 17 half-base with valid workday context. Unsupported identifiers, NITKU, payment context, and missing source documents block rows. Partial batches require explicit confirmation.
- Odoo 20/PostgreSQL 16 targeted BP21 run: 7 post-tests, 0 failures, 0 errors. No Coretax or PJAP request was made.
