# Withhold PPh 21 on irregular former-employee payments

Accepted. This decision supersedes only the exclusion of all former-employee cases from PPh 21 v1 in [ADR 0015](./0015-connect-thr-to-pph21-through-optional-bridge.md). The optional THR bridge keeps its existing scope.

## Context

A former employee can receive a bonus or similar irregular income after the employment ends. Calculating each branch payment independently can apply the lowest Article 17 bracket twice. Carrying earlier months forward can move a payment into a higher bracket prematurely.

## Decision

Use a separate former-employee payment record. Require a reviewed domestic-resident classification, a matching recipient and ended employment, evidence for the irregular payment and tax identity, and valid employer mappings for the employment and payment dates. Block incomplete or unsupported cases. Severance, termination compensation and post-termination THR remain outside this route. An old employee payslip cannot substitute for the review.

[PMK 168/2023, Pasal 5(1)(h), 12(8), 16(6) and Lampiran II.VII](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf) sets the Article 17 basis at gross irregular income received by the former employee in one Masa Pajak.

Apply [ADR 0013](./0013-group-pph21-history-by-employer-npwp.md) to identify the withholding employer by normalized NPWP. Combine the current gross with confirmed former-employee payments to the same recipient in that period across all branches of that employer. Apply Article 17 and the reviewed tax-ID multiplier, then subtract the withholding already confirmed for that same group. Exclude earlier periods from both totals.

## Consequences

- For a valid tax ID, Rp60 million in April gives Rp3 million of withholding. Another Rp20 million from a second branch in April brings the period tax to Rp6 million, leaving Rp3 million for that branch to withhold. A March payment has no effect.
- Each confirmed payment retains its own gross, paying company, NITKU, employer identity, evidence and result. The calculation uses cross-branch totals without granting access to other branches' payment records.
- Confirmation checks the calculation again. If another payment has changed the result, payroll must recalculate before confirming.
