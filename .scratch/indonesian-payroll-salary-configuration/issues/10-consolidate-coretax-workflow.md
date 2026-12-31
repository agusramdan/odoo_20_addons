# 10: Keep the manual Coretax export workflow available

**What to build:** Payroll administrators can prepare auditable Coretax export batches and record manual outcomes from the consolidated payroll addon, while production generation remains guarded until the official layout is verified.

**Blocked by:** None

**Status:** resolved

- [x] Keep confirmed PPh 21 snapshots, preflight results, blocked-row handling, and manual batch outcomes available from l10n_id_payroll.
- [x] Preserve immutable batch history and manual import, issuance, rejection, correction, and cancellation records.
- [x] Keep production XML generation disabled unless the official DJP layout and required artifacts have been independently verified.
- [x] Do not claim synthetic fixtures establish DJP compatibility.
- [x] Preserve existing export and manual-outcome records through the migration path selected in ticket 01; legacy addon identities remain available until ticket 13 verifies the supported upgrade path.

## Answer

The BPMP Coretax audit workflow is consolidated in `l10n_id_payroll` at integration commit `5368eae` (feature commit `147ace4`). It carries confirmed PPh 21 snapshots into preflight, handles blocked rows, and records manual import, issuance, rejection, correction, and cancellation outcomes in immutable batch history. Production XML generation remains guarded because the official DJP layout and required artifacts have not been independently verified; synthetic fixtures are not compatibility evidence.

The change leaves legacy addon identities in place, so existing export and manual-outcome records are not discarded by this consolidation. Ticket 13 remains responsible for verifying the supported database upgrade before those identities can be removed. The supplied Odoo 20/PostgreSQL 16 evidence reports 349 full-suite tests with 0 failures or errors, plus 12 BPMP-focused tests.
