# 05: Daily-paid worker wage basis

**What to build:** Payroll calculates a daily-paid worker's monthly THR wage basis from confirmed wage history, using the appropriate 12-month or shorter-service observation period.

**Blocked by:**
- 03: Monthly wage basis and more generous policy
- 04: PKWTT and PKWT eligibility and pro-rata service

**Status:** ready-for-agent

- [ ] Daily-paid workers with at least 12 months of continuous service use the average monthly wages from the 12 months before the holiday.
- [ ] Daily-paid workers with less than 12 months of service use the average monthly wages over their service period.
- [ ] HR can enter a reviewed historical amount with its observation period, reason, and evidence when confirmed payslips are unavailable.
- [ ] Incomplete source history without an approved manual basis blocks calculation; the system does not infer missing months as zero or fabricate wages.
- [ ] The payslip snapshot identifies the observed period and source records or reviewed manual evidence.
- [ ] Public workflow tests cover full-year and shorter-service averages, manual history, incomplete history, and snapshot stability.
