# 08: Continued-service transfer evidence

**What to build:** HR can process a worker who transfers with continuous service by recording verified prior service and prior THR payment evidence in the receiving company, without reading the former company's payroll records.

**Blocked by:**
- 02: Holiday occurrences and worker assignment
- 04: PKWTT and PKWT eligibility and pro-rata service

**Status:** ready-for-agent

- [ ] HR can enter and review the prior employer, continuous-service period, relevant holiday occurrence, and whether THR was already paid.
- [ ] The receiving company calculates eligible continued service using the reviewed transfer evidence and current company's reviewed wage basis.
- [ ] Evidence that the same occurrence was already paid prevents a duplicate active THR entitlement.
- [ ] The transfer workflow does not automatically read another Odoo company's payroll history or widen ordinary company access.
- [ ] Confirmed THR snapshots retain the transfer evidence and source company context needed for audit.
- [ ] Public workflow tests cover eligible and ineligible transfer history, prior payment, duplicates, and company access.
