# 01: Define the supported two-addon migration path

**What to build:** Existing employers can identify how their current Indonesian payroll installation will move to the two-addon package while retaining payroll history and posted accounting entries.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Inventory current localized addon names, dependencies, released/installable states, and the capabilities each addon owns.
- [x] Map each capability to l10n_id_payroll or l10n_id_payroll_account, including shared employer reporting, cross-program bridges, and accounting.
- [x] Recommend a supported path for unreleased databases and any already released or installed databases, including whether compatibility addons or upgrade scripts are required.
- [x] Record the selected migration contract and align ADR-0010 and ADR-0011 with the two-addon boundary and supported upgrade commitment.
- [x] State how the path preserves payroll history, configuration, and posted accounting records.

## Answer

### Repository evidence

At the audited base, the checkout has 18 localized addon manifests. Seventeen explicitly declare `installable: True`; `l10n_id_payroll` omits the flag, and no manifest declares `installable: False`. A manifest flag is source metadata; it does not show that an addon is installed or published.
Four manifests set `auto_install: True`: `l10n_id_payroll_bpjs_kes_account`, `l10n_id_payroll_pph21_bpjs_kes`, `l10n_id_payroll_pph21_bpjs_ket`, and `l10n_id_payroll_pph21_thr`.

The mapping below is a historical audit snapshot. THR and its PPh 21 integration are now consolidated in `l10n_id_payroll`; `l10n_id_payroll_thr` and `l10n_id_payroll_pph21_thr` are legacy source addon IDs, not current addon identities.

| Current addon | Declared dependencies | Current capability | Target |
| --- | --- | --- | --- |
| `l10n_id_payroll` | `hr`, `payroll` | Shared fixed-allowance entitlements, UMP/UMK references, and company salary configuration | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_kes` | `l10n_id_payroll` | BPJS Kesehatan participation, wage reviews, parameters, calculations, payslip results, adjustments, and refunds | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_kes_account` | `l10n_id_payroll_bpjs_kes`, `payroll_account` | Optional BPJS Kesehatan accounting mappings, posting, and reversal traceability | `l10n_id_payroll_account` |
| `l10n_id_payroll_bpjs_kes_group_report` | `l10n_id_payroll_statutory_reporting`, `l10n_id_payroll_bpjs_kes` | Cross-company BPJS Kesehatan reports | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_kes_operations` | `l10n_id_payroll_bpjs_kes` | Manual BPJS Kesehatan employer and participant operation records | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_kes_reconciliation` | `l10n_id_payroll_bpjs_kes` | BPJS Kesehatan bill reconciliation and manual payment evidence | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_ket` | `l10n_id_payroll` | BPJS Ketenagakerjaan participation, parameters, wage reviews, calculations, adjustments, refunds, and reconciliation workflow | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_ket_group_report` | `l10n_id_payroll_statutory_reporting`, `l10n_id_payroll_bpjs_ket` | Cross-company BPJS Ketenagakerjaan reports | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_ket_operations` | `l10n_id_payroll_bpjs_ket` | Manual BPJS Ketenagakerjaan employer and participant operation records | `l10n_id_payroll` |
| `l10n_id_payroll_bpjs_ket_reconciliation` | `l10n_id_payroll_bpjs_ket` | BPJS Ketenagakerjaan bill reconciliation and manual payment evidence | `l10n_id_payroll` |
| `l10n_id_payroll_pph21` | `l10n_id_payroll` | PPh 21 profiles, statutory tables, salary-rule classification, calculation snapshots, and tax-period reconciliation | `l10n_id_payroll` |
| `l10n_id_payroll_pph21_bpjs_kes` | `l10n_id_payroll_pph21`, `l10n_id_payroll_bpjs_kes` | PPh 21 classification and mapping for BPJS Kesehatan results | `l10n_id_payroll` |
| `l10n_id_payroll_pph21_bpjs_ket` | `l10n_id_payroll_pph21`, `l10n_id_payroll_bpjs_ket` | PPh 21 mapping for BPJS Ketenagakerjaan results | `l10n_id_payroll` |
| `l10n_id_payroll_pph21_coretax` | `l10n_id_payroll_pph21` | Manual Coretax BP21, BPA1, and BPMP export workflows and history | `l10n_id_payroll` |
| `l10n_id_payroll_pph21_thr` | `l10n_id_payroll_thr`, `l10n_id_payroll_pph21` | Optional THR-to-PPh 21 integration | `l10n_id_payroll` |
| `l10n_id_payroll_statutory_reporting` | `l10n_id_payroll`, `mail` | Shared statutory employer, company, branch, and reporting-scope records | `l10n_id_payroll` |
| `l10n_id_payroll_thr` | `l10n_id_payroll` | THR Keagamaan events, assignments, wage reviews, calculations, corrections, and snapshots | `l10n_id_payroll` |
| `l10n_id_payroll_thr_group_report` | `l10n_id_payroll_statutory_reporting`, `l10n_id_payroll_thr` | Cross-company THR reports | `l10n_id_payroll` |

The target `l10n_id_payroll_account` does not exist yet. It should depend on `l10n_id_payroll` and `payroll_account`; it will receive the existing localized accounting integration. The core addon will own every non-accounting capability above, including shared employer reporting and all cross-program bridges. Keeping bridge code in core does not mean every business workflow is enabled for every company. The two-addon package boundary concerns technical modules; company setup remains selective.

Local refs show no release tags and no remote-tracking ref for `20.0-indonesian-payroll-config-integration`; that branch is present locally. The tracked tree has no addon migration/upgrade scripts. Repository docs include development release scopes and explicitly call the PPh 21 and THR addons unreleased, but they do not establish publication or installation state for the whole package. There is no customer database inventory, package-registry record, or deployment record in this checkout. Therefore external release state and actual installed module sets cannot be determined from repository evidence. The existing manifest version fields and README wording are not proof of publication.

### Supported path

1. **New databases and disposable development databases:** install the consolidated `l10n_id_payroll`, and install `l10n_id_payroll_account` only where payroll accounting is wanted. A development database may be recreated only when it has no payroll history, company configuration, or accounting records that must be retained.
2. **Any installed database whose data must be retained:** support it through a versioned, tested in-place upgrade migration before removing its legacy addon identities from supported upgrade artifacts. This applies whether or not that database was publicly released. Do not uninstall the old addons and then install the consolidated modules as a substitute for migration.
3. **Compatibility addons:** do not make permanent compatibility addons part of the two-addon package. A short-lived transition addon is permissible only if the chosen Odoo/OCA upgrade mechanism requires it to carry old identities through an upgrade. The repository does not establish that tooling requirement, so ticket 13 must validate the mechanism.

The migration must keep existing model/table identities and payroll records addressable, retain contract and company salary configuration, preserve statutory snapshots, reports, operations, reconciliation history, and migrate module-owned XML/data identifiers without losing their references. For accounting databases, keep posted `account.move` records, their lines and links to payroll intact; do not delete or recreate posted entries as part of consolidation, and avoid duplicate postings during upgrade. Existing reversal and traceability behavior remains owned by the accounting addon.

**Contract and gate:** the target steady state is exactly `l10n_id_payroll` plus optional `l10n_id_payroll_account`. Fresh databases use that package. Installed databases with data to preserve receive an upgrade migration; the update framework and scripts must be proven against a representative preserved-data database. Until ticket 13 verifies external release/install state and the migration path, keep current addon names available to supported installations and do not remove or rename them in a way that makes legacy databases uninstallable. This contract does not claim that a public release or customer installation exists.

No behavioral tests were run because this is a repository-evidence and architecture ticket, not a code implementation. The checks were the complete localized-manifest inventory, dependency and installability inspection, local refs/tags inspection, migration-artifact search, and relevant ADR/spec/documentation review.


## Scope update

On 2026-12-31 the user confirmed that no database or release using the former addon identities needs preservation and authorized removing those identities for a new-install-only release. This supersedes the migration recommendation above for this release; it does not claim any preserved-data upgrade path.
