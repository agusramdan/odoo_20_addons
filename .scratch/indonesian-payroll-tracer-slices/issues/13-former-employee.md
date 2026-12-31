# 13: Withhold on supported former-employee payments

**What to build:** Let payroll identify a former employee receiving a payment that has an explicit withholding route, process that payment with its applicable method, and show a reviewable result while keeping termination compensation and post-termination THR outside this path.

**Parent:** Implement bounded PPh recipient classification.

**Blocked by:** 07: Classify PPh recipients and block unsupported withholding.

**Status:** ready-for-agent

- [ ] The former-employee status, payment type, and required inputs are explicit.
- [ ] Only payment types with a supported statutory method produce a withholding result.
- [ ] Termination severance/compensation and separate post-termination THR do not enter this route.
- [ ] Missing or ambiguous treatment blocks calculation with a clear reason, and confirmed results retain source inputs for audit.
