# 11: Withhold on activity-participant payments

**What to build:** Let payroll record a payment to a participant in an activity and process it through the participant-specific supported withholding route, with a reviewable result linked to the activity payment.

**Parent:** Implement bounded PPh recipient classification.

**Blocked by:** 07: Classify PPh recipients and block unsupported withholding.

**Status:** ready-for-agent

- [ ] The payee is explicitly classified as an activity participant and the payment context is recorded.
- [ ] The supported participant method produces a visible withholding result for the payment.
- [ ] Missing or ambiguous activity/payment inputs block calculation instead of falling back to an employee or service-provider method.
- [ ] The confirmed result retains its category and source inputs for audit.
- [ ] If the participant is also a permanent employee of the same payer, the award is included in that period's employee PPh 21 route; a standalone participant calculation blocks until the payment can be combined.

**Legal basis:** [PMK 168/2023](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf), Pasal 5(1)(f), Pasal 12(6), Pasal 16(4), and Lampiran II.V, including point 2 for a participant who is also a permanent employee of the payer.
