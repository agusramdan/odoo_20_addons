# 10: Prior-employer certificate reconciliation

**What to build:** HR can enter prior-employer BPA1/BPA2 details manually and, when the employee chooses to combine them, final reconciliation includes prior net income and prior PPh withheld.

**Blocked by:**
- 09: Permanent employee final-period reconciliation

**Status:** resolved

- [x] Manual input records certificate identity/number, prior employer NPWP, tax year, net income, and PPh 21 withheld.
- [x] Prior-employer values are included only when the employee's combine choice is explicit.
- [x] Included prior net income affects final annual/part-year tax due and included prior withholding is credited as tax already paid.
- [x] Certificate values, source reference, and include choice are retained in the confirmed calculation snapshot.
- [x] A certificate involving an excluded special facility is flagged for manual review rather than silently treated as ordinary withholding.
- [x] Public payroll tests cover included and excluded certificates, year/employer validation, and final result changes.

## Answer

Implemented manual prior-employer certificate records for identity, NPWP, tax year, net income and PPh withheld, with an explicit include choice and snapshot provenance. Included values participate in permanent employee final reconciliation; special-facility cases are flagged for manual review. Added certificate reconciliation tests; ORM tests could not run because Docker rejected the test runner bind mount.
