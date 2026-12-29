# 20: BPJS Ketenagakerjaan bill reconciliation and payment evidence

**What to build:** An accountant or BPJS Ketenagakerjaan administrator can reconcile a monthly agency bill against finalized contributions for an NPP/division, resolve visible variances, and record manual payment evidence.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Reconciliation compares the bill with finalized BPJS Ketenagakerjaan results for the NPP/division and contribution month.
- [ ] Source result components, adjustments, and reversals remain separately inspectable where applicable.
- [ ] Variance amount, reason, and resolution status are recorded without silently changing a confirmed payslip or source result.
- [ ] Users can manually record payment date, channel, reference, receipt, and paid status; Odoo does not transfer funds or submit to the agency portal.
- [ ] Reconciliation and payment-evidence changes retain user/time audit history and remain independent of BPJS Kesehatan.
