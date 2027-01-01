# Indonesian Payroll: BPJS Ketenagakerjaan

Status: ready-for-agent

Implementation plan: [Detailed plan](./plan.md).

## Problem Statement

Indonesian payroll administrators need to calculate the employment social-security contributions for JHT, JKK, JKM, JP, and JKP for private-sector wage-earner employees. The contribution depends on the employee's program enrollment, employer size, the BPJS-assigned workplace-risk class, the employee's reviewed monthly wage, and whether the employee is registered for JKP.

The shared Indonesian payroll foundation provides reusable fixed monthly allowance entitlements and payroll records. The BPJS Ketenagakerjaan workflow uses those shared records together with its own reviewed wage and program-enrollment evidence. It must not require BPJS Kesehatan enrollment data to calculate employment-program contributions. Payroll users need clear employee deductions and employer costs, a controlled process for resolving changes within a month, and historical records that remain stable after settings change.

Payroll and HR also need to correct and reverse contributions without changing the original values, prevent duplicate active monthly contributions, and reconcile confirmed payroll activity by program and reporting month. JKP must be represented accurately: it adds no employee or employer payable salary-rule result, while eligibility changes the applicable JKK and JKM rates.

## Solution

Provide the BPJS Ketenagakerjaan capability inside the existing Odoo 20 core addon **l10n_id_payroll**. Do not create a separately installable **l10n_id_payroll_bpjs_ket** addon. It supports private-sector PPU employees across micro, small, medium, and large employers, and processes monthly JHT, JKK, JKM, JP, and JKP eligibility through payroll.

HR and Payroll Managers maintain effective-dated employer and employee records, including employer size, JKK risk class, program enrollment, same-employer JKN PPU enrollment, exact JKP registration date, and a reviewed monthly wage. The addon exposes separate JHT and JP employee/employer results and employer-paid JKK and JKM results. Active JKP enrollment selects the legally applicable JKK and JKM rates without creating a separate JKP payable amount.

The feature follows established payroll review and reconciliation patterns: it requires explicit review when dated values conflict within a contribution month, keeps immutable finalized calculation snapshots, supports reasoned later-period adjustments and exact refunds, prevents duplicate active contributions, and provides manual reconciliation by reporting month. Documentation is in English and uses government regulations as the authority for statutory behavior.

## User Stories

1. As a payroll administrator, I want the BPJS Ketenagakerjaan workflow to use the shared Indonesian payroll foundation, so that it reuses common payroll data.
2. As a payroll administrator, I want to calculate Ketenagakerjaan contributions without maintaining BPJS Kesehatan participation records, so that the two business workflows remain independently configurable.
3. As a payroll administrator, I want the workflow to work without the optional payroll accounting addon, so that payroll-only companies can use it.
4. As a payroll administrator, I want to attach the supplied salary rules to my company's salary structure, so that I control when the contribution rules apply.
5. As a payroll administrator, I want the addon to leave my wage payment, allowance payment, proration, and net-pay rules under company control, so that it does not impose a complete salary structure.
6. As a payroll administrator, I want distinct employee and employer results for each contribution, so that deductions and employer costs are not confused.
7. As a Payroll Manager, I want to identify my company's effective-dated employer size, so that JKP program requirements follow the applicable employer category.
8. As a Payroll Manager, I want to maintain employer size history, so that a past contribution month does not use today's classification by default.
9. As a Payroll Manager, I want to record the BPJS-assigned JKK risk class for each company and period, so that JKK uses the company's registered risk category.
10. As a Payroll Manager, I want exactly one applicable company risk class for a contribution month, so that the addon never guesses between conflicting classifications.
11. As a Payroll Manager, I want to maintain shared effective-dated statutory contribution rates, so that payroll uses the values applicable to each month.
12. As a Payroll Manager, I want to maintain the JP wage ceiling by effective period, so that employee and employer JP shares use the correct capped wage.
13. As a Payroll Manager, I want both 2026 JP wage ceilings available with their effective dates, so that payroll uses the value applicable to each contribution month.
14. As a Payroll Manager, I want missing historical rates and ceilings to stop calculation, so that current settings are not silently applied retroactively.
15. As a Payroll Manager, I want changes to shared parameters to require a reason and record the user and time, so that statutory setup changes are auditable.
16. As an HR user, I want to record a separate participation period for each employee, employer, and BPJS Ketenagakerjaan program, so that payroll applies only the programs in which the employee is enrolled.
17. As an HR user, I want an explicit not-applicable state to differ from missing enrollment setup, so that an unreviewed employee is not silently treated as excluded.
18. As an HR user, I want program participation periods to be effective-dated and non-overlapping, so that each contribution month has one clear enrollment state.
19. As an HR user, I want to record the employee's JKN PPU enrollment through the same employer, so that JKP validation uses the required coverage evidence.
20. As an HR user, I want to record the actual JKP registration date separately from its contribution-month period, so that age eligibility is checked on the correct date.
21. As an HR user, I want JKP enrollment rejected when the employee's nationality is missing or is not Indonesian, so that payroll does not accept an ineligible JKP record.
22. As an HR user, I want JKP eligibility checked against the employee's age on the actual registration date, so that a worker who has reached age 54 is not enrolled as eligible.
23. As an HR user, I want medium and large employers to validate JKN, JKK, JHT, JP, and JKM enrollment for JKP, so that all required programs are present.
24. As an HR user, I want micro and small employers to validate JKN, JKK, JHT, and JKM enrollment for JKP, so that the required program set matches employer size.
25. As a payroll user, I want payroll blocked when an otherwise eligible employee has no active JKP registration record, so that missing enrollment cannot silently select the wrong JKK and JKM rates.
26. As a payroll user, I want invalid active JKP enrollment to block calculation with an actionable message, so that HR can correct the source data.
27. As a Payroll Manager, I want each employee's program enrollment processed through the relevant employer record, so that the addon does not automatically combine wages or choose a responsible employer across companies.
28. As an HR user, I want the employee's contract wage treated as monthly basic wage, so that it can be combined with fixed allowance entitlements.
29. As an HR user, I want fixed monthly allowances kept separate from basic wage, so that the same allowance is not counted twice.
30. As an HR user, I want the full monthly entitlement of each fixed allowance included in the reviewed wage, so that payroll proration does not unintentionally lower the contribution wage.
31. As an HR user, I want to confirm the wage and fixed allowances for the applicable employee contract version, so that payroll uses reviewed inputs.
32. As an HR user, I want to confirm explicitly when an employee has no fixed allowances, so that no allowances is distinguishable from unfinished review.
33. As an HR user, I want attendance-based or variable allowances excluded from the fixed contribution wage, so that only the agreed wage components are used.
34. As an HR user, I want to enter a reviewed monthly basic wage for a daily or hourly employee, so that payroll does not infer an unsupported conversion.
35. As a payroll user, I want the wage review to identify missing or ambiguous inputs, so that an incomplete wage basis stops calculation.
36. As a payroll user, I want a standard non-JKP employee's JHT contribution calculated at 2% for the employee and 3.7% for the employer, so that the applicable shares appear separately.
37. As a payroll user, I want standard JKK calculated from the employer risk class at 0.24%, 0.54%, 0.89%, 1.27%, or 1.74%, so that the employer contribution matches the registered risk category.
38. As a payroll user, I want non-JKP JKM calculated at 0.30% of the reviewed monthly wage, so that the employer share is correct.
39. As a payroll user, I want JP calculated at 1% for the employee and 2% for the employer, subject to the effective-dated ceiling, so that both shares use the capped contribution base.
40. As a payroll user, I want each program and each employee/employer share rounded independently to whole rupiah using half-up rounding, so that displayed payroll results follow the agreed rounding rule.
41. As a payroll user, I want the employee JHT and JP shares to remain deductions and the JKK, JKM, and employer shares to remain employer costs, so that take-home pay is calculated correctly.
42. As a payroll user, I want the addon to require an IDR company and a calendar-month payslip, so that monthly statutory amounts are not interpreted using another currency or period.
43. As a payroll user, I want contribution results to identify the program, share, employee, employer, and contribution month, so that later reports can reconcile each result.
44. As a payroll administrator, I want a regular contribution to be recorded at most once per employee, employer, and contribution month, so that a second active payslip cannot duplicate the BPJS amount.
45. As a payroll administrator, I want concurrent payslip confirmations to preserve that one-active-contribution rule, so that simultaneous processing cannot create duplicate monthly contributions.
46. As a payroll user, I want an eligible active JKP enrollment to select JKK rates of 0.10%, 0.40%, 0.75%, 1.13%, or 1.60%, so that the JKK reallocation is reflected in payroll.
47. As a payroll user, I want an eligible active JKP enrollment to select the 0.20% JKM rate, so that the JKM reallocation is reflected in payroll.
48. As a payroll user, I want JKP to have no separate employee deduction or employer payable result, so that government funding is not presented as payroll cash due.
49. As an HR user, I want to review a wage or employee enrollment change that occurs within a contribution month, so that the feature does not guess which monthly inputs apply.
50. As a Payroll Manager, I want to review a mid-month employer-size, risk-class, rate, or ceiling change, so that one documented monthly state is selected.
51. As a Payroll Manager, I want the review to select the applicable full-month state without proration, so that a mid-month enrollment or parameter change does not create an unsupported partial-month amount.
52. As an HR user or Payroll Manager, I want each review to retain the selected source records, reason, reviewer, and review time, so that the monthly decision can be audited.
53. As a payroll user, I want finalized contribution results to retain an immutable snapshot of their wage, enrollment, employer settings, rates, and amounts, so that later edits do not rewrite history.
54. As a payroll administrator, I want a signed adjustment by program and employee/employer share on a later regular payslip, so that I can correct an earlier contribution in payroll.
55. As a payroll administrator, I want each adjustment to identify the original contribution month and reason, so that the correction remains traceable.
56. As a payroll user, I want positive and negative adjustments to increase or decrease the selected share, so that both underpayments and overpayments can be represented.
57. As a payroll administrator, I want adjustments restricted to valid program/share combinations, so that an employee deduction is not recorded against an employer-only program.
58. As a payroll administrator, I want an adjustment to require a regular payslip, so that the feature does not create adjustment-only payroll documents.
59. As a payroll user, I want a refund to reverse original contribution results and their adjustments using their original amounts, so that later rate or wage changes do not recalculate the reversal.
60. As a payroll administrator, I want a finalized contribution to be fully reversed only once, so that repeated refunds cannot duplicate credits.
61. As a payroll administrator, I want to confirm a replacement only after the original contribution is fully reversed or canceled, so that two active contributions cannot exist for the same month.
62. As a payroll administrator, I want attempts to undo a refund or cancellation rejected when a replacement is active, so that a correction cannot reactivate duplicate contributions.
63. As a payroll user, I want the reconciliation report to group confirmed contributions by company, reporting month, program, and employee/employer share, so that I can compare payroll totals with BPJS billing.
64. As a payroll user, I want the report to retain each transaction's original contribution month, so that backdated adjustments and refunds remain understandable.
65. As a payroll user, I want the report to include signed adjustments and reversals and exclude drafts and canceled activity, so that it reflects confirmed payroll activity only.
66. As a payroll user, I want the report to show JKP eligibility without adding a JKP payable amount, so that the report matches the payroll treatment.
67. As a payroll user with access to only some employees, I want the report to label totals as partial, so that I do not mistake a restricted total for the company-wide total.
68. As a multi-company payroll user, I want setup, payslip results, and report access limited to my allowed companies and employees, so that contribution records remain protected.
69. As a payroll administrator, I want an English setup guide with contribution examples and monthly workflows, so that HR and payroll users can configure and operate the feature.
70. As a maintainer, I want the statutory assumptions, glossary vocabulary, tests, and regulatory references documented, so that future changes can be reviewed without relying on hidden implementation knowledge.

## Implementation Decisions

- The technical home is the existing Odoo 20 core addon **l10n_id_payroll** (LGPL-3). Do not create a separately installable **l10n_id_payroll_bpjs_ket** addon. The optional **l10n_id_payroll_account** addon remains the home for accounting integrations. ADR 0010 defines independent business workflows within the shared core; ADR 0011 defines the two technical addon names. Company configuration remains selective even though capabilities share one addon.
- The first release covers private-sector PPU employees for micro, small, medium, and large employers. Store one effective-dated employer size and one effective-dated BPJS-assigned JKK risk class per Odoo company.
- Maintain shared effective-dated statutory parameters for program rates and JP wage ceiling. Record changes with reason, actor, and time. Never apply a current parameter set to a missing historical period.
- Maintain effective-dated employee program enrollment by employee, employer, and program. Maintain same-employer JKN PPU enrollment as Ketenagakerjaan-owned evidence in the shared core; do not import, synchronize, or infer it from BPJS Kesehatan participation records. Store the exact JKP registration date separately from the contribution-month participation period, consistent with ADR 0012.
- Validate JKP against Indonesian nationality, age under 54 on the actual registration date, active same-employer JKN PPU enrollment, and the required program set. Medium/large employer requirements are JKN, JKK, JHT, JP, and JKM; micro/small requirements are JKN, JKK, JHT, and JKM. If an employee satisfies eligibility but has no active JKP record for the month, block payroll until HR records or corrects the enrollment.
- Add a Ketenagakerjaan-owned HR wage review. Use the contract version's monthly basic wage plus the foundation's full monthly fixed allowance entitlements. Require explicit no-allowance review. Daily/hourly employees require an HR-reviewed monthly basic wage; do not infer conversions. Exclude variable and attendance-based payroll components from this reviewed wage.
- Require an IDR company and calendar-month payslip for contribution calculation. Use the same monthly wage base for JHT, JKK, and JKM; cap the JP base by its dated ceiling. Do not prorate contribution wage or rates.
- Use these statutory values: JHT employee 2% and employer 3.7%; standard JKK 0.24%, 0.54%, 0.89%, 1.27%, or 1.74%; standard JKM 0.30%; JP employee 1% and employer 2%. Seed the 2026 JP ceiling at Rp10,547,400 from 2026-01-01 through 2026-02-28, then Rp11,086,300 from 2026-03-01 through 2026-12-31, following BPJS letter B/1226/022026. For valid active JKP enrollment, apply JKK 0.10%, 0.40%, 0.75%, 1.13%, or 1.60% and JKM 0.20%. Round each program and employee/employer share independently to whole rupiah using half-up rounding.
- JKP contributes no separate payroll result or employee/employer payable amount. Its payroll effect is limited to validated eligibility and the conditional JKK/JKM rates.
- Provide separate salary-rule results for JHT employee/employer, JKK employer, JKM employer, and JP employee/employer. Administrators attach the rules to company structures; the feature does not supply a complete salary structure or net-pay formula.
- When wage, enrollment, employer size, risk class, or statutory values change within a month, require an HR or Payroll Manager review to select the applicable whole-month state. Record the reason, reviewer, time, and selected sources. A finalized payslip keeps an immutable calculation snapshot.
- Support signed adjustments by program and share on a later regular payslip, with original contribution month and reason. A refund reverses original result and adjustment values exactly and only once; a replacement can become active only after full reversal or cancellation. Enforce one active regular contribution per employee, employer, and month, including concurrent confirmations.
- Provide a manual company/reporting-month reconciliation grouped by program and contribution share. Include confirmed standard contributions, adjustments, and reversals with original contribution-month references. Show JKP eligibility without a payable amount, exclude draft and canceled activity, and label restricted employee totals as partial.
- Use HR access for employee enrollment and wage reviews and Payroll Manager access for statutory parameters and parameter reviews, with company and employee record rules.
- Seed validated effective-dated statutory defaults, including both 2026 JP ceiling periods. Require administrators to configure earlier periods and periods after 2026 that are not seeded; do not silently use current rates for historical calculations.

## Testing Decisions

- A good test exercises public, observable behavior: user-maintained setup, calculated payslip results, validation failures, confirmation and refund outcomes, accessible report values, and concurrent attempts. Tests should not depend on private helper implementation details.
- Use the public Odoo 20 payroll workflow through the ORM and form interactions on an isolated test database with synthetic records. The user confirmed this seam. Test **l10n_id_payroll** without the optional accounting addon and without BPJS Kesehatan setup or participation data.
- Use the existing payroll workflow and BPJS Kesehatan contribution, review, adjustment, refund, reconciliation, access, and concurrency tests as prior art. Keep Ketenagakerjaan participation and JKN eligibility evidence in their own models; the shared technical addon does not merge the business records.
- Verify employer-size, risk-class, and statutory parameter setup; overlapping periods; missing historical parameters; audit reasons; and company access.
- Verify all non-JKP contribution rates, all five JKK risk classes for both standard and JKP enrollment, the 2026 JP ceiling change from Rp10,547,400 through February to Rp11,086,300 from March, per-share whole-rupiah half-up rounding, and separate employee/employer results.
- Verify WNI and nationality-missing behavior, age on the exact JKP registration date, same-employer JKN PPU enrollment, employer-size-specific program requirements, invalid and missing JKP enrollment, and month-boundary enrollment periods.
- Verify fixed allowance inclusion, explicit no-allowance confirmation, daily/hourly reviewed monthly wage, non-IDR rejection, non-calendar payslip rejection, and missing/ambiguous wage configuration.
- Verify within-month wage, enrollment, employer, and statutory changes require the correct review; no proration occurs; and finalized snapshots remain stable after source changes.
- Verify signed adjustments, exact refunds, repeated refund rejection, replacement and cancellation safeguards, duplicate confirmation, and concurrency.
- Verify reporting-month grouping by program and share, original contribution-month traceability, inclusion of confirmed adjustments/reversals, exclusion of draft/canceled activity, JKP status without a payable amount, and partial-scope labeling.

## Out of Scope

- Government employees, BPU, construction workers, and Indonesian migrant workers.
- BPJS Ketenagakerjaan-specific accounting mappings, postings, and reversals. The core payroll feature must work without the optional accounting addon; the separate accounting integration remains in [l10n_id_payroll_account](../../l10n_id_payroll_account/README.md).
- External BPJS actions: e-SIPP/e-Dabu participant registration or submission, bill import, bank payment, automatic credit carryforward, and BPJS-side refund submission. Internal enrollment evidence, payroll refunds/replacements, and manual reconciliation are part of this feature.
- A separate JKP salary result, employee deduction, employer payable amount, or accounting entry for government-funded JKP.
- A complete company salary structure, basic-wage payment rules, allowance-payment rules, proration rules, or net-pay formula. Shared salary configuration and fixed-allowance entitlements already belong to the core foundation; this feature only consumes their reviewed inputs. See [salary configuration](../indonesian-payroll-salary-configuration/spec.md).
- PPh 21, TER, final tax-period reconciliation, and THR calculations. These are owned by the [PPh 21](../indonesian-payroll-pph21/spec.md) and [THR](../Indonesian-payroll-thr/spec.md) feature specs. The existing core PPh 21 bridge consumes BPJS Ketenagakerjaan result metadata; this feature owns the contribution values, not tax calculation.
- Automatic monthly-wage conversion for daily/hourly workers, automatic aggregation across employers, or choosing a responsible employer for an employee working for multiple companies.
- Automatic contribution calculation for non-calendar payroll periods or non-IDR companies.
- Adjustment-only payslips when an employee has no regular payslip available.
- Automatic historical statutory parameter generation for periods not supported by validated seeded values.

## Further Notes

- The supplied [BPJS payroll article](https://blog.agusramdan.web.id/artikel/2026-12-13-bpjs-odoo-indonesia.html) could not be retrieved during the design discussion. Treat it as supplemental; use applicable government regulations as the authority. The current BPJS public summary shows standard PU rates, while the JKP conditions and reallocated JKK/JKM rates must follow the applicable regulations.
- Regulatory references: [PP 44/2015](https://peraturan.bpk.go.id/Details/5612/pp-no-44-tahun-2015) for JKK/JKM rates and wage basis; [PP 46/2015](https://peraturan.bpk.go.id/Download/28934/PP%20Nomor%2046%20Tahun%202015.pdf) for JHT; [PP 45/2015](https://peraturan.bpk.go.id/Download/28931/PP%20Nomor%2045%20Tahun%202015.pdf) for JP; [PP 49/2023](https://peraturan.bpk.go.id/Details/266186/pp-no-49-tahun-2023) for JKP-related JKK/JKM reallocation; [PP 6/2025](https://peraturan.bpk.go.id/Details/314623/pp-no-6-tahun-2025) for current JKP program rules; and [BPJS PU information](https://www.bpjsketenagakerjaan.go.id/penerima-upah.html) for current published reference values.
- BPJS letter [B/1226/022026 dated 25 February 2026](https://494075.fs1.hubspotusercontent-na1.net/hubfs/494075/compliance-portal/notification-number-b1226022026.pdf) sets the JP wage ceiling at Rp11,086,300 from 1 March 2026. The BPJS PU information page still displays Rp10,547,400, which is the value through February 2026; use the letter for the later effective period.
- The package has two technical addons: **l10n_id_payroll** for non-accounting Indonesian payroll capabilities and optional **l10n_id_payroll_account** for localized accounting integration. ADR 0010 and ADR 0011 define that boundary; the resolved [addon migration-path issue](../indonesian-payroll-salary-configuration/issues/01-define-addon-migration-path.md) records the selected new-install-only package state. Do not interpret feature independence as a separate module per feature.
- BPJS Kesehatan, BPJS Ketenagakerjaan, PPh 21, THR, salary configuration, and their non-accounting bridges are implemented in the shared core addon, but remain separate business workflows. The [BPJS Kesehatan spec](../indonesian-payroll-bpjs-kesehatan/spec.md), salary-configuration, PPh 21, and THR slugs own their respective rules; this spec owns Ketenagakerjaan contributions and its evidence. The optional accounting addon remains separate.
- The Ketenagakerjaan JKN PPU evidence is stored independently for JKP validation. Do not reuse or synchronize BPJS Kesehatan participation records automatically; [ADR 0012](../../docs/adr/0012-store-independent-jkn-evidence-for-bpjs-ketenagakerjaan.md) records this decision.
- The current implementation already has Ketenagakerjaan models and workflow tests in **l10n_id_payroll**. See [the detailed plan](./plan.md) for the code inventory and ticket-by-ticket gap-first execution order. No separate Ketenagakerjaan module installation or migration is part of this scope.
