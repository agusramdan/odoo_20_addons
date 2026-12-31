# 13: Verify the two-addon new-install release

**What to build:** Employers can install the consolidated Indonesian payroll package on a new database, with only the two agreed localized addon names offered.

**Blocked by:** None

**Status:** resolved

- [x] Verify `l10n_id_payroll` installs without accounting and `l10n_id_payroll_account` installs with the core addon and OCA `payroll_account` on clean databases.
- [x] Verify only the two agreed localized addon names are present in addon directories and package metadata after legacy removal.
- [x] Record that upgrade and data preservation from former addon identities are outside this release by explicit user decision.
- [x] Carry the BPJS Kesehatan, BPJS Ketenagakerjaan, THR, PPh 21, Coretax, bridge, and accounting workflows in the two consolidated addons.
- [x] Verify payroll-only installation does not require accounting.
- [x] Run the consolidated core and accounting regression suites after legacy removal.
- [x] Record that regression against a preserved legacy database is not required for this new-install-only release.

## Answer

### Release scope

The user confirmed on 2026-12-31 that no database or release using the former localized addon identities needs preservation. This release supports new databases only. The 17 former localized addon directories and their metapackage dependencies were removed. The old PPh post-init hook was removed because it recreated old module/XMLID identities for upgrade compatibility. The release does not provide or claim an in-place migration path.

The repository root contains only the two localized addon directories. The metapackage declares only `l10n_id_payroll` and `l10n_id_payroll_account`. Core PPh test references resolve to the current addon XMLID namespace. The core addon is version `20.0.4.0.0`, the accounting addon is `20.0.2.0.0`, and the metapackage is `20.0.20261231.0`.

### Verification

The official Testcontainers runner did not produce a test verdict. One run stopped during provisioning with `NETWORK_SETUP_FAILED`; a rootless/Ryuk-disabled attempt proceeded further but stopped at `IMAGE_BUILD_FAILED`. Both reported cleanup `PASS`, and neither started Odoo tests. The Odoo Testcontainers skill's documented Docker CLI fallback ran both fresh-database suites:

- Core: Odoo reported `0 failed, 0 error(s) of 353 tests`. Module statistics reported 429 `l10n_id_payroll` tests and 6 `web` tests; that count disagrees with the aggregate.
- Accounting: Odoo reported `0 failed, 0 error(s) of 14 tests`. Module statistics reported 14 `l10n_id_payroll_account` tests and 6 `web` tests; Odoo's aggregate line does not include those web tests in its total.
- The fallback removed its Odoo/PostgreSQL containers and internal networks. No preserved-database upgrade was run because the user excluded former installations from this release.

The Docker CLI fallback is documented by the Odoo Testcontainers skill but is not a Testcontainers verdict. No independent test observer was available.

## Comments

- 2026-12-31: The user confirmed that no database or release using the former localized addon identities needs preservation and authorized removing them. This supersedes the original ticket 01 migration recommendation for this release; any future data-retention request needs a separate migration project.
- Earlier T12 clean-install evidence: the core-only install passed 4 tests; the accounting-addon suite passed 14 addon tests plus 6 web tests, all with no failures or errors.
- Earlier T11 focused bridge tests passed 3 tests. Its full run reported no failures or errors, but module counts (429 core plus 6 web) conflict with aggregate summary (353 post-tests); the same discrepancy remains visible in the T13 core run.
- T13 completed the two-addon package audit and fresh-database regression runs through the skill's documented fallback. All source and tracker changes are local; nothing was pushed.
