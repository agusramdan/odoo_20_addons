# Treaty inputs for standalone PPh 26 payments

Status: ready-for-human

Parent spec: [Indonesian payroll ready slices](../indonesian-payroll-ready-slices/spec.md)

## Problem

The stable-compatible PPh 26 implementation calculates the 20% domestic-law rate for standalone recipient-payment workflows. Those workflows do not have structured treaty inputs, so an applicable treaty rate cannot be reviewed or retained with the result.

## Solution

On Odoo's development branch, add structured, reviewed treaty treatment to supported standalone non-resident recipient classifications. Use the 20% domestic-law rate by default. Apply a treaty rate only when its evidence is complete, reviewed, and valid for the payment date. Preserve the inputs in the confirmed result snapshot.

## Scope

- Standalone PPh 26 routes for irregular commissioners or supervisors, Bukan Pegawai, activity participants, periodic pension recipients, current employees making partial pension-benefit withdrawals, and former employees.
- Reuse the existing employee PPh 26 treaty validation and snapshot vocabulary where appropriate.
- Store treaty residence country, treaty article, rate, document type/reference, valid-from/valid-to dates, and reviewed state on the recipient classification or another established source record. Keep treaty data separate from residency evidence, recipient category, and payment pattern.
- On calculation, require a treaty rate from 0% through 20%, nonempty article and evidence reference, supported evidence type, reviewer authorization, and validity on the payment date. If treaty treatment is selected and evidence is incomplete or expired, block calculation with a clear reason. The domestic-law 20% option remains available without treaty evidence.
- Copy the selected treatment, residence country, rate, article, document reference/type, validity dates, and reviewed state into the immutable confirmed snapshot using existing snapshot fields where available.
- Preserve company/employer context and the no-cross-status-credit reconciliation boundary.
- Add schema only on Odoo's development branch and provide upgrade-safe module data initialization. Do not forward-port stored treaty fields into released 20.0.

## Acceptance criteria

- Each in-scope standalone route can select the domestic 20% rate or a reviewed treaty rate.
- Incomplete, expired, or unreviewed treaty data blocks only treaty treatment; it never falls back silently to a different rate.
- Confirmed results retain the treatment, treaty residence country, rate, treaty article, evidence reference/type, validity interval, and review state used.
- Domestic PPh 21 routes, the existing monthly non-resident employee route, and the 20.0 stable branch behavior remain unchanged.
- Public workflow tests cover valid treaty treatment, invalid and expired evidence, the domestic-law default, immutable snapshots, and each route family.

## Out of scope

- Determining treaty eligibility or rates for individual treaty jurisdictions without an official, reviewed legal rule.
- Changing resident PPh 21 methods, residency inference, accounting integration, or employer-side cross-status reconciliation.
- Adding these stored fields to Odoo 20.0 stable.

## Target

Target branch name: `indonesian-payroll-pph26-standalone-treaty`. Its base Odoo release still needs to be identified. The local Odoo checkout currently contains only 20.0, so code work must wait until the target branch exists on a compatible development base.
