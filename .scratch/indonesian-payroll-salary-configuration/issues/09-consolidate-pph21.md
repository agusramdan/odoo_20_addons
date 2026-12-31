# 09: Keep PPh 21 workflows in the payroll addon

**What to build:** Payroll users can continue to calculate, review, and report PPh 21 after the tax capability moves into l10n_id_payroll.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Keep PPh 21 employer and employee tax profiles, statutory parameters, salary-rule classification, and withholding behavior available from l10n_id_payroll.
- [x] Preserve monthly aggregation and final tax-period reconciliation behavior.
- [x] Preserve the existing supported employee payment-period workflows and their payroll results.
- [x] Keep the existing PPh model and table identities and leave the legacy addon installable under the ticket 01 migration contract; ticket 13 owns preserved-database upgrade verification.
- [x] Verify representative PPh 21 computation and payslip review through the public payroll workflow.

## Answer

PPh 21 profiles, statutory data, salary-rule classification, supported withholding workflows, snapshots, and final-period reconciliation now live in `l10n_id_payroll`. Existing PPh model names remain in place, and `l10n_id_payroll_pph21` remains installable as a transition identity. A public `Form`-based payslip workflow test covers tax computation and snapshot creation.

On integration commit `b7b3477`, the supplied verification reports 228 consolidated core tests and 6 web tests with zero failures or errors, plus a successful install of the legacy PPh addon shim. The representative preserved-data upgrade and external release/install state are not established here; ticket 13 retains those checks.


## Scope update

T13 removes the former PPh addon identity and its post-init compatibility hook under the user-approved new-install-only release scope. The earlier passing legacy-shim installation is historical evidence and is not a supported migration path in this release.
