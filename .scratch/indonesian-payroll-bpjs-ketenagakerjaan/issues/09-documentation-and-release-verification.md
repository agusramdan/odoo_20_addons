# 09: Documentation and release verification

**What to build:** Complete the English user guide and domain documentation for BPJS Ketenagakerjaan payroll, then verify the existing shared-core feature through the agreed public payroll workflow.

**Blocked by:** 01. Employer setup and statutory parameters; 02. Employee enrollment and wage review; 03. Standard program contributions; 04. JKP eligibility and adjusted rates; 05. Mid-month reviews and historical snapshots; 06. Contribution adjustments; 07. Refunds and replacements; 08. Reconciliation by program and reporting month

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Document and verify the current two-addon package; do not describe or install a separate Ketenagakerjaan addon.

- [ ] The English guide covers installation, company and employee setup, effective-dated statutory values, monthly wage review, salary-rule configuration, JKP eligibility, contribution examples, mid-month reviews, adjustments, refunds, reconciliation, and the two effective-dated 2026 JP ceilings with their BPJS source.
- [ ] Documentation states BPJS Ketenagakerjaan is a feature of **l10n_id_payroll** and works without the optional **l10n_id_payroll_account** addon; no BPJS Kesehatan setup or participation data is required. External registration/submission and bank payment are not provided.
- [ ] The glossary defines BPJS Ketenagakerjaan program participation, contribution and reporting months, JKK risk class, JKP eligibility, and the reviewed contribution wage without redefining unrelated Kesehatan terms incorrectly.
- [ ] The design record explains why Ketenagakerjaan stores its own same-employer JKN PPU and JKP evidence even though BPJS Kesehatan is also part of **l10n_id_payroll**.
- [ ] Regulatory documentation uses government regulations as authority for rates and eligibility; the user-provided blog is supplemental and is not presented as verified if it remains inaccessible.
- [ ] The public Odoo 20 payroll workflow is tested with synthetic data in an isolated database for setup, payslips, eligibility, reviews, adjustments, refunds, reports, access, and concurrency.
- [ ] Installation succeeds with **l10n_id_payroll** without optional payroll accounting; public workflow tests require neither BPJS Kesehatan setup nor BPJS Kesehatan participation data and verify that the intended Odoo tests were collected and run.

References: [PP 44/2015](https://peraturan.bpk.go.id/Details/5612/pp-no-44-tahun-2015), [PP 45/2015](https://peraturan.bpk.go.id/Download/28931/PP%20Nomor%2045%20Tahun%202015.pdf), [PP 46/2015](https://peraturan.bpk.go.id/Download/28934/PP%20Nomor%2046%20Tahun%202015.pdf), [PP 49/2023](https://peraturan.bpk.go.id/Details/266186/pp-no-49-tahun-2023), [PP 6/2025](https://peraturan.bpk.go.id/Details/314623/pp-no-6-tahun-2025), and the user-provided [BPJS payroll article](https://blog.agusramdan.web.id/artikel/2026-12-13-bpjs-odoo-indonesia.html).
