# 06: Track a BPJS participant update end to end

**What to build:** Let an authorized BPJS operator process one worker data update through the existing employer/program mapping and operations workflow, review its effective value and evidence, and follow it through owner, due date, status, and agency reference.

**Parent:** Implement bounded BPJS register data.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] The existing statutory employer mapping and BPJS operations record remain the authoritative source; no parallel master register is created.
- [ ] The operator can review the participant value and effective period required for the verified update.
- [ ] The update retains its responsible owner, verified due date, lifecycle status, agency reference, and manual portal evidence.
- [ ] Access follows company and BPJS program permissions; the operation does not rewrite confirmed contribution or reconciliation history.
- [ ] No vendor API, file exchange, or automated portal submission is added.
