# 13: Verify the upgrade path and two-addon release

**What to build:** Employers can install the consolidated Indonesian payroll package or follow the supported upgrade path, with payroll history and posted accounting entries preserved and only the two agreed localized addons offered.

**Blocked by:** Implementation tickets 04, 05, 07, 08, 10, 11, and 12 are resolved. The preserved-data upgrade and release inventory still need evidence from a supported installation.

**Status:** needs-info

- [x] Verify l10n_id_payroll installs without accounting and l10n_id_payroll_account installs with l10n_id_payroll and OCA payroll_account on a clean database.
- [ ] Verify only the two agreed localized addon names are offered in the release package after the legacy migration gate is proven.
- [ ] Verify a supported upgrade preserves payroll history, configuration, and posted accounting entries.
- [x] Verify the consolidated BPJS Kesehatan, BPJS Ketenagakerjaan, THR, PPh 21, Coretax, bridge, and accounting workflows through their clean-database regression suites.
- [x] Verify payroll-only installation does not require accounting.
- [x] Run the localized payroll regression suites and approved salary-configuration integration workflow on clean databases.
- [ ] Run the localized payroll regression suites against a supported preserved-data upgrade.

## Comments

- 2026-12-31: T05, T11, and T12 are integrated. T12's clean-database evidence
  reports 4 base-only tests, then 14 accounting-addon tests plus 6 web tests,
  all without failures or errors. T11's focused bridge suite reports 3 tests
  with no failures or errors. Its full run reports no failures or errors, but
  Odoo's module counts (429 core plus 6 web) conflict with its aggregate
  summary (353 post-tests); keep that count discrepancy visible.
- A new Testcontainers clean-install attempt for the accounting addon stopped
  during provisioning with `NETWORK_SETUP_FAILED`; Odoo did not start and no
  addon tests ran. Cleanup reported `PASS`. A direct internal Docker network
  probe succeeded. A retry with a temporary Ryuk-disabled config was rejected
  as `INVALID_CONFIGURATION` before provisioning. The prior T12 clean-install
  evidence remains the successful package evidence.
- The tracked checkout contains installable legacy localized addon
  directories and has no `migrations/` or `upgrades/` scripts. No customer
  database inventory, released-package record, or preserved-data backup is
  available here, so the supported migration and release-state criteria
  cannot be verified from this checkout. Odoo documents that migration scripts
  run during module updates from a versioned `upgrades/` or `migrations/`
  directory ([upgrade scripts](https://www.odoo.com/documentation/20.0/developer/reference/upgrades/upgrade_scripts.html));
  upgrade utilities document database module rename/merge operations
  ([upgrade utilities](https://www.odoo.com/documentation/20.0/developer/reference/upgrades/upgrade_utils.html)).
- To resume the remaining checks, provide an authorized sanitized staging
  database or representative pre-consolidation backup, the installed legacy
  module list and versions, the supported Odoo/OCA upgrade tooling, and the
  accounting records whose preservation must be asserted. If no released or
  installed database is in scope, confirm that the release gate can be limited
  to the two clean-install paths and that legacy identities must remain
  available for any future installed databases.
