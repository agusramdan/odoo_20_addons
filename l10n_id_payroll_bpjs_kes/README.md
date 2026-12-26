# BPJS Kesehatan payroll guide

This guide explains how to configure the Indonesian payroll foundation and
BPJS Kesehatan addons, run a monthly contribution through Odoo Payroll, and
reconcile the result. It is for HR, payroll, and accounting administrators.

## Install the addons

Install the addons for the features you need:

| Addon | Purpose | Dependencies |
| --- | --- | --- |
| `l10n_id_payroll` | Indonesian payroll foundation, fixed allowance entitlements, and UMP/UMK references | HR and Payroll |
| `l10n_id_payroll_bpjs_kes` | BPJS Kesehatan participation, calculation, reviews, adjustments, refunds, and reconciliation | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_kes_account` | Optional BPJS-specific payroll accounting | `l10n_id_payroll_bpjs_kes` and `payroll_account` |

The accounting companion installs automatically when BPJS Kesehatan and
`payroll_account` are installed. The foundation and BPJS calculation work
without payroll accounting. The foundation does not install a complete salary
structure, wage payment rules, allowance payment rules, proration rules, or a
net-pay formula. Configure those for each company. The supplied payroll sample
rules and categories are not production configuration.

BPJS Kesehatan calculations require the payroll company currency to be IDR
and a calendar-month payslip. The Indonesian foundation itself supports
companies with other currencies.

## Configure company and employee data

### 1. Set up the workplace wage reference

Create or select the employee's company workplace in Odoo HR. Open **Payroll >
Configuration > Regional Minimum Wages** and create one effective-dated
reference for the company and workplace. Select **UMP** or **UMK**, enter the
IDR amount, and set **Effective From** and, when applicable, **Effective
Through**.

Maintain the reference that applies to each workplace and period. The addon
does not provide a complete national UMP/UMK dataset, convert currencies, or
treat missing UMK information as confirmation that UMP applies.

### 2. Set up the contribution floor and statutory values

In **Payroll > Configuration > BPJS Kesehatan Wage Floor Policies**, create
one policy for the company and effective period. Select **Selected UMP or
UMK** for the ordinary regional floor. Select **Micro or small employer
floor** only when that policy applies, then enter its IDR amount and confirm
it. An explicitly confirmed zero is valid; a missing amount is not treated as
zero. Configure the applicable policy for each company.
The addon does not set a micro or small employer floor amount; configure the value that applies to the employer.

In **Payroll > Configuration > BPJS Kesehatan Statutory Parameters**, check
the effective-dated employee rate, employer rate, additional-family rate, and
wage ceiling. These parameters are shared across all companies in the
database. Changes require a reason and are recorded in the **BPJS Kesehatan
Parameter Change Log** with the user and time. Do not use today's values for
an earlier period unless they apply to that period.

The release provides these defaults from 1 December 2026:

- Employee rate: 1%.
- Employer rate: 4%.
- Additional-family rate: 1% per registered member.
- Wage ceiling: Rp12,000,000 per month.

Enter earlier statutory values explicitly before processing earlier months.
A configured floor above the ceiling is invalid.

### 3. Review the employee's monthly wage and fixed allowances

Open the employee's Payroll information and the contract version that covers
the contribution month.

- Treat the contract **Wage** as monthly basic wage for BPJS. Keep separately
  recorded fixed allowances out of that wage to avoid counting them twice.
- In **Full Monthly Fixed Allowances**, record each fixed monthly entitlement
  as a fixed amount or a percentage of basic wage. The full monthly
  entitlement is used even when the payslip's actual wage or allowance
  payment is prorated. For hourly or daily workers, percentage allowances use
  the **Reviewed Monthly Basic Wage** entered below as their basis.
  Attendance-based and other variable allowances are ordinary salary
  components, not fixed allowances for this calculation.
- In **BPJS Kesehatan Wage Review**, select the wage frequency. For a daily
  or hourly worker, enter **Reviewed Monthly Basic Wage** and confirm
  **Monthly Basic Wage Confirmed**. The addon does not convert daily or hourly
  pay to a monthly amount.
- Confirm **BPJS Wage and Fixed Allowances Reviewed** after checking the
  monthly basic wage and every fixed allowance. Confirm it even when the
  employee has no fixed allowances. Editing a wage input clears this review.

The eligible BPJS wage is the reviewed monthly basic wage plus all fixed
allowance entitlements on the applicable contract version. Companies choose
their own wage payment, allowance payment, proration, and net-pay rules.

### 4. Configure the company's salary structure

Add the supplied BPJS salary rules to the company's production salary
structure when they apply:

- **BPJS Kesehatan Standard Employee Contribution**.
- **BPJS Kesehatan Standard Employer Contribution**.
- **BPJS Kesehatan Additional Family Employee Contribution**.
- **BPJS Kesehatan Employee Contribution Adjustment**.
- **BPJS Kesehatan Employer Contribution Adjustment**.
- **BPJS Kesehatan Additional-family Contribution Adjustment**.

Include the employee and additional-family deduction categories in the
company's net-pay formula. Keep the employer contribution category outside
that formula so it remains an employer cost and does not directly reduce
take-home pay. Check the company's other salary-rule ordering and categories
as part of its own payroll configuration.

## Set participation and additional family coverage

### Participation through each employer

Open **Payroll > Configuration > BPJS Kesehatan Participation** and create a
record for the employee and employer. Select **Applicable through this
employer** or **Not applicable through this employer**, then enter the first
and last contribution months. Start dates must be the first day of a month;
end dates must be the last day. Keep periods for the same employee and
employer separate and non-overlapping. Set a status explicitly; the addon
does not infer participation from hire or termination dates or resolve
multiple-employer eligibility for you.

### Additional family members

Open **Payroll > Configuration > BPJS Kesehatan Additional Family** and
record the registered additional-family count, its first and last
contribution months, and whether the employee's written deduction
authorization is on file. The addon stores a count, not individual family
identities. A zero count produces no additional-family contribution. A
positive count without recorded written authorization stops the calculation.

## Process a monthly payslip

1. Prepare a calendar-month payslip for the employee and company.
2. Confirm that the contract wage, fixed allowances, workplace reference,
   participation, family count, and authorizations cover the full contribution
   month.
3. Compute the payslip. Review the separate employee deduction, employer
   cost, and additional-family deduction results.
4. Confirm the payslip through the normal Odoo Payroll workflow.

The addon stops calculation when required setup is missing or ambiguous. For
example, it requires an IDR company, one participation status, reviewed wages,
a full-month floor and statutory parameter set, and a configured family count.
Multiple draft payslips can be prepared, but only one active regular
contribution can be confirmed for an employee, employer, and contribution
month. A finalized payslip keeps its calculation snapshot after later setting
changes.

### Review changes within a contribution month

When contract wage or workplace information changes during a contribution
month, open the employee's **BPJS Month Reviews** page. Select the wage
version and floor version that apply to that month, and enter a reason. HR can
select those versions independently when the wage and workplace timing
differs.

When a statutory rate, ceiling, or floor changes within the month, a Payroll
Manager records a decision on the payslip's **BPJS Reviews** page. Select the
applicable dated parameter and floor sources and enter a reason. The review
records the selected values, reviewer, and time. The addon does not guess
which mid-month values apply. A Payroll Manager can use **Reopen for BPJS
Recalculation** to explicitly reopen finalized payroll for review.

## Calculation examples

The standard contribution base is the reviewed monthly basic wage plus
reviewed fixed allowances, raised to the configured floor when lower and
capped at the statutory ceiling when higher. The combined standard amount is
rounded to the nearest rupiah using half-up rounding. The employee share is
rounded separately, and the employer share is the remainder so the two shares
sum to the rounded standard amount. The additional-family amount is rounded
per person before multiplication by the registered count.

With the defaults from 1 December 2026, an eligible wage of Rp10,000,000, a
Rp5,000,000 floor, and two authorized registered additional family members
produce:

| Result | Amount |
| --- | ---: |
| Employee standard share (1%) | Rp100,000 |
| Employer standard share (4%) | Rp400,000 |
| Additional family (1% each x 2) | Rp200,000 |
| Total due | Rp700,000 |

For a contribution base of Rp5,000,010, the combined 5% standard amount is
Rp250,000.50 and rounds half-up to Rp250,001. The 1% employee share is
Rp50,000.10 and rounds to Rp50,000. The employer receives the one-rupiah
remainder, Rp200,001.

## Adjustments and refunds

### Enter a contribution adjustment

On a later regular payslip, open the **BPJS Adjustments** page and enter an
adjustment for the employee, employer, or additional-family share. Enter a
signed amount, the original contribution month, and a reason. Positive
amounts increase the amount due; negative amounts decrease it. A positive
additional-family adjustment requires recorded written authorization. Use a
regular payslip that is available for the employee. This release does not
create adjustment-only payslips for cases without one.

### Refund and replace a contribution

Use the regular Odoo payroll refund workflow. A BPJS refund reverses the
original BPJS amounts, including the original adjustment values; later rate,
wage, family, or account-mapping changes do not recalculate the reversal. A
second full reversal is blocked. A replacement can be confirmed after the
original contribution is fully reversed or canceled. Undoing a cancellation
or refund is also checked so the original and replacement cannot both become
active.

Before replacing an accounted contribution, or recalculating an accounted
payslip in place, cancel its original payroll journal entry or fully reverse
it and post the reversal. A draft accounting reversal is not sufficient.

## Reconcile with BPJS

Open **Payroll > BPJS Kesehatan Reconciliation**, select the company and
reporting month, and choose **Print Summary**. The summary includes confirmed
employee, employer, and additional-family amounts due, adjustments,
reversals, reasons, and original contribution months. Employee and employer
shares are both presented as amounts due; do not subtract the employee
deduction from the employer cost to calculate the BPJS bill.

A regular contribution defaults to its payslip month. On a refund or
backdated replacement, use the payslip's **BPJS Reporting Month** field to
choose the month in which the transaction should appear. The summary retains
the original contribution month for traceability. A net overpayment appears
as a net credit. Draft and canceled activity is excluded. If your payroll
role can access only some employees, the report labels the total as a partial
employee scope.

The summary is a manual reconciliation aid. It does not register employees,
submit e-Dabu, pay BPJS, import a BPJS bill, carry credits forward, or process
BPJS refunds.

## Optional payroll accounting

When `l10n_id_payroll_bpjs_kes_account` is installed, an Accounting Manager
sets **BPJS Kesehatan Accounting** on each company:

- **Do not post BPJS amounts** omits BPJS-specific amounts from new payroll
  journal entries. Other payroll accounting remains configured as usual and
  can still reflect net-pay effects.
- **Post BPJS amounts** posts BPJS amounts. Add both a debit and credit account
  for each applicable BPJS salary rule in **BPJS Kesehatan Account Mappings**
  on that company. Choose accounts belonging to the company or its parent
  company. This addon does not prescribe chart-of-account numbers.

An unset company choice blocks confirmation of a BPJS payslip. Missing an
account pair blocks confirmation when posting is enabled. The bridge records
the original BPJS journal postings on the payslip, displayed in **Payroll
Journal Entries** for users with accounting access. A refund reverses the
original BPJS accounts and amounts even if the company later changes its
mode or mappings. If the original contribution had no BPJS-specific posting,
its refund does not create one merely because posting was later enabled.

The original payroll journal entry must be canceled or fully reversed with
the reversal posted before an accounted contribution is replaced or
recalculated in place. This preserves the original posting history and
prevents a second active payroll entry.

## Limits and future addons

This release calculates the agreed non-government employer PPU BPJS Kesehatan
payroll shares. It does not provide BPJS registration or e-Dabu submission,
BPJS billing import, payment, manual BPJS credits or refunds, adjustment-only
payslips, non-calendar payroll calculation, automatic monthly wage conversion
for hourly or daily workers, or automatic resolution of multi-employer
eligibility. Companies maintain their own UMP/UMK references and payment
rules.

BPJS employee, employer, and additional-family results, adjustments, and
reversals have stable BPJS-specific identification plus employee, company,
and contribution-period context for later integrations. This release does
not calculate PPh 21 or decide its tax period. Future PPh 21 tax rules,
classifications, and tax-period reconciliation belong to the PPh 21 addon or
its optional integration bridges.

The planned **l10n_id_payroll_bpjs_ket**, **l10n_id_payroll_pph21**, and
**l10n_id_payroll_thr** addons are separate future business addons intended
to depend on the shared `l10n_id_payroll` foundation without requiring one
another. Their detailed rules are not part of this release.

## Regulatory references and limits

The supplied defaults and agreed workflow are documented in the approved
release specification. The references below are pointers for administrators;
this guide is not a legal opinion or a substitute for checking current BPJS
billing and applicable rules.

- [Perpres 117/2026](https://perpajakan.ddtc.co.id/id/sumber-hukum/peraturan-pusat/peraturan-presiden-117-tahun-2026), effective 1 December 2026, including Articles 5 and 117-123 on family coverage, contribution shares, limits, and wage basis.
- [BPJS Kesehatan contribution management guidelines, Perdir 67/2021](https://peraturan.bpk.go.id/Download/347995/Perdir%20BPJS%20Nomor%2067%20Tahun%202021%20tentang%20Pedoman%20Pengelolan%20Iuran.pdf), which predate Perpres 117/2026. Check their continued operational application against current BPJS billing. Assigning a rounding difference to the employer is an agreed design decision.
- [Ministry of Finance Regulation 168/2023, Article 5](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf#page=9), on employer-paid health contributions as employment income for permanent employees. Future PPh 21 tax treatment belongs to that addon.
- [DJP text of PMK 168/2023, Article 15](https://pajak.go.id/id/peraturan/wj1rkowdL2-168-tahun-2023), on monthly TER and final tax-period calculation for permanent employees and periodic pensioners. Tax calculation is outside this release.

The user-provided BPJS and PPh 21 articles were unavailable for review. This
guide does not represent their content as read or verified.
