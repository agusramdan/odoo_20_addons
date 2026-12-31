# 10: Keep the manual Coretax export workflow available

**What to build:** Payroll administrators can prepare auditable Coretax export batches and record manual outcomes from the consolidated payroll addon, while production generation remains guarded until the official layout is verified.

**Blocked by:** 09: Keep PPh 21 workflows in the payroll addon

**Status:** ready-for-agent

- [ ] Keep confirmed PPh 21 snapshots, preflight results, blocked-row handling, and manual batch outcomes available from l10n_id_payroll.
- [ ] Preserve immutable batch history and manual import, issuance, rejection, correction, and cancellation records.
- [ ] Keep production XML generation disabled unless the official DJP layout and required artifacts have been independently verified.
- [ ] Do not claim synthetic fixtures establish DJP compatibility.
- [ ] Preserve existing export and manual-outcome records through the migration path selected in ticket 01.
