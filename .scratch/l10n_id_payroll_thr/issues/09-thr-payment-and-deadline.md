# 09: Full THR payment, deadline, and status

**What to build:** Payroll can track whether a worker's full THR amount was paid by the due date for the assigned holiday occurrence, without creating installment or bank-payment workflows.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence
- 02: Holiday occurrences and worker assignment

**Status:** ready-for-agent

- [ ] The applicable event deadline is calculated from the holiday occurrence; for the current supported rule it is no later than seven days before the holiday.
- [ ] The full THR amount is tracked as one payment and installments are rejected.
- [ ] Payroll manually records the actual date on which the full amount was paid.
- [ ] Payment status distinguishes unpaid, paid on time, and paid late using the event deadline and actual payment date.
- [ ] No late-fine amount, bank instruction, or accounting entry is calculated or created.
- [ ] Public workflow tests cover event-specific deadline, full-payment constraint, status transitions, and missing/late dates.
