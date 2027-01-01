# 08: Reconciliation by program and reporting month

**What to build:** Give payroll users a company-level monthly report that reconciles confirmed BPJS Ketenagakerjaan payroll activity by program and contribution share, including later adjustments and reversals.

**Blocked by:** 06. Contribution adjustments; 07. Refunds and replacements

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Implement only confirmed gaps in the shared **l10n_id_payroll** feature.

- [ ] A payroll user can select a company and reporting month and print or view the confirmed BPJS Ketenagakerjaan reconciliation summary.
- [ ] The summary separates JHT, JKK, JKM, and JP, and separates employee and employer shares where applicable.
- [ ] The report includes standard contributions, signed adjustments, and refunds/reversals, while retaining each transaction’s original contribution month.
- [ ] JKP eligibility is shown as status only; no JKP payable amount is included.
- [ ] Draft and canceled payroll activity is excluded.
- [ ] A report using a restricted employee scope clearly labels totals as partial; company and employee access rules are respected.
- [ ] The reconciliation remains a manual aid and does not register participants, submit data, import BPJS bills, process BPJS payments, or carry credits forward automatically.
