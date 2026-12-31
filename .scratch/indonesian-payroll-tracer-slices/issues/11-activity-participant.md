# 11: Withhold on activity-participant payments

**What to build:** Let payroll record a payment to a participant in an activity and process it through the participant-specific supported withholding route, with a reviewable result linked to the activity payment.

**Parent:** Implement bounded PPh recipient classification.

**Blocked by:** 07: Classify PPh recipients and block unsupported withholding.

**Status:** ready-for-agent

- [ ] The payee is explicitly classified as an activity participant and the payment context is recorded.
- [ ] The supported participant method produces a visible withholding result for the payment.
- [ ] Missing or ambiguous activity/payment inputs block calculation instead of falling back to an employee or service-provider method.
- [ ] The confirmed result retains its category and source inputs for audit.
