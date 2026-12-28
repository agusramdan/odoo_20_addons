# 08: Non-permanent weekly, unit, and job-completion withholding

**What to build:** Each weekly, unit-based, or job-completion payment is calculated from its gross amount and workdays using the applicable average-daily method.

**Blocked by:**
- 05: Permanent monthly TER withholding

**Status:** resolved

- [x] One payslip represents one payment event and records its taxable gross, workdays, payment/due date, and tax period.
- [x] Average daily gross is calculated from payment gross and workdays; missing or zero workdays stop calculation.
- [x] At or below Rp2,500,000 average daily gross, daily TER is applied to the average daily amount and the resulting withholding is multiplied by workdays.
- [x] Above Rp2,500,000 average daily gross, Article 17 is applied once to 50% of total payment gross.
- [x] The reviewed no-valid-tax-ID treatment applies to the relevant withholding; no annual final-period reconciliation runs for the non-permanent employee.
- [x] Public payroll tests cover weekly, unit, and job-completion payments on both sides of the threshold and the exact threshold.

## Answer

Implemented weekly, unit and borongan withholding with one payslip per payment, required workdays, average daily gross, the Rp2,500,000 method boundary, and tax-ID treatment. Added payment method and boundary tests. ORM tests could not run because Docker rejected the test runner bind mount.
