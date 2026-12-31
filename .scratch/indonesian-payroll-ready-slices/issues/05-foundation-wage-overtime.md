# Implement bounded wage foundation and overtime evidence

Status: ready-for-agent

Spec: [Indonesian payroll ready slices](../spec.md)

## Scope

Extend the existing salary configuration in `l10n_id_payroll` to represent supported monthly, daily, hourly, and unit/result wage bases and to retain required overtime evidence (instruction, scheduled and actual time, worker agreement, and worker/period association). Keep full monthly entitlement distinct from prorated paid amounts. Preserve current basic wage, fixed allowance, deduction, net pay, and company-selected proration behavior.

Do not build attendance devices, general timesheets, or automatic overtime amount calculation. Do not encode an overtime formula until its legal basis is settled under UU 27/2026 and applicable implementing rules.

## Acceptance Criteria

- Existing salary structure and payslip workflows remain the calculation engine.
- Supported wage arrangements are reviewable against the relevant contract/payroll record and do not conflate full monthly entitlement with prorated results.
- Overtime evidence captures written/electronic instruction, scheduled and actual time, worker agreement, and the applicable worker and period.
- Missing or contradictory required evidence is visible to the payroll user and does not produce an unsupported automatic overtime amount.
- Existing company boundaries and employee-versus-employer cost treatment remain intact.

## Test Seam

Exercise setup and payroll through public Odoo Payroll forms/ORM; assert visible contract/payslip values and evidence behavior, not private calculation helpers.
