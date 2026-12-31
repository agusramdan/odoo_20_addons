# Indonesian Payroll Foundation

`l10n_id_payroll` supplies reusable Indonesian payroll data for Odoo HR and
Payroll. A payroll manager can open **Payroll > Configuration > Indonesian
Monthly Salary Structure** to create an editable structure owned by the selected
company. Its `BASIC_WAGE` rule pays the contract's `Wage`; assign the structure
to a monthly contract to show basic wage as a separate payslip result.

The starter contains no allowance, deduction, tax, contribution, proration, or
net-pay rules. Configure those features in each company's salary structure.
Payroll accounting is optional.

## Fixed monthly allowances

On the employee's Payroll information, select a contract version and enter
its named full monthly entitlements under **Full Monthly Fixed Allowances**.
Each entitlement can be a fixed amount or a percentage of basic wage. For
Indonesian BPJS payroll, use the contract **Wage** as monthly basic wage and
keep those allowances separate. For hourly or daily workers, the BPJS addon
uses **Reviewed Monthly Basic Wage** as the percentage-allowance basis. A
later contract version copies its entitlements so you can update the new
version without changing earlier records.

A company salary rule can read the total full-month amount before the
company's proration rules:

```python
result = contract.l10n_id_fixed_allowance_total
```

Individual named entitlements are available in
`contract.l10n_id_fixed_allowance_ids`, with each full monthly value in its
`monthly_amount` field. Attendance-dependent allowances remain ordinary
company payroll components.

## Regional minimum-wage references

Open **Payroll > Configuration > Regional Minimum Wages** to maintain a
company and workplace reference. Choose **UMP** or **UMK**, enter its IDR
amount, and set its effective dates. Keep each workplace's history
non-overlapping. The foundation does not provide a national wage dataset or
automatically convert the IDR amount to another company currency.

## BPJS Kesehatan

For BPJS Kesehatan configuration, employee reviews, contributions, adjustments,
reconciliation, and the optional accounting bridge, see the
[BPJS Kesehatan payroll guide](../l10n_id_payroll_bpjs_kes/README.md).

## PPh 21

`l10n_id_payroll` also provides PPh 21 employer and employee profiles,
statutory tables, salary-rule classification, supported payment-period
withholding, tax snapshots, and final-period reconciliation. Use the
[Indonesian PPh 21 payroll guide](../l10n_id_payroll_pph21/README.md) for
configuration and review steps. BPJS and THR bridge addons retain their own
identities pending their separate consolidation tickets.
