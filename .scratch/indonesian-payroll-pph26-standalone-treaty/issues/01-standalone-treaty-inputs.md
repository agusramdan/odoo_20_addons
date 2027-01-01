# Add reviewed treaty inputs to standalone PPh 26 routes

Status: ready-for-human

Spec: [Treaty inputs for standalone PPh 26 payments](../spec.md)

Parent: [PPh recipient classification](../../indonesian-payroll-ready-slices/issues/06-pph-recipient-classification.md)

## Scope

Add classification-level treaty treatment inputs for standalone non-resident PPh 26 recipient routes: irregular commissioners/supervisors, Bukan Pegawai, activity participants, periodic pension recipients, current employees making partial pension-benefit withdrawals, and former employees. Keep the existing 20% domestic-law path available. Use the existing employee treaty-validation and PPh 26 snapshot fields as the design baseline; add stored fields only where the current standalone source records lack them. Target Odoo `master` and preserve the current 20.0 stable branch unchanged.

Treaty residence country must be captured separately from the evidence reference, recipient category, and payment pattern. A selected treaty rate requires a valid article, supported document type and reference, a 0%-20% rate, validity covering the payment date, and review by a PPh 21 officer. Snapshot the country and all selected inputs when the result is confirmed. Missing or expired treaty evidence blocks the selected treaty treatment with a clear reason; it does not silently change a treaty selection to 20%.

## Acceptance criteria

- Each in-scope standalone workflow exposes domestic-law 20% treatment and reviewed treaty treatment.
- A complete valid treaty record calculates at its configured rate and appears in the immutable result snapshot.
- Missing, invalid, expired, or unreviewed treaty inputs block calculation before a valid withholding amount is shown.
- Confirmed payment snapshots retain the treaty residence country and remain unchanged when classification treaty data is later edited.
- Domestic PPh 21 routes and the existing monthly non-resident employee PPh 26 route keep their current behavior.
- Public workflow tests cover valid, invalid, expired, and default 20% cases across the standalone route families.

## Test seam

Use the existing public recipient-payment workflows and confirmation actions. Assert visible withholding, blocked states, access, and immutable treaty snapshots; do not test private helper calls.

## Comments

- The user selected branch name `indonesian-payroll-pph26-standalone-treaty`. That ref is not present locally or on the configured origin. The available local Odoo core checkout is Odoo 20.0 `FINAL`, so the target branch's Odoo release base must be confirmed before adding stored fields.
- Stable implementation remains in `.scratch/indonesian-payroll-ready-slices/issues/06-pph-recipient-classification.md`. Code work waits for the named branch on a development Odoo base.
