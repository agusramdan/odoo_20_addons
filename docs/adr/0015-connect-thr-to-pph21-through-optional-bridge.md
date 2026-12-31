# Connect THR to PPh 21 through an optional bridge

Status: accepted

## Context

THR is calculated on a separate payslip, while PPh 21 is calculated from income in a tax period. Calculating TER independently on a regular payslip and a separate THR payslip can split the monthly gross and duplicate withholding. THR must also remain usable by employers that do not configure PPh 21.

## Decision

The THR and PPh 21 capabilities share `l10n_id_payroll`, but company setup can use THR without configuring PPh 21. THR owns no tax calculation. The in-addon bridge supplies stable THR result metadata to PPh 21 when the company's applicable tax workflow is configured. For permanent employees and monthly-paid non-permanent employees with a reviewed classification, the bridge calculates applicable same-period withholding from cumulative taxable gross under the employee's PPh employer NPWP profile and tax period, then deducts PPh already withheld in that period. In ordinary, non-final monthly periods, confirmation order does not change total withholding. In a permanent employee's final period, a separate THR payslip uses monthly TER and the later regular final payslip includes the THR source and withholding in the existing annual/part-year history. Exactly one final snapshot stays active. A later THR source cannot silently alter an already-confirmed final snapshot; it is blocked until the final payslip is explicitly replaced/recalculated. The bridge does not apply monthly TER to non-monthly non-permanent employees. Because PMK 168/2023 does not specify a method for a separately paid THR in that category, that bridge path blocks until a tax-role-reviewed, legally supported method is documented. Former-employee cases remain outside PPh 21 v1.

## Consequences

- THR remains a separately configurable business workflow and can be used without configuring PPh 21.
- The THR capability owns stable semantic source metadata and a calculation snapshot reference; the in-addon bridge maps them into PPh source lines. The bridge has no dependency on Odoo Enterprise modules, models, or fields. Editable salary-rule codes are not the integration contract.
- In ordinary, non-final monthly periods, regular and THR payslip order does not change total PPh withholding for supported monthly methods.
- Final-period behavior is explicit: THR confirmed before the final payslip is included in the one final reconciliation; a later THR source is blocked until an explicit final replacement/recalculation.
- THR is included in permanent employee final-period reconciliation without creating a second independent final snapshot.
- Non-monthly non-permanent THR remains payable through the base addon, but automatic PPh integration stops until its treatment has a documented legal basis.
- PPh corrections retain existing snapshot, cancellation, refund, and replacement behavior.

## Alternatives considered

- **Require PPh 21 setup for every THR workflow.** This prevents use of the THR workflow without tax setup and contradicts company-selectable configuration.
- **Apply monthly TER to every THR payslip.** The PPh rules distinguish monthly from daily, weekly, unit, and job-completion payments; a universal monthly method would be incorrect for some non-permanent workers.
- **Calculate the entire THR PPh amount in THR processing.** This duplicates tax profiles, period aggregation, tax snapshots, and final reconciliation outside PPh 21.

## References

- [PMK 168/2023, official Ministry of Finance copy](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf) — employee/payment-cadence-specific PPh 21 treatment in Pasal 5, 8, 12, 15, and 16 and Lampiran III.
- [DJP explanation of monthly gross including THR](https://www.pajak.go.id/index.php/id/berita/pajak-tambora-gandeng-erajaya-group-sosialisasi-ter-pph-21)
- [ADR 0010: keep Indonesian payroll features independent](./0010-keep-indonesian-payroll-features-independent.md)
- [ADR 0013: group PPh 21 history by employer NPWP](./0013-group-pph21-history-by-employer-npwp.md)
- [Permenaker 6/2016 and current status](https://jdih.kemnaker.go.id/peraturan/detail/1207/peraturan-menteri-ketenagakerjaan-nomor-6-tahun-2016)
- [PP 36/2021 on wages](https://jdih.kemnaker.go.id/peraturan/detail/1724/peraturan-pemerintah-nomor-36-tahun-2021)
- [PP 51/2023, first PP 36/2021 amendment](https://jdih.kemnaker.go.id/peraturan/detail/2406/peraturan-pemerintah-nomor-51-tahun-2023)
- [PP 49/2025, second PP 36/2021 amendment](https://jdih.kemnaker.go.id/peraturan/detail/2802/peraturan-pemerintah-nomor-49-tahun-2025/)
- [Kemnaker THR circular M/3/HK.04.00/III/2026](https://jdih.kemnaker.go.id/peraturan/detail/2983/surat-edaran-menteri-nomor-m-3-hk-04-00-iii-2026)
- [UU 27/2026 on Pelindungan Ketenagakerjaan](https://jdih.kemnaker.go.id/peraturan/detail/3126/undang-undang-nomor-27-tahun-2026)
