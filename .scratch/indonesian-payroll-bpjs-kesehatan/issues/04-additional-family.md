# 04. Additional family contributions

Status: resolved
Type: task
Blocked by: 03

## Goal

Add the employee-paid BPJS Kesehatan contribution for registered additional family members, based on the existing contribution base.

## Scope

- Record an effective additional-family count and confirmation that the employee's written deduction authorization is on file.
- Provide a separate reusable additional-family salary rule. Use the applicable per-person rate and round each person's contribution before multiplying by the count.
- Stop calculation for a positive count without recorded authorization; reject invalid counts. No additional-family charge is due for a zero count.
- Keep the result separately identifiable with employee, employer, and relevant period context. Do not maintain individual family identities or infer eligibility automatically.

## Acceptance checks

- For a Rp10,000,000 contribution base and two additional family members, the additional-family deduction is Rp200,000; the employee's standard share is Rp100,000 and the employer share is Rp400,000.
- At a base of Rp5,000,050, a 1% per-person amount rounds to Rp50,001; two additional family members result in Rp100,002.
- A positive count without recorded written authorization stops calculation. A zero count produces no additional-family deduction.
- An authorized registered parent can be counted as an additional family member even when the employee has no spouse or children using standard coverage.
- Changes to counts and authorization retain the values applicable to the relevant period and respect company access.

## Tests

Exercise the public payslip workflow without accounting. Cover zero, one, and multiple additional members, per-person rounding, authorization, invalid counts, historical changes, and the separate employee deduction.

Reference: [full specification](../spec.md).

## Answer

- Fast-forward merged commit `ddd58c63d0366b49f6e82f20f9216f603b9ac364` into `20.0-bpjs-kesehatan-integration-03d3ncrq`.
- Added effective employee/company/month records for additional-family count and written deduction authorization, with company access controls. Added a separate reusable employee deduction rule that charges zero for a zero count, rejects invalid counts and positive counts without authorization, and rounds the per-person rate before multiplying. The period-based records retain historical values and support registered parents without requiring spouse or child coverage.
- Implementer-reported full native Odoo 20/PostgreSQL 16 integration run: exit 0, 33 tests, zero failures or errors; `payroll`, `l10n_id_payroll`, and `l10n_id_payroll_bpjs_kes` loaded, `payroll_account` absent, and containers/volumes removed. Native logs were removed with the worktree `.runtime` directory, so this report could not be independently re-opened.
- Testcontainers evidence observed 33 tests, zero failures or errors, and cleanup `PASS`; its overall result is `UNKNOWN_ERROR`, with synthetic JUnit and raw logs withheld, so this evidence is not independently verified. Evidence: `/tmp/bpjs_testcontainers_evidence/ticket04/e3470d2a09c4448fa950c61f5b9b73e3`.
