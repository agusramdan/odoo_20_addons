# Align shipped wage bases and overtime evidence

Status: ready-for-human

Spec: [Indonesian payroll ready slices](../spec.md)

## Scope

Treat the shipped monthly, daily, hourly, and unit/result wage bases and overtime-evidence workflow in `l10n_id_payroll` as the baseline. Verify their documentation and acceptance coverage, then add only a specific gap confirmed against current code and the legal boundary in the spec. The daily wage basis is the agreed rate for each paid workday; it is distinct from payment cadence. Keep full monthly entitlement distinct from prorated paid amounts and preserve current basic wage, fixed allowance, deduction, net pay, and company-selected proration behavior.

Missing or ambiguous overtime evidence blocks its review or use only; it does not block an unrelated regular payslip. Do not build attendance devices, general timesheets, or automatic overtime-pay calculation in this slice. UU 27/2026 Pasal 116(2)–(3) sets the general multipliers and hourly wage base; detailed rules and sector exceptions remain subject to Pasal 116(5) and applicable implementing rules.

## Acceptance Criteria

- Existing monthly, daily, hourly, and unit/result wage bases and payslip workflows remain the calculation engine and are not duplicated.
- Wage arrangements are reviewable against the relevant contract/payroll record and do not conflate full monthly entitlement with prorated results.
- Overtime evidence captures the written/electronic instruction, scheduled and actual time, worker agreement, and the applicable worker, period, and payroll record.
- Missing or contradictory required evidence prevents review or use of that overtime evidence while an unrelated regular payslip remains processable.
- No automatic overtime-pay calculation is introduced by this ticket; the legal boundary distinguishes the general formula in Pasal 116(2)–(3) from details delegated by Pasal 116(5).
- Existing company boundaries and employee-versus-employer cost treatment remain intact.

## Test Seam

Exercise setup and payroll through public Odoo Payroll forms/ORM; assert visible contract/payslip values and evidence behavior, not private calculation helpers.

## Comments

- Implemented on `20.0-indonesian-payroll-ready-slices-impl` in commit `24a53fd`. The shipped wage and overtime workflows remain the engine; the addon README now records their agreed wage and evidence boundaries.
- The integration suite could not start because the local Odoo test image is unavailable. `git diff --check` passed.
