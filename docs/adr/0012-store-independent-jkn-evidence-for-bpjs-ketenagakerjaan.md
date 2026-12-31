# Store independent JKN evidence for BPJS Ketenagakerjaan payroll

## Context

The Indonesian payroll suite has two technical addons. [ADR 0010](./0010-keep-indonesian-payroll-features-independent.md) places both BPJS programs in `l10n_id_payroll`, while company configuration keeps their business workflows independently selectable. BPJS Ketenagakerjaan JKP eligibility uses JKN participation as an input.

The JKP regulation and BPJS public summary identify JKN enrollment as an eligibility condition. The payroll design further requires evidence of active JKN PPU enrollment through the same employer for the contribution month. This is an explicit product decision for this payroll scope; it is not a claim that the regulations require an employer-specific JKN record.

## Decision

The BPJS Ketenagakerjaan capability in `l10n_id_payroll` owns its effective-dated **Same-Employer JKN PPU Enrollment** evidence and the effective-dated Ketenagakerjaan program participation used by its JKP checks. It stores the actual JKP registration date separately from the contribution month. Payroll validates Indonesian nationality and age on that date, same-employer JKN PPU enrollment, and the program set selected by employer size.

This capability does not import from or synchronize with BPJS Kesehatan records. The two programs remain separate business workflows inside `l10n_id_payroll`; neither requires payroll accounting. A valid JKP record selects the JKP-adjusted JKK and JKM rates; JKP creates no separate salary deduction or employer payable amount.

## Consequences

HR maintains JKN evidence in the Ketenagakerjaan employee section even when the BPJS Kesehatan add-on is installed. This keeps the feature's dependencies and payroll result independent, but it does not provide cross-add-on synchronization. The payroll record is eligibility evidence; it does not register the employee with BPJS Kesehatan or BPJS Ketenagakerjaan.

## References

- [PP 6/2025, amending the JKP program rules](https://peraturan.bpk.go.id/Details/314623/pp-no-6-tahun-2025)
- [PP 49/2023, including JKK and JKM recomposition for JKP](https://peraturan.bpk.go.id/Details/266186/pp-no-49-tahun-2023)
- [BPJS Ketenagakerjaan JKP eligibility summary](https://www.bpjsketenagakerjaan.go.id/jaminan-kehilangan-pekerjaan.html)
- The supplemental [BPJS payroll article supplied for this design](https://blog.agusramdan.web.id/artikel/2026-12-13-bpjs-odoo-indonesia.html) could not be accessed during this verification and is not treated as an authority.
