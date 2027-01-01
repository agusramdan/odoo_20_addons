# Later payroll backlog: legal basis and boundaries

**Checked against official Indonesian primary sources on 2026-12-31.** This is a product-planning research note, not a legal opinion. It distinguishes statutory duties from implementation choices and flags points where the texts do not settle payroll treatment.

## Current-law frame

**UU 27/2026 is the current labor-law baseline.** It was promulgated on 28 October 2026 and takes effect on promulgation (Art. 313). Article 310 preserves provisions of UU 13/2003 and UU 6/2023 only so far as they do not conflict with UU 27/2026; Art. 311 expressly repeals UU 13/2003 and specified provisions of UU 6/2023; Art. 312 gives the Government one year from promulgation to issue implementing rules. Therefore, do not treat the old Manpower Law as an unqualified current rule. [Official Kemnaker JDIH record and text](https://jdih.kemnaker.go.id/peraturan/detail/3126/undang-undang-nomor-27-tahun-2026) · [BPK record](https://peraturan.bpk.go.id/Details/359755/uu-no-27-tahun-2026-pelindungan-ketenagakerjaan).

**Wage regulations remain relevant subject to that conflict rule.** PP 36/2021 remains listed as in force and was amended by PP 51/2023 and PP 49/2025 (the latter effective 17 December 2025). PP 35/2021 and Permenaker 6/2016 remain useful for details only to the extent consistent with UU 27/2026. [PP 36/2021, Kemnaker JDIH](https://jdih.kemnaker.go.id/peraturan/detail/1724) · [PP 49/2025, Kemnaker JDIH](https://jdih.kemnaker.go.id/peraturan/detail/2802/Peraturan-Pemerintah-Nomor-49-Tahun-2025).

## Implementation-readiness split

This split is about whether the legal rule is clear enough to encode, not whether a particular product design has already been approved. Each item below maps to the detailed legal analysis in sections 1–5.

### Ready to specify and implement within these boundaries

1. **Payroll foundation:** configure wage components and agreed monthly, daily, and unit-result wage arrangements; capture schedules, actual hours, overtime consent, and written/electronic overtime instructions. Keep automatic overtime-pay calculation out of this first slice until its wage base is reconciled (see section 1).
2. **PPh recipient classification:** implement the recipient categories and withholding paths stated in PMK 168/2023, including PPh 21/26 distinctions. Store tax-residency status explicitly and keep treaty treatment evidence-backed. Treat DTP and other facilities as separately versioned rules with their own current-period eligibility, not as a general exemption (see section 2).
3. **Standard THR:** implement the one-month service threshold, pro-rata entitlement, and wage base for known worker categories, including the stated daily-worker averages. Apply the corresponding current-employee withholding path from PMK 168/2023 (see section 5).
4. **BPJS employer-data register:** manage required employer/worker data, changes, validation, and reporting follow-up. The legal duty is clear; this does not imply a required payroll-vendor API or file format (see section 4).

### Specify only after a bounded legal or source review

1. **Overtime calculation:** wait to encode the wage base where PP 35/2021’s older allowance rule may conflict with UU 27/2026 Art. 116(3). The evidence-capture workflow above can proceed.
2. **DTP and special facilities:** each facility needs an explicit regulation, period, employer/recipient eligibility, and reporting treatment. A 2026 facility must not become an assumed 2027 rule (see section 2).
3. **Severance and termination payments:** the entitlement framework is in UU 27/2026, but reconcile PP 35/2021’s detailed calculation rules against the new statute before automating final amounts. Keep distinct termination-payment types separate. Confirm the tax treatment of PKWT end-of-contract compensation before applying PP 68/2009’s final severance regime (see section 3).
4. **BPJS import/export integration:** proceed only after selecting and verifying the employer-facing template or interface actually in use. The law requires data reporting, but does not prescribe a third-party payroll connector (see section 4).
5. **THR edge cases:** hold the under-12-month fallback for unit-result workers who are not clearly daily workers, and obtain tax review for separately paid post-termination THR and nonmonthly/nonpermanent cases where classification or withholding period is not explicit (see section 5).

### Current legal-review questions

- How should PP 35/2021’s overtime wage base be reconciled with UU 27/2026 Art. 116(3)?
- What wage average applies below 12 months to a unit-result worker who is not clearly a daily-work-agreement worker?
- How should separately paid post-termination THR be classified and withheld under PMK 168/2023?
- Does PKWT end-of-contract compensation qualify for PP 68/2009’s final severance-tax regime?
- Which current official BPJS employer-facing template or interface should an optional integration support?

## 1. Private-sector payroll inputs: attendance, overtime, allowances, daily/hourly/unit-result wages

**Direct duties.** UU 27/2026 Arts. 115–116 set the ordinary work-time framework and require worker consent plus a written or electronic employer instruction for overtime. The statutory ceiling is four overtime hours a day and 18 a week, subject to statutory sector exceptions. Overtime pay is 1.5 times the hourly wage for the first hour and 2 times for each following hour (Art. 116(1)–(2)). The new hourly overtime base is base wage plus fixed allowances, divided by 173 (Art. 116(3)). A fixed allowance is fixed in amount and payment timing and is not linked to attendance or productivity.

**Calculation constraints.** PP 36/2021 Arts. 7 and 14–19 distinguish base wage, fixed/nonfixed allowances, time wages, and unit-result wages. Under Arts. 16–17, hourly wages are for part-time work and use monthly wage / 126; daily conversion is monthly wage / 25 for a six-day week or / 21 for a five-day week. Art. 18 ties unit-result rates to the parties’ agreement. Art. 19 uses the average unit-result wages actually received in the previous 12 months to establish monthly wage for statutory calculations (its elucidation includes THR, overtime, severance/service award, sick pay, and social security).

PP 35/2021 Arts. 28 and 31 contain the overtime-order/consent and rate mechanics; Arts. 32–33 contain older wage-base and conversion rules. Art. 32(4) can include nonfixed allowances in the overtime base, while UU 27/2026 Art. 116(3) now says base wage plus fixed allowance. Apply the older rule only to the extent it can be reconciled with the new statute; the inconsistent allowance-base point needs implementing guidance or authoritative interpretation. [PP 35/2021, official BPK text](https://peraturan.bpk.go.id/Download/154582/PP%20Nomor%2035%20Tahun%202021.pdf).

**Optional product workflow.** No reviewed law mandates a payroll vendor’s attendance device, timesheet screen, allowance catalogue, approval chain, or BPJS/tax export. These are possible ways to support wage payment and preserve the required overtime instruction, consent, duration, and calculation evidence. A system should keep taxable gross pay distinct from statutory wage bases: PMK 168/2023 includes overtime, THR, and allowances in employee taxable income, while labor rules use particular wage components for particular calculations.

## 2. Expanded PPh scope, withholding methods, and facilities

**Who and what must be handled.** PMK 168/2023 has applied since 1 January 2024. Article 5 covers permanent employees (regular and irregular pay), pensioners, commissioners/supervisors receiving irregular pay, nonpermanent employees (including daily, weekly, piecework/unit-result, and monthly pay), nonemployees paid for independent services, activity participants, certain partial pension withdrawals, and former employees receiving irregular pay. For employees, taxable amounts include pay of any name/form, including overtime, THR, bonuses, allowances, and specified JKK/JKM/health premiums (Art. 5(2)–(3)). Under Art. 6, a resident recipient is generally subject to PPh 21; a nonresident recipient is subject to PPh 26.

**Withholding is recipient-specific.** For nonresidents, PMK 168 Art. 14 generally sets PPh 26 at 20% of gross, or the applicable treaty rate; a later change to resident status affects finality/credit treatment. For resident recipients, Arts. 12–16 distinguish the bases and methods: nonemployees generally use 50% of gross; activity participants and former employees use gross; nonpermanent-employee daily thresholds and monthly-payment patterns have separate rules; permanent employees use the monthly TER during nonfinal periods and an annual/part-year Art. 17 reconciliation in the final period. Do not apply a monthly-employee method to every recipient just because the payment is processed in payroll. Employers must calculate, withhold, deposit/report, provide evidence, and retain records under Arts. 19–20. [DJP official PMK 168/2023 text](https://pajak.go.id/id/peraturan/wj1rkowdL2-168-tahun-2023) · [Kemenkeu JDIH summary](https://jdih.kemenkeu.go.id/dok/pmk-168-tahun-2023/summary).

**DTP and special facilities are eligibility-driven.** PMK 105/2025 sets a 2026 PPh 21 borne by Government facility for specified employers/main business classifications and qualifying employees in named sectors; it requires the prescribed cash payment/reporting treatment. It is not a blanket payroll tax exemption. [Official Kemenkeu JDIH text/summary](https://jdih.kemenkeu.go.id/dok/pmk-105-tahun-2025/summary). PMK 6/2026 creates a separate DTP treatment for specified university-graduate apprenticeship participants and qualifying income/periods; it is not a general private-employee facility. [Official Kemenkeu JDIH summary](https://jdih.kemenkeu.go.id/dok/pmk-6-tahun-2026/summary).

**Optional product workflow.** Recipient classification, tax-period reconciliation, treaty documentation, eligibility checks, evidence, and return reporting are statutory-method support. Automated sector/employee eligibility checks and configurable registers are implementation choices; retain the legal rule and evidence per facility rather than hard-coding a universal DTP rate.

## 3. Termination compensation and tax

**Labor entitlement.** UU 27/2026 Art. 232 requires severance and/or service-award pay plus compensation for accrued rights, with the applicable amount depending on termination reason. Art. 234 sets the wage basis: base wage plus fixed allowances; daily wages convert to monthly at 30 times the daily wage; unit-result monthly pay uses the last 12 months’ average; if that amount is below the applicable minimum wage, use the applicable minimum wage. Art. 232(4) identifies accrued rights including unused/unexpired annual leave, repatriation for worker/family, and other rights in the relevant employment instruments. These new provisions control over inconsistent older rules under Art. 310.

**Tax method.** PP 68/2009 Arts. 1–4 treats “uang pesangon” as including termination sums such as service-award pay and rights-replacement compensation and applies final withholding to qualifying lump-sum payment(s); payment(s) within at most two calendar years are treated under that lump-sum regime. Its final rates are 0% through Rp50 million, 5% above Rp50m–Rp100m, 15% above Rp100m–Rp500m, and 25% above Rp500m. Payments from year three onward use ordinary Art. 17 treatment (Art. 6). [Official BPK PP 68/2009 text](https://peraturan.bpk.go.id/Download/36688/PP_No_68_2009.pdf) · [BPK record](https://peraturan.bpk.go.id/Details/4994/pp-no-68-tahun-2009).

**Unresolved classification.** Reconcile a severance worksheet against the new UU 27/2026 entitlement/base and the still-operative tax rule. A distinct PKWT end-of-contract compensation is not expressly named in PP 68/2009’s “uang pesangon” categories; whether it qualifies for that final regime should be confirmed with DJP/tax counsel before encoding. Do not silently treat every termination payment as the same labor or tax category.

## 4. BPJS data exchange

**Direct duties.** UU 24/2011 Art. 15 requires employers to register themselves and workers in the social-security programs they participate in and provide complete/correct employer, worker, and family data, including updates. For JKK/JKM, PP 44/2015 Art. 9 requires employer changes to worker/family data and changes to wages, worker count, address, or program information to be reported to BPJS Ketenagakerjaan within seven working days; check the current text together with its amendments. For JKN, Perpres 117/2026 Art. 26(1)–(3) places a seven-day employer reporting duty on participation-data changes.

Perpres 117/2026 Art. 12 requires BPJS Kesehatan and BPJS Ketenagakerjaan to exchange participation data through an integrated information system for employer-compliance enforcement. That is an inter-agency BPJS exchange rule, not an express payroll-vendor API or file-format mandate. [Official SETNEG Perpres 117/2026 PDF](https://jdih.setneg.go.id/api/hukumproduk/pdf?f=Salinan+Perpres+Nomor+117+Tahun+2026.pdf&fl=P20672&l=uploads#page=10) · [UU 24/2011, BPK](https://peraturan.bpk.go.id/Details/39268/uu-no-24-tahun-2011) · [PP 44/2015, BPK](https://peraturan.bpk.go.id/Details/5612/pp-no-44-tahun-2015).

**Optional product workflow.** CSV/XLS upload, employer-facing portals, import validation, and vendor APIs are implementation options. BPJS Ketenagakerjaan’s SIPP is an official employer reporting service, but its existence does not make a third-party payroll integration legally compulsory. [SIPP](https://sipp.bpjsketenagakerjaan.go.id/) · [SIPP user guide](https://sipp.bpjsketenagakerjaan.go.id/panduan-pengguna).

## 5. THR edge cases and PPh 21 for nonmonthly/former employees

**Labor entitlement and base.** Permenaker 6/2016 Arts. 2–3 requires religious THR for workers with at least one month’s continuous service: one month’s wage at 12+ months, pro rata (months served / 12) below 12 months. “One month’s wage” is wage without allowances or base wage plus fixed allowance (Art. 3(2)). For a daily-work-agreement worker, Art. 3(3)(a) uses the preceding 12-month average at 12+ months; Art. 3(3)(b) uses the monthly average over the service period if under 12 months. Art. 5 requires annual payment no later than seven days before the holiday. Art. 4 preserves a more favorable employer rule/practice. [Official BPK regulation and text](https://peraturan.bpk.go.id/Details/146101/permenaker-no-6-tahun-2016) · [BPK PDF](https://peraturan.bpk.go.id/Download/252116/Kemnaker%20No.%206%20Tahun%202016.pdf).

**Termination edge.** Under Art. 7, a PKWTT employee terminated by the employer within 30 days before the religious holiday retains current-year THR; the rule does not extend that right to a PKWT whose contract expires before the holiday. This labor-law entitlement does not by itself settle the income-tax label of a separate post-termination THR payment.

**Unit-result short service is not fully specified.** PP 36/2021 Art. 19 sets a 12-month unit-result average for statutory calculations, including THR, but does not clearly state a less-than-12-month fallback. Permenaker 6/2016 Art. 3(3)(b) supplies an under-12-month average for a daily-work-agreement worker; it does not plainly say that every unit-result worker is a daily worker. Confirm the work-agreement category and obtain authoritative interpretation before using that fallback for other piece-rate workers.

**Tax treatment is payee- and period-specific.** PMK 168/2023 Art. 5 expressly lists THR as irregular income for permanent employees. It separately covers former employees’ irregular income (production service, tantiem, gratuity, bonus, or other irregular income), but does not expressly name a separately paid post-termination THR. It may fit “other irregular income,” but that is an interpretation point for DJP/tax counsel. For ordinary current employees, use the PMK 168 regular/final-period reconciliation; for nonpermanent employees use the applicable daily/monthly pattern; for former employees, use the former-employee gross-income method unless the payment’s classification is clarified. Do not infer the former-employee method just from a payment date after termination.
