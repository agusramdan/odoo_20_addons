# 12: Withhold on qualifying pension payments and withdrawals

**What to build:** Let payroll distinguish regular pension income paid to a pensioner from a partial pension-benefit withdrawal by a worker who remains employed. Process each payment through its own supported withholding method and show the payment basis and result for review.

**Parent:** Implement bounded PPh recipient classification.

**Blocked by:** 07: Classify PPh recipients and block unsupported withholding.

**Status:** ready-for-agent

- [ ] The two supported subtypes are explicit: regular pension income to a pensioner, and a partial pension-benefit withdrawal by a current employee.
- [ ] Regular pension income follows its applicable recurring-period and final-period treatment; partial withdrawals by a current employee use the separately applicable method and gross basis.
- [ ] For regular pension, nonfinal periods use monthly TER on gross; the final period uses year or partial-year pension income, permitted pension cost (5% capped at Rp200,000 per month or Rp2,400,000 per year for each pension fund/payer), PTKP, and prior withholding.
- [ ] A mandatory zakat or religious contribution reduces the final-period base only when it was paid through the periodic pension payer and the required payment and eligible-recipient evidence is retained; otherwise it is not deducted.
- [ ] A deductible mandatory contribution also has valid payment proof, an authorized recipient with NPWP, does not exceed the religious obligation, and does not create a fiscal loss; otherwise it is not deducted.
- [ ] A payee-level pension tax profile records reviewed PTKP and tax-ID evidence plus payer/provider and pension periods, so a pensioner does not need an employee profile.
- [ ] Required recipient, payment-period, and source evidence are retained for the selected subtype.
- [ ] Unsupported payment types or incomplete evidence block calculation with a clear reason.
- [ ] The confirmed result retains the payment classification and source inputs for audit.

**Legal basis:** [PMK 168/2023](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf), Pasal 5(1)(b) and (g), Pasal 8, Pasal 11(1)-(3), Pasal 12(7), Pasal 15(1)-(3), Pasal 16(5), and Lampiran II.B.I and II.B.VI. Regular pension income follows the pensioner method and final-period true-up; partial withdrawals by a current employee use the gross-benefit basis and separate Article 17 method. For mandatory zakat or religious contributions, see [PMK 114/2025](https://jdih.kemenkeu.go.id/dok/pmk-114-tahun-2025/summary), Pasal 9 and Pasal 12(3)(b), effective 31 December 2025.
