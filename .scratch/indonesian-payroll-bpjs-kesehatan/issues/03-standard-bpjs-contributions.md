# 03. Standard BPJS Kesehatan contributions

Status: resolved
Type: task
Blocked by: 01, 02

## Goal

Introduce **l10n_id_payroll_bpjs_kes** and calculate the standard employee and employer shares for a reviewed, applicable PPU employee on a calendar-month payslip.

## Scope

- Depend on **l10n_id_payroll** without requiring accounting. Provide reusable employee and employer salary rules for administrators to attach to their structures.
- Record explicit participation by employee and employer, including non-overlapping contribution-month periods and the distinction between unset and not applicable. Do not infer the contribution months solely from employment dates or automatically combine wages or select a responsible employer for a person with multiple employers.
- Require HR review of the contract's monthly basic wage and fixed allowances, including an explicit no-allowance confirmation. Include every reviewed entitlement from the foundation and exclude attendance-based payroll components.
- Maintain shared effective-dated statutory rates and ceiling, with the agreed 1%, 4%, 1% additional-family rate, and Rp12,000,000 ceiling from 1 December 2026. Earlier periods need explicit values; shared changes show their cross-company effect and record who changed them, when, and why.
- Apply the selected workplace UMP/UMK floor or an explicitly configured micro/small employer floor. Distinguish a confirmed zero floor from missing data, reject negative settings and a floor above the ceiling, and restrict BPJS calculation to IDR companies.
- Apply whole-rupiah half-up rounding to the combined standard total and employee share; assign the difference to the employer. Expose separate, stably identifiable results with employee, company, and contribution-month context for the implemented PPh 21 integration and other consumers.
- For this development increment, do not silently guess values for mid-month wage, workplace, or contribution-parameter changes; stop for review until issue 05 provides the complete review workflow.

## Acceptance checks

- For an eligible wage of Rp10,000,000 and a Rp5,000,000 floor, the employee share is Rp100,000 and the employer share is Rp400,000.
- With the same floor, an eligible wage of Rp15,000,000 uses the Rp12,000,000 ceiling; an eligible wage of Rp3,000,000 uses the Rp5,000,000 floor.
- At a contribution base of Rp5,000,010, the rounded standard total is Rp250,001, the employee share is Rp50,000, and the employer remainder is Rp200,001.
- Unset participation, an unreviewed wage, missing required floor or parameter, invalid limits, and a non-IDR company produce clear errors. Explicitly not-applicable participation produces no regular contribution.
- The company can include the employee deduction in its net-pay formula while displaying the employer share as a separate cost before tax. The addon does not rely on demo rules or categories.
- When a full monthly contribution is due, a prorated payslip still uses the reviewed full monthly basic wage and fixed allowances. Hourly or daily workers need a reviewed monthly basic wage.
- Earlier periods do not silently use the December 2026 defaults, and finalized results do not silently change when settings are edited.

## Tests

Use the Odoo payslip workflow without accounting. Cover standard wage and allowance calculation, floor and ceiling, explicit zero versus missing floor, effective settings, participation and review, company access, IDR enforcement, rounding, and safe handling of unresolved mid-month changes.

Additional-family contributions are delivered by [issue 04](04-additional-family.md); the full BPJS release is not complete at this increment.

Reference: [full specification](../spec.md).

## Answer

- Fast-forward merged commit `39460f0116b701c1957525d1678f684dfc1670c7` into `20.0-bpjs-kesehatan-integration-03d3ncrq`.
- Added the standard-contribution addon on the payroll foundation, without an accounting dependency. It records explicit employee and employer participation periods, uses reviewed monthly basic wage and fixed allowances, applies effective-dated statutory parameters and configured wage floors, validates IDR and statutory limits, and exposes separate rounded employee and employer results. Unresolved mid-month changes stop for review.
- Native Odoo 20/PostgreSQL 16 run: exit 0, 18 tests, zero failures or errors. Payroll and the foundation were installed; accounting was absent. Containers and volumes were removed.
- Reported TDD red/green checks reproduced and then fixed the missing-key and subsequent feature cases; the participation-period overlap mutation was detected, and the full 18-test suite passed.
- Testcontainers green run: 18 tests observed, zero failures or errors, cleanup `PASS`. Overall result was `UNKNOWN_ERROR`; the evidence is provisional and not independently verified.
- Evidence: native run `/tmp/bpjs_native_standard.AClWvVyN`; Testcontainers red/green runs `/tmp/bpjs_testcontainers_evidence/red` and `/tmp/bpjs_testcontainers_evidence/green`.
