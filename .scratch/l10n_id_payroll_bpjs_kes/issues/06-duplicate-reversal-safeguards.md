# 06. Duplicate and reversal safeguards

Status: resolved
Type: task
Blocked by: 04, 05

## Goal

Keep at most one active regular BPJS contribution for an employee, employer, and contribution month across confirmation, refund, cancellation, replacement, and concurrent processing.

## Scope

- Allow multiple draft payslips, but enforce the one-active-regular-contribution invariant on confirmation and every other state change that can activate a contribution.
- Enforce the invariant under concurrent confirmations without relying on a non-atomic check.
- Reverse the original employee, employer, and additional-family payroll amounts using their original values. Prevent a second full reversal.
- Allow a replacement only after the original is fully reversed or canceled. Prevent undoing a refund or cancellation when it would reactivate an original alongside an active replacement.
- Preserve stable BPJS result identification and employee, employer/company, and contribution-month context for standard results and reversals.

## Acceptance checks

- Two drafts for the same employee, employer, and month can exist, but at most one regular contribution becomes active.
- Two concurrent confirmations cannot both create an active regular contribution.
- A refund uses the original shares after wage or statutory settings change, including the original additional-family amount.
- A second full refund is blocked. A replacement becomes possible after the original is fully reversed or canceled.
- Undoing a refund or cancellation is blocked when it would leave an original and replacement active together.
- Contributions for different employees, employers, or months are not incorrectly treated as duplicates.

## Tests

Exercise confirmation, refund, cancellation, and replacement through the Odoo workflow. Use independent transactions in an isolated test database for the concurrency case, and verify historical amounts and company isolation.

Original journal-account preservation is delivered by [issue 09](09-optional-accounting-bridge.md).

Reference: [full specification](../spec.md).

## Answer

- Fast-forward merged commit `ff2e3a0245d9f85b8534a2673a9e29118452d077` into `20.0-bpjs-kesehatan-integration-03d3ncrq`.
- Added a database-unique active claim per employee, company, and contribution month, so simultaneous confirmations cannot both become active. Payslip state changes claim or release that slot; refund claims bind a single full reversal to the original. The guards block duplicate refunds, invalid direct BPJS reversals, and reactivating a canceled or refunded original alongside a replacement while retaining the original payroll reversal amounts and context.
- Coverage includes duplicate draft confirmations, different employee/company/month scopes, refund and replacement amounts, cancel/reopen protection, and independent-transaction concurrent confirmation.
- Native Odoo run: `/tmp/bpjs06_safeguards_native8.log` records 38 post-tests, with addon stats of 44 BPJS tests and 6 web tests, zero failures or errors, and `ODOO_PROCESS_EXIT=0`. `payroll`, `l10n_id_payroll`, and `l10n_id_payroll_bpjs_kes` loaded; `payroll_account` was absent.
- The ticket 06 Testcontainers run did not reach test execution: Docker exited 125 while provisioning because it could not bind-mount the checkout path. No resources were created and no test counts are available for that attempt.
