# Indonesian Payroll: THR Keagamaan

This Community addon calculates mandatory THR Keagamaan for eligible PKWTT and
PKWT workers, including part-time hourly workers, at private, BUMN, and BUMD
employers. It depends on `l10n_id_payroll` only and accepts IDR companies. It
does not depend on PPh 21, either BPJS addon, or payroll accounting.

## Install and configure

Install `l10n_id_payroll_thr` on the Indonesian payroll foundation. The optional
`l10n_id_payroll_pph21_thr` addon auto-installs when both THR and
`l10n_id_payroll_pph21` are installed. See that addon’s README for its tax
workflow and supported boundaries.

Under Payroll, create a company-owned holiday occurrence with its holiday name,
year, date, payment deadline, and HR review evidence. Review the occurrence.
Create and review one worker assignment for each worker and occurrence. The same
named holiday may have separate occurrences in one year. An alternate date needs
documented agreement between employer and worker. The addon records an
event-specific assignment; it does not add a permanent religion field to the
employee.

Create and review an effective-dated wage basis for the employee and contract.
Use one of these methods:

- Monthly wages without allowances.
- Basic wages plus explicitly mapped fixed allowances from the contract version.
- Daily-paid wage history averaged over complete payroll-month buckets before
  the holiday month. Use the 12 full payroll months before that month for at
  least 12 completed service months; for shorter service, use available payroll
  months from the contract-start payroll month through the last full payroll
  month before the holiday. This source-month divisor is separate from the
  completed service months used for THR proration. If history is missing,
  overlapping, or crosses a window boundary, use the documented HR-reviewed
  manual basis or stop for review.
- Unit-result wage history over the 12 complete payroll months before the
  holiday month. Shorter or incomplete automatic histories stop. A manual
  average is accepted only with the required HR evidence and legal-review
  reference.
- A reviewed hourly rate for a part-time contract version. The monthly-equivalent
  wage uses the current reviewed PP 36/2021 divisor of 126.

Add an effective-dated employer policy for the company or contract. A
statutory-only policy can use a zero policy amount. A reviewed company
regulation, collective agreement, contract, or established practice can set a
more generous full-service amount. Missing, unreviewed, or overlapping wage
reviews and policies block calculation.

Eligibility uses the employment contract type, continuous service, event date,
and separation date. A PKWTT employee whose employment ends within 30 days
before the holiday remains eligible; the same exception does not extend a PKWT
contract that ended before the holiday. For a continued-service transfer, enter
the prior employer's name, verified service dates, continuity evidence, and
whether the prior employer already paid this occurrence on the receiving
company's worker assignment. If it was paid, enter its payment date, reference,
and evidence; the assignment prevents a duplicate entitlement. This is local
receiving-company evidence; the addon does not read the former company's payroll
records.

## Calculate and pay

Use a dedicated payroll structure containing the THR Keagamaan salary rule.
Create one separate payslip per worker and holiday occurrence, and select its
reviewed occurrence, assignment, and wage basis. Workers with less than one
completed service month are ineligible. One to fewer than 12 completed months
are prorated by completed months divided by 12; 12 or more months receive one
month of the applicable wage basis. A reviewed employer policy may increase the
statutory amount.

Confirm the payslip through the regular payroll flow. Confirmation freezes the
event, assignment, contract and service interval, wage source, policy, formula
version, and amount in a calculation snapshot. Later source edits do not change
that result. One full payment is tracked; installments and accounting or bank
payment integration are not included. Enter the actual full-payment date on the
confirmed payslip to show unpaid, paid on time, or paid late status.

The event reconciliation view shows each assigned worker, eligibility,
service interval, wage basis, amount, payslip, due date, actual paid date, and
payment status. A blocked row hides its amount and makes the event total
incomplete. Event and assignment data are available to payroll users, payroll
managers, and HR managers, subject to allowed-company and employee access. They
remain scoped to the paying company.

Cancel or refund through the payroll workflow and give the correction a reason.
Create an explicit linked replacement when a new THR result is needed. The
original snapshot and the correction trail remain available for audit.

## Legal and release notes

The legal source review dated 2026-12-28 found Permenaker 6/2016 listed as
`Berlaku` by Kemnaker JDIH. PP 36/2021 has amendments in PP 51/2023 and PP
49/2025; the 126 hourly divisor is in PP 36/2021 Pasal 16. PP 36/2021 Pasal 62
sets a 5% late-payment fine. This addon records late status but does not
calculate that fine. Review the effect of UU 27/2026 and the implementing rules
before adding automated fine calculation.

Kemnaker’s published annual THR circular found during this review is
M/3/HK.04.00/III/2026, for 2026. Check the applicable annual circular again
before releasing support for 2027; do not treat the 2026 circular as a permanent
rule.

No bank instructions, accounting entries, tax filings, bukti potong, Coretax
exports, or late-fine amounts are produced.

## References

- [Permenaker 6/2016 and current status](https://jdih.kemnaker.go.id/peraturan/detail/1207/peraturan-menteri-ketenagakerjaan-nomor-6-tahun-2016)
- [Kemnaker THR circular M/3/HK.04.00/III/2026](https://jdih.kemnaker.go.id/peraturan/detail/2983/surat-edaran-menteri-nomor-m-3-hk-04-00-iii-2026)
- [PP 36/2021 on wages](https://jdih.kemnaker.go.id/peraturan/detail/1724/peraturan-pemerintah-nomor-36-tahun-2021)
- [PP 51/2023, first PP 36/2021 amendment](https://jdih.kemnaker.go.id/peraturan/detail/2406/peraturan-pemerintah-nomor-51-tahun-2023)
- [PP 49/2025, second PP 36/2021 amendment](https://jdih.kemnaker.go.id/peraturan/detail/2802/peraturan-pemerintah-nomor-49-tahun-2025/)
- [UU 27/2026 on Pelindungan Ketenagakerjaan](https://jdih.kemnaker.go.id/peraturan/detail/3126/undang-undang-nomor-27-tahun-2026)
- [UU 27/2022 on Personal Data Protection](https://peraturan.bpk.go.id/Download/224884/UU%20Nomor%2027%20Tahun%202022.pdf)
