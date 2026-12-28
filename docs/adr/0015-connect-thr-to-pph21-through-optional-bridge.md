# Connect THR to PPh 21 through an optional bridge

Status: accepted

## Context

THR is calculated on a separate payslip, while PPh 21 is calculated from income in a tax period. Calculating TER independently on a regular payslip and a separate THR payslip can split the monthly gross and duplicate withholding. THR must also remain usable by employers that do not install PPh 21.

## Decision

The `l10n_id_payroll_thr` addon does not depend on PPh 21 and owns no tax calculation. When both addons are installed, an optional `l10n_id_payroll_pph21_thr` bridge supplies THR result metadata to PPh 21. For permanent employees and monthly-paid non-permanent employees with a reviewed taxable classification, the bridge calculates applicable same-period withholding from cumulative taxable gross under the employee's PPh employer NPWP profile and tax period, then deducts PPh already withheld in that period. Permanent final-period reconciliation includes THR in the existing PPh history and retains one active final snapshot. The bridge does not apply monthly TER to non-monthly non-permanent employees. Because PMK 168/2023 does not specify a method for a separately paid THR in that category, that bridge path blocks until a tax-role-reviewed, legally supported method is documented. Former-employee cases remain outside PPh 21 v1. A later THR source cannot silently alter an already-confirmed final snapshot; it requires an explicit replacement/recalculation or the bridge blocks.

## Consequences

- The base THR addon remains independently installable and usable without PPh 21.
- The THR Community addon owns stable semantic source metadata and a calculation snapshot reference; the optional Community bridge maps them into PPh source lines. The bridge has no dependency on Odoo Enterprise modules, models, or fields. Editable salary-rule codes are not the integration contract.
- Same-period regular and THR payslip order does not change total PPh withholding for supported monthly methods.
- THR is included in permanent employee final-period reconciliation without creating a second independent final snapshot.
- Non-monthly non-permanent THR remains payable through the base addon, but automatic PPh integration stops until its treatment has a documented legal basis.
- PPh corrections retain existing snapshot, cancellation, refund, and replacement behavior.

## Alternatives considered

- **Make PPh 21 a THR dependency.** This prevents use of the THR addon on its own and contradicts independent addon installation.
- **Apply monthly TER to every THR payslip.** The PPh rules distinguish monthly from daily, weekly, unit, and job-completion payments; a universal monthly method would be incorrect for some non-permanent workers.
- **Calculate the entire THR PPh amount in the THR addon.** This duplicates tax profiles, period aggregation, tax snapshots, and final reconciliation outside the PPh addon.

## References

- [PMK 168/2023, official Ministry of Finance copy](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf) — employee/payment-cadence-specific PPh 21 treatment in Pasal 5, 8, 12, 15, and 16 and Lampiran III.
- [DJP explanation of monthly gross including THR](https://www.pajak.go.id/index.php/id/berita/pajak-tambora-gandeng-erajaya-group-sosialisasi-ter-pph-21)
- [ADR 0010: keep Indonesian payroll features independent](./0010-keep-indonesian-payroll-features-independent.md)
- [ADR 0013: group PPh 21 history by employer NPWP](./0013-group-pph21-history-by-employer-npwp.md)
