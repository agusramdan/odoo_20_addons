# 05. Historical and mid-month reviews

Status: resolved
Type: task
Blocked by: 03

## Goal

Resolve changes to an employee's wage or workplace and to contribution parameters within a contribution month without silently selecting an arbitrary version or rate.

## Scope

- Inspect all relevant contract versions for the contribution month independently of the generic payslip's selected version.
- Require HR to confirm the applicable full monthly eligible wage and workplace floor when the wage or workplace changes during the month. Permit selections from different relevant versions and record the reason.
- Require a Payroll Manager to confirm the applicable monthly values and reason when a rate, ceiling, or workplace floor changes during the month.
- Use effective-dated data for historical recalculation. Preserve finalized results until explicit reopening and recalculation, and retain the selected review context.
- Keep the regular BPJS calculation to one set of shares even if the generic payroll engine selects or evaluates multiple versions.

## Acceptance checks

- A wage change on the 15th stops calculation until the applicable monthly wage is confirmed; the recorded choice is then used.
- HR can select a wage from one relevant version and a workplace floor from another with a reason.
- A mid-month rate, ceiling, or floor change requires a Payroll Manager's recorded selection before calculation.
- Updating current wage or parameter settings does not silently rewrite a finalized historical payslip.
- A past month can be explicitly recalculated using the values and review decisions applicable to that month.
- Evaluating multiple contract versions does not create multiple regular BPJS calculations.

## Tests

Use calendar-month Odoo payslips with multiple contract versions and dated parameters. Verify required reviews, role boundaries, independent wage/workplace selection, recorded reasons, historical behavior, and one resulting set of shares.

Accounting-specific safeguards for reopening an accounted payslip are delivered by [issue 09](09-optional-accounting-bridge.md).

Reference: [full specification](../spec.md).

## Comments

- Merged by fast-forward into `20.0-bpjs-kesehatan-integration-03d3ncrq` at `646e37a9ceb535cda9dff089d5ccaa10520bf3eb` (parent `39460f0116b701c1957525d1678f684dfc1670c7`). The change is limited to nine files in `l10n_id_payroll_bpjs_kes`.
- The addon now records immutable HR month reviews that independently select the wage-source and workplace-floor contract versions, and Payroll Manager parameter reviews for rates, ceilings, and floors. It checks all contract versions overlapping the contribution month, blocks calculation when review is required, and snapshots the selected context and amounts so finalized calculations remain stable until a draft recalculation. The standard contribution path still creates one set of shares when multiple versions are evaluated.
- Native Odoo test run: exit status 0; 22 tests, 0 failures, 0 errors; cleanup passed.
- Testcontainers run: observed 22 tests, 0 failures, 0 errors; cleanup passed. The overall runner result was `UNKNOWN_ERROR` / `NOT_VERIFIED`, so this attempt is inconclusive and is not recorded as a verified pass.
- Accounting-specific reopening safeguards remain tracked in issue 09. The implementation commit currently carries the provisional `Local Automation <local-automation@localhost>` author and committer identity.
