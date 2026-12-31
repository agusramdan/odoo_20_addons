Status: ready-for-agent

# Indonesian payroll ready slices

## Problem Statement

Indonesian employers need payroll records and workflows that cover the normal wage basis, the worker classifications needed for withholding, standard THR, and required BPJS reporting data. The repository already contains a shared payroll foundation, PPh 21, THR, and BPJS operations. Extending these areas without clear legal and product boundaries risks duplicating shipped behavior, treating an unsupported tax category as calculable, or collecting more personal data than a statutory workflow needs.

## Solution

Extend the existing Indonesian payroll capabilities in four bounded slices: wage configuration and overtime evidence; PPh recipient classification and only the withholding methods with an explicit legal basis; standard THR on the existing workflow; and a BPJS data register based on existing employer mappings and operations records. Preserve the Odoo Payroll engine and current company-level configuration. The work belongs in `l10n_id_payroll`; accounting remains optional in `l10n_id_payroll_account`.

## User Stories

1. As an HR user, I want a contract version to retain the agreed basic wage and fixed-allowance entitlements, so that the payroll wage basis can be reviewed against the worker's agreement.
2. As a payroll administrator, I want monthly, daily, hourly, and unit/result wage arrangements represented using the existing Odoo Payroll structure, so that different worker payment patterns can be processed without a second payroll engine.
3. As a payroll manager, I want the full monthly entitlement distinguishable from a prorated payslip amount, so that wage reporting and payment rules use the appropriate value.
4. As a payroll administrator, I want employee deductions distinct from employer costs, so that only authorized employee deductions reduce net pay.
5. As an HR user, I want overtime instructions and worker agreement retained with scheduled and actual overtime time, so that the employer can show the required authorization and evidence.
6. As a payroll manager, I want overtime evidence linked to the relevant worker, period, and payroll record, so that it can be reviewed later without using payroll as an attendance system.
7. As a payroll user, I want a payslip to stop when its wage basis or required overtime evidence is missing or ambiguous, so that it does not imply an unsupported statutory calculation.
8. As an HR user, I want tax residency recorded explicitly, so that the system never infers residency from nationality.
9. As a tax administrator, I want the recipient's PPh classification and payment pattern recorded separately from tax-residency evidence, so that each withholding path can be reviewed against its own requirements.
10. As a tax administrator, I want explicit classifications for domestic permanent and non-permanent employees, non-residents, irregularly paid commissioners or supervisors, Bukan Pegawai, activity participants, qualifying pension recipients, and former employees, so that the system can identify the relevant statutory route.
11. As a payroll user, I want withholding to use only a method explicitly supported for the selected recipient and payment pattern, so that the system does not apply TER or another method by analogy.
12. As a tax administrator, I want a supported non-resident path to retain treaty-rate eligibility and its required evidence, so that a treaty rate is used only when substantiated.
13. As a payroll officer, I want unsupported, incomplete, or conflicting tax setup to block calculation with a clear reason, so that no unreviewed amount is presented as valid withholding.
14. As a tax manager, I want confirmed tax results to retain the classification, evidence references, employer, and rule version used, so that later profile changes do not rewrite payroll history.
15. As an HR user, I want standard THR eligibility to use the existing direct-worker PKWTT/PKWT and service-period rules, so that current supported workers receive the established treatment.
16. As a payroll user, I want standard THR wage basis to follow the existing monthly, daily-average, hourly part-time, and supported unit/result history rules, so that THR remains consistent with the configured wage basis.
17. As a payroll manager, I want each holiday occurrence, assignment, calculation snapshot, payment date, and reconciliation to remain separate and auditable, so that repeated occurrences do not merge into one entitlement.
18. As a payroll user, I want the standard THR workflow to remain usable without configuring PPh 21 or accounting, so that statutory capabilities remain independently selectable.
19. As a BPJS administrator, I want employer and program mappings to remain the authoritative employer setup, so that the register does not create a parallel source of truth.
20. As an HR/BPJS user, I want current worker and relevant family data, effective values, and update evidence available where a verified obligation requires them, so that required BPJS data can be reported and followed up.
21. As a BPJS operator, I want each update to retain its owner, verified due date, status, agency reference, and manual portal evidence, so that follow-up is traceable.
22. As a payroll manager, I want BPJS data access limited to authorized company and program users, so that worker and family information is purpose-limited.
23. As a payroll administrator, I want BPJS contribution calculations and operations to keep their existing periods and snapshots, so that the register does not silently alter payroll or reconciliation history.
24. As an employer, I want the workflows to continue using the existing Odoo Payroll and localized addon setup, so that payroll remains usable without accounting and without a vendor-specific BPJS connector.

## Implementation Decisions

- Keep all non-accounting behavior in `l10n_id_payroll`; keep localized accounting integration optional in `l10n_id_payroll_account`. Continue to use OCA `payroll` and its existing salary structures, rules, contract versions, payslips, and access patterns. This follows ADR-0010.
- Treat the existing salary-configuration spec and shipped behavior as the wage-configuration baseline: basic wage, full monthly fixed allowances, company-configured employee deductions, net pay, and company-selected proration. Do not add another calculation engine or prescribe one universal proration policy.
- Extend wage configuration only to represent the supported wage bases (monthly, daily, hourly, and unit/result) and the records needed for overtime evidence: instruction, scheduled/actual time, worker agreement, and a link to the affected worker/period. Keep attendance devices, general timesheets, and automatic overtime amount calculation out of scope until the applicable formula is settled under UU 27/2026 and implementing rules.
- Extend the current PPh 21 capability using PMK 168/2023 recipient/payment classifications. Include domestic resident permanent and non-permanent workers, non-residents/PPh 26, irregularly compensated commissioners or supervisors, Bukan Pegawai, activity participants, qualifying pension recipients, and former employees. Keep tax residence explicit and separate from nationality.
- A classification does not imply an available calculation method. Implement a withholding method only where the rule is explicit and required inputs are available; require supporting evidence for any treaty-rate treatment. Stop calculation for unsupported or ambiguous cases. Preserve existing confirmed snapshot, employer NPWP/NITKU, access, and reconciliation behavior under ADR-0013. Do not include DTP or termination severance/compensation.
- Keep standard THR on the existing specification and implementation baseline: direct PKWTT/PKWT workers, supported service thresholds/proration, wage basis, occurrence assignment, snapshot, payment, and reconciliation. Change existing behavior only where a verified current legal source conflicts or the PPh classification work requires an explicit bridge update. Keep event-specific assignment and company scope under ADR-0014, and the optional THR-to-PPh bridge under ADR-0015.
- For BPJS, use the existing statutory employer mapping and BPJS operations record as the system of record. Do not create a parallel master register. Add effective-dated employer, worker, or relevant family data only where a verified obligation requires data not already available. Keep contribution calculations, operations, manual portal evidence, and reconciliation distinct; do not add a file/API connector or portal automation.
- Use purpose-limited access and retention for tax, THR assignment, and BPJS personal data. Avoid adding permanent religion data or collecting unrelated family/identity data.
- Treat UU 27/2026 as the employment-law baseline. Retain prior implementing rules only where they do not conflict. Do not encode a disputed or unsupported legal interpretation as an automatic result.
- No database migration is required for this new-install-only release boundary. Any migration for legacy localized addon identities remains separate under ADR-0010.

## Testing Decisions

- Use one highest-level seam: public Odoo Payroll form/ORM workflows from company and employee setup through contract version, payslip computation, review/confirmation, and the resulting records. Assert visible payslip results, classifications, blocked states, access, and audit data; do not assert private helper calls or internal rule-evaluation details.
- Exercise wage basis and overtime evidence through configured structures and payslip behavior; exercise each supported PPh route plus missing/ambiguous-input blocking; exercise standard THR eligibility, wage bases, repeated holiday occurrences, payment/reconciliation, and optional PPh integration; exercise BPJS mappings, operations lifecycle, evidence retention, and access boundaries.
- Follow existing integration-test patterns in the localized payroll foundation, PPh 21, THR, and BPJS operations. Reuse their fixtures and public entry points where possible; add no new test seam unless a missing external behavior cannot be expressed through this workflow.

## Out of Scope

- Attendance-device integration, general timesheets, and automatic overtime amount calculation.
- PPh DTP/special facilities; unsupported withholding methods; tax handling for THR paid separately after employment ends; termination severance and other termination compensation.
- THR for unit/result workers with short unsupported wage history or other cases whose legal treatment is not established.
- BPJS vendor APIs, file exchange formats, automated portal submission, or inter-agency data exchange.
- Government/ASN payroll, replacement of the Odoo Payroll engine, bank payment processing, database migration, and changes to the optional accounting boundary.
- Changes to existing shipped behavior without a verified legal conflict or a requirement stated in this spec.

## Further Notes

- The four implementation tickets below map to the four slices. Their earlier Wayfinder decision tickets record the chosen boundaries and remain linked from the map.
- This spec defines product and legal boundaries for implementation; it does not assert that a new legal rule, rate, or official export format has been independently verified for a future payroll period. Period-specific statutory values still require the existing release review.
