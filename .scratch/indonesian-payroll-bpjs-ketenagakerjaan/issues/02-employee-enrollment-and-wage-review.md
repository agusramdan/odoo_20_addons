# 02: Employee enrollment and wage review

**What to build:** Let HR record which BPJS Ketenagakerjaan programs apply to an employee through an employer, record the JKN PPU coverage needed for JKP, and confirm the monthly wage inputs used by payroll.

**Blocked by:** 01. Employer setup and statutory parameters

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Implement only confirmed gaps in **l10n_id_payroll**; do not create a separate addon or reuse BPJS Kesehatan participation as JKN evidence.

- [ ] HR can record effective-dated, non-overlapping participation periods for JHT, JKK, JKM, JP, and JKP by employee and employer, with applicable and not-applicable states represented explicitly.
- [ ] HR can record effective-dated JKN PPU enrollment through the same employer as the JKP record.
- [ ] A JKP participation record stores the actual registration date separately from its contribution-month period.
- [ ] JKP enrollment is rejected when the employee nationality is missing or is not Indonesia, or when the employee has reached age 54 on the actual registration date.
- [ ] JKP enrollment is rejected unless JKN PPU is active through the same employer and the employee has the required program enrollments for the employer size: JKN, JKK, JHT, and JKM for micro/small; those programs plus JP for medium/large.
- [ ] HR can review the monthly basic wage and full monthly fixed allowance entitlements on the employee’s contract version, including an explicit confirmation that there are no fixed allowances.
- [ ] For daily or hourly workers, HR must enter and confirm a reviewed monthly basic wage. The addon does not infer a monthly wage conversion.
- [ ] Employee and company access rules prevent users from maintaining records outside their allowed companies or employees.
