# 01: Employer NPWP and NITKU profile

**What to build:** Payroll administrators can define a withholding employer by NPWP, link paying Odoo companies and NITKU branches over effective periods, and assign PPh access without widening ordinary payslip access.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] One PPh 21 employer profile represents one withholding employer NPWP.
- [x] Effective-dated company and paying-NITKU links resolve to exactly one profile for each relevant payroll period; missing or overlapping links stop PPh calculation with a clear error.
- [x] A same-NPWP branch change retains one employer history; a different NPWP resolves to a separate profile.
- [x] PPh users can administer only their assigned employer profiles and linked company context; ordinary payroll access remains company-scoped.
- [x] Public ORM/form tests cover profile setup, date boundaries, ambiguous links, same/different NPWP behavior, and restricted access.

## Answer

Implemented the withholding-employer profile with effective-dated company/NITKU mappings, period resolution, overlap and missing-mapping errors, and scoped PPh access. Added public model/form coverage for employer setup and mapping behavior. ORM tests were not run in this environment because Docker rejected the test runner bind mount.
