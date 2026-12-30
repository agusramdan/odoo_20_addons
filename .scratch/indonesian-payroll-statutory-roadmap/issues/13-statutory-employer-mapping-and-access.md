# 13: Verified statutory employer mappings and access

**What to build:** A payroll manager can verify which Odoo companies and branches belong to one legal employer, maintain each program's own reporting identity, and assign statutory users access to that verified scope.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] A legal-employer mapping links only reviewed Odoo companies and branches; a shared NPWP or corporate parent alone does not merge separate legal employers.
- [x] Program-specific reporting identities remain distinct: confirmed BPJS Kesehatan employer account, BPJS Ketenagakerjaan NPP/division, and THR employer relationship with reviewed continuity evidence.
- [x] Only assigned statutory roles can access cross-company detail within their approved legal-employer and program scope.
- [x] Ambiguous or incomplete mappings are visibly unverified and cannot silently enter a complete statutory report.
- [x] Ordinary payroll access remains company-scoped and unchanged; mapping and access changes are auditable.

## Comments

Implemented in `l10n_id_payroll_statutory_reporting` (feature commit `6edf7c0`, integrated at `c8bf65f`). Fresh Odoo 20/PostgreSQL 16 install passed all 6 mapping and access tests with 0 failures and 0 errors. The addon defines legal-employer, source-company, and program-specific scopes, with review and assignment controls.
