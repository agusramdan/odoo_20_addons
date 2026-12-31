# 02: Hourly wage basis through payslip

**What to build:** Let HR record an agreed hourly wage arrangement and let payroll compute a reviewable payslip from the supported hours for that period, using the wage-basis behavior established by the daily-wage slice.

**Parent:** Implement bounded wage foundation and overtime evidence.

**Blocked by:** 01: Daily wage basis through payslip.

**Status:** ready-for-agent

- [ ] HR can select and maintain the hourly wage basis for the relevant contract period.
- [ ] A payroll user can enter or select the supported period hours and compute a payslip through the existing payroll workflow.
- [ ] The payslip shows the hourly basis, supported hours, and resulting amount for review.
- [ ] Incomplete or invalid period-hour inputs are surfaced instead of silently producing a misleading result.
- [ ] No attendance device, general timesheet system, or overtime amount formula is introduced.
