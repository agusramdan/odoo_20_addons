# BPJS Ketenagakerjaan payroll guide

This guide covers monthly JHT, JKK, JKM, and JP payroll contributions and JKP eligibility for private-sector wage-earner (PPU) employees. It is for HR and payroll users configuring `l10n_id_payroll_bpjs_ket` with Odoo Payroll.

## Install and prepare payroll

Install `l10n_id_payroll_bpjs_ket`. It depends only on `l10n_id_payroll`, the Indonesian payroll foundation. It does not require `l10n_id_payroll_bpjs_kes` or `payroll_account`.

The addon supplies contribution salary rules and BPJS-specific payroll records. It does not supply a complete company salary structure, basic-wage or allowance payment rules, payroll proration, or a net-pay formula. The foundation's fixed monthly allowance records are used as contribution-wage inputs. Configure and review each company's salary structure and net-pay calculation.

Contribution calculation requires an IDR company and a payslip covering one complete calendar month. This addon does not register participants with BPJS, submit registration data, import BPJS bills, process payments, or submit contribution reports.

## Access and navigation

Use **Payroll > Configuration** for company setup. Payroll Managers can create and maintain **BPJS Employer Size**, **BPJS JKK Risk Class**, and **BPJS Statutory Parameters**, and can create **BPJS Contribution Month Reviews**. **BPJS Parameter Change Log** is read-only audit history for Payroll Managers. Payroll users can read the configuration records needed for calculation.

On the employee form, HR users and Payroll users can review the **BPJS Ketenagakerjaan Wage Review**, **BPJS Ketenagakerjaan Program Participation**, and **Same-Employer JKN PPU Enrollment** sections. HR users create **BPJS Month Reviews** from the employee's **BPJS Month Reviews** page.

Payroll users open **Payroll > BPJS Ketenagakerjaan Reconciliation** for the reconciliation wizard. The payslip form contains **BPJS Contribution Adjustments**, **BPJS Ketenagakerjaan History**, and **BPJS Reporting** sections when the relevant payroll views are installed and visible to the user. Access remains limited to the companies and employees the user's payroll and HR access permits.

These English navigation and field labels come from the addon view definitions. They have not been verified against a live Odoo screen; translated labels and effective menu visibility can differ with the database language and user access.

## Configure a company

### Employer size and JKK risk class

1. When employees use JKP, open **Payroll > Configuration > BPJS Employer Size**. Create one dated record for the company and select **Micro**, **Small**, **Medium**, or **Large**. Use non-overlapping effective periods.
2. Open **Payroll > Configuration > BPJS JKK Risk Class**. Select the BPJS-assigned **Class 1** through **Class 5** and set its effective dates. Keep one applicable class per company and date.
3. If employer size or risk class changes during a contribution month, use a company contribution-month review to record the state to apply to that full month. The addon does not prorate contribution rates or infer a monthly split.

### Statutory parameters

Open **Payroll > Configuration > BPJS Statutory Parameters** and review the effective period, JHT rates, standard and JKP-adjusted JKK rates, standard and JKP-adjusted JKM rates, JP rates, and JP wage ceiling. The parameter records are shared across companies in the Odoo database. Changes require a reason and create a **BPJS Parameter Change Log** entry with the user and time.

The addon seeds these 2026 values:

| Program or parameter | Standard | With active JKP |
| --- | ---: | ---: |
| JHT, employee | 2% | 2% |
| JHT, employer | 3.7% | 3.7% |
| JKK, Class 1 | 0.24% | 0.10% |
| JKK, Class 2 | 0.54% | 0.40% |
| JKK, Class 3 | 0.89% | 0.75% |
| JKK, Class 4 | 1.27% | 1.13% |
| JKK, Class 5 | 1.74% | 1.60% |
| JKM, employer | 0.30% | 0.20% |
| JP, employee | 1% | 1% |
| JP, employer | 2% | 2% |

The JP wage ceiling is Rp10,547,400 per month from 1 January through 28 February 2026, and Rp11,086,300 per month from 1 March through 31 December 2026. There is no seeded rate period before 2026 or after 31 December 2026. Add and review the rates and ceiling for any other period before calculating payroll for it; the addon will not apply today's values to a missing historical or future period.

## Review employee wages and enrollment

Open the employee record and the contract version that applies to the contribution month.

### Review the contribution wage

1. For monthly-paid employees, use the contract version's **Wage** as monthly basic wage. Keep fixed allowances in the foundation's **Full Monthly Fixed Allowances** records so they are not counted twice.
2. For daily or hourly employees, set **BPJS Wage Frequency** and enter **Reviewed Monthly Basic Wage**. Confirm **Monthly Basic Wage Confirmed**; the addon does not convert a daily or hourly rate into a monthly wage.
3. Enter each full monthly fixed allowance entitlement on that contract version. The contribution wage uses the full monthly fixed amount, including when the company's payroll payment is prorated. Attendance-based or variable allowances are not included.
4. If there are no fixed allowances, select **No Fixed Allowances Confirmed**.
5. Select **BPJS Ketenagakerjaan Wage Reviewed** after checking the wage and allowance inputs. A change to those inputs clears the review.

The reviewed contribution wage is the monthly basic wage plus the full monthly fixed allowances. JHT, JKK, and JKM use that wage. JP uses the lesser of that wage and the effective JP wage ceiling.

### Record program and JKN participation

In **BPJS Ketenagakerjaan Program Participation**, create one effective-dated row for each of JHT, JKK, JKM, JP, and JKP. Select **Applicable through this employer** or **Not applicable through this employer**, enter **Effective From** and, when known, **Effective Through**, and avoid overlapping periods for the same employee, employer, and program. Month-based periods begin on the first day of a month and end on the last day.

For an applicable JKP row, enter **Actual JKP Registration Date**. The employee must have Indonesian nationality recorded on the contract version covering that date, be younger than 54 on that date, and have the required program participation and active same-employer JKN PPU evidence. Medium and large employers require JKN, JKK, JHT, JP, and JKM; micro and small employers require JKN, JKK, JHT, and JKM. The payroll uses JKP only to validate eligibility and select the adjusted JKK and JKM rates. JKP has no separate employee deduction or employer payable amount.

When JKP is in scope for the employee, record the employee's dated JKN PPU enrollment in **Same-Employer JKN PPU Enrollment**, using **Applicable through this employer** or **Not applicable through this employer** as appropriate. The Ketenagakerjaan addon owns this evidence so it can be installed without BPJS Kesehatan; enrollment is not imported or synchronized from the separate BPJS Kesehatan addon.

If an employee otherwise requires JKP but has no applicable, valid JKP record for the contribution month, calculation stops until HR corrects the enrollment. If a registration or other dated input changes within the month, use an employee contribution-month review to select the state for the entire month. Contributions are not prorated.

## Add the salary rules to a company structure

Open **Payroll > Configuration > Salary Rules** and add the supplied rules to the company's production salary structure. The standard rules are:

- BPJS Ketenagakerjaan JHT Employee Contribution
- BPJS Ketenagakerjaan JHT Employer Contribution
- BPJS Ketenagakerjaan JKK Employer Contribution
- BPJS Ketenagakerjaan JKM Employer Contribution
- BPJS Ketenagakerjaan JP Employee Contribution
- BPJS Ketenagakerjaan JP Employer Contribution

The addon also supplies adjustment rules for JHT employee/employer, JKK employer, JKM employer, and JP employee/employer. Add those only if the company will enter BPJS contribution adjustments. Include the **BPJS_KET_EMPLOYEE** category in the company's net-pay calculation. Keep **BPJS_KET_EMPLOYER** outside net pay as employer cost. Confirm rule order and category behavior in the company's own salary structure; this addon does not define net pay.

## Process a monthly payslip

1. Prepare an IDR payslip from the first through the last day of the contribution month, using the contract version that covers the month.
2. Check the reviewed wage and fixed allowances, program participation, JKK risk class, and complete statutory-parameter period. For employees with applicable JKP participation, also check same-employer JKN PPU enrollment and employer size.
3. If an employee input changes within the month, HR creates a **BPJS Employee Contribution Month Review** from the employee's **BPJS Month Reviews** page. If company size, risk class, or statutory parameters change within the month, a Payroll Manager creates a **BPJS Company Contribution Month Review** under **Payroll > Configuration > BPJS Contribution Month Reviews**. Select the applicable dated sources for the full month and enter a reason. These review records are historical and cannot be edited or deleted.
4. Compute the payslip and review its employee deductions and employer costs. Confirm the payslip using the regular Odoo Payroll workflow.

The calculation rounds each program and employee/employer share independently to whole rupiah using half-up rounding. Finalization stores a historical calculation snapshot. A second active regular contribution for the same employee, company, and contribution month is blocked, including when payslips are confirmed concurrently.

For a Rp10,000,000 reviewed contribution wage, Class 2 risk, and no active JKP, the results are:

| Result | Rate | Amount |
| --- | ---: | ---: |
| JHT employee deduction | 2% | Rp200,000 |
| JHT employer cost | 3.7% | Rp370,000 |
| JKK employer cost | 0.54% | Rp54,000 |
| JKM employer cost | 0.30% | Rp30,000 |
| JP employee deduction | 1% | Rp100,000 |
| JP employer cost | 2% | Rp200,000 |

With an applicable and valid JKP record, Class 2 JKK becomes 0.40% (Rp40,000) and JKM becomes 0.20% (Rp20,000). The other rates remain as shown, and no separate JKP amount is added.

## Adjustments, refunds, and replacements

### Add a contribution adjustment

On a later regular BPJS payslip in draft, open **BPJS Contribution Adjustments** and add a signed adjustment. Choose the program, employee or employer share allowed for that program, original contribution month, and a reason. A positive amount increases the due amount for that share; a negative amount decreases it. The original contribution month must be earlier than the payslip month, and the matching adjustment salary rule must be on the structure.

### Refund and replace a payslip

Use the regular Odoo Payroll refund workflow. The refund reverses the original contribution results and adjustments using the original values; it does not recalculate them with current rates or wages. A contribution can be fully reversed only once. Confirm a replacement only after the original is fully reversed or canceled. The addon blocks undoing a refund or cancellation while a replacement contribution is active.

## Reconcile a reporting month

Open **Payroll > BPJS Ketenagakerjaan Reconciliation**, select the company and **Reporting Month**, and choose **Print Summary**. The report groups confirmed amounts by program and employee/employer share, shows the original contribution month for each transaction, and includes signed adjustments and reversals. It excludes draft and canceled payslips. JKP appears as eligibility status and has no payable total.

If the user can access only some employees, the report labels the totals **Partial employee scope** and includes only accessible payslips. The reporting month may differ from the original contribution month for a later adjustment or refund. The report is a manual reconciliation aid; it does not register participants, submit BPJS data, import bills, process payments, or carry credits forward.

## Troubleshooting

| Message or symptom | What to check |
| --- | --- |
| BPJS payroll requires an IDR company | Set the payroll company's currency to IDR. |
| Standard contributions require a calendar-month payslip | Set the payslip start and end to the first and last day of one calendar month. |
| Historical statutory parameters are missing | Add a complete parameter record covering the whole contribution month; do not reuse a later period. |
| Wage review is required | Confirm the monthly basic wage, fixed allowance inputs, and the wage-review flag on the applicable contract version. |
| A daily or hourly monthly wage is not confirmed | Enter **Reviewed Monthly Basic Wage** and confirm **Monthly Basic Wage Confirmed**. |
| JKP registration is invalid | Check Indonesian nationality and date of birth on the contract version for the actual registration date, employer size, same-employer active JKN PPU record, required program rows, and JKP registration date. |
| Employee or company inputs change within the month | Record the applicable employee or company contribution-month review and reason. |
| An active monthly contribution already exists | Check for an already confirmed payslip or finish its refund/cancellation workflow before confirming a replacement. |
| An adjustment cannot be added | Use a regular draft IDR payslip for a later month, select the matching adjustment rule, enter a non-zero signed amount and an earlier contribution month, and add a reason. |

## Scope and sources

The first release covers private-sector PPU employees. It does not cover government employees, BPU, construction workers, Indonesian migrant workers, external BPJS registration, electronic submission, bill import, payments, or accounting integration. Payroll administrators remain responsible for reviewing current statutory inputs and configuring the periods their payroll needs.

The statutory design uses government regulations as its authority: [PP 44/2015](https://peraturan.bpk.go.id/Details/5612/pp-no-44-tahun-2015) for JKK and JKM, [PP 46/2015](https://peraturan.bpk.go.id/Details/5614/pp-no-46-tahun-2015) for JHT, [PP 45/2015](https://peraturan.bpk.go.id/Details/5613/pp-no-45-tahun-2015) for JP, [PP 49/2023](https://peraturan.bpk.go.id/Details/266186/pp-no-49-tahun-2023) for JKK/JKM recomposition, and [PP 6/2025](https://peraturan.bpk.go.id/Details/314623/pp-no-6-tahun-2025) amending JKP program rules. The [BPJS Ketenagakerjaan PPU information](https://www.bpjsketenagakerjaan.go.id/penerima-upah.html) and [JKP information](https://www.bpjsketenagakerjaan.go.id/jaminan-kehilangan-pekerjaan.html) pages provide public summaries. The 2026 JP ceiling from 1 March is based on [BPJS Ketenagakerjaan letter B/1226/022026, dated 25 February 2026](https://494075.fs1.hubspotusercontent-na1.net/hubfs/494075/compliance-portal/notification-number-b1226022026.pdf).

The supplied [BPJS payroll article](https://blog.agusramdan.web.id/artikel/2026-12-13-bpjs-odoo-indonesia.html) could not be accessed during this verification. It is supplemental and is not treated as a verified or authoritative source here.
