Status: ready-for-agent

# Indonesian payroll ready slices

## Problem Statement

Indonesian employers need payroll records and workflows that cover the normal wage basis, the worker classifications needed for withholding, standard THR, and required BPJS reporting data. The repository already contains a shared payroll foundation, PPh 21, THR, and BPJS operations. Extending these areas without clear legal and product boundaries risks duplicating shipped behavior, treating an unsupported tax category as calculable, or collecting more personal data than a statutory workflow needs.

## Solution

Keep the existing payroll workflow for agreed monthly, daily, hourly, and unit/result wages and overtime evidence; make tax-recipient routes explicit, including PPh 26 beyond the current monthly non-resident employee route; preserve standard THR as an independently usable workflow; and maintain BPJS data only where a cited program obligation requires it, using the existing employer mappings and operations records. Preserve shipped behavior and block unsupported routes. Keep localized accounting optional.

## User Stories

1. As an HR user, I want a contract version to retain the agreed basic wage and fixed-allowance entitlements, so that the payroll wage basis can be reviewed against the worker's agreement.
2. As a payroll administrator, I want the existing monthly, daily, hourly, and unit/result wage bases to remain reviewable through Odoo Payroll, so that different agreed wage arrangements use the existing engine.
3. As a payroll manager, I want the full monthly entitlement distinguishable from a prorated payslip amount, so that wage reporting and payment rules use the appropriate value.
4. As a payroll administrator, I want employee deductions distinct from employer costs, so that only authorized employee deductions reduce net pay.
5. As an HR user, I want overtime instructions and worker agreement retained with scheduled and actual overtime time, so that the employer can show the required authorization and evidence.
6. As a payroll manager, I want overtime evidence linked to the relevant worker, period, and payroll record, so that it can be reviewed later without using payroll as an attendance system.
7. As a payroll user, I want a missing or ambiguous wage basis to block its dependent wage result and incomplete overtime evidence to block review or use of that evidence, so that unrelated regular salary results can still be processed.
8. As an HR user, I want tax residency recorded explicitly, so that the system never infers residency from nationality.
9. As a tax administrator, I want the recipient's PPh classification and payment pattern recorded separately from tax-residency evidence, so that each withholding path can be reviewed against its own requirements.
10. As a tax administrator, I want explicit classifications for domestic resident employees, non-resident recipients, irregularly paid commissioners or supervisors, Bukan Pegawai, activity participants, periodic pension recipients, employees making partial pension-benefit withdrawals, and former employees, so that the system can identify the relevant statutory route.
11. As a payroll user, I want withholding to use only a method explicitly supported for the selected recipient and payment pattern, so that the system does not apply TER or another method by analogy.
12. As a tax administrator, I want a supported non-resident path to retain treaty-rate eligibility and its required evidence, so that a treaty rate is used only when substantiated.
13. As a payroll officer, I want unsupported, incomplete, or conflicting tax setup to block calculation with a clear reason, so that no unreviewed amount is presented as valid withholding.
14. As a tax manager, I want confirmed tax results to retain the classification, evidence references, employer, and rule version used, so that later profile changes do not rewrite payroll history.
15. As an HR user, I want standard THR eligibility to use the existing direct-worker PKWTT/PKWT and service-period rules, so that current supported workers receive the established treatment.
16. As a payroll user, I want standard THR wage basis to follow the existing monthly, daily-average, hourly part-time, and supported unit/result history rules, so that THR remains consistent with the configured wage basis.
17. As a payroll manager, I want each holiday occurrence, assignment, calculation snapshot, payment date, and reconciliation to remain separate and auditable, so that repeated occurrences do not merge into one entitlement.
18. As a payroll user, I want the standard THR workflow to remain usable without configuring PPh 21 or accounting, so that statutory capabilities remain independently selectable.
19. As a BPJS administrator, I want employer and program mappings to remain the authoritative employer setup, so that the register does not create a parallel source of truth.
20. As an HR/BPJS user, I want current worker and program-specific family data, effective values, and update evidence available only where a cited BPJS obligation requires them, so that required data can be reported and followed up without collecting unrelated information.
21. As a BPJS operator, I want each update to retain its owner, verified due date, status, agency reference, and manual portal evidence, so that follow-up is traceable.
22. As a payroll manager, I want BPJS data access limited to authorized company and program users, so that worker and family information is purpose-limited.
23. As a payroll administrator, I want BPJS contribution calculations and operations to keep their existing periods and snapshots, so that the register does not silently alter payroll or reconciliation history.
24. As an employer, I want the workflows to continue using the existing Odoo Payroll and localized addon setup, so that payroll remains usable without accounting and without a vendor-specific BPJS connector.
25. As a tax administrator, I want a mid-year residency change to preserve prior PPh 26 snapshots and require a reviewed transition, so that employer reconciliation does not apply an unvalidated cross-status credit.

## Implementation Decisions

- Keep all non-accounting behavior in `l10n_id_payroll`; keep localized accounting integration optional in `l10n_id_payroll_account`. Continue to use OCA `payroll` and its existing salary structures, rules, contract versions, payslips, and access patterns. This follows ADR-0010.
- Treat shipped monthly, daily, hourly, and unit/result wage bases and the overtime-evidence workflow as the foundation baseline. The **Daily wage basis** is an agreed rate per paid workday; it is separate from the payment cadence. Only close a documented gap; do not recreate shipped models or workflows. Continue to use the existing salary structures, rules, contract versions, and payslips.
- Keep overtime evidence capture and review separate from overtime-pay calculation. Missing or ambiguous evidence blocks review or use of the overtime evidence only; it does not block unrelated regular payroll results. The existing record retains the instruction, scheduled and actual time, worker agreement, and association with the worker, period, and payroll record. Keep attendance devices and general timesheets out of scope. UU 27/2026 Pasal 116(2)–(3) sets the general overtime multipliers and hourly wage base; leave automatic overtime calculation out of this slice while delegated details and sector exceptions are reviewed under Pasal 116(5) and applicable implementing rules.
- Treat existing domestic employee, commissioner/supervisor, Bukan Pegawai, activity-participant, pension, and former-employee workflows as shipped PPh baselines. Preserve them and the existing monthly non-resident employee PPh 26 route. Extend PPh 26 to other non-resident recipient and payment categories listed in PMK 168/2023 where the rule and required inputs are explicit. Keep tax residency separate from recipient category and payment pattern; never infer it from nationality.
- For a supported non-resident recipient, use the PMK 168/2023 PPh 26 basis of gross income and the 20% final rate or an applicable treaty rate. Require reviewed treaty eligibility evidence and retain it in the result snapshot. Do not use a resident TER or Article 17 method for a non-resident route. Stop calculation for unsupported or ambiguous classification, gross basis, or treaty evidence. Preserve employer NPWP/NITKU, access, and reconciliation behavior under ADR-0013; preserve the former-employee boundary under ADR-0016. DTP, severance, termination compensation, and separately paid post-termination THR remain out of scope.
- The route boundary is:

  | Recipient/payment route | Preserve existing domestic route | PPh 26 scope in this slice |
  | --- | --- | --- |
  | Permanent or non-permanent employee paid monthly | Existing employee method and final-period behavior | Preserve the current monthly non-resident employee route. |
  | Non-permanent employee paid daily, weekly, by unit, or by job completion | Existing daily or average-daily method | Add PPh 26 on gross; do not apply domestic TER or Article 17. |
  | Commissioner or supervisor with irregular remuneration | Existing monthly TER | Add PPh 26 on gross. |
  | Bukan Pegawai service payment | Existing Article 17 route on 50% of eligible gross | Add PPh 26 on gross. |
  | Activity participant | Existing Article 17 route on gross | Add PPh 26 on gross. |
  | Periodic pension payment | Existing monthly TER and final-period behavior | Add PPh 26 on gross. |
  | Partial pension-benefit withdrawal while still employed | Existing Article 17 route on full withdrawal gross | Add PPh 26 on gross. |
  | Former-employee irregular payment | Existing Article 17 route by tax period and employer | Add PPh 26 on gross. |

  Apply the 20% final PPh 26 rate or the applicable evidence-backed treaty rate to each supported non-resident route.
- If tax residency changes from non-resident to domestic resident during a tax year, retain the confirmed PPh 26 snapshots and require tax-role review before the transition is finalized. Do not automatically carry prior PPh 26 withholding into the employer's PPh 21 final reconciliation; any individual-return credit remains separate from this payroll workflow.
- Keep standard THR on the existing specification and implementation baseline: direct PKWTT/PKWT workers, supported service thresholds/proration, wage basis, occurrence assignment, snapshot, payment, and reconciliation. Change existing behavior only where a verified current legal source conflicts or the PPh classification work requires an explicit bridge update. Keep event-specific assignment and company scope under ADR-0014, and the optional THR-to-PPh bridge under ADR-0015.
- For BPJS, use the existing statutory employer mapping and BPJS operations record as the system of record. Do not create a parallel master register. Before adding any effective-dated employer, worker, or family field, require a program-specific matrix naming the data item, the official source and obligation, effective period, provenance, responsible update, access scope, and retention need. Add a field only when that matrix shows the data is required and not already available. Keep family data program-specific and contribution calculations, operations, manual portal evidence, and reconciliation distinct; do not add a file/API connector or portal automation.
- Use purpose-limited access and retention for tax, THR assignment, and BPJS personal data. Avoid adding permanent religion data or collecting unrelated family/identity data.
- Treat UU 27/2026 as the employment-law baseline. Retain prior implementing rules only where they do not conflict. Do not encode a disputed or unsupported legal interpretation as an automatic result.
- No database migration is required for this new-install-only release boundary. Any migration for legacy localized addon identities remains separate under ADR-0010.

## Testing Decisions

- Use public Odoo Payroll forms and ORM workflows. Cover contract wage bases and overtime-evidence review through payroll records; use payslip computation for employee withholding and the existing public PPh recipient-payment workflows for categories that do not use an employee payslip. Assert visible results, blocked states, access, and audit data; do not assert private helper calls or internal rule-evaluation details.
- Preserve regression coverage for shipped domestic PPh routes and the monthly non-resident employee route; exercise the added non-resident PPh 26 categories, gross basis, treaty evidence, and explicit blocking. Exercise standard THR eligibility, wage bases, repeated holiday occurrences, payment/reconciliation, and optional PPh integration; exercise BPJS mappings, the required-data matrix, operations lifecycle, evidence retention, and access boundaries.
- Exercise a mid-year non-resident-to-resident status change through the public payroll flow: preserve confirmed PPh 26 snapshots, require tax-role review, and do not create an automatic employer-side credit in PPh 21 final reconciliation.
- Follow existing integration-test patterns in the localized payroll foundation, PPh 21, THR, and BPJS operations. Reuse their fixtures and public entry points where possible; add a new seam only when a missing external behavior cannot be expressed through these public workflows.

## Out of Scope

- Attendance-device integration, general timesheets, automatic overtime amount calculation, and delegated or sector-specific overtime cases pending the applicable legal review.
- PPh DTP/special facilities; withholding methods without an explicit legal basis and required inputs; tax handling for THR paid separately after employment ends; termination severance and other termination compensation.
- Automatic employer-side credit or reconciliation of PPh 26 withheld before a mid-year change to domestic resident status.
- THR for unit/result workers with short unsupported wage history or other cases whose legal treatment is not established.
- BPJS vendor APIs, file exchange formats, automated portal submission, or inter-agency data exchange.
- Government/ASN payroll, replacement of the Odoo Payroll engine, bank payment processing, database migration, and changes to the optional accounting boundary.
- Changes to existing shipped behavior without a verified legal conflict or a requirement stated in this spec.

## Further Notes

- The four implementation tickets linked from the map correspond to these slices. Their earlier Wayfinder decision tickets record the chosen boundaries and remain linked from the map.
- The legal anchors for these boundaries are UU 27/2026 Pasal 116 for overtime and PMK 168/2023 Pasal 3, 5, 6, 12(9), and 14 for recipient classification and PPh 26. Current-period rules and required BPJS data still need the release/source review stated in the relevant ticket. [Official UU 27/2026 text](https://jdih.kemnaker.go.id/peraturan/baca_digital/3126).
- PMK 168/2023 Pasal 14(3) addresses PPh 26 creditability after a residency change in the individual's annual return. This spec does not create an automatic employer-side credit path for that transition. [Official DJP text](https://pajak.go.id/id/peraturan/wj1rkowdL2-168-tahun-2023).
- This spec defines product and legal boundaries for implementation; it does not assert that a new legal rule, rate, or official export format has been independently verified for a future payroll period. Period-specific statutory values still require the existing release review.
