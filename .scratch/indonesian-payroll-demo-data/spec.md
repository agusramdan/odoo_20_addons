# Indonesian Payroll demo data

Status: ready-for-agent

## Problem Statement

An administrator can install the Indonesian payroll addons without seeing a working example. The addons provide many connected workflows, including salary setup, PPh 21, BPJS, THR, and optional payroll accounting, but the manifests do not load a demo scenario. A new user must first configure a company, employees, contracts, salary structures, statutory profiles, and reviews before they can explore those workflows.

## Solution

Provide a clearly synthetic, useful demo scenario for the current two-addon package. Load the Indonesian payroll examples only through Odoo's demo-data mechanism when demo data is enabled. The optional accounting addon adds its own example only when that addon is installed.

The core scenario gives a user an IDR demo company, a small set of employee and contract examples, reviewed payroll setup, and draft payslips that can be calculated through the normal Odoo Payroll flow. It demonstrates current supported PPh 21, BPJS, and THR paths without inventing legal parameter values or claiming that any agency filing or payment occurred. The accounting addon supplies an isolated example of BPJS Kesehatan account mapping.

## User Stories

1. As an administrator, I want demo records loaded only in an Odoo database created with demo data enabled, so that an ordinary production database does not receive sample payroll records.
2. As an administrator, I want demo records registered separately from ordinary module data, so that statutory defaults remain available without demo data.
3. As an administrator, I want to install `l10n_id_payroll` with demo data and no accounting addon, so that the core payroll examples do not depend on localized accounting.
4. As an administrator, I want to install `l10n_id_payroll_account` only when I need payroll accounting, so that the core demo remains usable without that optional addon.
5. As an administrator, I want the accounting demo records loaded only when `l10n_id_payroll_account` is installed in a demo-enabled database, so that the optional addon does not affect the core installation.
6. As a payroll user, I want the demo company, employees, contracts, and records clearly marked as examples, so that I do not mistake them for real payroll data.
7. As a payroll user, I want the demo company to use IDR and a supported 2026 payroll period, so that its examples can use the currently reviewed statutory data already present in the addon.
8. As a payroll user, I want one monthly permanent-employee example with a basic wage and fixed allowance, so that I can inspect the standard monthly salary configuration.
9. As a payroll user, I want the demo salary structure to show employee deductions separately from employer costs, so that the net-pay result is understandable.
10. As a payroll user, I want the company to own the sample salary structure, so that demo setup follows the existing company-specific configuration boundary.
11. As a payroll user, I want a non-permanent daily-paid worker example, so that I can explore the supported daily payroll and withholding path.
12. As a tax user, I want demo tax profiles to use an explicit reviewed tax-ID state, so that PPh 21 does not infer tax status from citizenship or unrelated HR data.
13. As a tax user, I want the demo records to exercise currently supported permanent and non-permanent PPh 21 methods, so that I can follow the existing tax-period workflow.
14. As a tax user, I want demo records to use the statutory tables already supplied by the addon, so that a demo fixture does not become a second source of tax rates or thresholds.
15. As a tax user, I want demo data to avoid real NIK, NPWP, NITKU, treaty, or certificate details, so that no real person's tax identity or employer filing is represented.
16. As a BPJS Kesehatan user, I want the permanent-employee example to have a reviewed monthly wage, workplace, participation status, and applicable company floor, so that I can compute the standard contribution through the normal payslip flow.
17. As a BPJS Kesehatan user, I want the demo to include an additional-family example with a synthetic authorization reference, so that I can see the authorization requirement before a family deduction is calculated.
18. As a BPJS Ketenagakerjaan user, I want the example to include effective-dated participation and reviewed wage inputs, so that I can inspect the supported contribution components and snapshot inputs.
19. As a payroll user, I want the demo records to use only a period with reviewed BPJS statutory parameters, so that no missing-year fallback is hidden by demo data.
20. As a THR user, I want a sample holiday occurrence and worker assignment, so that I can inspect event-specific eligibility and the THR wage review.
21. As a THR user, I want the event and assignment to follow the existing company and occurrence boundary, so that the demo does not create a permanent religion field on an employee.
22. As a payroll user, I want demo payslips to start in draft, so that the user calculates and confirms results through the public Odoo Payroll workflow.
23. As a payroll user, I want demo data to avoid manually seeded confirmed calculation snapshots, so that no fixture bypasses the validations that create those snapshots.
24. As a BPJS administrator, I want a prepared participant-change operation with an obviously synthetic reference, so that I can inspect owner, effective date, and portal-follow-up fields without suggesting an agency submission occurred.
25. As an accountant, I want demo records to include a company-specific BPJS Kesehatan accounting configuration, so that I can see where the optional addon stores its mapping.
26. As an accountant, I want any demo accounts and journals to belong only to the demo company and carry clear demo labels, so that no existing company's chart of accounts is changed.
27. As a payroll user, I want demo records to respect normal company and role access, so that demo data does not widen access to source payroll or statutory records.
28. As a payroll user, I want synthetic agency references and payment evidence to remain clearly marked as examples, so that Odoo does not imply BPJS portal submission, payment, tax filing, or Coretax issuance.
29. As a maintainer, I want the demo records to use stable module-owned external identifiers, so that each sample record can be inspected and maintained with its owning addon.
30. As a maintainer, I want the fixtures to depend only on records and capabilities available in the addon combination that owns them, so that the optional accounting demo does not block installation of `l10n_id_payroll` alone.
31. As a THR user, I want the sample occurrence to use the reviewed 2026 annual guidance, so that the demo does not imply that 2027 guidance has already been approved.

## Implementation Decisions

- Add demo fixtures to the existing `l10n_id_payroll` and `l10n_id_payroll_account` technical addons. Do not create separate technical addons for demo data.
- Register the fixtures through each addon's Odoo demo-data manifest entry. Do not place sample company, employee, contract, payslip, agency, or account records in the regular data-loading list.
- The core addon owns one synthetic IDR company and a small employee set containing a monthly permanent employee and a daily-paid non-permanent employee. The sample setup covers a basic wage, a fixed allowance, company salary rules, reviewed tax profiles, BPJS participation and wage reviews, a THR occurrence, and draft payroll documents.
- Use current addon statutory records for the selected 2026 example period. Do not duplicate tax tables, BPJS parameters, THR guidance, minimum-wage references, or other effective-dated statutory defaults in the demo fixtures.
- Keep demo identifiers and references synthetic. Do not add actual personal tax identifiers, employer registrations, BPJS account numbers, bank references, receipts, or agency documents. Do not create demo data that claims a real external submission or payment.
- Where an existing model requires an identifier-shaped value for a demo calculation, use an obviously synthetic value, mark the associated record as a demo, and keep it out of filing/export fixtures.
- Keep demo payslips in draft and let the normal payroll flow calculate and confirm them. Do not hand-create confirmed payslip results or calculation snapshots in XML demo data.
- Do not create a permanent religion value on the employee. The sample THR assignment stays attached to its holiday occurrence and company.
- The optional accounting addon adds a company-scoped example with demo-owned accounts and journal setup needed for the BPJS Kesehatan account mapping. It does not modify the main company's chart or require a non-demo accounting configuration.
- Keep existing access-control rules. Demo fixtures must not assign new broad statutory roles or change ordinary company access.
- Do not make the demo a prerequisite for module installation, salary computation, or accounting behavior.

## Testing Decisions

- A good test uses an isolated Odoo 20 database with demo data enabled or disabled, then observes the created records and payroll behavior through the public Odoo Form/ORM workflow. It does not assert private XML loader details or helper methods.
- Test `l10n_id_payroll` both with demo data enabled and without demo data. Verify the demo company, setup records, and draft payslips exist only in the demo-enabled case, and that a draft sample can be computed and confirmed through the regular Payroll flow.
- Test installation of `l10n_id_payroll_account` with the core addon in a demo-enabled database. Verify its demo company account configuration is isolated to the sample company, and exercise the BPJS Kesehatan accounting mapping through the public payslip accounting flow.
- Test the core addon without `l10n_id_payroll_account` to confirm that demo setup does not require accounting.
- Verify demo records do not contain real personal or agency identifiers, duplicate statutory defaults, pre-confirmed snapshots, or records implying portal submission or bank payment.
- Reuse the existing public Payroll Form/ORM seam and prior tests for monthly salary structure, fixed allowances, PPh 21 workflow, BPJS Kesehatan and Ketenagakerjaan contributions, THR payslips, and BPJS accounting bridge behavior.

## Out of Scope

- Adding demo data to former localized addon identities that were removed during the two-addon consolidation.
- Seeding every feature permutation, every statutory edge case, or every report and correction state. The dataset demonstrates representative workflows only.
- Real employee, employer, tax, BPJS, bank, treaty, or agency data.
- Demo Coretax XML files, official certificate issuance, actual portal submission, bill payment, or accounting data for a real chart of accounts.
- New product behavior not yet settled in [Empat slice payroll dengan batas hukum yang jelas](../indonesian-payroll-ready-slices/map.md): overtime evidence, expanded PPh recipient categories, and changes to current THR or BPJS register capabilities. This spec may demonstrate shipped behavior without deciding those pending expansions.
- Changing security groups, production defaults, or normal module data to make a demo record visible.

## Further Notes

- This is a separate feature spec from the four currently open Wayfinder decision tickets in [Empat slice payroll dengan batas hukum yang jelas](../indonesian-payroll-ready-slices/map.md). It may seed current shipped behavior, including THR and BPJS, without deciding any pending expansion from those tickets.
- The public Payroll Form/ORM integration seam was already selected in the existing Indonesian payroll specifications; this spec reuses it rather than introducing a new test seam.
- The current addon names and dependency boundary follow [ADR-0010](../../docs/adr/0010-keep-indonesian-payroll-features-independent.md) and [ADR-0011](../../docs/adr/0011-use-oca-indonesia-payroll-addon-names.md). The demo data must preserve the core-without-accounting installation path.
- Existing behavior lives in the [salary configuration spec](../indonesian-payroll-salary-configuration/spec.md), [PPh 21 spec](../indonesian-payroll-pph21/spec.md), [THR spec](../Indonesian-payroll-thr/spec.md), [BPJS Kesehatan spec](../indonesian-payroll-bpjs-kesehatan/spec.md), and [BPJS Ketenagakerjaan spec](../indonesian-payroll-bpjs-ketenagakerjaan/spec.md).
