# 13: THR in permanent employee final PPh reconciliation

**What to build:** THR paid in a permanent employee's final PPh 21 tax period is included in the existing annual or part-year reconciliation without creating a second independent final result.

**Blocked by:**
- 12: THR PPh 21 bridge for permanent employees

**Status:** ready-for-agent

- [ ] Taxable THR contributes to the permanent employee's final-period gross and tax due under the same PPh 21 employer profile.
- [ ] Prior PPh withheld, including the current-period THR bridge delta, is included in the final reconciliation.
- [ ] Exactly one active final-period calculation snapshot exists after reconciliation.
- [ ] A THR source confirmed after an existing final snapshot cannot mutate that snapshot; the workflow requires explicit replacement/recalculation or blocks the new independent result with a clear message.
- [ ] Cancellation and replacement retain links between THR source, original final snapshot, and replacement snapshot.
- [ ] Public workflow tests cover year-end and part-year termination final periods, late-added THR, and the single-active-final invariant.
