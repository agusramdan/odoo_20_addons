# 06: Review the THR 2027 annual guidance gate

**What to build:** A payroll manager can rely on THR calculations for the supported 2027 holiday occurrence only after the applicable current annual guidance has been reviewed and any required rule changes have been applied.

**Blocked by:** None (can start immediately).

**Status:** resolved as a release gate — no 2027 annual circular was present in the official Kemnaker JDIH results on 31 December 2026, so 2027 occurrence review remains blocked until a current official source is recorded.

**Current-source lead:** The official [Kemnaker JDIH search](https://jdih.kemnaker.go.id/peraturan?keyword=THR&sort=terbaru)
currently surfaces Surat Edaran M/3/HK.04.00/III/2026, dated 2 March 2026,
for the 2026 THR occurrence; it does not show 2027-specific THR guidance in
the current search results. Review that circular's scope from the [official
JDIH entry](https://jdih.kemnaker.go.id/peraturan/detail/2983/surat-edaran-menteri-nomor-3-tahun-2026),
then recheck official sources before claiming 2027 support. Do not extend an
annual circular's one-year guidance to the 2027 occurrence by default.

- [x] Reviewed the official Kemnaker JDIH results on 31 December 2026. The available annual circular was for 2026; no 2027-specific guidance was listed, so 2027 support is not claimed.
- [x] No 2027 statutory change was found to apply. Existing effective-dated THR rules and historical snapshots remain unchanged while the occurrence gate blocks unreviewed 2027 events.
- [x] Existing tests keep automatic unit-result averaging blocked without full 12-month history and require legal-review provenance for any manual exception.
- [x] `action_review()` now requires a reference and HTTPS URL on an official Kemnaker host for 2027 and later. Changing the guidance reference/URL increments the revision and invalidates review.
- [x] Updated the payroll guide with the 31 December 2026 review date, the 2026 JDIH circular link, and the no-reuse limitation. The 2027 guidance-gate ORM test passed: 0 failures/errors; it checks missing and non-official URLs, review acceptance for a synthetic official-host fixture, and invalidation after the source changes.
