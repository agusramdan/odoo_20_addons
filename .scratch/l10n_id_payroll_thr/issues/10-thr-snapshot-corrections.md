# 10: THR snapshot corrections and replacement

**What to build:** Payroll can correct a confirmed THR payslip through an explicit cancellation, refund, or replacement while preserving the original calculation and a traceable history.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence

**Status:** ready-for-agent

- [ ] Confirmation freezes the holiday event, assignment, service history, wage basis, policy, formula version, and result used by the original payslip.
- [ ] Later edits to employee assignment, event, wage source, or employer policy do not rewrite the confirmed snapshot.
- [ ] A correction or replacement explicitly links to the original payslip/snapshot and records the reason and reviewer.
- [ ] Only one active entitlement for the same worker and holiday occurrence remains after cancellation, refund, or replacement.
- [ ] Refund/reversal values retain the original source and do not duplicate the entitlement.
- [ ] Public workflow tests cover snapshot immutability, cancellation/refund, replacement, and duplicate prevention.
