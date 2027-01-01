# 10. Documentation and release verification

Status: resolved
Type: task
Blocked by: 08, 09

## Goal

Complete the English user documentation and verify the agreed Kesehatan behavior in the shared addon with the optional accounting companion absent and present.

## Scope

- Document installation and dependencies, company salary structures and net-pay setup, fixed allowances, workplace UMP/UMK references, BPJS participation and authorization, dated rates and floors, monthly reviews, adjustments, refunds, and the summary.
- Explain the optional accounting bridge, the company posting choice, account setup, and the requirement to reverse or cancel original postings before replacement or in-place recalculation.
- Explain that the contract wage is treated as monthly basic wage for BPJS, that hourly/daily employees need a reviewed monthly wage, and that companies configure their own wage and allowance payment/proration rules.
- Record the default rates and ceiling from 1 December 2026, the need to configure earlier periods, the separately configured micro/small employer floor, and the relevant regulatory references and limitations already documented in the specification.
- Document the implemented BPJS participant-period enrollment, additional-family count and authorization, contribution adjustments, and internal refund/reversal records. Keep e-Dabu submission, bank payment, automatic bill import, and cases without a regular payslip outside this release.
- Verify that BPJS results expose stable semantic identification and employee/company/period context consumed by the PPh 21 integration in shared `l10n_id_payroll`.
- Keep BPJS Ketenagakerjaan, PPh 21, and THR calculations outside the Kesehatan-specific scope while documenting that those adjacent features are already implemented in `l10n_id_payroll`; link the [BPJS Ketenagakerjaan](../../indonesian-payroll-bpjs-ketenagakerjaan/spec.md), [PPh 21](../../indonesian-payroll-pph21/spec.md), and [THR](../../Indonesian-payroll-thr/spec.md) specs and avoid describing them as future addons.

## Acceptance checks

- An administrator can follow the English documentation to configure an IDR company, its workplace reference, contract wage and fixed allowances, participation, authorization, salary structure, and optional accounting mode.
- The documented Rp10,000,000 example with two additional family members produces Rp100,000 employee, Rp400,000 employer, Rp200,000 additional-family, and Rp700,000 total due.
- The documentation explains the Rp5,000,010 half-up example and the employer's one-rupiah rounding remainder.
- The shared `l10n_id_payroll` addon without accounting and with `l10n_id_payroll_account` have each been verified using the confirmed Odoo workflow seam.
- Cross-addon verification covers company access, dated values and mid-month reviews, duplicate confirmation and refund safeguards, adjustments, reporting-month reconciliation, and original accounting reversals.
- BPJS Ketenagakerjaan, PPh 21, and THR are described as implemented sibling features with separate scope; the unavailable user-provided reference articles remain identified as unverified.

## Tests

Run the relevant Odoo behavioral tests for the shared core addon with and without the accounting companion, using an isolated test database and synthetic data. Confirm that the tests exercise the public payroll workflow and that the intended tests were actually collected and run.

Reference: [full specification](../spec.md).

## Answer

- Fast-forward merged the three documentation commits in order: `c23b30115d11dea29a507fce33cb20d09b14fdb1`, `08201243d71f843e718f70b5c128af5440898635`, and `5c9b9d4f2e298c92a4e8a23eabc43b1c4eb4d611`.
- Added English setup guides for the Indonesian payroll foundation, BPJS Kesehatan payroll workflow, and optional accounting bridge. The guides cover company and employee setup, salary rules, dated parameters and reviews, adjustments and reconciliation, accounting configuration and reversal requirements, release limits, and adjacent feature boundaries.
- Implementer-reported native verification covered the three configurations: base-only (20 post-tests), BPJS without accounting (58 post-tests), and BPJS with accounting (12 post-tests). Each exited 0 with zero failures or errors; module state was verified in each configuration. Test logs were not retained.
- These three-configuration results are historical evidence from before BPJS Kesehatan, BPJS Ketenagakerjaan, PPh 21, and THR were consolidated in `l10n_id_payroll`. They are not the current technical-addon installation matrix.
- The user-provided BPJS and PPh 21 articles were unavailable for review and are identified as such in the guide. UI labels were checked in XML; they were not checked in a browser.

## Comments

### Review fixes integrated, 2026-12-26

- Fast-forwarded review-fix commits `5058eca342bf1a065287da74cea79ca5f391f6da` and `287b3b15d6f3bf10219550a27ba94956fcad9592` into the integration branch at `287b3b15d6f3bf10219550a27ba94956fcad9592`.
- Corrected hourly and daily percentage allowances to use the confirmed reviewed monthly basic wage. Payroll allowance totals and BPJS eligible wage now share the monthly value; regression assertions cover both frequencies.
- Added accounting coverage for canceling a completed refund and reversing its BPJS refund move. Review cleanup also split model files, normalized XML/data/security conventions, and batched the reviewed ORM lookups.
- Static whitespace checks pass. Initial Testcontainers attempts stopped before startup because Docker could not see either worktree bind source. The user approved the isolated Odoo 20 setup; the final suite results are recorded below.
- The existing guide should state explicitly that percentage allowances for hourly and daily workers use **Reviewed Monthly Basic Wage**. Update it after the agreed Odoo workflow verification is available.

### Isolated Odoo 20 test attempt, 2026-12-26

- Initialized the isolated Odoo 20 database successfully and applied the final monthly-allowance fix to the test mirror before setup.
- The base-suite command exited 255 before test collection. Odoo reported that the local `payroll` dependency was unavailable; the command also logged that port 8069 was already in use by the stack's running Odoo service. No addon test methods ran.
- Stopped the isolated services with the documented `stop` command; the database volume remains intact. Following the `odoo-devenv` error rule, no stack configuration was changed and no second route was attempted.
- At this first attempt, BPJS and accounting suites were unrun. They were run after the OCA dependency mounts and test command were corrected; see final verification below.

### Final Odoo 20 verification, 2026-12-26

- Ran the suites sequentially in isolated synthetic-data databases using the approved Odoo 20 worktree stack. Local OCA `payroll` and `payroll_account` sources were mounted read-only; test CLI runs used a separate internal HTTP port.
- Base-only: 18 tests, exit 0, zero failures and errors.
- BPJS Kesehatan without the accounting bridge: 59 tests, exit 0, zero failures and errors.
- BPJS Kesehatan with the accounting bridge: 13 tests, exit 0, zero failures and errors.
- Odoo 20 loading exposed and fixed two BPJS addon issues: import `SerializationFailure` from `psycopg2.errors`, and define the addon-owned result-kind field with `selection` rather than `selection_add`.
- Accounting tests now add each fixture company to the current test user's allowed-company list and use that company context for payslip, account, and journal operations.
- Updated the foundation and BPJS guides to explain that percentage allowances for hourly or daily workers use **Reviewed Monthly Basic Wage**.
- The isolated stack was stopped with its database volume preserved. Temporary raw logs were removed; `.env.compose` remains private with mode `0600`. XML labels were not browser-verified.
