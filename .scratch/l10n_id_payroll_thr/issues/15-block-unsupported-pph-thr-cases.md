# 15: Block unsupported non-monthly and former-employee THR tax cases

**What to build:** Payroll clearly stops optional PPh 21 integration for separately paid THR to non-monthly non-permanent employees and former employees until a legally supported method is available, while leaving the base THR workflow usable.

**Blocked by:**
- 12: THR PPh 21 bridge for permanent employees

**Status:** ready-for-agent

- [ ] Non-monthly non-permanent THR does not use monthly TER, fabricate workdays, or silently omit its taxable source.
- [ ] When no reviewed legal method exists, PPh calculation stops with a clear actionable message and the user can still calculate and pay base THR without automatic PPh integration.
- [ ] A THR payment that PPh 21 classifies as former-employee income is blocked by the bridge while former-employee cases remain outside PPh 21 v1.
- [ ] The error identifies which unsupported tax path needs review without exposing unrelated payroll or cross-company data.
- [ ] Public integration tests cover non-monthly and post-termination cases and confirm no monthly TER or fabricated workdays are used.
