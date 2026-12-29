# 18: BPJS Kesehatan bill reconciliation and payment evidence

**What to build:** An accountant or BPJS Kesehatan administrator can reconcile a monthly agency bill against finalized BPJS Kesehatan results, resolve visible variances, and record manual payment evidence.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Reconciliation compares the bill with finalized results for the employer account and contribution month.
- [ ] Employee, employer, additional-family, adjustment, and reversal amounts remain separately inspectable where applicable.
- [ ] Variance amount, reason, and resolution status are recorded without silently changing a confirmed payslip or source result.
- [ ] Users can manually record payment date, channel, reference, receipt, and paid status; Odoo does not transfer funds or submit to the agency portal.
- [ ] Reconciliation and payment-evidence changes retain user/time audit history and remain independent of BPJS Ketenagakerjaan.
