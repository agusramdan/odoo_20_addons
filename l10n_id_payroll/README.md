# Indonesian Payroll

`l10n_id_payroll` supplies the shared Indonesian payroll foundation and the
non-accounting BPJS Kesehatan workflows. It also contains reviewed statutory
employer mappings, employer and participant operations, manual bill
reconciliation, and cross-company BPJS Kesehatan reporting. Companies configure
the business features they use; installation does not attach every statutory
rule to each salary structure.

A payroll manager can open **Payroll > Configuration > Indonesian Monthly
Salary Structure** to create an editable structure owned by the selected
company. Its `BASIC_WAGE` rule pays the contract's `Wage`; assign the structure
to a monthly contract to show basic wage as a separate payslip result. The
starter has no allowance, deduction, tax, proration, or net-pay rules. Configure
those features in each company's salary structure.

## Contract wage bases and overtime evidence

On the employee's Payroll information, review the effective contract version
and choose its **Payroll Wage Basis**. **Monthly** uses the contract's full
monthly **Wage**. **Daily** uses the agreed daily rate for each paid workday;
this rate is independent of the contract's payment schedule. **Hourly** uses
the agreed hourly rate for supported regular hours on the payslip's `WORK100`
line. **Unit/Result** uses the agreed rate for one named output multiplied by
the positive quantity on the payslip's `UNIT_RESULT` line. The contract version
retains the agreed amounts, and the payslip shows the selected basis and
calculated basic-wage result through the existing `BASIC_WAGE` rule.

Keep full monthly entitlements separate from the paid result. The contract's
monthly **Wage** and fixed-allowance entitlements remain source values. A
company's configured proration rules can reduce the monthly payslip amount
without changing those entitlements. Review the contract version alongside the
payslip when checking the agreed basis and paid amount.

Create overtime evidence from a payslip's **Overtime Evidence** tab or open
**Payroll > Overtime Evidence**. The linked payroll record supplies the worker,
company, and period. Record the written or electronic instruction, scheduled
and actual start and end times, the worker's agreement, when agreement was
recorded, and its evidence reference. Missing evidence or an agreement that is
not recorded as agreed keeps the evidence in **To Review** and blocks its
review. Editing reviewed evidence returns it to **To Review**. Incomplete
overtime evidence does not block an unrelated regular payslip.

This workflow records and reviews overtime evidence; it does not provide
attendance devices, general timesheets, or automatic overtime-pay calculation.
UU 27/2026 Pasal 116(2)-(3) sets the general overtime multipliers and hourly
wage base. Details and sector exceptions remain subject to Pasal 116(5) and
applicable implementing rules ([official UU 27/2026 text](https://jdih.kemnaker.go.id/peraturan/baca_digital/3126)).

## Fixed monthly allowances

On the employee's Payroll information, select a contract version and enter its
named full monthly entitlements under **Full Monthly Fixed Allowances**. Each
entitlement can be a fixed amount or a percentage of basic wage. For Indonesian
BPJS payroll, use the contract **Wage** as monthly basic wage and keep those
allowances separate. For hourly or daily workers, BPJS Kesehatan uses
**Reviewed Monthly Basic Wage** as the percentage-allowance basis. A later
contract version copies its entitlements so you can update the new version
without changing earlier records.

A company salary rule can read the total full-month amount before the company's
proration rules:

```python
result = contract.l10n_id_fixed_allowance_total
```

Individual named entitlements are available in
`contract.l10n_id_fixed_allowance_ids`, with each full monthly value in its
`monthly_amount` field. Attendance-dependent allowances remain ordinary
company payroll components.

## Regional minimum-wage references

Open **Payroll > Configuration > Regional Minimum Wages** to maintain a company
and workplace reference. Choose **UMP** or **UMK**, enter its IDR amount, and set
its effective dates. Keep each workplace's history non-overlapping. The
foundation does not provide a national wage dataset or automatically convert
the IDR amount to another company currency.

## BPJS Kesehatan

Install `l10n_id_payroll` for contribution calculations, employee and parameter
reviews, adjustments, refunds, reconciliation reports, statutory employer
mapping, operations, bill reconciliation, and cross-company reporting. These
features use Odoo Payroll's existing salary structure and payslip flow. The
payroll company must use IDR and each BPJS Kesehatan calculation must cover a
calendar month. The BPJS salary rules are examples; add the applicable rules to
each company's own salary structure and configure its net-pay formula.

`l10n_id_payroll` does not depend on `payroll_account` and does not post
accounting entries. Indonesian payroll accounting remains optional and belongs
in the separate accounting addon.

### Configure the contribution

1. Maintain the applicable effective-dated UMP or UMK in **Payroll >
   Configuration > Regional Minimum Wages**.
2. Create a company policy under **Payroll > Configuration > BPJS Kesehatan
   Wage Floor Policies**. Select the regional floor, or enter and confirm a
   micro or small employer floor only after checking its applicable official
   basis. Without a configured company-month floor policy, payroll blocks the
   contribution.
3. Review the effective-dated employee rate, employer rate, additional-family
   rate, and wage ceiling under **Payroll > Configuration > BPJS Kesehatan
   Statutory Parameters**. Parameter changes require a reason and are logged.
   The 2027 row is sourced to Perpres 117/2026, Articles 117, 122, and 123
   ([official Setneg copy](https://jdih.setneg.go.id/api/hukumproduk/pdf?f=Salinan+Perpres+Nomor+117+Tahun+2026.pdf&fl=P20672&l=uploads)); it applies 1 January through 31 December 2027. Review the applicable floor separately. Micro and small employer floor settings remain blocked until their applicable official basis is established.
4. On the contract version covering the contribution month, enter monthly basic
   wage and full fixed-allowance entitlements. For daily or hourly workers,
   enter and confirm a reviewed monthly basic wage. Confirm **BPJS Wage and
   Fixed Allowances Reviewed** after checking the source amounts.
5. Record the employee's effective-dated participation status under **Payroll >
   Configuration > BPJS Kesehatan Participation**. Participation is explicit;
   the addon does not infer it from hiring dates or decide eligibility across
   multiple employers.
6. If the employee has additional family members, record the effective-dated
   count and written deduction authorization under **Payroll > Configuration >
   BPJS Kesehatan Additional Family**.
7. Add the supplied employee, employer, family, and adjustment rules to the
   company's salary structure when they apply. Keep employer costs outside the
   employee net-pay formula.

Compute the payslip through the normal Payroll workflow. Review the separate
employee deduction, employer cost, and additional-family deduction before
confirming it. Missing or ambiguous company, wage, participation, floor,
parameter, or authorization data stops the calculation. A finalized payslip
keeps its calculation snapshot after later setup changes.

For wage or workplace changes within a contribution month, HR records a **BPJS
Month Review**. Payroll Managers record a **BPJS Review** when statutory
parameters or floors change within the month. The selected sources, reason,
reviewer, and review time remain recorded.

### Adjustments, reversals, and monthly reconciliation

Enter signed employee, employer, or additional-family corrections on a later
regular payslip under **BPJS Adjustments**. Each adjustment retains its original
contribution month and reason. Use the normal Payroll refund workflow to reverse
a finalized contribution; reversals use the original amounts and cannot be
confirmed twice. Replacement contributions remain traceable to their corrected
period.

Open **Payroll > BPJS Kesehatan Reconciliation**, choose the company and
reporting month, and print the summary. It reports employee, employer, and
additional-family amounts due, adjustments, reversals, reasons, and original
contribution months. It includes confirmed payroll results only. A backdated
correction can use the payslip's **BPJS Reporting Month** while retaining the
original contribution month. A report is marked partial when the user's
employee access covers only part of the company.

### Employer and participant operations

Open **Payroll > BPJS Kesehatan Operations** to record employer registration or
participant changes, the effective date, responsible user, source evidence,
and agency portal reference. Participant-data and wage changes receive the
seven-day reporting deadline calculated from the effective date. Submit the
change in the agency portal yourself, then record submission, validation, and
finalization in Odoo. Each saved outcome adds a history entry. The operations
role does not grant payroll access, and Odoo does not connect to BPJS or submit
changes for you.

### Reviewed employer mapping and cross-company reports

A **Statutory Reporting Manager** reviews the legal employer, each company or
branch, and the BPJS reporting scope. Confirm a legal relationship using
controlled evidence; a shared NPWP, parent company, brand, or payroll service
alone does not establish a shared BPJS scope. Verify the employer and mappings,
then verify the BPJS Kesehatan account and assign a **Statutory Reporting User**.
Changing identity, company mappings, or evidence makes the scope unverified and
closes its active assignments until reviewed again.

An assigned user opens **Payroll > Cross-company BPJS Kesehatan Report** and
selects the verified scope and reporting month. The report reads finalized
payslips for mapped companies, retains the source company and branch reference,
and keeps standard contributions, adjustments, and reversals separate. It
warns when the scope is partial or mapped companies use different currencies.
The assignment does not grant access to source payslips or change ordinary
company-scoped payroll access.

### Bill reconciliation and manual payment evidence

A **BPJS Kesehatan Bill Reconciliation User** opens **Payroll > BPJS Kesehatan
Bill Reconciliation**, verifies the agency account and covered Odoo companies,
and enters the monthly bill reference, date, and amount. Employee, employer,
family, adjustment, and reversal results remain separate. Record a reason for a
difference and track its review without changing source payslips.

After a payment has been made outside Odoo, enter its date, channel, reference,
and receipt, then choose **Record Manual Payment**. This stores the operator's
evidence and adds an actor-and-time history entry. It does not submit a payment,
create an accounting entry, or connect to BPJS or a bank.

## THR Keagamaan

`l10n_id_payroll` includes THR Keagamaan occurrence, eligibility, wage review,
employer policy, calculation, payslip, correction, and payment-status workflows.
Create a company-owned holiday occurrence, then review one worker assignment
for each occurrence. Repeated named holidays stay separate. The assignment is
event-specific, so the addon does not store a permanent religion field on the
employee.

Review the worker's service history and wage basis before calculation. Monthly
basic wage, mapped fixed allowances, complete daily-paid history, unit-result
history, hourly-rate monthly equivalents, and documented HR exceptions follow
their existing THR validation rules. A company policy can raise the statutory
minimum. Missing or ambiguous reviewed inputs stop confirmation.

Reviewing a holiday occurrence for 2027 or later also requires the current
annual THR guidance reference and an HTTPS URL on an official Kemnaker host.
As of 31 December 2026, the official JDIH listing available for annual THR
guidance is the 2026 circular ([Kemnaker JDIH](https://jdih.kemnaker.go.id/peraturan/detail/2983/surat-edaran-menteri-nomor-m-3-hk-04-00-iii-2026)); do not use it as 2027 guidance. Updating the source resets occurrence review.

Add the **THR Keagamaan** salary rule to a dedicated THR salary structure and
confirm one payslip per worker and holiday occurrence through the normal Payroll
flow. The generic monthly salary template remains separate. Confirmation saves
the eligibility, reviewed wage and policy sources, formula, and result in a
calculation snapshot. Later source edits do not rewrite confirmed amounts.
Record the actual date of full payment on the confirmed payslip. Cancellation,
refund, and replacement keep their correction trail.

For cross-company THR reporting, a Statutory Reporting Manager reviews the
legal employer, company or branch mappings, and the THR program scope. An
assigned Statutory Reporting User can then open **Payroll > Cross-company THR
Keagamaan Report**. The report includes finalized snapshots from verified,
mapped companies and keeps each source occurrence and payslip separate. It
does not grant ordinary access to source-company payroll records.

THR is calculated separately from PPh 21. If the THR structure includes the
PPh 21 withholding rule, the PPh integration classifies the approved THR result
and applies its same-period withholding treatment. This does not change the
THR calculation.
## BPJS Ketenagakerjaan

Use **BPJS Ketenagakerjaan** setup to maintain effective-dated JHT, JKK, JKM,
JP, and JKP participation, employer size, JKK risk class, and statutory
parameters. HR reviews each employee's monthly basic wage and full fixed
allowances for the contribution month. JKP evidence is maintained independently
in this employee section, including actual JKP registration date and same-
employer JKN PPU enrollment; it does not depend on BPJS Kesehatan.

The verified JP ceiling is Rp11,086,300 from March through December 2026 per
BPJS Ketenagakerjaan notice B/1226/022026 ([official notice](https://494075.fs1.hubspotusercontent-na1.net/hubfs/494075/compliance-portal/notification-number-b1226022026.pdf)). No 2027 parameter is loaded until BPJS publishes and the addon reviews the applicable official value, so a 2027 contribution stops instead of reusing the 2026 ceiling.

Add the BPJS Ketenagakerjaan salary rules to a company payroll structure and
compute the payslip through Odoo Payroll. The result keeps employee JHT/JP
deductions separate from employer JHT/JKK/JKM/JP costs, records JKP eligibility
without a separate payable, and retains the reviewed inputs in its snapshot.
Use employee and company month reviews when wage, workplace, or parameter
inputs change within a contribution month. Enter signed corrections on a later
regular payslip and use the normal refund workflow for reversals.

Open **Payroll > BPJS Ketenagakerjaan Operations** for manual employer or
participant changes, evidence, deadlines, portal references, and immutable
operation history. Odoo records the work; it does not submit changes to BPJS.

Open **Payroll > BPJS Ketenagakerjaan Bill Reconciliation** to compare a
verified agency bill with finalized company payroll results and record manual
payment evidence. The report keeps contribution, adjustment, and reversal
amounts separately inspectable. A **Statutory Reporting Manager** can review
company and branch mappings for a shared BPJS reporting unit; an assigned
**Statutory Reporting User** can run the cross-company report for that verified
scope. These assignments do not grant access to source payslips.

## PPh 21

`l10n_id_payroll` provides PPh 21 employer and employee profiles, statutory
tables, salary-rule classification, supported payment-period withholding, tax
snapshots, and final-period reconciliation. Use the
PPh 21 sections in this guide for configuration and review steps.

PPh 21 recognizes BPJS Kesehatan and BPJS Ketenagakerjaan results from their
stable result kinds, program, and share. Salary-rule code edits do not change
their tax treatment. The PPh snapshot retains each source result and its BPJS
contribution and reporting months while the tax period continues to come from
the payslip's payment or due date. PPh officers configure supported
non-permanent treatments in the BPJS Kesehatan PPh Treatment and BPJS
Ketenagakerjaan Tax Mappings screens.

For a separate THR payslip, add the PPh 21 withholding rule to its structure.
The bridge includes the approved THR result in same-period withholding for
permanent employees and monthly-paid non-permanent employees with a reviewed
tax classification. THR calculation remains owned by its reviewed wage and
employer policy.

### Installation scope

This release supports new databases. Install `l10n_id_payroll` for Indonesian
payroll capabilities, and add `l10n_id_payroll_account` only when localized
payroll accounting is needed. The former feature-specific addon identities are
not included in this package. Upgrading a database installed with those old
addons is not supported by this release and requires a separate migration
project.

## Coretax BPMP manual workflow

A PPh 21 officer can open **PPh 21 > Prepare BPMP** to review confirmed
permanent monthly TER snapshots for one employer, paying company, and tax
month. The preflight shows eligible snapshots and blocked rows. If some rows
are blocked, the officer must explicitly allow a partial company batch; the
blocked rows and included snapshots are saved with that batch. Confirmed
snapshot values are used, so later employee or contract edits do not rewrite an
export history.

**Production XML generation is disabled.** This release has no independently
verified official DJP template and converter pair. Registering files and
recording a layout review does not establish official compatibility or enable
production generation. Synthetic test fixtures do not prove DJP compatibility.
Enablement requires maintainers to verify the official artifacts and update the
reviewed checksum-to-column mapping with a regression test against the verified
layout.

When a batch exists, officers can append manual import, rejection, issuance,
correction, and cancellation outcomes. Odoo does not connect to Coretax or
submit, issue, correct, or cancel filings. Batch and outcome history is
immutable and retains its actor and recording time.
