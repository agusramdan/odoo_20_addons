# 05: Review and release BPJS Ketenagakerjaan 2027 parameters

**What to build:** A payroll administrator can calculate BPJS Ketenagakerjaan contributions for a 2027 contribution month only from reviewed, effective-dated official parameters, while historical months keep their original values.

**Blocked by:** None (can start immediately).

**Status:** resolved as a release gate — the applicable 2027 JP ceiling is not available in an official BPJS adjustment notice, so 2027 contribution months remain blocked.

**Current-source lead:** Review the [official PP 45/2015 record at JDIH
BPK](https://peraturan.bpk.go.id/Details/5613/pp-no-45-tahun-2015) and the
[BPJS Ketenagakerjaan notice B/1226/022026](https://494075.fs1.hubspotusercontent-na1.net/hubfs/494075/compliance-portal/notification-number-b1226022026.pdf).
The notice sets the JP monthly ceiling at Rp11,086,300 from 1 March 2026,
using 2025 GDP growth of 5.11%; [BPS published that growth on
5 February 2026](https://www.bps.go.id/id/pressrelease/2026/02/05/2546/pertumbuhan-ekonomi.html).
As of this ticket's 31 December 2026 review date, do not invent a 2027 JP
ceiling before the required 2026 GDP figure and BPJS adjustment notice exist.
Check existing 2026 data against the cited notice and keep any unsupported
2027 contribution months blocked until their applicable official version is
available.

- [x] Reviewed the official 2026 BPJS notice B/1226/022026: Rp11,086,300 effective 1 March 2026. Checked for a 2027 ceiling notice as of 31 December 2026; none was available, so no 2027 amount was invented.
- [x] Kept 2027 without a parameter version; the implementation does not infer a ceiling or reuse the 2026 period.
- [x] Existing historical calculation snapshots remain unchanged; no parameter or snapshot behavior was changed for Ketenagakerjaan.
- [x] A January 2027 parameter lookup raises the missing-contribution-month error instead of returning a prior-year value.
- [x] `test_2027_period_is_blocked_until_an_official_jp_ceiling_is_reviewed` passed through the parameter ORM workflow, checking the March 2026 ceiling and blocked January 2027 lookup (0 failures/errors). A full payroll addon suite was not rerun: only 213 MB was free versus about 247 MB used by its earlier run.
