# 06: Contribution adjustments

**What to build:** Let payroll users correct a previously calculated BPJS Ketenagakerjaan contribution on a later regular payslip, while preserving the original contribution month and the reason for the correction.

**Blocked by:** 05. Mid-month reviews and historical snapshots

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Implement only confirmed gaps in the shared **l10n_id_payroll** feature.

- [ ] A payroll user can enter signed adjustments for a supported program and employee/employer share on a later regular payslip.
- [ ] Each adjustment requires the original contribution month and a non-empty reason.
- [ ] Positive adjustments increase and negative adjustments decrease the selected program/share result.
- [ ] Employee adjustments are limited to employee-paid JHT and JP shares; employer adjustments are limited to employer-paid JHT, JKK, JKM, and JP shares.
- [ ] Adjustments retain employee, employer, program, share, payslip, and contribution-month context in the resulting payslip lines and reconciliation data.
- [ ] An adjustment cannot be silently dropped during payslip recalculation, and cannot be entered on an adjustment-only payslip without a regular payslip.
- [ ] Users without access to the employee, employer, or payslip cannot create or inspect its adjustments.
