# 04: JKP eligibility and adjusted rates

**What to build:** Apply the correct JKK and JKM rates when an employee is an active, legally eligible JKP participant, while keeping JKP itself out of employee deductions and employer payable totals.

**Blocked by:** 02. Employee enrollment and wage review; 03. Standard program contributions

**Status:** ready-for-agent

**Implementation boundary:** Read the [plan](../plan.md) and audit the listed models and public workflow tests first. Implement only confirmed gaps in the shared **l10n_id_payroll** feature, preserving Ketenagakerjaan-owned JKN evidence.

- [ ] A valid active JKP enrollment selects the JKK rate for JKP participants based on the company risk class: 0.10%, 0.40%, 0.75%, 1.13%, or 1.60%.
- [ ] A valid active JKP enrollment selects the 0.20% employer JKM rate.
- [ ] Employees without active JKP enrollment use the standard JKK and JKM rates.
- [ ] If an employee meets JKP eligibility criteria for a contribution month but no active JKP registration record exists, payslip calculation stops with a clear message for HR to record or correct the enrollment.
- [ ] An active JKP record that fails nationality, age, same-employer JKN PPU, or employer-size program validation cannot produce a payslip result.
- [ ] JKP has no separate salary-rule amount or employee/employer payable result; its effect is visible through JKK and JKM rates and the employee’s eligibility status.
- [ ] Tests exercise each risk class for standard and JKP-adjusted rates through the public payroll workflow.

References: [PP 6/2025](https://peraturan.bpk.go.id/Details/314623/pp-no-6-tahun-2025) and [PP 49/2023](https://peraturan.bpk.go.id/Details/266186/pp-no-49-tahun-2023).
