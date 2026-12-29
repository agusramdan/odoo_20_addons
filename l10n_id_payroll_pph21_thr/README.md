# Indonesian Payroll: THR and PPh 21 Bridge

This Community addon connects confirmed THR results with the Community PPh 21
calculation. It auto-installs when `l10n_id_payroll_thr` and
`l10n_id_payroll_pph21` are both installed. The base THR addon remains usable
without PPh 21, BPJS, or payroll accounting.

## Permanent employees

For an ordinary monthly tax period, the host payslip’s PPh payment date
determines the tax period. The bridge aggregates active same-period taxable
income for the employee and the mapped employer NPWP. It computes tax on
cumulative gross, subtracts PPh already withheld, and puts the resulting delta
on the payslip being confirmed. Confirming the ordinary or THR payslip first
produces the same total monthly withholding.

In a final tax period, a separately paid THR payslip uses the monthly TER path
and the later regular final payslip includes that THR and its withholding in
the existing annual or part-year reconciliation. The final payslip creates one
final snapshot. If that snapshot already exists before a later THR result is
confirmed, the bridge blocks the new result. Use the PPh replacement workflow
to explicitly recalculate the final payslip. The original final snapshot and
replacement link stay intact.

The THR addon owns the stable semantic result kind. PPh snapshot sources retain
the paying company, holiday occurrence, THR payslip, THR calculation snapshot,
and amount. Editing a salary-rule code does not break the link.

## Monthly-paid non-permanent employees

Configure an effective-dated taxable THR classification per PPh employer/NPWP
and have a PPh 21 officer review it with evidence. A missing, ambiguous, or
non-taxable classification blocks confirmation. The bridge applies the
same-period monthly method and stores the reviewed classification in the PPh
snapshot source.

## Unsupported PPh paths

The bridge stops for separately paid THR to non-monthly non-permanent workers
and for former-employee tax treatment. It does not substitute monthly TER,
invent workdays, or omit the THR source. A THR payslip without a PPh 21 result
rule stays available for the base THR calculation and payment workflow.

Corrections use the existing PPh refund and replacement flow. THR corrections
also retain their own event and calculation-snapshot links.

The bridge has no Enterprise, BPJS, or accounting dependency and does not
produce tax filings, withholding certificates, bank instructions, or accounting
entries.
