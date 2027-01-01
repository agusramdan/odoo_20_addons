Status: ready-for-agent

# Indonesian Payroll Company Salary Configuration

## Problem Statement

Private employers using Odoo Payroll must build monthly salary structures and
salary rules around their own payroll policy. The Odoo engine is configurable,
but the Indonesian localization currently supplies reusable fixed-allowance
data and workplace UMP/UMK references without a company-editable monthly salary
structure that demonstrates basic wage, fixed allowances, deductions, net pay,
and company-selected proration together.

Indonesian payroll capabilities are also spread across many localized addons.
The user wants one non-accounting localized addon and one accounting addon so
companies can install the localized payroll suite through two technical
modules, then configure the business features they use.

## Solution

Use Odoo Payroll's existing salary-structure and salary-rule engine. Add at
least one editable Indonesian monthly salary-structure template and salary-rule
examples for basic wage, full monthly fixed allowances, company-configured
employee deductions, and net pay. Each company can select and maintain its
proration method on its own salary structure. The template is a starting point
for company policy; it does not impose one national payroll formula.

Consolidate all Indonesian payroll capabilities that do not require accounting
in `l10n_id_payroll`. Put Indonesian payroll accounting integrations in the
optional `l10n_id_payroll_account` addon. The company configures the localization
features it uses. Installing the accounting addon is not required to calculate
or review payroll.

## User Stories

1. As a payroll administrator at a private employer, I want an Indonesian
   monthly salary-structure template, so that I can start from a usable setup
   instead of building every salary rule from scratch.
2. As a payroll administrator, I want the template to use Odoo Payroll's
   existing structure and rule engine, so that my team can use familiar payroll
   configuration tools.
3. As a payroll administrator, I want to edit the starter structure and its
   rules for my company's arrangements, so that the template does not dictate
   our wage policy.
4. As a payroll manager, I want my company to own its structure configuration,
   so that changes for one company do not change another company's payroll.
5. As a payroll manager, I want the salary structure to use the employee's
   monthly basic wage, so that the wage basis is clear in the payslip.
6. As an HR user, I want to maintain named full monthly fixed-allowance
   entitlements on a contract version, so that the same source values are
   available to salary rules and Indonesian payroll features.
7. As an HR user, I want a fixed allowance entitlement to be either a fixed
   monthly amount or a percentage of basic wage, so that common fixed-allowance
   agreements can be represented.
8. As a payroll administrator, I want a salary rule to read full monthly fixed
   allowance entitlements, so that the payable amount is calculated from the
   contract data maintained by HR.
9. As a payroll administrator, I want the full monthly entitlement kept
   distinct from the amount paid on a prorated payslip, so that statutory wage
   bases and company payment rules can use the right amount.
10. As a payroll administrator, I want to configure employee deductions in my
    company's salary structure, so that deductions follow the company's
    authorized payroll arrangements.
11. As a payroll administrator, I want employee deductions and employer costs
    displayed separately, so that employer costs do not reduce employee net
    pay.
12. As a payroll administrator, I want the salary structure to calculate net
    pay after employee deductions, so that the payslip shows the amount payable
    to the employee.
13. As an employee reviewing a payslip, I want basic wage, fixed allowances,
    employee deductions, and net pay shown as distinct results, so that I can
    understand how the payable amount was formed.
14. As a payroll manager, I want the company to select a proration method on
    each salary structure, so that monthly earnings follow the company's
    policy.
15. As a payroll manager, I want the selected proration rule to be editable
    using Odoo salary-rule configuration, so that the company can adapt it
    without a new payroll engine.
16. As a payroll user, I want a monthly payslip to apply the selected structure
    rule when a contract starts or ends during the pay period, so that the
    partial-period result follows the configured policy.
17. As a payroll user, I want unpaid absence treatment to follow the selected
    structure rules, so that absence adjustments are predictable for our
    company.
18. As a payroll manager, I want the structure to use the company's configured
    currency and payroll setup, so that localized templates can coexist with
    other company payroll configurations in one database.
19. As a payroll administrator, I want to assign the structure to the
    appropriate employee contract or payroll, so that the correct rules are
    used for the employee's monthly payslip.
20. As a payroll user, I want to compute a monthly payslip through the normal
    Odoo Payroll flow, so that the structure produces visible, reviewable rule
    results.
21. As a payroll manager, I want a later contract version to preserve its own
    fixed-allowance entitlements, so that changing a new agreement does not
    rewrite earlier contract data.
22. As a payroll officer, I want access to structures and employee payroll
    data limited by my company and payroll permissions, so that I cannot view
    another company's restricted configuration or employee information.
23. As a payroll administrator, I want `l10n_id_payroll` to contain all
    Indonesian payroll capabilities that do not require accounting, so that I
    can install the localized payroll suite through one addon.
24. As a payroll manager, I want to configure only the Indonesian payroll
    features my company uses, so that the combined addon does not require us to
    set up every statutory workflow.
25. As an accountant, I want Indonesian payroll accounting integrations in
    `l10n_id_payroll_account`, so that accounting remains optional for
    payroll-only companies.
26. As a payroll administrator, I want `l10n_id_payroll` to work without
    `payroll_account` or `l10n_id_payroll_account`, so that accounting is not a
    prerequisite for monthly payroll.
27. As a payroll administrator, I want the localized addon names to retain the
    `l10n_id_` prefix, so that they follow the repository's OCA localization
    naming convention.
28. As a release owner, I want this package supported for new databases only,
    with no compatibility promise for former localized addon identities, so
    that the supported release boundary matches the approved scope.
29. As a payroll administrator, I want the existing BPJS, PPh 21, THR,
    reporting, reconciliation, operations, and export capabilities to remain
    available in the combined payroll addon, so that consolidation does not
    remove localized workflows my company already uses.
30. As a payroll manager, I want statutory rules to remain distinct from the
    generic salary template, so that I can configure statutory features
    separately from company wage and deduction policy.
31. As a tax administrator, I want ordinary monthly PPh 21 snapshots for
    permanent employees available for BPMP export, so that I can prepare the
    corresponding Coretax document.
32. As a tax administrator, I want supported permanent-employee final-period
    snapshots available for BPA1 export, so that final-period withholding can
    be prepared in Coretax.
33. As a tax administrator, I want supported non-permanent PPh 21 snapshots
    available for BP21 export, so that supported payment patterns can use the
    corresponding Coretax document.
34. As a tax administrator, I want each export artifact's current official
    DJP template, converter, and Odoo field mappings validated separately,
    so that generation is enabled only for verified formats.
35. As a tax administrator, I want each export batch tied immutably to its
    exact confirmed PPh snapshots and file checksum, so that later payroll
    corrections cannot rewrite a previous export.
36. As a tax administrator, I want to record Coretax import, issuance,
    rejection, correction, and cancellation outcomes and references manually,
    so that Odoo retains evidence without claiming portal synchronization.
37. As a payroll manager, I want current official BPJS parameter values and
    applicable annual THR guidance reviewed before 2027 coverage is advertised,
    so that the system does not silently reuse prior-year rules.

## Implementation Decisions

- The localized payroll package has exactly two technical addon names:
  `l10n_id_payroll` and `l10n_id_payroll_account`.
- `l10n_id_payroll` owns all Indonesian payroll capabilities that do not
  require accounting, including the monthly salary-configuration templates and
  the existing BPJS, PPh 21, THR, reporting, operations, reconciliation, export,
  and bridge capabilities.
- The first Coretax XML tranche includes BPMP for ordinary permanent-employee
  monthly periods, BPA1 for permanent-employee final periods, and BP21 for
  supported non-permanent periods. Enable each artifact's production
  generation only after its current official DJP template/converter pair and
  Odoo field mappings have been independently validated. Synthetic fixtures
  do not establish DJP compatibility. Coretax import, issuance, correction,
  and cancellation remain manual actions recorded in Odoo.
- Each Coretax artifact has its own validation state and production-generation
  gate. A verified BPMP pair does not enable BPA1 or BP21; an unverified or
  changed artifact remains blocked until its source, checksum, mapping, and
  XML validation are reviewed.
- `l10n_id_payroll_account` owns Indonesian payroll accounting integrations
  and depends on the localized payroll addon and OCA Payroll accounting.
- The OCA `payroll` and `payroll_account` modules remain the underlying payroll
  engines. The localized modules do not replace or rename them.
- Business capabilities install in the consolidated addon, while companies
  configure the capabilities they use. The generic salary template does not
  automatically attach every statutory rule to every company structure.
- Use the existing Odoo salary-structure, salary-rule, contract-version, and
  payslip models. Do not add a second calculation engine.
- Use the contract's monthly wage as basic wage and reuse the foundation's
  full monthly fixed-allowance entitlements. Keep those entitlements separate
  from the prorated salary-rule result.
- Deliver a company-editable structure and rule examples for basic wage,
  fixed monthly allowances, employee deductions, and net pay. The company owns
  the deduction values and applicable rules; the localization does not seed
  company-specific deduction amounts.
- Distinguish employee deductions from employer costs. Only employee
  deductions reduce the net-pay result.
- Each company can select its proration method on its own salary structure.
  The company configures the salary rule; the localization does not prescribe
  one national proration method or a fixed universal method list.
- Company edits must remain company-scoped and must not alter another
  company's structure or its payroll history.
- Upgrading databases that installed former localized addon identities is
  outside this new-install-only release. Any future data-retention request
  requires a separately scoped migration project.
- Support for a 2027 BPJS period requires current official-source review and
  reviewed effective-dated BPJS parameter values. Support for 2027 THR
  requires review of applicable annual guidance. Do not use a prior-year
  statutory value as a fallback when the current period has not passed its
  release gate.
- Expanded non-resident PPh 26 coverage is outside this salary-configuration
  feature and is specified in the [ready slices spec](../indonesian-payroll-ready-slices/spec.md).
  DTP/special facilities and termination severance/compensation remain later
  roadmap candidates and are not included in this specification.

## Testing Decisions

- Use one highest-level integration seam: the public Odoo Payroll Form/ORM
  workflow. Create the employee contract version and company salary structure,
  compute and confirm a monthly payslip, and assert the externally visible
  salary-rule lines and net-pay result.
- A good test asserts payroll behavior and access outcomes through public
  records and forms. It does not assert private helper calls or internal rule
  evaluation steps.
- Exercise a fixed amount and percentage fixed-allowance entitlement, company
  deductions, and the configured proration behavior through computed monthly
  payslips.
- Verify that one company's editable structure does not affect a second
  company's structure or payroll results, and that users cannot access
  restricted employee or company records.
- Verify installation of `l10n_id_payroll` without accounting, and installation
  of `l10n_id_payroll_account` with OCA `payroll_account`.
- Run the existing localized payroll regression suites after module
  consolidation so the existing BPJS, PPh 21, THR, reporting, operations,
  reconciliation, export, and accounting behavior remains available.
- Validate BPMP, BPA1, and BP21 separately against their reviewed official
  artifacts and field mappings; verify generation stays blocked for any
  artifact whose current layout has not passed that review.
- Through public payroll/setup flows, verify effective-dated 2027 BPJS
  parameter selection and that unsupported periods do not fall back to prior
  year values. Verify that 2027 THR support remains gated until applicable
  annual guidance has been reviewed.
- Prior art is the existing `TestFixedAllowance` flow, which creates a
  contract version, salary rule, salary structure, and payslip before computing
  and asserting the payslip line; `TestWorkplaceMinimumWage` also uses Odoo's
  public `Form` flow and company-scoped records.
- Target Odoo Community 20.0 and PostgreSQL 16 or newer.

## Out of Scope

- A replacement for Odoo Payroll's salary-structure or salary-rule engine.
- A single mandatory Indonesian salary structure or fixed national wage,
  allowance, deduction, or net-pay formula.
- Attendance-based or variable allowances and overtime in the starter
  structure.
- Daily, hourly, or other non-monthly wage calculation in this feature.
- New BPJS, PPh 21, or THR statutory formulas. Those existing capabilities
  remain separately configured within the consolidated payroll addon.
- Automatic nationwide UMP/UMK data import or automatic minimum-wage selection.
- Bank transfers, payment orders, or making payroll accounting mandatory.
- A technical migration or compatibility shim for databases using the
  former localized addon identities.
- PPh 26/non-resident tax, additional PPh recipient categories, DTP/special
  facilities, and termination severance/compensation. These remain later
  roadmap candidates for separate specifications.
- Direct Coretax/PJAP submission, SPT filing, automatic portal actions, and
  bank transfer. BPJS file exchange remains deferred until a current
  employer-specific template and its validation path are verified.

## Further Notes

- ADR-0010 and ADR-0011 now state the two-addon boundary and the
  new-install-only release scope. ADR-0011's `l10n_id_` country-prefix
  rationale remains applicable.
- The user confirmed that no database or release using the former addon
  identities needs to be retained. This release is for new databases only;
  migration of any former installation is outside scope.
- Exact proration formula examples and deduction source types are company
  policy. The initial structure provides editable rules and does not invent
  one statutory or national default.
- The two-addon package boundary is technical. Companies configure only the
  payroll capabilities they use.
- The user confirmed that BPMP, BPA1, and BP21 remain in the target package,
  with independent official-artifact validation before generation.
- The user confirmed an explicit 2027 release gate for BPJS source/value review
  and THR annual guidance. Exact official values and applicable guidance must
  be reviewed before those periods are claimed as supported.
