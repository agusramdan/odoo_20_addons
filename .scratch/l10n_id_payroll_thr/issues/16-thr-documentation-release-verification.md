# 16: THR documentation and release verification

**What to build:** Payroll teams can configure and operate the supported THR workflow, and maintainers can verify the Community install matrix, current legal gates, target Odoo build, and complete integration behavior before release.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence
- 02: Holiday occurrences and worker assignment
- 03: Monthly wage basis and more generous policy
- 04: PKWTT and PKWT eligibility and pro-rata service
- 05: Daily-paid worker wage basis
- 06: Part-time hourly worker wage basis
- 07: Unit-result wage history and short-history gate
- 08: Continued-service transfer evidence
- 09: Full THR payment, deadline, and status
- 10: THR snapshot corrections and replacement
- 11: THR event reconciliation
- 12: THR PPh 21 bridge for permanent employees
- 13: THR in permanent employee final PPh reconciliation
- 14: THR PPh 21 bridge for monthly-paid non-permanent employees
- 15: Block unsupported non-monthly and former-employee THR tax cases

**Status:** ready-for-agent

- [ ] User documentation covers base and optional bridge installation, event and assignment review, wage basis, eligibility, transfer evidence, payslip confirmation, payment-date entry, reconciliation, and correction.
- [ ] The documented install matrix verifies the foundation with THR alone, foundation with PPh 21 alone, and the Community THR + PPh 21 bridge combination; no BPJS or accounting addon is required.
- [ ] Tests are collected and run for the intended THR and bridge modules in the supported Odoo/PostgreSQL environment; a command that selected no THR tests is not reported as verification.
- [ ] The exact target Odoo 20 build and installed Indonesian addons are inspected for an existing THR capability before release to avoid duplicating built-in behavior.
- [ ] The applicable implementing regulation and annual Kemnaker circular are checked for each supported holiday year; 2026 guidance is not treated as evergreen.
- [ ] Unit-result averaging below 12 months and late-fine calculation remain blocked unless the applicable current rule or documented legal interpretation validates them.
- [ ] No Enterprise dependency, migration, tax filing, bukti potong, Coretax, bank payment, or accounting posting is introduced.
