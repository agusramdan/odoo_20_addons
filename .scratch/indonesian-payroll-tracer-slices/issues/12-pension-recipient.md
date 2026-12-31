# 12: Withhold on qualifying pension payments and withdrawals

**What to build:** Let payroll distinguish regular pension income paid to a pensioner from a partial pension-benefit withdrawal by a worker who remains employed. Process each payment through its own supported withholding method and show the payment basis and result for review.

**Parent:** Implement bounded PPh recipient classification.

**Blocked by:** 07: Classify PPh recipients and block unsupported withholding.

**Status:** ready-for-agent

- [ ] The two supported subtypes are explicit: regular pension income to a pensioner, and a partial pension-benefit withdrawal by a current employee.
- [ ] Regular pension income follows its applicable recurring-period and final-period treatment; partial withdrawals by a current employee use the separately applicable method and gross basis.
- [ ] Required recipient, payment-period, and source evidence are retained for the selected subtype.
- [ ] Unsupported payment types or incomplete evidence block calculation with a clear reason.
- [ ] The confirmed result retains the payment classification and source inputs for audit.

**Legal basis:** [PMK 168/2023](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf), Pasal 5(1)(b) and (g), Pasal 12(7), Pasal 15(1)-(3), Pasal 16(5), and Lampiran II.B.I and II.B.VI. Regular pension income follows the pensioner method and final-period true-up; partial withdrawals by a current employee use the gross-benefit basis and separate Article 17 method.
