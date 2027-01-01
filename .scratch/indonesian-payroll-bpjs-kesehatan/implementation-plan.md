# Implementation plan: Indonesian payroll and BPJS Kesehatan

The [specification](./spec.md) is split into ten implementation issues. Each issue is reviewable on its own and includes behavioral acceptance checks. Complete the blocked issues first; **ready-for-agent** means the issue is specified, not that its dependencies have already been completed.

The intermediate issues are development increments. The BPJS Kesehatan release is complete only after the lifecycle, reporting, accounting, and cross-addon verification issues have been finished.

| Order | Issue | Depends on |
| --- | --- | --- |
| 01 | [Shared payroll foundation and fixed allowances](./issues/01-foundation-fixed-allowances.md) | None |
| 02 | [Workplace minimum-wage references](./issues/02-workplace-minimum-wages.md) | 01 |
| 03 | [Standard BPJS contributions](./issues/03-standard-bpjs-contributions.md) | 01, 02 |
| 04 | [Additional family contributions](./issues/04-additional-family.md) | 03 |
| 05 | [Historical and mid-month reviews](./issues/05-historical-midmonth-reviews.md) | 03 |
| 06 | [Duplicate and reversal safeguards](./issues/06-duplicate-reversal-safeguards.md) | 04, 05 |
| 07 | [Contribution adjustments](./issues/07-contribution-adjustments.md) | 06 |
| 08 | [Reconciliation summary](./issues/08-reconciliation-summary.md) | 07 |
| 09 | [Optional accounting bridge](./issues/09-optional-accounting-bridge.md) | 07 |
| 10 | [Documentation and release verification](./issues/10-documentation-release-verification.md) | 08, 09 |

Issues 04 and 05 can be developed independently after 03. Issues 08 and 09 can be developed independently after 07; the accounting bridge does not require the summary. Coordinate changes to shared payroll behavior when working in parallel. Issue 10 waits for both reporting and accounting before verifying the complete release.

Use the confirmed Odoo payroll workflow on an isolated test database as the principal testing seam. Each issue includes relevant behavioral checks; issue 10 verifies the complete Kesehatan flow in shared `l10n_id_payroll` with the optional accounting companion absent and present.

BPJS Ketenagakerjaan, PPh 21, and THR are outside this BPJS Kesehatan-specific implementation plan, but their features are already implemented in shared `l10n_id_payroll`. See the [BPJS Ketenagakerjaan](../indonesian-payroll-bpjs-ketenagakerjaan/spec.md), [PPh 21](../indonesian-payroll-pph21/spec.md), and [THR](../Indonesian-payroll-thr/spec.md) specs for their detailed rules. This plan covers only Kesehatan-specific contribution behavior and its optional accounting integration.

## Specification coverage

The numbers below refer to user stories in the [specification](./spec.md). Some stories span more than one issue; issue 10 also verifies the completed release across addons.

| Issue | User stories |
| --- | --- |
| 01 | 1, 2, 7-10, 13-20, 25 |
| 02 | 26-32 |
| 03 | 3, 4, 6, 9, 11-15, 21-25, 33-43, 46-54, 65-72, 74, 76, 77, 83, 88, 89, 122, 123 |
| 04 | 6, 55-63, 73, 75 |
| 05 | 44, 45, 78-83, 88, 89 |
| 06 | 83-87, 90-92, 103, 122, 123 |
| 07 | 64, 93-99, 122, 123 |
| 08 | 98, 100-112 |
| 09 | 5, 113-121 |
| 10 | 124, 125 |
