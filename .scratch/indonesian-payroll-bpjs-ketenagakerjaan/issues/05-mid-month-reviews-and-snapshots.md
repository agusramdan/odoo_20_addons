# 05: Mid-month reviews and historical snapshots

**What to build:** Let HR and Payroll Managers resolve dated wage, employer, parameter, and enrollment changes within a contribution month, then keep the selected monthly calculation unchanged after payslip finalization.

**Blocked by:** 03. Standard program contributions; 04. JKP eligibility and adjusted rates

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Implement only confirmed gaps in the shared **l10n_id_payroll** feature.

- [ ] HR can record a reasoned contribution-month review when employee wage, fixed allowances, or program enrollment changes within the month.
- [ ] A Payroll Manager can record a reasoned review when employer size, JKK risk class, or statutory parameters change within the month.
- [ ] A review identifies the source records and contribution state used for that full month; the addon does not prorate wages or rates or silently select between conflicting periods.
- [ ] A mid-month JKP registration uses the exact date for the age check and a review to select the applicable monthly JKP state, with no proration.
- [ ] Payslip calculation is blocked while a required month review is missing or unconfirmed.
- [ ] Finalized payslip results retain the selected wage, employer settings, participation state, statutory rates, ceiling, and calculated amounts in an immutable snapshot.
- [ ] Later edits to source records do not change finalized amounts or their review history.
- [ ] HR and Payroll Manager review permissions and company boundaries are enforced through the public Odoo workflow.
