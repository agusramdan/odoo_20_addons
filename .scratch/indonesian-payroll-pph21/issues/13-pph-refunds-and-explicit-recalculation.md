# 13: PPh refunds and explicit recalculation

**What to build:** A confirmed PPh calculation remains historically stable through refunds and source changes, while an intentional correction creates a traceable new calculation from selected inputs.

**Blocked by:**
- 05: Permanent monthly TER withholding
- 06: Non-permanent monthly withholding
- 07: Non-permanent daily withholding
- 08: Non-permanent weekly, unit, and job-completion withholding
- 09: Permanent employee final-period reconciliation
- 10: Prior-employer certificate reconciliation
- 11: BPJS Kesehatan PPh bridge
- 12: BPJS Ketenagakerjaan PPh bridge

**Status:** resolved

- [x] Confirmation finalizes the original employee profile, employer/NITKU context, source classifications/results, tax period/year, certificate inputs, statutory versions, and calculated values.
- [x] Later edits to profiles, salary-rule classification, company/NITKU mappings, statutory tables, or BPJS values do not rewrite the finalized snapshot.
- [x] A standard payslip refund/reversal references the original PPh snapshot and tax period and uses the original calculation values rather than current inputs.
- [x] An explicit cancellation/reopening/replacement flow records the new calculation and preserves the original result for audit.
- [x] A replacement does not inherit the original payslip's refund relation; a confirmed final replacement stays active and blocks another replacement or independent final reconciliation.
- [x] Public payroll tests cover source edits after confirmation, exact refund/reversal, deliberate recalculation with changed inputs, and final-replacement uniqueness.

## Answer

Implemented immutable confirmed snapshots, linked refund/reversal history and explicit replacement recalculation. A completed slip must be fully refunded before replacement; canceled originals can be replaced, and only one active replacement is allowed. Replacements clear the copied refund relation so the active replacement remains in final-period history. Added lifecycle and reconciliation tests. The full Odoo 20/PostgreSQL 16 integration suite passed: 66 tests, 0 failures, 0 errors.
