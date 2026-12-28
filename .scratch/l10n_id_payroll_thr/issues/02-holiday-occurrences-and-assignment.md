# 02: Holiday occurrences and worker assignment

**What to build:** HR can assign a worker to the correct religious holiday occurrence, including repeated occurrences and documented alternate dates, while access to the assignment remains limited to the paying company and authorized roles.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence

**Status:** ready-for-agent

- [ ] The same named religious holiday can have multiple dated occurrences in a year, each with a separate assignment and entitlement.
- [ ] A worker's holiday assignment is reviewed per occurrence; an alternate date requires documented employer-worker agreement and reviewer evidence.
- [ ] An absent or unreviewed assignment blocks calculation with an actionable message.
- [ ] The addon does not require a permanent religion field on the employee, and only authorized THR HR/payroll roles can read or change event assignments.
- [ ] Event and assignment records remain company-scoped, including when users have access to multiple Odoo companies.
- [ ] Public workflow tests cover repeated occurrences, alternate-date evidence, missing review, role access, and cross-company access.
