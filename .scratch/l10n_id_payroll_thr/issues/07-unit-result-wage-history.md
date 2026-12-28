# 07: Unit-result wage history and short-history gate

**What to build:** Payroll calculates the THR wage basis for unit-result workers from supported confirmed history and blocks an automatic average when the available history is shorter than the legally supported period.

**Blocked by:**
- 03: Monthly wage basis and more generous policy
- 04: PKWTT and PKWT eligibility and pro-rata service

**Status:** ready-for-agent

- [ ] The supported unit-result wage basis uses the average from confirmed payroll history over the 12 months before the holiday.
- [ ] Available history shorter than 12 months does not silently become a shorter statutory averaging window; automatic calculation stops until an applicable annual rule or documented legal interpretation approves the method.
- [ ] An HR-entered historical wage basis for an approved exception records its period, evidence, and legal/HR review.
- [ ] Missing, incomplete, or unreviewed history blocks calculation with a useful message.
- [ ] The snapshot identifies the observation period and all source values or approved manual evidence.
- [ ] Public workflow tests cover complete 12-month history, the shorter-history block, approved manual history, and snapshot stability.
