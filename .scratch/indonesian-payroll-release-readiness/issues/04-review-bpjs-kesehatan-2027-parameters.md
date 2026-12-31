# 04: Review and release BPJS Kesehatan 2027 parameters

**What to build:** A payroll administrator can calculate BPJS Kesehatan contributions for a 2027 contribution month only from reviewed, effective-dated official parameters, while historical months keep their original values.

**Blocked by:** None (can start immediately).

**Status:** resolved — 2027 parameters are sourced and effective-dated; the micro/small floor still needs its separate official basis before an operator confirms it.

**Current-source lead:** Perpres 117/2026 on Jaminan Kesehatan was enacted and
promulgated on 1 December 2026. Its Article 136 revokes Perpres 82/2018 and
its amendments, including Perpres 59/2024; Article 137 makes it effective on
promulgation. Start the review from the [official Setneg copy](https://jdih.setneg.go.id/api/hukumproduk/pdf?f=Salinan+Perpres+Nomor+117+Tahun+2026.pdf&fl=P20672&l=uploads),
not the superseded Perpres 59/2024. Articles 117, 122, and 123 cover private
PPU rates, wage limits, and wage basis. Check for later official instruments
and confirm the exact employer scope before publishing 2027 values.

The new Perpres states 5% total PPU contributions (4% employer, 1% worker),
a Rp12,000,000 monthly upper wage base, a UMP/UMK lower base, and a lower-base
exception for micro and small businesses whose base is to be set after an
actuarial study. It defines private PPU wage as base wage plus fixed
allowances. Do not silently apply a UMP/UMK floor to a micro/small employer
unless the applicable official implementing rule establishes its base.

- [x] Reviewed Perpres 117/2026, Articles 117, 122, 123, 136, and 137, from the official Setneg copy on 31 December 2026. Recorded PPU rates of 1% employee, 4% employer, 1% additional family and the Rp12,000,000 monthly ceiling effective from 1 December 2026.
- [x] Added an explicit 1 January–31 December 2027 parameter row; closed the 2026 row at 31 December 2026. No prior-year fallback is used after the row ends.
- [x] Kept the existing finalized-result snapshot behavior; the 2027 period selection and the existing parameter-edit snapshot regression both pass.
- [x] Confirmed missing BPJS Kesehatan parameters block a January 2028 period. Micro/small employer floors remain separate and require an applicable official basis before an operator confirms an amount.
- [x] Tests passed through Odoo ORM: `test_2027_selects_the_new_bpjs_kesehatan_parameter_period` and `test_parameter_edit_does_not_change_finalized_result_snapshot`, both 0 failures/errors. The former checks December 2026 and January 2027 values plus the 2028 missing-period block.
