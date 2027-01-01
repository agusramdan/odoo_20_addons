# 13: Withhold on supported former-employee payments

**What to build:** Let payroll identify a former employee receiving a payment that has an explicit withholding route, process that payment with its applicable method, and show a reviewable result while keeping termination compensation and post-termination THR outside this path.

**Parent:** Implement bounded PPh recipient classification.

**Blocked by:** 07: Classify PPh recipients and block unsupported withholding.

**Status:** ready-for-agent

- [ ] The former-employee status, payment type, and required inputs are explicit.
- [ ] Only payment types with a supported statutory method produce a withholding result.
- [ ] Apply Article 17 to the recipient's combined gross for one Masa Pajak across paying companies and NITKU branches sharing a normalized employer NPWP. Deduct only withholding already confirmed for that recipient, NPWP and period. Exclude earlier periods.
- [ ] Preserve each confirmed payment's own gross, paying company and NITKU in its immutable audit record. Recalculate stale amounts before confirmation.
- [ ] Termination severance/compensation and separate post-termination THR do not enter this route.
- [ ] Missing or ambiguous treatment blocks calculation with a clear reason, and confirmed results retain source inputs for audit.

**Legal basis:** [PMK 168/2023](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf), Pasal 5(1)(h), Pasal 12(8), Pasal 16(6), and Lampiran II.VII. This route covers irregular former-employee income; severance/termination compensation and post-termination THR remain outside this ticket.
