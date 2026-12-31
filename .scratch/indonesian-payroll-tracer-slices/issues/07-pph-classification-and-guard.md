# 07: Classify PPh recipients and block unsupported withholding

**What to build:** Let payroll record an employee or payee's explicit tax residency, recipient category, and payment pattern, then compute an existing supported route or clearly stop a payslip when its classification or legal method is missing or unsupported.

**Parent:** Implement bounded PPh recipient classification.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Tax residency is explicit and is never inferred from nationality.
- [ ] Recipient category and payment pattern are separately reviewable with their required evidence.
- [ ] Existing domestic permanent and non-permanent routes continue to calculate as before.
- [ ] A missing, conflicting, or not-yet-supported route blocks calculation with a clear reason and no misleading withholding amount.
- [ ] Confirmed results preserve the classification and source inputs in existing snapshot and employer-access boundaries.
