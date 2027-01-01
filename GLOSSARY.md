# Indonesian Payroll

This context covers Indonesian payroll, BPJS contributions, PPh 21, and THR Keagamaan processed through employer payroll.

## Language

**PPh 21**:
Indonesian income tax withheld from domestic individual taxpayers on income related to work, services, or activities.

**PPh recipient classification**:
A review of a person's tax residency, recipient category and payment pattern for a paying company, withholding employer and tax year. Evidence for all three determines which withholding route payroll can use.

**PPh 26**:
Withholding on Indonesian-source income received by a non-resident individual, generally at 20% of gross or at an applicable tax-treaty rate.

**Irregular commissioner or supervisor income**:
Irregular remuneration for a board role. Payroll applies monthly **TER** to the supported domestic recipient category.

**Bukan Pegawai**:
An individual providing services outside employment. The service-payment route applies Article 17 to half the eligible service gross after documented exclusions.

**Activity participant**:
An individual receiving an award or fee for taking part in an activity. An award from the participant's own permanent employer belongs in the employee calculation.

**Pension tax profile**:
A pensioner's reviewed PTKP, tax identity, payer, provider and applicable periods for a tax year. It supports periodic payments independently of an employee profile.

**Periodic pension payment**:
Recurring pension income paid to a pensioner. Payroll applies monthly **TER** before the final period and reconciles the pensioner's tax in the final period.

**Pension benefit withdrawal during employment**:
A partial withdrawal by a person who remains employed. The withdrawal route uses the full withdrawal gross.

**Former-employee irregular payment**:
A documented bonus, tantiem, production incentive, gratuity or similar irregular payment to a former employee. Payroll applies Article 17 to the recipient's gross for one **PPh 21 tax period** under one **PPh 21 employer profile**. Severance, termination compensation and post-termination THR are excluded.

**TER**:
Tarif Efektif Rata-rata, an effective rate used to calculate **PPh 21** withholding for eligible tax periods.

**Final tax-period reconciliation**:
The **PPh 21** calculation for a permanent employee's final tax period that compares tax due for the year or applicable part-year with tax withheld in earlier periods of the same tax year.
_Avoid_: Tax consolidation

**PPh 21 tax period**:
A Masa Pajak, the calendar month or part of a calendar month in which PPh 21 income is paid or becomes due. It is distinct from a BPJS contribution month or reporting month.

**PPh 21 monthly aggregation**:
The calculation of PPh 21 from all taxable employment income in one **PPh 21 tax period** for an employee under one **PPh 21 employer profile**, less PPh 21 already withheld for that period.

**THR PPh 21 bridge**:
A company-configurable in-addon integration that supplies a **THR payslip** result to PPh 21 for same-period withholding; it follows the worker's PPh method and does not replace THR calculation.

**PPh 21 tax year**:
The calendar year used for annual PPh 21 calculations and the employee's annual PTKP profile.

**PPh 21 employer profile**:
A PPh 21 withholding employer identified by one NPWP and linked to the Odoo companies and NITKU branches that pay income for that employer. It is the boundary for combining payroll history across companies.

**PPh 21 employee tax profile**:
An employee's HR-reviewed record for one PPh 21 tax year. It contains the PTKP code and reviewed NIK/NPWP status used by the applicable tax rules.

**PPh 21 calculation snapshot**:
The confirmed PPh 21 result together with the employee tax profile, employer and branch context, salary-rule tax classifications, payroll amounts, and statutory table versions used to calculate it.

**Coretax export batch**:
An immutable XML file generated for manual Coretax import from a recorded set of confirmed PPh 21 snapshots. Corrected tax results use a new batch; Coretax correction or cancellation is tracked separately.

**Non-monthly employee payment**:
A payment to a non-permanent employee made daily, weekly, by units, or by job completion. Its payroll record identifies the payment event and records gross pay and the applicable workdays needed for the daily calculation.

**Daily wage basis**:
The daily rate agreed under employment terms for each paid workday. It is a wage rate; **Non-monthly employee payment** describes when that wage is paid.

**Hourly wage basis**:
The contract's agreed basic wage per hour, paid against supported regular hours for the applicable payroll period.

**BPJS Ketenagakerjaan**:
Indonesia's administrator of employment-related social security programs.

**Statutory employer mapping**:
A reviewed mapping between a legal employer, its Odoo companies or branches, and each agency's reporting account or unit. NPWP alone does not establish a shared BPJS or THR reporting scope.

**BPJS operations record**:
A program-specific record of employer or participant changes, applicable reporting deadlines and status, monthly bill reconciliation, and payment evidence.

**THR Keagamaan**:
A mandatory non-wage allowance paid by an employer to an eligible worker in connection with the worker's religious holiday.
_Avoid_: Holiday bonus, generic THR bonus

**THR holiday occurrence**:
A dated instance of a worker's religious holiday for which the employer's THR obligation is calculated and paid. A repeated occurrence of the same religious holiday in one year is a separate occurrence.

**THR eligibility**:
A worker's entitlement to a specific **THR holiday occurrence**, based on the applicable employment relationship, continuous service, separation or transfer history, and whether THR for that occurrence has already been paid.

**THR wage basis**:
The amount of one month's wages used to calculate **THR Keagamaan**, based on the applicable wage components or required wage-averaging period.

**THR employer policy**:
An employment agreement, company regulation, collective labor agreement, or established practice that provides a more generous **THR Keagamaan** amount than the statutory minimum.

**THR payslip**:
A payslip recording a worker's **THR Keagamaan** payment for one **THR holiday occurrence**.

**THR calculation snapshot**:
A finalized record of the eligibility, wage basis, policy, source values, and result used for one **THR payslip**.

**THR payment status**:
The state showing whether the full **THR Keagamaan** amount for a **THR holiday occurrence** has been paid by its due date.

**PPU employee**:
An employee registered as a wage-earner participant in BPJS Kesehatan through an employer.

**Non-government employer**:
An employer in the BPJS Kesehatan category for employers other than government institutions, including private, state-owned, and regionally owned companies.

**BPJS Kesehatan contribution**:
A monthly payment for coverage under Indonesia's national health insurance program.

**Employee contribution**:
The share of the standard **BPJS Kesehatan contribution** paid by a **PPU employee**.

**Employer contribution**:
The share of the standard **BPJS Kesehatan contribution** paid by the employer.

**Eligible wage**:
A **PPU employee**'s monthly basic wage plus **Fixed allowances**.

**Fixed allowance**:
An allowance paid to an employee without regard to attendance.

**Fixed allowance entitlement**:
The full monthly amount of a **Fixed allowance** before payroll proration.

**Regional minimum wage**:
The province-wide or regency/city-wide minimum monthly wage in Indonesia, known respectively as UMP or UMK.

**Applicable regional minimum wage**:
The **Regional minimum wage** selected for a company's workplace and a given period.

**BPJS wage review**:
HR's confirmation of the basic wage and **Fixed allowance entitlements** used to determine an employee's **Eligible wage**.

**Contribution base**:
The amount derived from an **Eligible wage** by applying the applicable wage floor and ceiling, and used to calculate standard employee and employer contributions.

**Contribution month**:
The calendar month for which a **BPJS Kesehatan contribution** is due.

**Reporting month**:
The calendar month in which a payroll transaction is included in the BPJS summary. It can differ from the **Contribution month** to which the transaction relates.

**Payroll participation status**:
The determination of whether a **PPU employee**'s contributions apply through an employer for a **Contribution month**.

**Participation period**:
A continuous range of **Contribution months** for which a **PPU employee**'s contributions apply through an employer.

**Contribution month review**:
HR's confirmation of the **Eligible wage** and workplace floor for a **Contribution month** when the wage or workplace changes within that month.

**Contribution parameter review**:
A Payroll Manager's confirmation of the contribution rates, ceiling, or workplace floor for a **Contribution month** when those values change within that month.

**Wage floor**:
The minimum amount used as the standard **Contribution base**; it can differ from the **Applicable regional minimum wage** for micro and small employers.

**Wage ceiling**:
The maximum amount used as the standard **Contribution base**.

**Additional family member**:
A family member registered under a **PPU employee** outside the standard coverage for one legal spouse and up to three eligible children.

**Additional family contribution**:
A **BPJS Kesehatan contribution** paid by a **PPU employee** for an **Additional family member**.

**Additional family deduction authorization**:
A **PPU employee**'s written permission for an employer to deduct **Additional family contributions** from payroll.

**Contribution adjustment**:
An amount correcting a previously calculated **BPJS Kesehatan contribution** for a specified **Contribution month**.

**Contribution reversal**:
A transaction that offsets the contribution amounts on a finalized payslip using their original values.

**BPJS Ketenagakerjaan program participation**:
An employee's effective-dated applicable or not-applicable status for one employment social-security program through one employer.

**Same-employer JKN PPU enrollment**:
Effective-dated evidence that an employee is enrolled in JKN as a wage-earner participant through the employer whose BPJS Ketenagakerjaan payroll is being processed.

**JKP actual registration date**:
The date the employee was registered for Jaminan Kehilangan Pekerjaan, stored separately from the contribution month so age eligibility can be checked on the registration date.

**JKP eligibility**:
The validated state for Jaminan Kehilangan Pekerjaan based on the employee's nationality and age at registration, active same-employer JKN PPU evidence, employer size, and required program participation. In BPJS Ketenagakerjaan payroll it selects the applicable JKK and JKM rates and creates no separate payable amount.

**JKK risk class**:
The BPJS-assigned company risk category from Class 1 through Class 5 used to select the JKK rate for an effective period.

**Reviewed BPJS Ketenagakerjaan contribution wage**:
The HR-reviewed monthly basic wage plus the full monthly fixed allowance entitlements for the applicable contract version. It is used for JHT, JKK, and JKM and is capped at the effective JP wage ceiling for JP.

**BPJS Ketenagakerjaan contribution month**:
The calendar month for which JHT, JKK, JKM, JP, and JKP eligibility are processed through payroll.

**BPJS Ketenagakerjaan reporting month**:
The calendar month in which a confirmed BPJS Ketenagakerjaan payroll transaction is included in the reconciliation report. It can differ from the original contribution month for an adjustment or reversal.

**Unit/result wage basis**:
The agreed rate for one named output unit or result on an effective contract
version. Payroll records supported output on the payslip's UNIT_RESULT worked
days line; basic wage is the agreed rate multiplied by that output quantity.
