# 07: Refunds and replacements

**What to build:** Let payroll users reverse a finalized contribution and its adjustments using the original calculated values, then make a replacement without activating two contributions for the same month.

**Blocked by:** 05. Mid-month reviews and historical snapshots; 06. Contribution adjustments

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Implement only confirmed gaps in the shared **l10n_id_payroll** feature.

- [ ] Refunding a finalized payslip reverses each original program/share result and every adjustment using its original amount and context; later setup changes do not recalculate a reversal.
- [ ] A contribution can be fully reversed only once.
- [ ] A replacement contribution can be confirmed after the original is fully reversed or canceled, but cannot coexist with an active original contribution.
- [ ] Undoing a cancellation or refund is rejected when it would make both original and replacement contributions active.
- [ ] Concurrent refund, cancellation, or replacement attempts preserve the one-active-contribution invariant.
- [ ] Refunds and adjustments remain traceable to the original employee, employer, program/share, and contribution month.
