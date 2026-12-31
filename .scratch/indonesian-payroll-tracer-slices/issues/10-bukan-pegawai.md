# 10: Withhold on Bukan Pegawai service payments

**What to build:** Let payroll record a Bukan Pegawai service payment and process it through its supported statutory withholding route, with the payment basis and resulting withholding visible for review.

**Parent:** Implement bounded PPh recipient classification.

**Blocked by:** 07: Classify PPh recipients and block unsupported withholding.

**Status:** ready-for-agent

- [ ] The recipient is explicitly classified as Bukan Pegawai and the relevant service-payment basis is recorded.
- [ ] The supported statutory method produces a reviewable withholding result tied to the payment.
- [ ] Missing required inputs or unsupported arrangements block calculation with a clear reason.
- [ ] The confirmed result retains its classification and source inputs without changing existing employee tax history.
