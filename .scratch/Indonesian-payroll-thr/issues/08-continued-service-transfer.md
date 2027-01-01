# 08: Continued-service transfer evidence

**What to build:** HR can process a worker who transfers with continuous service by recording verified prior service and prior THR payment evidence in the receiving company, without reading the former company's payroll records.

**Blocked by:**
- 02: Holiday occurrences and worker assignment
- 04: PKWTT and PKWT eligibility and pro-rata service

**Status:** resolved

- [x] HR can enter and review prior employer identity, prior service dates, continuity evidence, the assigned holiday occurrence, and prior THR payment status with date/reference/evidence when paid.
- [x] The receiving company calculates service from the verified prior start and uses its own reviewed wage basis.
- [x] Prior payment evidence for the same occurrence prevents a new THR payslip entitlement.
- [x] Transfer data stays on the receiving company's assignment as manual evidence; no former-company payroll lookup or broader company access is introduced.
- [x] Confirmed THR snapshots retain prior employer, prior service dates, continuity evidence, prior-payment evidence, review identity, and receiving-company context.
- [x] Public workflow tests cover eligible and ineligible transfer service, prior payment, snapshot provenance, and company access.

## Answer

Added continued-service evidence to the company-scoped worker assignment. HR records the prior employer name, verified service dates, continuity evidence, and whether the same occurrence was paid. A valid transfer changes the service start used for completed-month eligibility while the receiving company's reviewed wage basis remains in use. Prior payment requires a date, reference, and evidence and blocks a new THR payslip at create time. The frozen snapshot stores the prior employer details, service dates, payment evidence, HR reviewer, and receiving-company context. The workflow uses no relation to the former employer's Odoo company and retains existing company record rules. Transfer calculations use formula version `thr-service-policy-v4`.

## Comments

- 2026-12-28: A fresh Odoo 20/PostgreSQL 16 integration run passed all 73
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors, including transfer
  service, short-service ineligibility, prior-payment blocking, snapshot
  provenance, and company access checks.
