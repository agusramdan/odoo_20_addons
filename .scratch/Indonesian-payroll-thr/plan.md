# THR Keagamaan implementation plan

Status: ready-for-agent

Specification: [Indonesian religious holiday allowance](./spec.md)

This plan stages THR as a feature of the existing `l10n_id_payroll` addon. Its PPh 21 integration is implemented in that same addon; unsupported withholding paths remain blocked while THR calculation and payment tracking stay available.

## Architecture and delivery shape

- Extend `l10n_id_payroll` with THR events, assignments, wage reviews, calculation snapshots, payment dates, and reconciliation; do not create a separate THR addon.
- Keep THR-to-PPh 21 integration in `l10n_id_payroll`, using the THR result metadata and provenance in the same module. Do not create a separate integration addon.
- Keep company and access boundaries aligned with the payslip's paying Odoo company. Transfer history is HR-reviewed evidence entered in the receiving company; no automatic intercompany payroll read is added.
- Use event-scoped worker assignment and restricted HR/payroll roles. Do not add a permanent employee religion field.
- Use one separate THR payslip per employee and holiday occurrence. Keep the calculation immutable after confirmation; correct it through an explicit cancellation, refund, replacement, or reviewed recalculation path.
- Keep the core addon in IDR. Do not depend on accounting or either BPJS addon.
- Before defining addon models or salary rules, inspect the exact Odoo 20 target build and installed Indonesian payroll addons for existing THR support. The article's public-documentation review does not establish what is present in the deployment target.
- Recheck current implementing regulations and the annual Kemnaker circular for each supported holiday year. Do not treat the 2026 circular as an evergreen rule; keep late-fine calculation outside v1 until the current legal basis is confirmed.
- For PPh, aggregate taxable same-period gross for permanent workers and monthly-paid non-permanent workers, subtract prior same-period withholding, and put the delta on the current payslip. Confirmation-order independence applies to ordinary non-final monthly periods. In a final period, a separate THR slip uses monthly TER and the later regular final payslip includes that source and withholding in the annual/part-year reconciliation; a later THR after final confirmation is blocked until the final payslip is explicitly replaced. Do not apply monthly TER to non-monthly non-permanent THR; block that integration path until a reviewed legal method is available.

## Implementation stages

| Order | Stage | Depends on |
| --- | --- | --- |
| 01 | Core addon shell, IDR boundary, and core install | None |
| 02 | Company-scoped holiday occurrences and worker assignments | 01 |
| 03 | Reviewed wage basis and employer policy | 01 |
| 04 | Eligibility, service calculation, and transfer evidence | 02, 03 |
| 05 | THR computation and immutable snapshot | 02-04 |
| 06 | THR payslip lifecycle and payment status | 05 |
| 07 | Event reconciliation view and access verification | 02, 05, 06 |
| 08 | THR/PPh 21 integration | 05, 06 |
| 09 | Privacy, correction, and cross-company hardening | 02-08 |
| 10 | Documentation and release verification | 01-09 |

Stages 02 and 03 can proceed independently after stage 01. Stage 04 needs both to evaluate event-specific eligibility against a complete wage basis. The PPh integration requires neither BPJS nor accounting addons.

### 01. Core addon shell, IDR boundary, and core install

- Add THR models, views, security, data, and tests to the existing `l10n_id_payroll` addon and its manifest. Do not create another addon manifest or package initializer.
- Reject a non-IDR payroll company before calculating a THR payslip. Do not change the shared foundation's currency support.
- Inspect the deployed Odoo 20 source/build and installed localization addons for existing THR models, salary rules, and payslip behavior before creating equivalents. Record the observed target version and avoid duplicating any existing capability.
- Establish a base fixture with an IDR company, employee, contract, salary structure, payroll user, and one payslip.
- Verify installation and test collection without BPJS Kesehatan, BPJS Ketenagakerjaan, or `payroll_account`. THR and its PPh 21 integration ship in the same addon.

### 02. Company-scoped holiday occurrences and worker assignments

- Add a company-owned holiday occurrence with holiday identity, year, occurrence date, payment deadline, state, and HR review evidence.
- Allow two or more occurrences of the same named holiday in one year as separate records. Prevent accidental duplicate event records for the same company, holiday identity, occurrence date, and year.
- Add a worker-to-occurrence assignment with review state and assignment evidence. Do not infer or persist an employee's religion on the employee record.
- Store an alternate date only with a documented employer-worker agreement and reviewer identity.
- Keep active event and assignment access limited to HR and THR payroll roles. Snapshot the assignment on a confirmed THR payslip.
- Test company access, repeated holidays, event date edits before and after confirmation, missing/unreviewed assignments, and alternate-date evidence.

### 03. Reviewed wage basis and employer policy

- Add an effective-dated wage-basis review keyed to employee and contract version. Identify whether the basis uses monthly wage without allowances, basic wage plus fixed allowances, daily wage, unit-result history, or hourly wage.
- Map salary-rule or contract components explicitly. Do not include variable or unrelated results by default and do not add unprorated fixed-allowance entitlements on top of actual source values.
- For daily-paid workers, average confirmed wages over complete payroll-month buckets. With at least 12 months of service, use the 12 calendar months before the event month; with shorter service, use the contract-start month through the last full month before the event month. Record the exact legal service interval separately from the source-period interval. Require non-overlapping confirmed payslip periods to cover the full source interval; if an edge period does not align, block automatic averaging and require reviewed manual history. Divide the source total by the number of source-period month buckets; keep T04 completed service months as the THR pro-rata divisor. Snapshot each payslip, mapped line, amount, and both intervals.
- For unit-result wages, require an event-linked HR-reviewed salary-rule mapping and average confirmed, non-THR payslip history over the 12 complete payroll months before the event month. Require non-overlapping periods to cover the entire window; block gaps, boundary-crossing periods, and every shorter history instead of changing the divisor or window. Permit a manual monthly average only as a documented exception with a positive amount, an observed period inside the required 12-month window, reason, HR evidence, legal-review reference, and named reviewer. Snapshot both periods, mapped rules, all source payslips/lines/amounts, or the manual approval provenance.
- Permit a manual HR-reviewed historical wage amount when payroll source history is unavailable. Store the period, reason, reviewer, and evidence reference; reject incomplete or unreviewed input.
- For part-time hourly workers, require an HR-reviewed part-time status and positive hourly rate on the selected contract version. Treat the version's contract start/end dates as the rate period, require re-review if that period changes, and calculate the monthly-equivalent wage as hourly rate multiplied by 126. Snapshot the rate, multiplier, contract period, reviewer, and monthly-equivalent result; block unreviewed, full-time, missing-rate, and invalid-period inputs.
- Add effective-dated company policies that identify the contract, company regulation, collective agreement, or established practice. Resolve the applicable calculation to the higher of the statutory minimum and reviewed policy amount.
- Test all wage-basis methods, daily-worker averages for full-year and shorter service, unit-result 12-month source history, shorter and incomplete-history blocking, the legal-review manual exception, component mapping, policy effective dates, and snapshot stability.

### 04. Eligibility, service calculation, and transfer evidence

- Determine PKWTT or PKWT status and applicable contract dates from payroll/HR records and event-specific review inputs.
- Require at least one completed continuous service month for eligibility. Count completed calendar months and retain the interval used; do not prorate residual days.
- Apply the one-month wage amount at 12 or more completed months and the completed-month ratio below 12 months.
- Keep the PKWTT 30-day termination exception separate from PKWT eligibility. A PKWT contract ended before the holiday does not gain the PKWTT exception.
- For a continued-service transfer, accept the prior employer's name, prior service start/end dates, continuity evidence, and same-occurrence prior THR payment status in the receiving company's worker assignment. Require a payment date, reference, and evidence when the prior employer already paid; reject a new payslip for that occurrence. Calculate completed service from the verified prior start while using the receiving company's reviewed wage basis. Keep prior-employer data as local evidence with no relational read or access expansion into the former company; freeze receiving company, prior employer, review identity, service dates, and payment evidence in the snapshot.
- Test one-month and 12-month edges, partial service, each contract type, termination dates, transfer service and prior payment, source company context in the snapshot, and company access boundaries.

### 05. THR computation and immutable snapshot

- Calculate one month of the applicable reviewed wage basis for service of at least 12 months. For one to fewer than 12 completed months, multiply the wage basis by completed months divided by 12.
- Select an applicable more-generous employer policy when its reviewed amount is higher. Preserve the statutory floor and selected policy amount in the computation details.
- Store the selected holiday occurrence, worker assignment, contract and service interval, wage basis source, source payslip amounts or manual evidence, policy version, formula version, and result in a draft preview.
- On payslip confirmation, freeze calculation inputs and output in a snapshot. Later edits to wages, assignment, policy, or event cannot alter the historical result.
- Test formula boundaries, policy override, IDR rounding, all required source values, and post-confirmation stability.

### 06. THR payslip lifecycle and payment status

- Generate a separate THR payslip for one worker and one holiday occurrence. Ensure only one active entitlement/payslip exists for that pair unless an explicit replacement links to the original.
- Require full payment in one transaction. Do not add installment amounts or schedules.
- Derive due date from the configured occurrence date and seven-day deadline. Add a manually entered actual date for when the full amount was paid; do not infer settlement from the foundation's payment-order flag.
- Display unpaid, paid on time, and paid late states. Do not calculate a late fine or create payment/accounting records.
- Route corrections through the standard payroll cancellation/refund and explicit replacement flow. Preserve a link from the replacement to the original snapshot.
- Test duplicate prevention, one-payment constraint, due date, payment statuses, correction, and replacement.

### 07. Event reconciliation view and access verification

- Add a company-scoped event reconciliation with assigned and eligible counts, service interval, wage basis, entitlement amount, THR payslip, due date, actual paid date, and payment status. Use confirmed snapshots for finalized rows and follow explicit correction/replacement links.
- Show actionable validation failures and hide blocked row amounts. Mark the event total incomplete while a worker row is blocked so missing assignments, wage history, or policies are never treated as zero entitlements.
- Enforce THR role and company access for event, assignment, snapshot, and summary data. Keep ordinary payslip record rules intact.
- Verify the summary against confirmed snapshots and prevent it from silently pooling records from another company.

### 08. THR/PPh 21 integration

- Implement THR-to-PPh 21 source mapping and withholding within `l10n_id_payroll`; test it with the public payslip workflow and preserve unsupported-cadence blocking. Do not depend on Odoo Enterprise modules, models, or fields.
- Keep stable semantic THR source kind and provenance in THR-owned result metadata: employee, paying company, holiday occurrence, calculation snapshot, and amount. Map those results into PPh snapshot lines within `l10n_id_payroll` and use the host payslip's payment/due date for the tax period. Do not key integration on editable salary-rule codes.
- For a permanent employee in an ordinary, non-final monthly period, combine taxable THR and other PPh income under the same employee, employer NPWP profile, and PPh tax period. Calculate current period tax on cumulative gross and subtract the amount already withheld in that period; put the delta on whichever of regular pay or THR is confirmed later.
- For a monthly-paid non-permanent employee, use the monthly PPh method and same-period aggregate only when the THR result has a reviewed taxable classification.
- In a permanent employee final tax period, confirm a separate THR slip with the monthly method, then include its source and withholding in the later regular annual/part-year final reconciliation. Retain exactly one active final snapshot. Block a later THR source after final confirmation until an explicit final replacement/recalculation; never mutate the final snapshot or create a second independent final.
- For a non-monthly non-permanent employee, preserve the daily/average-daily or Article 17 method. Since PMK 168/2023 does not state a specific method for a separate THR payment to this category, return a clear blocking error until an authorized tax reviewer supplies a documented legal method. Do not substitute monthly TER, guess workdays, or silently omit THR.
- Test the THR and PPh 21 workflows in `l10n_id_payroll`: regular/THR confirmation orders in ordinary non-final periods, same-period delta, stable THR-owned source identity/provenance, final-period inclusion and late-source blocking, explicit final replacement, adjustment/refund/replacement, and the non-monthly blocking path. Do not require BPJS or accounting addons.

### 09. Privacy, correction, and cross-company hardening

- Verify sensitive event assignments are visible only to authorized HR/THR roles, including after invalidating the ORM cache.
- Verify ordinary payroll users cannot read unrelated company events, employee assignments, or payslips through the event summary or integration.
- Verify a confirmed snapshot is not editable through direct form writes, recomputation, policy update, event update, wage-source change, or refund recalculation.
- Verify event cancellation/replacement leaves an auditable source trail and does not create two active paid entitlements.
- Review access groups, record rules, multi-record behavior, and bounded ORM queries for event reports and same-period PPh aggregation.

### 10. Documentation and release verification

- Document installation choices, event setup, assignment review, wage-basis setup, eligibility, transfer evidence, payslip confirmation, payment-date entry, reconciliation summary, and correction behavior.
- Explain why religion is not stored as a permanent employee attribute and who may access event assignments.
- Document the PPh release gates and that non-monthly non-permanent THR withholding is blocked until a validated method is supplied.
- Verify the `l10n_id_payroll` addon with THR and PPh 21 workflows, without BPJS or accounting addons.
- Confirm tests were collected for the intended modules in the Odoo/PostgreSQL integration environment. Do not count a command that selected no THR or integration tests as verification.
- Confirm no bank payment, accounting posting, tax reporting, Coretax, bukti potong, or late-fine calculation was introduced.
- Recheck the current implementing regulations and the applicable annual Kemnaker circular for each supported holiday year. Do not reuse 2026 guidance as a permanent default.
- Record the official source review date and exact Odoo image version/digest. Review completed 2026-12-28 against the current JDIH records and the 2026 circular M/3/HK.04.00/III/2026; no 2027 circular was available, so keep 2027 support behind a release gate and recheck before release. Integration verification used Odoo Server 20.0-20261223, image digest `sha256:839a056252415d56c130ac520c2fdb0cca2d851ad6c9d5f5eccce94f047aa5be`.
- Verify the exact Odoo 20 target build and installed Indonesian addons before release; public documentation cannot prove that the target has or lacks a built-in THR capability.
- Keep the 5% late-fine calculation out of v1 unless a legal review confirms its application under UU 27/2026 and current implementing rules.
- Do not enable automated unit-result averaging for less than 12 months of history unless the applicable rule or a documented legal interpretation confirms the period.

## Release gates

- The core `l10n_id_payroll` addon supplies THR calculation and accepts only IDR companies.
- A worker/event entitlement has one reviewed holiday assignment, contract/service basis, wage basis, applicable policy, and traceable calculation snapshot.
- PKWTT and PKWT eligibility, the PKWTT 30-day termination exception, and the PKWT pre-holiday contract end are covered by public payslip workflow tests.
- Missing or ambiguous assignment, employment history, wage basis, or policy stops calculation with an actionable message.
- One full THR is paid per worker and holiday occurrence; an installment or duplicate active entitlement is rejected.
- Payment status derives from a manually entered full-payment date and the event deadline. Late-fine and bank-payment behavior are absent.
- Confirmed snapshots remain stable after source changes; corrections use an explicit and linked payroll flow.
- Event reconciliation stays within the paying Odoo company and respects role/company access.
- The optional PPh integration aggregates same-period gross for permanent and reviewed monthly-paid non-permanent employees and keeps one permanent final snapshot.
- The PPh integration requires a reviewed legal classification for monthly-paid non-permanent THR and blocks post-termination cases outside PPh 21 v1.
- The PPh integration never applies monthly TER to non-monthly non-permanent THR; an unvalidated case blocks with a clear message.
- No accounting dependency, BPJS dependency, tax filing, export, or migration is present.

## Repository references

- [THR spec](./spec.md)
- [ADR 0010: independent Indonesian payroll features](../../docs/adr/0010-keep-indonesian-payroll-features-independent.md)
- [ADR 0014: THR scope by company and holiday occurrence](../../docs/adr/0014-scope-thr-by-company-and-holiday-occurrence.md)
- [ADR 0015: optional THR/PPh 21 integration](../../docs/adr/0015-connect-thr-to-pph21-through-optional-integration.md)
- [PPh 21 spec](../indonesian-payroll-pph21/spec.md)
- [PPh 21 implementation plan](../indonesian-payroll-pph21/plan.md)
- [BPJS Kesehatan spec and implementation plan](../indonesian-payroll-bpjs-kesehatan/implementation-plan.md)
- [BPJS Ketenagakerjaan spec](../indonesian-payroll-bpjs-ketenagakerjaan/spec.md)
- [Permenaker 6/2016](https://jdih.kemnaker.go.id/asset/data_puu/permenaker_6_2016.pdf?a=3EDPE1Z2)
- [Kemnaker Circular M/3/HK.04.00/III/2026](https://jdih.kemnaker.go.id/peraturan/detail/2983/surat-edaran-menteri-nomor-m-3-hk-04-00-iii-2026)
- [UU 27/2026 on Pelindungan Ketenagakerjaan](https://jdih.kemnaker.go.id/peraturan/detail/3126/undang-undang-nomor-27-tahun-2026)
- [Permenaker 6/2016 status and record](https://jdih.kemnaker.go.id/peraturan/detail/1207/peraturan-menteri-ketenagakerjaan-nomor-6-tahun-2016)
- [PP 36/2021](https://jdih.kemnaker.go.id/asset/data_puu/PP362021.pdf)
- [PMK 168/2023](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf)
- [UU 27/2022](https://peraturan.bpk.go.id/Download/224884/UU%20Nomor%2027%20Tahun%202022.pdf)
