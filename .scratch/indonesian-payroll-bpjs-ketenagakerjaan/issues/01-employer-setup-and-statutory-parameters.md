# 01: Employer setup and statutory parameters

**What to build:** Review and complete the shared-core employer configuration and effective-dated statutory values needed for BPJS Ketenagakerjaan payroll. Extend **l10n_id_payroll**; do not create a separate Ketenagakerjaan addon. Keep BPJS Kesehatan workflow data and optional accounting integration independent.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Implement only acceptance criteria that are confirmed gaps.

- [ ] A payroll manager can record an effective-dated employer size of micro, small, medium, or large for each company.
- [ ] A payroll manager can record one effective-dated BPJS-assigned JKK workplace-risk class per company, using the five statutory classes.
- [ ] A payroll manager can maintain effective-dated JHT, JKK, JKM, and JP statutory parameters, including both standard and JKP-adjusted JKK rates, JKM rates, JP rates, and JP wage ceiling.
- [ ] The configured standard rates are JHT 2% employee and 3.7% employer; JKK 0.24%, 0.54%, 0.89%, 1.27%, or 1.74%; JKM 0.30%; and JP 1% employee and 2% employer. JKP-adjusted values are recorded as JKK 0.10%, 0.40%, 0.75%, 1.13%, or 1.60% and JKM 0.20%.
- [ ] The 2026 JP ceiling is seeded as Rp10,547,400 from January through February and Rp11,086,300 from March through December, following BPJS letter B/1226/022026. A missing historical parameter set is not silently replaced by current values.
- [ ] Overlapping employer-size, risk-class, or statutory periods and invalid negative or non-finite rates are rejected with a clear message.
- [ ] Changes to shared statutory parameters require a reason and retain who changed them and when.
- [ ] Payroll managers can use the public Odoo configuration workflow to create and review these settings with company access enforced.

References: [PP 44/2015](https://peraturan.bpk.go.id/Details/5612/pp-no-44-tahun-2015), [PP 45/2015](https://peraturan.bpk.go.id/Download/28931/PP%20Nomor%2045%20Tahun%202015.pdf), [PP 46/2015](https://peraturan.bpk.go.id/Download/28934/PP%20Nomor%2046%20Tahun%202015.pdf), [PP 49/2023](https://peraturan.bpk.go.id/Details/266186/pp-no-49-tahun-2023), and [BPJS PU information](https://www.bpjsketenagakerjaan.go.id/penerima-upah.html).
