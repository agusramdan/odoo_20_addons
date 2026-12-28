# PPh 21 implementation plan

Status: ready-for-agent

Specification: [PPh 21 payroll addon](./spec.md)

This plan turns the agreed specification into reviewable implementation stages. The base addon stays independently installable. BPJS integrations are separate bridge addons, and the final verification covers every supported installation combination.

## Architecture and delivery shape

- Build `l10n_id_payroll_pph21` on `l10n_id_payroll`. Keep tax profiles, employer NPWP grouping, statutory tables, salary-rule tax classifications, PPh calculation, and PPh snapshots in this addon.
- Build optional `l10n_id_payroll_pph21_bpjs_kes` and `l10n_id_payroll_pph21_bpjs_ket` bridge addons. Each depends on PPh 21 and only its corresponding BPJS addon, and uses `auto_install` so it is present when both feature addons are installed.
- Build optional `l10n_id_payroll_pph21_thr` depending on PPh 21 and `l10n_id_payroll_thr`. Use `auto_install` so it is present when both addons are installed. Aggregate same-period gross for permanent and monthly-paid non-permanent employees; retain a blocking error for non-monthly non-permanent THR until a method is legally validated.
- Do not add tax models or tax behavior to the shared payroll foundation, BPJS addons, or THR addon. Optional bridges adapt semantic BPJS/THR result metadata into a small, stable description for the PPh calculation.
- Keep the payroll calculation interface centered on payslip calculation and confirmation. Hide the detailed table lookup, source classification, and arithmetic behind the PPh implementation rather than exposing a large collection of tax-specific helper calls to salary rules.
- Use the public Odoo payroll workflow through ORM and `Form` tests. Exercise `compute_sheet()`, `action_payslip_done()`, and the standard refund/cancellation flow where applicable.
- Avoid adding QWeb tax reports, tax exports, or Coretax controllers. The PPh result and calculation breakdown are available from payroll records only.

## Implementation stages

| Order | Stage | Depends on | Stories |
| --- | --- | --- | --- |
| 01 | Addon shell and base-only install | None | 1, 15 |
| 02 | Employer NPWP profile, company/NITKU mapping, and access | 01 | 6, 14 |
| 03 | Annual employee profile and prior-employer certificates | 01 | 2, 7, 13 |
| 04 | Versioned statutory data | 01 | 5, 13 |
| 05 | Salary-rule classifications and source-line metadata | 01, 04 | 3, 10, 11 |
| 06 | PPh result and snapshot lifecycle | 02-05 | 11, 12, 13 |
| 07 | Permanent employee monthly TER | 03-06 | 4, 13 |
| 08 | Non-permanent payment methods | 03-06 | 4, 9, 13 |
| 09 | Optional BPJS and THR bridges | 05-08 | 10, 11, 16 |
| 10 | Permanent final-period reconciliation | 02-07, 09 | 6-8, 12 |
| 11 | Correction, access, and historical-stability verification | 02-10 | 12-14 |
| 12 | User documentation and release verification | 01-11 | 1-16 |

Stages 02, 03, and 04 can proceed independently after the addon shell. Stages 07 and 08 can proceed independently after shared result and table work. Stage 09 can be split into Kesehatan, Ketenagakerjaan, and THR bridge work. Stage 10 waits for bridge classifications because annual net income and deductions must include the configured BPJS treatment and same-period THR gross.

### 01. Addon shell and base-only install

- Create the addon manifest, package initializers, README, model/view/data/security/test directories, and dependency on `l10n_id_payroll` only.
- Keep all BPJS modules and payroll accounting out of the core manifest dependency list.
- Establish the base test fixture with an IDR company, employee, version, salary structure, salary rules, and monthly payslip, using synthetic names and values.
- Verify the new addon can be installed and its tests collected with the foundation and no BPJS addons.

### 02. Employer NPWP profile, company/NITKU mapping, and access

- Lock the payment-date employer mapping and employer profile during confirmation
  so concurrent mapping or NPWP edits cannot race snapshot capture.
- Add the PPh 21 employer profile keyed by NPWP and effective-dated links from paying Odoo company/NITKU to that profile.
- Store legacy 15-digit badan NPWP as canonical `0` plus 15 digits and preserve 16-digit NPWP unchanged. Use the shared canonicalizer when validating duplicate employer identities and comparing a prior BPA1/BPA2 certificate with the current employer.
- Canonicalize employer and prior-certificate NPWP values when records are created or changed. The addon is unreleased and has no existing PPh 21 records to backfill, so this release does not include a data migration.
- Lock the employer NPWP identity after a confirmed calculation snapshot references the employer. Permit an equivalent 15/16-digit representation; require a separate profile for a different NPWP.
- Enforce an unambiguous applicable profile and paying NITKU for every PPh calculation. Missing and overlapping mappings must produce an actionable validation error.
- Add the PPh access group for managing employer profiles and reviewing cross-company tax history. Preserve normal company and payslip record rules for payroll users.
- Restrict cross-company aggregation to employee records and companies linked to an employer profile assigned to the PPh user. Avoid widening access to unrelated source payslips.
- Test a same-NPWP branch move, an NITKU change over time, missing mapping, overlapping mapping, unrelated NPWP isolation, and restricted user access.

### 03. Annual employee profile and prior-employer certificates

- Add one employee tax profile per employee and tax year with PTKP code, NIK/NPWP, residency scope, tax-ID review state, and HR review status.
- Validate the supported states explicitly: valid tax ID, no valid tax ID, and not reviewed. Block computation for an unreviewed tax-ID state or missing PTKP code.
- Add manual prior-employer certificate entries with BPA1/BPA2 reference, prior employer NPWP, tax year, net income, PPh withheld, and the employee's include-in-final-reconciliation choice.
- Normalize prior-employer NPWP through the same shared rule as employer profiles, and compare normalized identities when rejecting a certificate for the current NPWP employer.
- Prevent duplicate or cross-year certificate inputs from silently affecting a calculation. Keep certificate fields and the include choice in the final calculation snapshot.
- Test PTKP codes, review-required errors, valid NIK/NPWP state, no-valid-tax-ID state, certificate validation, and exclusion when the employee does not choose to combine it.

### 04. Versioned statutory data

- Add statutory data records grouped by tax year and explicit version. Include monthly TER categories, daily TER, PTKP amounts, and Article 17 progressive brackets required by the supported calculations.
- Load validated 2026 and 2027 data as separate versions. Do not fall back to another tax year or to an incomplete table.
- Limit maintenance to the PPh role, retain who changed a version and when, and prevent edits to values referenced by confirmed snapshots. Correct a table by adding a version and requiring explicit recalculation for affected drafts.
- Centralize lookup and validation so every calculation method reports the same clear missing-table error.
- Test each table boundary, missing year/table behavior, version selection, and confirmed snapshot stability after a later version is added.

### 05. Salary-rule classifications and source-line metadata

- Add a tax classification to payroll salary rules for taxable income, non-taxable income, legally permitted annual deduction, or outside PPh 21. Make an unset classification distinguishable from an intentional outside-PPh classification.
- Copy the selected classification and relevant source identity to the calculated payslip line so the result can be reviewed and snapshotted after confirmation.
- Build taxable gross from actual payslip lines. Do not add full fixed-allowance entitlements directly and do not derive tax values from editable rule codes or category codes.
- Reject a relevant unclassified result before confirmation and show the rule/result that needs setup.
- Define the bridge input record as a semantic kind, signed amount, employee, paying company, source addon, source program/share where applicable, BPJS contribution month, BPJS reporting month, and host payslip tax event. Keep this input narrow so the PPh calculation does not depend on BPJS model internals.
- Test taxable and non-taxable lines, permitted deductions, intentional exclusions, unknown classifications, changed salary-rule codes, and no double counting of foundation allowance data.

### 06. PPh result and snapshot lifecycle

- Add a stable PPh 21 result kind to the payslip line and display its signed amount in the normal payroll result/net-pay flow.
- Add the PPh calculation snapshot and its source breakdown. Capture employee tax profile values, employer and NITKU context, tax period/year, source line amounts/classifications, selected statutory versions, certificates, and calculated values.
- During draft calculation, show a refreshed preview from current inputs. Create and finalize the historical snapshot on payslip confirmation; later profile, mapping, classification, or table edits cannot change it.
- Link refund/credit-note results to the original snapshot. Reuse original PPh calculation values for an exact reversal; do not recompute a refund with current tables or current employee status.
- Define correction behavior through Odoo's payslip cancel/refund/replacement workflow. A deliberate recalculation must create a traceable new calculation from selected inputs.
- Test signed PPh result behavior, confirmation freeze, source edits after confirmation, refund linkage, repeated recompute attempts, and explicit replacement calculations.

### 07. Permanent employee monthly TER

- Determine permanent-employee method from the reviewed employee tax profile and applicable payslip tax period.
- For every non-final period, aggregate taxable monthly gross from the payslip source lines and apply the monthly TER for the employee's PTKP category and statutory version.
- Apply the reviewed no-valid-tax-ID treatment to the applicable withholding. Keep the tax base and 120% adjustment visible in the working-paper details.
- Store payment/due date and tax period explicitly; do not use BPJS contribution month, reporting month, or the PPh profile's company link date as the tax period.
- Test ordinary monthly TER, each applicable PTKP category, the 120% treatment, classification inclusion/exclusion, period assignment, and whole-rupiah result behavior.

### 08. Non-permanent payment methods

- Store the payment method and payment-level gross on the payslip. For non-monthly weekly, unit-based, and job-completion payments, also store the number of workdays for that payment. Treat one payslip as one payment event.
- Monthly payment: apply monthly TER to taxable monthly gross.
- Daily payment: use daily TER at or below Rp2,500,000 daily gross. Above that threshold, apply Article 17 to 50% of the payment gross.
- Weekly/unit/job-completion payment: divide payment gross by workdays. At or below Rp2,500,000 average daily gross, apply daily TER to the average daily amount and multiply the withholding by workdays. Above the threshold, apply Article 17 once to 50% of total payment gross.
- Reject missing/zero workdays for a non-monthly payment that requires them. Apply the no-valid-tax-ID treatment to the applicable withholding.
- Do not run annual final-period reconciliation for non-permanent employees.
- Test monthly, daily, weekly, unit, and job-completion cases; both sides and the exact Rp2,500,000 threshold; invalid workdays; and the 50%-of-total-gross Article 17 path.

### 09. Optional BPJS and THR bridges

Implement the Kesehatan, Ketenagakerjaan, and THR bridges separately; none is required by the core addon.

- **Kesehatan bridge:** depend on PPh 21 and `l10n_id_payroll_bpjs_kes`. Read `l10n_id_bpjs_kes_result_kind` from payslip lines. Map standard employee/employer results, additional-family employee result, adjustments, and copied reversals. Preserve source company and contribution month from the result line and reporting month from the source payslip.
- **Ketenagakerjaan bridge:** depend on PPh 21 and `l10n_id_payroll_bpjs_ket`. Read `l10n_id_bpjs_ket_result_kind`, program, share, company, and contribution month. Preserve reporting month from the source payslip. Cover JHT/JKK/JKM/JP standard results and signed adjustment/reversal kinds.
- For permanent employees, apply the spec's taxable, excluded, and deductible treatment for BPJS result kinds. Map by employee category and calculation method; never reuse the permanent mapping automatically for non-permanent employees. Stop calculation if the required category/method mapping is missing.
- Do not add a dependency from either BPJS addon to PPh 21. Use the existing auto-install bridge pattern already used by the BPJS Kesehatan accounting companion.
- Test core PPh installation without a bridge, each bridge installed alone with its BPJS addon, both bridges installed together, rule-code changes, signed adjustments, refunds, and the distinction between source BPJS periods and host PPh tax period.
- **THR bridge:** depend on PPh 21 and `l10n_id_payroll_thr`, never in the reverse direction. Identify the source with a stable THR result kind and retain event, company, payslip, and snapshot references. For permanent and monthly-paid non-permanent employees, aggregate same-period taxable THR with other taxable income and subtract confirmed PPh already withheld in that period. Include permanent-worker THR in the existing final-period reconciliation and keep one active final snapshot.
- Do not apply monthly TER to non-monthly non-permanent THR. PMK 168/2023 does not define the method for that separately paid THR case; stop with an actionable message until a tax-role-reviewed method is documented. Test the blocking path and verify the base THR addon still calculates without PPh.
- If THR is paid/due after employment ends and PPh would classify the payment as a former-employee payment, block the bridge because PPh 21 v1 excludes former employees. If a final snapshot predates a later THR source, require explicit replacement/recalculation or block instead of changing the finalized snapshot.

### 10. Permanent final-period reconciliation

- Identify December or the period permanent employment ends with the current PPh employer profile as the final period. A same-NPWP branch move must not start a final period.
- Build annual/part-year history from confirmed PPh snapshots linked to the same employee, employer profile, and tax year. Do not use generic payslip sum methods that omit company/employer scope or include only fully contained periods.
- Include taxable gross, permitted statutory deductions, PTKP, and prior confirmed withholding. Include prior-employer certificate amounts only when the employee selected that treatment.
- Apply the Article 17 progressive brackets to annual/part-year taxable income, round taxable income down to full thousands, and apply the required annualization/proportional calculation for a part-year tax obligation.
- Set final payslip PPh to final tax due minus withholding already credited. Preserve a negative result as a refund to employee net pay.
- Keep at most one active final-reconciliation snapshot per employee, employer profile, and tax year. Canceled or fully refunded final payslips are inactive; an explicit replacement linked to one becomes the active final snapshot. Block a second independent final payslip while an active final exists, including across linked companies under that NPWP.
- Test December and termination final periods, branch moves, different-NPWP certificates, excluded certificate, part-year annualization, statutory deductions, all bracket edges, positive/zero/negative final amounts, duplicate-final rejection, and final replacement history.

### 11. Correction, access, and historical-stability verification

- Verify confirmed snapshots cannot be changed through form edits, salary-rule reclassification, table version updates, company/NITKU remapping, or recalculation of a refund.
- Verify a canceled/refunded/replaced payslip retains a source trail and the replacement records the new calculation inputs and version.
- Verify a replacement of a final payslip does not inherit the original payslip's refund relation, remains the active final in annual history, and blocks another replacement or independent final until it is canceled or fully refunded.
- Verify PPh cross-company reads are limited to explicitly assigned employer profiles while payroll users retain their company-limited payslip access.
- Check multi-record calculation and annual history retrieval for bounded ORM queries and batch reads. Keep all protected data access through ORM record rules.
- Test restricted users after invalidating the ORM cache, and test errors using the public workflow rather than private helper methods.
- Test employer and prior-certificate NPWP aliases, normalized duplicate rejection, and the confirmed-snapshot employer identity lock.

### 12. User documentation and release verification

- Add an English README covering installation, independent addon choices, profile setup, tax table versions, salary-rule classifications, monthly/non-monthly payslips, final reconciliation, prior employer certificates, PPh result inspection, snapshot behavior, and current out-of-scope items.
- Explain that optional bridges are installed only when PPh 21 and the corresponding BPJS addon are both present. Document which source fields are preserved and the tax-period distinction.
- Document the non-permanent threshold calculation and examples around Rp2,500,000, plus permanent final-period and negative-result examples.
- Verify install/test combinations: foundation + PPh only; plus BPJS Kesehatan and its bridge; plus BPJS Ketenagakerjaan and its bridge; plus THR and its bridge; and supported combinations with both BPJS addons and THR installed together.
- Verify intended PPh tests were collected and run in the implementation release job. Do not treat an Odoo command that selected no PPh tests as verification.
- Confirm no bukti potong, Coretax, tax report export, deposit, or filing feature was introduced.

## Implementation tickets

The approved tracer-bullet tickets live in individual files under the feature's local tracker directory. Their blocking edges are repeated in each ticket so an agent can claim an unblocked issue directly.

| Order | Ticket | Blocked by |
| --- | --- | --- |
| 01 | [Employer NPWP and NITKU profile](./issues/01-employer-npwp-and-nitku-profile.md) | None |
| 02 | [Annual employee tax profile](./issues/02-annual-employee-tax-profile.md) | None |
| 03 | [Versioned statutory tables](./issues/03-versioned-statutory-tables.md) | None |
| 04 | [Salary-rule tax classification](./issues/04-salary-rule-tax-classification.md) | None |
| 05 | [Permanent monthly TER withholding](./issues/05-permanent-monthly-ter-withholding.md) | 01-04 |
| 06 | [Non-permanent monthly withholding](./issues/06-nonpermanent-monthly-withholding.md) | 05 |
| 07 | [Non-permanent daily withholding](./issues/07-nonpermanent-daily-withholding.md) | 05 |
| 08 | [Non-permanent weekly, unit, and job-completion withholding](./issues/08-nonpermanent-weekly-unit-borongan-withholding.md) | 05 |
| 09 | [Permanent employee final-period reconciliation](./issues/09-permanent-final-period-reconciliation.md) | 05 |
| 10 | [Prior-employer certificate reconciliation](./issues/10-prior-employer-certificate-reconciliation.md) | 09 |
| 11 | [BPJS Kesehatan PPh bridge](./issues/11-bpjs-kesehatan-bridge.md) | 05-09 |
| 12 | [BPJS Ketenagakerjaan PPh bridge](./issues/12-bpjs-ketenagakerjaan-bridge.md) | 05-09 |
| 13 | [PPh refunds and explicit recalculation](./issues/13-pph-refunds-and-explicit-recalculation.md) | 05-12 |
| 14 | [Documentation and release verification](./issues/14-documentation-and-release-verification.md) | 01-13 |

## Test organization

Use the repository's `BaseCommon`, ORM, and `Form` conventions. Keep tests in `test_*.py` files imported by each addon's `tests/__init__.py`.

| Addon | Main test groups | Prior art |
| --- | --- | --- |
| `l10n_id_payroll_pph21` | tax setup and access; statutory data; rule classification; permanent TER; final reconciliation; non-permanent methods; snapshots and corrections | `l10n_id_payroll/tests/test_fixed_allowance.py`; BPJS Kesehatan standard/review/reconciliation tests; BPJS Ketenagakerjaan configuration, standard, snapshot, refund, and reconciliation tests |
| `l10n_id_payroll_pph21_bpjs_kes` | result-kind mapping, employee/employer/family classification, adjustment, refund, period context | `l10n_id_payroll_bpjs_kes/tests/test_standard_contribution.py`, `test_family_contribution.py`, `test_safeguards_concurrency.py` |
| `l10n_id_payroll_pph21_bpjs_ket` | program/share mapping, adjustment/reversal, period context, taxable/deduction rules | `l10n_id_payroll_bpjs_ket/tests/test_standard_contribution.py`, `test_contribution_adjustments.py`, `test_refunds_and_replacements.py` |
| `l10n_id_payroll_pph21_thr` | stable THR result identity, same-period cumulative gross/delta, final-period inclusion, corrections, non-monthly non-permanent blocking | `.scratch/l10n_id_payroll_thr/spec.md`; `l10n_id_payroll_thr` public payslip tests |

## Release gates

- Confirmed 2026 and 2027 statutory tables are complete, versioned, and covered at boundaries.
- Missing or ambiguous employee, employer, tax-ID, classification, statutory, and payment-basis inputs stop calculation with useful errors.
- The base PPh addon installs and calculates without either BPJS addon.
- The base PPh addon installs without THR; when THR and PPh 21 are both installed, the optional bridge uses same-period gross for permanent and monthly-paid non-permanent workers.
- Tax-role review confirms the monthly-paid non-permanent THR classification before the bridge enables that calculation path.
- The THR bridge includes taxable THR in permanent final-period history and does not create a second active final snapshot.
- The THR bridge blocks non-monthly non-permanent THR until a legally supported method is documented; monthly TER is never substituted.
- The THR bridge blocks post-termination cases outside PPh 21 v1 and never changes a confirmed final snapshot to include later THR implicitly.
- Each bridge consumes semantic result metadata and preserves source periods without treating them as PPh tax periods.
- Every seeded BPJS classification used for non-permanent employees has a validated statutory basis; a missing category/method mapping blocks release of that calculation path.
- Permanent monthly/final calculations and all non-permanent methods pass the public payslip workflow tests.
- At most one active final reconciliation exists per employee, employer profile, and tax year; a completed replacement is the active final and prevents a duplicate final calculation.
- Confirmed snapshots remain stable after later edits and negative final PPh 21 increases employee net pay.
- Cross-company aggregation is restricted to the same NPWP employer profile and assigned PPh access scope.
- No tax certificate generation, Coretax integration, export, deposit, or filing is included in v1.

## Specification coverage

| Specification stories | Plan stages |
| --- | --- |
| 1, 15 | 01, 12 |
| 2, 7 | 03, 10 |
| 3, 10, 11 | 05, 09 |
| 4, 9 | 07, 08 |
| 5 | 04 |
| 6, 14 | 02, 10, 11 |
| 8 | 10 |
| 12, 13 | 02-06, 10, 11 |
| 16 | 09, 12 |

## Repository references

- [PPh 21 spec](./spec.md)
- [ADR 0010: independent Indonesian payroll addons](../../docs/adr/0010-keep-indonesian-payroll-features-independent.md)
- [ADR 0013: group PPh 21 history by employer NPWP](../../docs/adr/0013-group-pph21-history-by-employer-npwp.md)
- [ADR 0015: connect THR to PPh 21 through an optional bridge](../../docs/adr/0015-connect-thr-to-pph21-through-optional-bridge.md)
- [THR spec](../l10n_id_payroll_thr/spec.md)
- [THR implementation plan](../l10n_id_payroll_thr/plan.md)
- [BPJS Kesehatan spec and implementation plan](../l10n_id_payroll_bpjs_kes/implementation-plan.md)
- [BPJS Ketenagakerjaan spec](../l10n_id_payroll_bpjs_ket/spec.md)
- [PMK 112/PMK.03/2022, as amended by PMK 136/2023 (official consolidated text)](https://jdih.kemenkeu.go.id/download/b0704e44-4871-4180-a453-ad3246d7a8bd/PMK%20112%202022.pdf)
- [DJP Coretaxpedia: Apa itu TKU](https://www.pajak.go.id/id/coretaxpedia/apa-itu-tku)
- [DJP Coretaxpedia: Pencantuman NITKU pada bukti potong](https://pajak.go.id/id/coretaxpedia/pencantuman-nitku-pada-bukti-potong)
