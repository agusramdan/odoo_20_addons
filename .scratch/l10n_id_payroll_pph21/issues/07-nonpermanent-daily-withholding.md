# 07: Non-permanent daily withholding

**What to build:** A daily-paid non-permanent employee receives the daily TER or Article 17 withholding required by the daily gross threshold on a payslip representing that payment.

**Blocked by:**
- 05: Permanent monthly TER withholding

**Status:** resolved

- [x] A daily payment records its daily gross and payment/due date as one payment event on the payslip.
- [x] At or below Rp2,500,000 daily gross, withholding uses the applicable daily TER.
- [x] Above Rp2,500,000 daily gross, Article 17 applies to 50% of that payment's gross.
- [x] The reviewed no-valid-tax-ID treatment applies to the relevant withholding.
- [x] A confirmed result retains the daily table version, source classification, and tax period in its snapshot.
- [x] Public payroll tests cover below, equal to, and above the threshold and assert the completed payslip result.

## Answer

Implemented daily non-permanent withholding as one payment per payslip: daily TER applies through Rp2,500,000 gross, and Article 17 on 50% of gross applies above the threshold. The result snapshots the table version, classified source and tax period, including the applicable tax-ID factor. Added threshold tests; ORM tests could not run because Docker rejected the test runner bind mount.
