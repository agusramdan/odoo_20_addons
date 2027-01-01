# 14: Documentation and release verification

**What to build:** Payroll users can install and configure the PPh 21 addon and optional bridges correctly, and the release verifies the complete supported payroll behavior without adding tax-document or filing features.

**Blocked by:**
- 01: Employer NPWP and NITKU profile
- 02: Annual employee tax profile
- 03: Versioned statutory tables
- 04: Salary-rule tax classification
- 05: Permanent monthly TER withholding
- 06: Non-permanent monthly withholding
- 07: Non-permanent daily withholding
- 08: Non-permanent weekly, unit, and job-completion withholding
- 09: Permanent employee final-period reconciliation
- 10: Prior-employer certificate reconciliation
- 11: BPJS Kesehatan PPh bridge
- 12: BPJS Ketenagakerjaan PPh bridge
- 13: PPh refunds and explicit recalculation

**Status:** ready-for-agent

- [x] English user documentation covers installation, employee/employer profiles, tax tables, salary-rule classification, payment methods, final reconciliation, prior certificates, snapshots, and supported limitations.
- [x] Documentation explains optional BPJS bridge installation, semantic result recognition, source-period provenance, and PPh tax-period behavior.
- [x] Examples cover the Rp2,500,000 non-permanent threshold, permanent final reconciliation, and a negative final PPh result.
- [x] Installation and test verification covers the foundation with PPh alone, PPh with each BPJS addon/bridge alone, and PPh with both BPJS addons/bridges.
- [ ] The full PPh-only, each-bridge, and combined test matrix passes; no tax certificates, Coretax submission, export, deposit, or filing feature is included.

## Answer

Added the English setup and release guide, including optional bridge installation, payment-method examples, final reconciliation, snapshots, and scope limits. Static validation passed for 96 Python files, 33 XML files, and all 22 six-column ACL rows. The initial Testcontainers wrapper could not launch because of a bind-path mismatch and denied Docker-socket access. The native-run follow-up, after adding the pinned Payroll addons, is recorded below.

## Runtime follow-up (2026-12-27)

Added root `getdeps.sh`, which reads `test-requirements.txt` and downloads its `payroll` and `payroll_account` PR refs into ignored repository-root directories. At the time of the run, PR #325 resolved to `cba6bcb096fea453cac7629c599137bd7851cf75` and PR #319 resolved to `a2a02286f3fc682071d578203cd090686b1e3325`. A native Odoo 20 / PostgreSQL 16 run then installed all four requested combinations and collected the selected PPh tests. Results: PPh core: 4 failed and 29 errors of 65; BPJS Kesehatan bridge: 0 failed and 0 errors of 6; BPJS Ketenagakerjaan bridge: 0 failed and 3 errors of 7; both bridges: 0 failed and 4 errors of 7. Core logs include the IDR-only guard being hit by test companies, statutory-table access errors, and a required form field. Ketenagakerjaan bridge errors stop at the unclassified test salary rule `PPh BPJS Ketenagakerjaan Net`. Full logs are under `/tmp/pph21-native-1798388704/`. The release matrix remains open; no test pass is claimed.
