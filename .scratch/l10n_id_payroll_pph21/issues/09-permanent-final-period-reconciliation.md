# 09: Permanent employee final-period reconciliation

**What to build:** In December or when permanent employment with a PPh employer ends, payroll reconciles annual or part-year tax due with confirmed withholding for that employee under the same NPWP employer profile.

**Blocked by:**
- 05: Permanent monthly TER withholding

**Status:** resolved

- [x] The final period is December or the period employment ends with that PPh employer; a move between linked same-NPWP branches alone does not start a final period.
- [x] Annual/part-year source history is selected by employee, employer profile, and tax year from confirmed PPh results across linked companies.
- [x] Final taxable net income applies the configured statutory deductions, PTKP, Article 17 brackets, full-thousand-rupiah rounding, and required annualized/proportional part-year calculation.
- [x] Prior PPh withheld within the same employer profile is credited against final tax due.
- [x] Final PPh can be positive, zero, or negative; a negative value increases employee net pay.
- [x] At most one active final snapshot exists per employee, employer profile, and tax year. A replacement of a canceled or fully refunded final becomes active; another independent final is rejected while it remains active.
- [x] Public payroll tests cover December, employment end, branch moves, part-year calculation, bracket boundaries, negative results, final replacement, and duplicate-final rejection.

## Answer

Implemented final-period reconciliation for permanent employees using confirmed history under the same NPWP employer, including linked-company periods, statutory deductions, PTKP, Article 17, and part-year treatment. Prior withholding is credited, and a negative result increases employee net pay. Added final-replacement and duplicate-final coverage. The full Odoo 20/PostgreSQL 16 integration suite passed: 66 tests, 0 failures, 0 errors.
