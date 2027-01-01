# Indonesian payroll foundation and BPJS Kesehatan

Status: ready-for-agent

Implementation plan: [ten implementation issues](./implementation-plan.md)

## Problem Statement

An Indonesian employer needs to calculate BPJS Kesehatan contributions consistently in payroll. The existing payroll addon supplies a configurable salary-rule engine, but the employer must create its own production salary structure, determine which wage amounts and limits apply, calculate the employee and employer shares, handle additional family members, and reconcile payroll results with BPJS billing.

The employer also needs shared Indonesian payroll data that can be reused across localization features. Fixed allowances and regional minimum-wage references should not have to be recreated inside each feature. Historical payroll must remain understandable after wage, location, participation, regulatory, or accounting settings change.

Payroll users need to avoid duplicate monthly contributions and incorrect reversals. They also need a clear way to handle differences from a BPJS bill, including adjustments for earlier periods, without treating employer costs as employee deductions. Companies may use the same database with different locations, access rights, and accounting choices.

## Solution

The existing `l10n_id_payroll` addon provides the shared Indonesian payroll foundation and BPJS Kesehatan workflow. Payroll and HR users maintain the relevant dated wage, workplace, participation, and authorization information. The Kesehatan feature calculates the employee, employer, and additional-family shares on the applicable monthly contribution base and exposes them as distinct payroll results. The separate `l10n_id_payroll_account` companion adds accounting integration when installed.

The payroll workflow must make missing or ambiguous information visible, preserve finalized results, support documented adjustments and reversals, and prevent duplicate active regular contributions. A company and reporting-month summary enables manual reconciliation with BPJS. The optional accounting companion preserves the original BPJS postings when a payslip is refunded.

BPJS Kesehatan results expose stable identity and company/period context consumed by the PPh 21 integration already implemented in shared `l10n_id_payroll`. BPJS Ketenagakerjaan, PPh 21, and THR are adjacent implemented features with their own detailed specs; their calculations remain outside this BPJS Kesehatan slice.

## User Stories

1. As a payroll administrator, I want an Indonesian payroll foundation based on the existing payroll addon, so that shared localization data can be reused.
2. As a payroll administrator, I want the foundation to work without accounting, so that payroll-only installations can use it.
3. As a payroll administrator, I want BPJS Kesehatan to use the shared foundation in `l10n_id_payroll`, so that its calculations share Indonesian payroll data.
4. As a payroll administrator, I want the BPJS Kesehatan workflow to work without payroll accounting, so that accounting remains optional.
5. As an accountant, I want to install the accounting companion when BPJS Kesehatan and payroll accounting are available, so that their integration is available when needed.
6. As a payroll administrator, I want to attach the provided BPJS salary rules to my company's payroll structure, so that I control when they are applied.
7. As a payroll administrator, I want to configure my own basic-salary, allowance-payment, proration, and net-pay rules, so that payroll follows my company's arrangements.
8. As a payroll administrator, I want the foundation to provide reusable data and calculation helpers without imposing a complete salary structure, so that it fits different payroll configurations.
9. As a payroll administrator, I want the addons to work without demo salary rules or categories, so that a production database can be configured explicitly.
10. As a payroll manager, I want the foundation to support companies with different currencies, so that its installation does not restrict unrelated companies.
11. As a payroll manager, I want BPJS Kesehatan calculation limited to companies using IDR, so that rupiah limits are not interpreted in another currency.
12. As a payroll manager, I want invalid or incomplete BPJS configuration to produce a clear error, so that payroll does not silently calculate an incorrect amount.
13. As an HR user, I want the contract wage to represent the monthly basic wage used for BPJS, so that it can be combined with fixed allowances.
14. As an HR user, I want separately recorded fixed allowances excluded from the contract wage used as basic wage, so that they are not counted twice.
15. As an HR user, I want to record a monthly basic wage for an hourly or daily worker, so that BPJS does not depend on an automatic hours-to-month conversion.
16. As an HR user, I want to record named fixed-allowance entitlements on an employee contract version, so that the full monthly amounts are available.
17. As an HR user, I want an entitlement expressed as a fixed monetary amount, so that a fixed monthly allowance can be represented.
18. As an HR user, I want an entitlement expressed as a percentage of basic wage, so that an allowance can follow the employee's basic wage.
19. As a payroll administrator, I want salary rules to access the same allowance entitlements, so that payroll and BPJS can use a shared source of monthly values.
20. As a payroll administrator, I want each company to choose how actual salary and allowances are prorated, so that payment rules remain under company control.
21. As a payroll user, I want the BPJS calculation to use full monthly entitlements when a full contribution is due, so that a prorated payslip does not unintentionally reduce the contribution base.
22. As an HR user, I want to confirm the eligible wage components for each contract version, so that BPJS uses reviewed information.
23. As an HR user, I want to confirm explicitly that an employee has no fixed allowances, so that no allowances is distinguishable from unfinished setup.
24. As a payroll user, I want all reviewed fixed-allowance entitlements included in the eligible wage, so that the contribution uses the agreed wage components.
25. As a payroll administrator, I want attendance-based allowances to remain ordinary payroll components, so that they are not treated as fixed allowances for BPJS.
26. As a payroll manager, I want to maintain a regional minimum-wage reference for each company workplace and effective period, so that local wage limits can be applied.
27. As a payroll manager, I want to identify a reference as UMP or UMK, so that the selected regional minimum is explicit.
28. As a payroll manager, I want to choose the applicable reference for each workplace, so that missing UMK data is not silently treated as proof that UMK does not apply.
29. As a payroll manager, I want workplace references to be effective-dated, so that historical and future contribution months use the applicable values.
30. As a payroll manager, I want regional minimum-wage references stored in IDR, so that their denomination remains clear.
31. As a payroll manager, I want no automatic currency conversion of those references, so that another addon must explicitly define any conversion it needs.
32. As a payroll manager, I want different companies to manage their own workplace references, so that each company controls its applicable locations and periods.
33. As a payroll manager, I want the ordinary BPJS wage floor to use the applicable UMK or UMP, so that the contribution base reflects the selected workplace reference.
34. As a payroll manager for a micro or small employer, I want to configure its applicable BPJS wage floor separately, so that the ordinary UMK/UMP floor is not assumed to apply.
35. As a payroll manager, I want an explicitly entered and confirmed zero floor to be distinguishable from a missing floor, so that zero is never assumed automatically.
36. As a payroll user, I want calculation stopped when a required floor is missing, so that the employee is not charged using an unconfigured minimum.
37. As a payroll user, I want invalid negative settings and a floor above the ceiling rejected, so that incompatible limits do not produce a contribution.
38. As a payroll manager, I want the initial employee, employer, and additional-family rates and ceiling available from 1 December 2026, so that the current standard rules can be configured consistently.
39. As a payroll manager, I want earlier-period statutory values entered explicitly, so that current defaults are not silently applied to older payroll.
40. As a payroll manager, I want rates and the ceiling maintained with effective dates, so that changes can be applied to the relevant contribution months.
41. As a payroll manager, I want the national rates and ceiling shared across companies, so that a statutory revision has one shared source.
42. As a payroll manager, I want changes to shared settings to show that all companies are affected, so that I understand their scope.
43. As a payroll manager, I want shared-setting changes to record who changed them, when, and why, so that the change can be audited.
44. As a payroll manager, I want to confirm the applicable values when a rate, ceiling, or workplace floor changes within a contribution month, so that the addon does not guess the monthly treatment.
45. As a payroll manager, I want the selected monthly parameter values and reason recorded, so that the decision can be reviewed later.
46. As an HR user, I want to mark whether a BPJS Kesehatan contribution applies through this employer, so that payroll follows the employee's participation.
47. As a payroll user, I want an unset participation status to stop calculation, so that an unreviewed employee is not silently included or excluded.
48. As a payroll user, I want an explicitly not-applicable participation status to produce no regular contribution, so that it is distinct from missing setup.
49. As an HR user, I want to record the first and last contribution months for a participation period, so that payroll uses the correct months.
50. As an HR user, I want participation months selected using BPJS records and applicable rules, so that they are not inferred solely from hire or termination dates.
51. As an HR user, I want multiple separate participation periods for an employee and employer, so that a returning employee's history is retained.
52. As a payroll manager, I want participation periods for the same employee and employer to be non-overlapping, so that a month has an unambiguous status.
53. As an HR user, I want participation determined separately for each employer using relevant BPJS guidance, so that the addon does not invent a universal multiple-employer rule.
54. As a payroll user, I want the automatic contribution calculated on a calendar-month payslip, so that one contribution month has a clear payroll period.
55. As an HR user, I want to record the number of registered additional family members for each applicable period, so that the additional contribution can be calculated.
56. As an HR user, I want no additional-family charge when the count is zero, so that employees are charged only for registered additional members.
57. As an employee, I want the additional-family contribution calculated per registered additional member, so that the deduction matches the number covered.
58. As an employee, I want the additional-family contribution shown as my share, so that it is distinguishable from the employer's standard contribution.
59. As an HR user, I want to record that the employee's written additional-family deduction authorization is on file, so that payroll has evidence of permission.
60. As a payroll user, I want calculation stopped when an additional-family count is positive but authorization is not recorded, so that the deduction is not made without the agreed confirmation.
61. As an HR user, I want the count and authorization to reflect the relevant period, so that changes do not overwrite historical payroll context.
62. As an HR user, I want to record a registered parent as an additional family member even when no spouse or children use standard coverage, so that the additional charge reflects registration.
63. As an HR user, I want to record the additional-family count without maintaining individual family identities in this addon, so that payroll uses only the information needed for calculation.
64. As an employee, I want a positive additional-family adjustment deducted only when written authorization covers it, so that an earlier-period correction is authorized.
65. As a payroll user, I want the eligible wage to consist of monthly basic wage and reviewed fixed allowances, so that variable payroll amounts do not enter the standard contribution base.
66. As a payroll user, I want the applicable wage floor applied when the eligible wage is below it, so that the contribution base uses the configured minimum.
67. As a payroll user, I want the wage ceiling applied when the eligible wage exceeds it, so that the contribution uses the configured maximum.
68. As an employee, I want the employee contribution calculated at the applicable employee rate, so that my standard deduction is identifiable.
69. As an employer, I want the employer contribution calculated at the applicable employer rate, so that my standard cost is identifiable.
70. As a payroll user, I want the combined standard contribution rounded to the nearest whole rupiah using half-up rounding, so that the standard amount matches the agreed rounding policy.
71. As a payroll user, I want the employee share rounded separately using half-up rounding, so that the employee deduction is a whole-rupiah amount.
72. As an accountant, I want any rounding difference between the standard total and employee share assigned to the employer share, so that the two shares reconcile to the rounded total.
73. As a payroll user, I want each additional-family contribution rounded separately before multiplying by the count, so that the per-person calculation is consistent.
74. As a payroll user, I want whole-rupiah rounding applied explicitly, so that Odoo's currency or payroll decimal precision does not change the agreed result.
75. As an employee, I want my standard and additional-family deductions visible as separate payroll results, so that I can understand my take-home pay.
76. As an employer, I want the employer contribution shown as a separate cost, so that it does not directly increase or reduce employee take-home pay before tax.
77. As a payroll administrator, I want the net-pay formula to include employee deductions and exclude the direct employer cost, so that the structure produces the intended take-home pay.
78. As an HR user, I want payroll to detect a wage or workplace change anywhere within the contribution month, so that the month's applicable values are reviewed.
79. As an HR user, I want to select the eligible wage and workplace floor from relevant contract versions, so that the monthly BPJS basis can reflect applicable records.
80. As an HR user, I want to select the wage and workplace floor from different versions when justified, so that their different effective timing can be represented.
81. As an HR user, I want the reason for a mid-month choice recorded, so that another payroll user can understand it.
82. As a payroll user, I want the addon to inspect the whole month independently of the generic payslip's selected contract version, so that a mid-month change is not missed.
83. As a payroll user, I want only one regular BPJS calculation for the employee, employer, and contribution month, so that multiple versions do not create duplicate charges.
84. As a payroll user, I want to prepare multiple draft payslips for the same month, so that I can work with drafts before choosing the confirmed result.
85. As a payroll manager, I want confirmation and other state changes to preserve the one-active-contribution limit, so that competing or repeated operations cannot create a second active regular contribution.
86. As a payroll manager, I want that limit preserved when confirmations occur concurrently, so that parallel payroll processing cannot bypass it.
87. As a payroll manager, I want undoing a refund or cancellation checked against an existing replacement, so that the original and replacement cannot both become active.
88. As a payroll user, I want finalized payslip amounts left unchanged until an explicit reopening and recalculation, so that later setting changes do not silently rewrite payroll.
89. As a payroll user, I want a historical recalculation to use values applicable to the contribution month, so that it does not use today's settings by default.
90. As a payroll user, I want a full refund to reverse the original BPJS amounts, so that later wage or rate changes do not alter the reversal.
91. As a payroll manager, I want a second full reversal of the same contribution prevented, so that a duplicate refund cannot be confirmed.
92. As a payroll manager, I want a replacement regular contribution allowed after the original is fully reversed or canceled, so that a corrected payslip can be issued.
93. As an authorized payroll user, I want to adjust employee, employer, and additional-family shares separately on a later regular payslip, so that a BPJS billing difference can be corrected.
94. As a payroll user, I want a positive adjustment to increase the contribution due, so that the sign has the same meaning for each share.
95. As a payroll user, I want a negative adjustment to decrease the contribution due, so that an overcharge can be credited.
96. As a payroll user, I want each adjustment to include a reason and its original contribution month, so that the correction can be traced.
97. As a payroll user, I want to reference an earlier month whose payslip was processed outside Odoo, so that migration history can still be corrected.
98. As a payroll user, I want a negative net contribution shown as a credit, so that an overpayment is not concealed.
99. As a payroll manager, I want adjustments entered on an available regular payslip, so that cases without such a payslip can be handled through the agreed manual process.
100. As a payroll manager, I want a BPJS summary by company and reporting month, so that payroll can be reconciled with BPJS billing.
101. As a payroll user, I want the summary to show employee, employer, and additional-family shares separately, so that I can understand the amount due.
102. As a payroll user, I want signed adjustments and their original contribution months shown, so that prior-period corrections are identifiable.
103. As a payroll user, I want reversals shown with the opposite effect of the original contribution, so that the summary does not add a refund as another charge.
104. As a payroll user, I want a regular contribution to default to its payslip month for reporting, so that routine payroll needs no additional month selection.
105. As a payroll user, I want to select the reporting month for a refund or backdated replacement, so that a later transaction can be reported in the appropriate month.
106. As a payroll user, I want the original contribution month retained when the reporting month differs, so that I can trace the transaction to the period it corrects.
107. As a payroll user, I want the summary to include confirmed payslips and reversals rather than drafts, so that it represents confirmed payroll activity.
108. As a payroll officer, I want to see only payslips and employees I can access, so that the summary respects existing payroll permissions.
109. As a payroll manager, I want the summary restricted to my allowed companies, so that another company's payroll is not disclosed.
110. As a payroll officer, I want a total based on a partial employee scope labeled accordingly, so that it is not mistaken for a complete company total.
111. As an accountant, I want the summary to reconcile employee deductions and employer costs as amounts due rather than blindly sum their payroll signs, so that the BPJS total is correct.
112. As an accountant, I want to reconcile the summary against BPJS manually, so that registration, submissions, payments, and credits can be managed through the established external process.
113. As a company administrator, I want to choose explicitly whether BPJS-specific results are posted to accounting before confirming BPJS payroll, so that companies in one database can use different accounting modes.
114. As an accountant, I want BPJS-specific accounting lines omitted when my company has disabled BPJS posting, so that the payroll-only mode is respected.
115. As an accountant, I want other payroll accounting to continue under its existing configuration, so that disabling BPJS-specific postings does not disable payroll accounting entirely.
116. As an accountant, I want both debit and credit accounts configured for applicable BPJS rules when BPJS accounting is enabled, so that each BPJS posting can be traced and reversed.
117. As an accountant, I want to choose account mappings for my company, so that the addons do not impose fixed chart-of-account numbers.
118. As an accountant, I want the original BPJS journal accounts and amounts retained, so that refunds use the original postings even if current mappings change.
119. As an accountant, I want a refund to reverse original BPJS postings after the company has disabled BPJS accounting, so that an existing liability is not left behind.
120. As an accountant, I want a refund to create no BPJS reversal when the original payslip had no BPJS postings, so that enabling accounting later does not invent an original entry.
121. As an accountant, I want replacement or in-place recalculation of an accounted payslip to wait until the original payroll entry is canceled or fully reversed with the reversal posted, so that payroll entries are not duplicated.
122. As the PPh 21 workflow, I want BPJS employee, employer, and additional-family results and their adjustments and reversals to have stable semantic identification, so that tax integration does not rely solely on editable salary-rule codes.
123. As the PPh 21 workflow, I want employee, company, and relevant period context available with BPJS results, so that applicable tax treatment can use the original contribution and reporting periods.
124. As a payroll maintainer, I want BPJS Ketenagakerjaan, PPh 21, and THR features to share `l10n_id_payroll` while their detailed rules remain documented separately, so that module consolidation does not blur their business boundaries.
125. As a payroll maintainer, I want PPh-specific rules and classifications owned by the implemented PPh feature, so that the general payroll foundation does not impose tax-specific behavior.

## Implementation Decisions

- The current package has two technical addons: shared **l10n_id_payroll** and optional **l10n_id_payroll_account**. BPJS Kesehatan is implemented as a feature of the shared addon; keep its calculations and results scoped as described here.
- The Indonesian payroll foundation depends on the existing payroll addon. It owns reusable contract-version fixed-allowance entitlements and manually maintained UMP/UMK references selected by company, workplace, and effective period. It provides data and helpers without a complete salary structure or basic-salary and allowance-payment rules.
- The shared `l10n_id_payroll` addon owns health-specific participation, wage reviews, contribution parameters, calculations, salary rules, adjustments, reversal safeguards, and the reconciliation summary alongside the Indonesian payroll foundation.
- The optional `l10n_id_payroll_account` companion depends on `l10n_id_payroll` and `payroll_account`; install it only where BPJS accounting integration is wanted. Neither the foundation nor the BPJS calculation requires it.
- The foundation supports different company currencies. UMP/UMK references are denominated in IDR and are not automatically converted. BPJS Kesehatan calculation requires the payroll company's currency to be IDR.
- Treat the existing contract wage as monthly basic wage for this calculation. HR must review it even for hourly or daily workers. Fixed-allowance entitlements are full monthly amounts, either fixed monetary amounts or percentages of basic wage; all entitlements in the fixed-allowance list enter the reviewed BPJS eligible wage.
- HR explicitly reviews each contract version's BPJS wage components, including a confirmation that there are no fixed allowances. Attendance-dependent and other variable payroll components are handled by ordinary company salary rules.
- Each company selects the applicable UMP or UMK reference for each workplace and effective period. No complete national district or wage dataset is assumed. Missing UMK data is not interpreted as confirmation that only UMP applies.
- BPJS Kesehatan applies the company workplace's applicable regional minimum wage as the ordinary wage floor. A micro or small employer has a separately configured floor. A zero floor is permitted only when explicitly entered and confirmed as applicable; it is never inferred from the employer's size.
- Keep one effective-dated table of national employee, employer, and additional-family rates and the wage ceiling shared across companies. Provide the agreed defaults of 1%, 4%, 1%, and Rp12,000,000 from 1 December 2026. Earlier values require explicit configuration. Shared changes must communicate their cross-company effect and record who changed them, when, and why.
- Reject missing or invalid required information, negative configuration values, and a wage floor above the ceiling. When a rate, ceiling, or workplace floor changes during a contribution month, a Payroll Manager confirms and records the applicable values and reason.
- HR records participation by employee and employer in non-overlapping contribution-month periods. An explicitly not-applicable status yields no regular contribution; an unset status stops calculation. Participation is not inferred solely from employment start or end dates.
- The standard BPJS contribution covers the PPU employee and, as applicable under BPJS registration and eligibility rules, up to one legal spouse and three eligible children. HR maintains the effective count of registered additional family members and confirmation of written authorization. A positive count without recorded authorization stops calculation. A positive additional-family adjustment also requires authorization covering that deduction; individual family identities and automatic eligibility determination are outside this addon.
- For a full monthly contribution, the eligible wage is monthly basic wage plus all reviewed fixed-allowance entitlements. Apply the selected floor and ceiling to obtain the contribution base. Calculate the standard total using the sum of the applicable employee and employer rates, round it to a whole rupiah using half-up rounding, round the employee share the same way, and assign the remainder to the employer. Round the additional-family amount per person before multiplying by the registered count.
- Provide distinct employee, employer, and additional-family payroll results. The company configures its net-pay formula so employee deductions affect take-home pay and the employer contribution is a separate cost before tax.
- Detect relevant contract versions throughout the contribution month independently of the generic payslip's selected version. If the eligible wage or workplace changes during the month, HR selects the applicable wage and workplace floor, potentially from different versions, and records the reason.
- Calculate regular BPJS contributions on calendar-month payslips. Multiple drafts are permitted, but confirmation and any other state transition must preserve at most one active regular contribution for each employee, employer, and contribution month. The invariant must also hold under concurrent confirmations and when a refund or cancellation is undone.
- Preserve finalized payroll amounts until an explicit reopening and recalculation. Historical recalculation uses the selected values applicable to the original contribution month. Before an accounted payslip is recalculated and confirmed in place, cancel or fully reverse its original payroll journal entry and post the reversal, preserving the original posting history.
- Allow authorized payroll users to enter signed employee, employer, and additional-family adjustments on a later regular payslip. Positive amounts increase the contribution due; negative amounts decrease it. Record the reason and original contribution month, including for periods whose original payroll was outside Odoo. Show a negative net amount as a credit; BPJS offset or refund processing remains manual.
- A full refund uses the original BPJS payroll amounts, prevents a second full reversal, and permits a replacement only after the original is fully reversed or canceled. Canceling or undoing a reversal must not reactivate an original while a replacement is already active.
- Provide a company and reporting-month summary of confirmed employee, employer, and additional-family shares, signed adjustments, reversals, total due or credit, and original contribution months. Regular results default to the payslip month; a payroll user chooses the reporting month for refunds and backdated replacements.
- Respect existing payslip and company access when collecting summary data. Payroll Officers and Managers can enter adjustments for payslips they can access; Payroll Managers manage statutory settings and workplace floors. Totals based on partial employee access must be labeled as partial.
- Each company explicitly chooses whether BPJS-specific amounts are posted when the accounting companion is available. If the choice is unset, BPJS payslip confirmation stops with a clear message. When enabled, both debit and credit accounts are required for applicable BPJS salary rules; the addons do not prescribe account numbers. When disabled, BPJS-specific salary-rule lines on new payslips are omitted from journal entries, while other payroll accounting continues as configured and can still reflect net-pay effects.
- Preserve traceability to the original BPJS journal postings and use their original accounts and amounts for refunds even if rule mappings or the company's BPJS accounting mode change. A refund creates no BPJS accounting reversal when the original payslip had no BPJS postings. An accounted contribution is eligible for replacement only after its original accounting entry is canceled or its reversal is posted.
- Expose stable BPJS-specific identification for employee, employer, and additional-family results, adjustments, and reversals, together with employee, company, and relevant period context. The implemented PPh 21 workflow in `l10n_id_payroll` consumes these results without relying solely on editable salary-rule codes. Do not assume the BPJS contribution month or reporting month is automatically the PPh 21 tax period.
- Keep PPh 21 rates, PTKP, tax classifications, and final tax-period reconciliation in the PPh 21 feature implemented in `l10n_id_payroll`; see the [PPh 21 spec](../indonesian-payroll-pph21/spec.md). BPJS Ketenagakerjaan and THR are also implemented in the shared addon with separate business specs; their presence does not make their detailed rules part of this Kesehatan spec.

## Testing Decisions

- A good test exercises public, observable behavior: configured payroll inputs, calculated payslip results, confirmation or reversal outcomes, accessible summary values, and posted journal entries. It should not depend on private helper implementation details.
- Use the public Odoo payroll workflow through the ORM and form interactions on a real, isolated test database as the primary seam. Exercise configuration, payslip calculation, confirmation, refund, reporting, access, concurrency, and accounting through that workflow. The user confirmed this testing seam.
- Create synthetic payroll data in the test database and clean it up through the test framework or by disposing of the database. Exercise concurrent confirmation with independent transactions. Odoo form helpers cover server-side form behavior and do not by themselves automate browser rendering.
- Cover three installation configurations: the Indonesian payroll foundation alone; the foundation with BPJS Kesehatan and no payroll accounting; and those addons with the optional accounting companion. Verify that the base can be used independently and that the companion behaves correctly when available.
- Use the existing [payslip flow tests](../../payroll/tests/test_payslip_flow.py), [payroll test fixture](../../payroll/tests/common.py), [refund and cancellation tests](../../payroll/tests/test_payroll_cancel.py), and [payroll accounting tests](../../payroll_account/tests/test_payroll_account.py) as prior art. Existing demo categories and formulas must not be assumed to be production data.
- Verify fixed monetary and percentage allowances, explicit no-allowance review, exclusion of attendance-based components, full monthly BPJS entitlement despite payroll proration, and monthly wage entry for hourly or daily workers.
- Verify company/workplace UMP or UMK selection, dated changes, missing references, explicit micro or small employer floors, confirmed zero versus missing, invalid negative values, a floor above the ceiling, and mid-month manager review. Check multi-company separation and non-IDR rejection for BPJS calculation.
- Verify participation periods by employee and employer, unset versus not-applicable status, gaps and returns, additional-family counts, missing written authorization, authorized positive family adjustments, and historical count changes.
- Verify the following current-rate examples with a Rp12,000,000 ceiling and the stated floor:

  | Eligible wage | Floor | Additional family members | Contribution base | Employee | Employer | Additional family | Total due |
  | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | Rp10,000,000 | Rp5,000,000 | 2 | Rp10,000,000 | Rp100,000 | Rp400,000 | Rp200,000 | Rp700,000 |
  | Rp15,000,000 | Rp5,000,000 | 2 | Rp12,000,000 | Rp120,000 | Rp480,000 | Rp240,000 | Rp840,000 |
  | Rp3,000,000 | Rp5,000,000 | 0 | Rp5,000,000 | Rp50,000 | Rp200,000 | Rp0 | Rp250,000 |

- Verify the half-up boundary at a contribution base of Rp5,000,010: the standard total is Rp250,001, the employee share is Rp50,000, and the employer remainder is Rp200,001. Verify per-person family rounding and explicit whole-rupiah behavior when Odoo currency precision allows decimals.
- Verify mid-month wage and workplace changes, independent selection from relevant versions, recorded review reasons, mid-month regulatory parameter review, historical values after settings change, and one BPJS calculation even if the generic payroll engine selects or evaluates multiple versions.
- Verify multiple drafts, duplicate confirmation, concurrent confirmation, full refund from original values, duplicate refund prevention, replacement after reversal, and attempts to undo a refund or cancellation after a replacement is active.
- Verify positive and negative adjustments to each share, the original contribution-month reference, a legacy month without an Odoo payslip, negative net credit, and summary grouping by reporting month. A regular Rp80,000 employee share plus Rp320,000 employer share, with a +Rp10,000 employee adjustment and a -Rp5,000 employer adjustment, must report Rp405,000 due.
- Verify that the summary does not net an employee deduction against the employer cost as if the result were the amount due, reverses credit-note effects, excludes unconfirmed activity, respects company and payslip access, and labels partial totals.
- With the accounting companion, verify that an unset company mode blocks confirmation, each selected mode behaves as configured, account pairs are required when applicable, and refunds use the original BPJS postings after account mappings or accounting mode change. Verify that an originally unposted contribution has no BPJS accounting reversal, and that a replacement or in-place recalculation cannot create a second posted payroll entry before the original entry is canceled or its reversal is posted.
- Verify stable BPJS result identification and employee/company/period context after salary-rule codes are changed. Do not treat the BPJS reporting or contribution month as a tested PPh 21 tax-period rule; tax calculation belongs to the later tax-addon design.

## Out of Scope

- Implementing BPJS Ketenagakerjaan, PPh 21/TER/final-period reconciliation, or THR is outside this BPJS Kesehatan slice. Those features are implemented in `l10n_id_payroll` and specified in [BPJS Ketenagakerjaan](../indonesian-payroll-bpjs-ketenagakerjaan/spec.md), [PPh 21](../indonesian-payroll-pph21/spec.md), and [THR](../Indonesian-payroll-thr/spec.md).
- Tax classification, PTKP, statutory PPh tables, and PPh withholding are owned by the implemented PPh 21 feature; see its [specification](../indonesian-payroll-pph21/spec.md). Tax facilities and tax forms remain outside that feature's documented v1 scope.
- A complete Indonesian salary structure and automatic salary payment, proration, and net-pay rules remain outside this BPJS Kesehatan slice. Shared fixed-allowance entitlements, company salary configuration, and minimum-wage references are implemented separately; see the [salary configuration spec](../indonesian-payroll-salary-configuration/spec.md). BPJS Kesehatan consumes reviewed wage inputs.
- External e-Dabu integration/submission, bank transfers, automatic bill import or credit carryforward, and automatic refund submission to BPJS remain out of scope. This slug includes participant-period enrollment, additional-family counts and authorization evidence, contribution adjustments, and internal refund/reversal records.
- Creating BPJS Kesehatan adjustment-only payslips without an available regular payslip. The separate former-employee PPh payment workflow does not provide a BPJS adjustment basis.
- Automatically deriving a monthly basic wage from hourly or daily work; hourly and daily workers need a reviewed monthly wage input.
- Automatically maintaining a national UMK/UMP dataset, inferring a missing UMK from missing data, or converting minimum-wage references between currencies. Company-level wage references and reviewed values are handled by the [salary configuration feature](../indonesian-payroll-salary-configuration/spec.md).
- Automatically deciding the responsible employer or combining wages when a person has multiple employers. Verified statutory-employer scope and company-mapping records are implemented in shared core; automatic liability inference and wage aggregation remain excluded. See the [employer identity research note](../indonesian-payroll-statutory-roadmap/research/06-employer-identities.md).
- Automatically calculating BPJS contributions for non-calendar payroll periods or non-IDR payroll companies. The current Kesehatan workflow accepts calendar-month periods and rejects non-IDR calculations.
- BPJS Kesehatan participant segments outside the agreed non-government employer PPU payroll scope.
- Maintaining individual additional-family identities or replacing the employee's written authorization with inferred consent. The implemented workflow stores a reviewed count and authorization evidence.

## Further Notes

BPJS Ketenagakerjaan, PPh 21, and THR capabilities are already implemented in the shared **l10n_id_payroll** addon. Their detailed scope is documented in the [BPJS Ketenagakerjaan](../indonesian-payroll-bpjs-ketenagakerjaan/spec.md), [PPh 21](../indonesian-payroll-pph21/spec.md), and [THR](../Indonesian-payroll-thr/spec.md) specs. The shared addon boundary does not move their rules into this BPJS Kesehatan spec; PPh consumes classified Kesehatan results through the implemented payroll integration.

The existing payroll engine's salary-rule and category codes are configurable, and its familiar sample categories and formulas are demo data. Its historical payslip sum is filtered by employee and dates but not company and includes only slips wholly contained in the requested range. These remain constraints on legacy aggregation. The implemented PPh 21 workflow has a separate employer and period design; consult the [PPh 21 spec](../indonesian-payroll-pph21/spec.md) and workflow tests before changing cumulative source selection.

Employer-paid BPJS Kesehatan contributions are employment income for PPh 21 purposes for permanent employees. The PPh 21 feature in `l10n_id_payroll` owns tax classification and withholding, while this Kesehatan feature owns contribution calculations and result context. For permanent employees, the implemented final tax-period reconciliation compares tax due for the year or applicable part-year with earlier withholding; detailed rules and exceptions are documented in the [PPh 21 spec](../indonesian-payroll-pph21/spec.md).

The applicable micro or small employer contribution floor must be configured; this specification does not prescribe a value. HR determines contribution applicability for a person with multiple employers using relevant BPJS records and guidance. The system does not infer that legal decision from employer-group membership or payroll company alone.

## Regulatory references:

- [Perpres 117/2026](https://perpajakan.ddtc.co.id/id/sumber-hukum/peraturan-pusat/peraturan-presiden-117-tahun-2026), effective 1 December 2026, including Articles 5 and 117-123 on family coverage, contribution shares, limits, and the wage basis.
- [BPJS Kesehatan contribution management guidelines, Perdir 67/2021](https://peraturan.bpk.go.id/Download/347995/Perdir%20BPJS%20Nomor%2067%20Tahun%202021%20tentang%20Pedoman%20Pengelolan%20Iuran.pdf), including the private-employer discussion of rounding, additional-family contributions, and authorization. These guidelines predate Perpres 117/2026; their continued operational application should be checked against current BPJS billing. Assigning a rounding difference to the employer is an agreed design decision.
- [Ministry of Finance Regulation 168/2023, Article 5](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf#page=9), on employer-paid health contributions as employment income for permanent employees.
- [DJP text of PMK 168/2023, Article 15](https://pajak.go.id/id/peraturan/wj1rkowdL2-168-tahun-2023), on monthly TER and final tax-period calculation for permanent employees and periodic pensioners.

The user-provided [BPJS article](https://blog.agusramdan.web.id/artikel/2026-12-13-bpjs-odoo-indonesia.html) and [PPh 21 article](https://blog.agusramdan.web.id/artikel/2026-12-15-pph21-payroll-odoo20-indonesia.html) could not be retrieved during the design interview. Domain vocabulary is recorded in the [glossary](../../GLOSSARY.md); architectural trade-offs are recorded in the [decision records](../../docs/adr/).
