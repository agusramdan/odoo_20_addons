# Scope THR by company and holiday occurrence

Status: accepted

## Context

THR is owed for a worker's religious holiday, and the same named holiday can occur more than once in a calendar year. Workers may be assigned to different holiday occurrences. Retaining religion as a permanent employee attribute would retain personal information beyond the payroll event that needs it. Odoo companies also define payroll access and payslip ownership.

## Decision

The THR capability in `l10n_id_payroll` owns company-scoped holiday occurrences, event-specific worker assignments, THR wage reviews, payslips, calculation snapshots, payment dates, and reconciliation. One worker receives one separate THR payslip per holiday occurrence. HR records an alternate holiday date only with documented agreement. The capability does not add a permanent religion field to the employee; access to assignments is restricted to THR HR/payroll roles. Transfer history between Odoo companies is reviewed and entered manually in the receiving company.

## Consequences

- Repeated holiday occurrences in the same year remain separate entitlements with separate payment status and audit history.
- A THR payslip and event summary remain under one paying Odoo company.
- HR must enter verified prior service and prior-payment evidence when processing a continued-service transfer in another company.
- Religion is general personal data under UU 27/2022. Assignment, calculation, and payment records must be purpose-limited, access-controlled, and retained only for applicable payroll audit and statutory retention needs.
- UU 27/2026 expressly includes THR in wage policy and preserves prior implementing regulations only where they do not conflict. This ADR fixes data and company boundaries; each release still validates the implementing rules and annual guidance that apply to its holiday dates.
- THR is a company-configurable workflow in `l10n_id_payroll`; event processing does not require the company to configure PPh 21, BPJS, or accounting workflows.

## Alternatives considered

- **Store religion permanently on the employee.** This keeps a broad personal attribute for an event-specific payroll purpose and increases access exposure.
- **Merge all holiday occurrences into one annual event.** This cannot represent the applicable date, entitlement, payment deadline, or payment status when one holiday happens more than once in a year.
- **Aggregate transfers across companies automatically.** This would broaden access to other companies' employment and payroll history; HR-reviewed evidence is the selected v1 boundary.

## References

- [Permenaker 6/2016 on THR Keagamaan](https://jdih.kemnaker.go.id/asset/data_puu/permenaker_6_2016.pdf?a=3EDPE1Z2) — event-specific assignment and the possibility of repeated religious holidays in one year.
- [UU 27/2022 on Personal Data Protection](https://peraturan.bpk.go.id/Download/224884/UU%20Nomor%2027%20Tahun%202022.pdf) — Pasal 4(3) lists religion as general personal data.
- [UU 27/2026 on Pelindungan Ketenagakerjaan, JDIH Kemnaker](https://jdih.kemnaker.go.id/peraturan/detail/3126/undang-undang-nomor-27-tahun-2026) — THR is included in wage policy; Pasal 310 preserves prior implementing rules only insofar as they do not conflict.
- [Permenaker 6/2016 status and record, JDIH Kemnaker](https://jdih.kemnaker.go.id/peraturan/detail/1207/peraturan-menteri-ketenagakerjaan-nomor-6-tahun-2016)
- [ADR 0010: keep Indonesian payroll features independent](./0010-keep-indonesian-payroll-features-independent.md)
