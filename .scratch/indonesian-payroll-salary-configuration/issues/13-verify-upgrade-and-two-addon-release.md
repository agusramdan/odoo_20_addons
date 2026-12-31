# 13: Verify the upgrade path and two-addon release

**What to build:** Employers can install the consolidated Indonesian payroll package or follow the supported upgrade path, with payroll history and posted accounting entries preserved and only the two agreed localized addons offered.

**Blocked by:** 01: Define the supported two-addon migration path; 02: Provide a company-owned monthly salary structure; 03: Apply fixed allowance entitlements to monthly payslips; 04: Configure employee deductions and calculate net pay; 05: Apply the company-selected proration rule; 06: Keep BPJS Kesehatan workflows in the payroll addon; 07: Keep BPJS Ketenagakerjaan workflows in the payroll addon; 08: Keep THR Keagamaan workflows in the payroll addon; 09: Keep PPh 21 workflows in the payroll addon; 10: Keep the manual Coretax export workflow available; 11: Keep PPh 21 bridges with BPJS and THR; 12: Keep Indonesian payroll accounting optional

**Status:** ready-for-agent

- [ ] Verify a fresh installation exposes l10n_id_payroll and l10n_id_payroll_account as the Indonesian localized payroll package.
- [ ] Verify a supported upgrade preserves payroll history, configuration, and posted accounting entries.
- [ ] Verify all migrated BPJS Kesehatan, BPJS Ketenagakerjaan, THR, PPh 21, Coretax, bridge, and accounting workflows remain usable.
- [ ] Verify payroll-only installation does not require accounting.
- [ ] Run the existing localized payroll regression suites and the approved salary-configuration integration workflow on both a clean database and the supported upgrade path.
