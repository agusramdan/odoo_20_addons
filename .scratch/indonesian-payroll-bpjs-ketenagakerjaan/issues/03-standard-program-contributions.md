# 03: Standard program contributions

**What to build:** Let payroll users calculate standard monthly JHT, JKK, JKM, and JP contributions for an employee who is not enrolled in JKP, using reviewed wage information and the employer’s dated settings.

**Blocked by:** 01. Employer setup and statutory parameters; 02. Employee enrollment and wage review

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Implement only confirmed gaps in the shared **l10n_id_payroll** feature.

- [ ] A calendar-month payslip for an IDR company calculates the full monthly wage base from reviewed basic wage plus full monthly fixed allowances, independent of payslip proration.
- [ ] JHT results show the 2% employee share and 3.7% employer share.
- [ ] JKK uses the company’s dated risk class and standard rate; JKM uses the 0.30% employer rate.
- [ ] JP calculates the 1% employee and 2% employer shares using the applicable effective-dated JP wage ceiling, including the 2026 change from Rp10,547,400 through February to Rp11,086,300 from March.
- [ ] Each program and employee/employer share is rounded independently to whole rupiah using half-up rounding.
- [ ] The salary structure can use separate employee and employer results. Employee JHT and JP results can reduce net pay; employer results remain employer costs. The addon does not attach rules to a company structure automatically.
- [ ] Results expose stable program, share, employee, employer, and contribution-month context for later reconciliation and integrations.
- [ ] Missing or ambiguous participation, wage review, rate, risk class, currency, or month configuration produces a clear calculation error.
- [ ] Confirming concurrent regular payslips cannot create more than one active contribution for the same employee, employer, and contribution month.
