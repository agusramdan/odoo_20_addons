# Indonesian PPh 21 payroll guide

This guide explains how to install and configure PPh 21 withholding in Odoo Payroll. It covers employee and employer tax profiles, salary-rule classification, payslip calculation, reconciliation, and the optional BPJS bridges.

## Install the addons

Install `l10n_id_payroll_pph21` with the Indonesian payroll foundation. Odoo installs `l10n_id_payroll` as a dependency.

| Addon | Purpose | Dependencies |
| --- | --- | --- |
| `l10n_id_payroll` | Indonesian payroll foundation | HR and Payroll |
| `l10n_id_payroll_pph21` | PPh 21 profiles, tables, withholding, reconciliation, and working papers | `l10n_id_payroll` |
| `l10n_id_payroll_pph21_bpjs_kes` | PPh 21 mapping for BPJS Kesehatan payroll results | `l10n_id_payroll_pph21`, `l10n_id_payroll_bpjs_kes` |
| `l10n_id_payroll_pph21_bpjs_ket` | PPh 21 mapping for BPJS Ketenagakerjaan payroll results | `l10n_id_payroll_pph21`, `l10n_id_payroll_bpjs_ket` |

Each BPJS bridge installs automatically when PPh 21 and its corresponding BPJS addon are installed. The base PPh 21 addon works without either BPJS addon. Installing one bridge does not require the other BPJS addon.

The Indonesian payroll foundation does not provide a complete company salary structure or net-pay formula. Configure the company's salary rules, rule order, categories, and net-pay calculation. PPh 21 requires the paying company currency to be IDR.

## Configure the employer

Open **PPh 21 > Withholding Employers** and create one PPh 21 employer profile for each withholding employer NPWP. Add every Odoo company that pays income for that NPWP. For each company, enter the paying NITKU and its effective dates.

Use one employer profile to join history across companies that share the same NPWP. Keep companies with different NPWPs in separate profiles. Do not overlap effective mappings for the same company and dates. The addon stops calculation if the paying company has no unique mapping for the payment date.

Assign the appropriate users to the employer profile. PPh 21 users can access only the employer profiles and linked company records assigned to them. A payslip remains owned by its paying company.

## Review each employee's annual tax profile

On the employee form, open the **PPh 21 Annual Tax Profiles** section and create one profile for the tax year. Review these values:

- Employee category: **Permanent** or **Non-Permanent**.
- PTKP code, such as `TK/0` or `K/1`.
- Start and end dates of the employee's tax-subject obligation in that tax year.
- Domestic resident status.
- Tax ID state and, when valid, the NIK or NPWP identity.

HR must review the PTKP code and tax-ID state. The addon does not infer PTKP from marital or dependent fields. A reviewed valid NIK or NPWP uses ordinary withholding. A reviewed state of no valid tax ID applies the 120% treatment. An unreviewed or missing profile stops calculation.

For a permanent employee who elects to combine employment from a different NPWP, enter the prior BPA1 or BPA2 details in **Prior-Employer Certificates**. Enter the certificate number and type, prior employer NPWP, tax year, net income, PPh 21 withheld, and the combine choice. The final reconciliation includes only certificates marked for combination. A certificate with a special facility requires manual review.

## Maintain statutory table versions

Open **Payroll > Configuration > PPh 21 Statutory Tables** and check the table version selected for the tax year. The addon supplies versioned tables for 2026 and 2027, including monthly TER, daily TER, PTKP, and Article 17 brackets.

Published versions are historical calculation inputs. Create and review a new version when statutory data changes; do not edit a published version. Select the version that applies to the tax year. The addon stops calculation when a required year or table version is missing and does not fall back to another year.

## Classify salary-rule results

Open **Payroll > Configuration > Salary Rules** and classify each salary rule that can produce an employee result. Select one of these PPh 21 treatments:

| Classification | Use |
| --- | --- |
| Taxable income | Include the actual payslip result in taxable gross. |
| Non-taxable income | Keep the result in the working paper without adding it to taxable gross. |
| Permitted deduction | Include the legally permitted employee deduction in the applicable final reconciliation. |
| Outside PPh 21 | Do not include the result in taxable gross or permitted deductions. |

The addon uses actual payslip result lines. It does not add the foundation's fixed-allowance entitlement a second time. A relevant non-zero result without a classification stops calculation.

The addon supplies the **PPh 21 Monthly Withholding** salary rule with code `PPH21_WITHHOLDING`. Add it to every applicable company salary structure. Its result is a deduction; make sure the company's net-pay rule includes the `DED` category. Do not classify this result as taxable income.

## Calculate PPh 21 on a payslip

Set the **PPh 21 Payment or Due Date** to the date the income is paid or becomes due. It sets the PPh 21 tax period to that calendar month. Select the employee's payment method on the payslip, then compute and confirm it through the usual payroll workflow.

| Employee and payment method | Calculation |
| --- | --- |
| Permanent, monthly | Apply the monthly TER to taxable monthly gross in each non-final period. December or the employee's final period with that NPWP employer uses final reconciliation. |
| Non-permanent, monthly | Apply the monthly TER to taxable gross for the payment. Do not run annual employer reconciliation. |
| Non-permanent, daily | Apply daily TER when the payment's daily gross is at or below Rp2,500,000. Above that amount, apply Article 17 to 50% of the payment gross. |
| Non-permanent, weekly | Enter the payment gross and workdays on one payslip for that payment. Apply daily TER to average daily gross and multiply by workdays when the average is at or below Rp2,500,000. Above it, apply Article 17 once to 50% of total payment gross. |
| Non-permanent, by unit | Enter the payment gross and workdays on one payslip for that payment. Use the same average-daily threshold method as weekly payments. |
| Non-permanent, job completion | Enter the payment gross and workdays on one payslip for that payment. Use the same average-daily threshold method as weekly payments. |

For weekly, unit, and job-completion payments, enter a positive workday count. The addon does not split one payment across multiple payslips for its daily-basis calculation. It applies the reviewed 120% treatment when the employee profile says there is no valid tax ID.

At the daily threshold, Rp2,500,000 uses daily TER. Rp2,500,001 uses Article 17 on half of the payment gross. For a weekly payment with five workdays, an average daily gross of Rp2,500,000 uses daily TER multiplied by five; an average daily gross above Rp2,500,000 uses Article 17 once on half of the total payment gross.

The PPh 21 tax period follows the payment or due date. A BPJS contribution month or BPJS reporting month is source context; it does not replace the PPh 21 tax period.

## Review permanent employee final reconciliation

For a permanent employee, the final period is December or the period when the employee's employment with that PPh 21 employer profile ends. The addon combines that employer's confirmed PPh 21 history for the employee and tax year. It applies the selected statutory version, PTKP, permitted deductions, tax-subject dates, and included prior-employer certificates.

The final PPh 21 result may be positive, zero, or negative. For example, if final tax due is Rp1,800,000 and eligible PPh 21 already withheld is Rp2,050,000, the final result is **-Rp250,000**. The negative result increases the employee's net pay by Rp250,000. Non-permanent employees are withheld per payment and do not receive this annual employer reconciliation.

Moving between linked companies with the same NPWP keeps one employer history and does not by itself trigger final reconciliation. Moving to a different NPWP starts a separate employer history. Combine a prior employer's figures only through the reviewed certificate input.

## Review snapshots, refunds, and replacements

The **PPh 21 Working Paper** on a confirmed payslip records the calculation result, employee profile, employer NPWP and paying NITKU, source salary-rule results and classifications, tax period, and statutory version. Later profile, rule, mapping, table, or BPJS changes do not rewrite that snapshot.

Use the normal Odoo Payroll refund workflow to reverse a confirmed payslip. The refund links to the original PPh 21 snapshot and tax period and carries the original PPh 21 result values. It does not recalculate the refund from current profiles or tables.

A canceled payslip can be replaced directly. A confirmed payslip must first be fully refunded through the normal Odoo Payroll workflow; after the refund is confirmed, select **Create PPh 21 Replacement** on the original payslip. Correct the draft replacement's inputs, enter a recalculation reason, and confirm it through the normal workflow. The new snapshot links to the original snapshot. The original result remains available for audit. Cancel or fully refund an existing replacement before creating another.

## Use the optional BPJS bridges

The bridges recognize BPJS payroll results through stable semantic result identity. They do not rely on an editable salary-rule code alone.

| Bridge | Source identity and PPh treatment |
| --- | --- |
| BPJS Kesehatan | Maps result kind and retains the employee, paying company, signed result, contribution month, reporting month, and adjustment/reversal context. Permanent employee employer-paid Kesehatan results are taxable. Standard and additional-family employee contributions are outside PPh 21 and are not permitted deductions. Non-permanent treatment requires a reviewed mapping. |
| BPJS Ketenagakerjaan | Maps result kind, program, and employee or employer share. For permanent employees, employer JKK/JKM results are taxable, employer JHT/JP results are excluded from taxable gross, and employee JHT/JP results are permitted deductions. Non-permanent treatment requires a reviewed category and payment-method mapping. |

The bridges preserve the source BPJS contribution and reporting months in the PPh working paper. If an adjustment appears on a later payslip, that payslip's payment or due date sets its PPh 21 tax period. The original BPJS contribution month remains available as provenance. A BPJS adjustment does not silently move PPh 21 into the old period.

## Verify an installation

Run each combination on a fresh database. Confirm that the PPh 21 calculation works without BPJS and that each bridge works without the other BPJS addon.

| Combination | Addons to install | Expected check |
| --- | --- | --- |
| PPh 21 only | `l10n_id_payroll_pph21` | Core profile, table, salary-rule, payment-method, reconciliation, and snapshot tests run without either BPJS addon. |
| PPh 21 with BPJS Kesehatan | `l10n_id_payroll_pph21_bpjs_kes` | Odoo installs PPh 21, BPJS Kesehatan, and the Kesehatan bridge; bridge mapping and refund tests run. |
| PPh 21 with BPJS Ketenagakerjaan | `l10n_id_payroll_pph21_bpjs_ket` | Odoo installs PPh 21, BPJS Ketenagakerjaan, and its bridge; mapping and refund tests run. |
| PPh 21 with both BPJS addons | `l10n_id_payroll_pph21_bpjs_kes`, `l10n_id_payroll_pph21_bpjs_ket` | Both bridges install and compose; run the combined-bridge test and verify each bridge retains its source context. |

The repository's Testcontainers runner can collect and run an addon's integration suite. From the repository root, use one fresh run per addon. Odoo 20 runner support is experimental, so check the installed module and collected test count in each report:

```sh
bash ~/.agents/skills/odoo-testcontainers/scripts/run_test.sh \
  --repo . --module l10n_id_payroll_pph21 --mode integration \
  --selector '*' --odoo-version 20 --postgres-version 15 --trust-addons

bash ~/.agents/skills/odoo-testcontainers/scripts/run_test.sh \
  --repo . --module l10n_id_payroll_pph21_bpjs_kes --mode integration \
  --selector '*' --odoo-version 20 --postgres-version 15 --trust-addons

bash ~/.agents/skills/odoo-testcontainers/scripts/run_test.sh \
  --repo . --module l10n_id_payroll_pph21_bpjs_ket --mode integration \
  --selector '*' --odoo-version 20 --postgres-version 15 --trust-addons
```

The combined installation test requires both bridge addons to be present in the same database. Run Odoo's native test command with both bridge names in one install list, for example:

```sh
./odoo-bin -d pph21_both_bridges_test \
  -i l10n_id_payroll_pph21_bpjs_kes,l10n_id_payroll_pph21_bpjs_ket \
  --test-enable --test-tags '*/l10n_id_payroll_pph21_bpjs_ket' --stop-after-init
```

Use the project's configured addons path and a disposable database. Confirm the combined bridge regression test is collected and that the run includes both bridge addons before treating this matrix row as complete.

## Supported scope

The first release calculates ordinary PPh 21 for domestic resident permanent and non-permanent employees of private companies, BUMN, and BUMD. It supports tax years 2026 and 2027 and IDR payroll companies.

It does not cover non-residents/PPh 26, government payroll or ASN-specific treatment, non-employee recipients, PPh 21 DTP or other special facilities, THR calculation, foreign-currency calculation, or automatic exchange with another NPWP employer. It does not generate BPA1/BPA2 or bukti potong, export tax reports, submit to Coretax, deposit tax, or file returns. Employers remain responsible for statutory documents and submissions outside this addon.

The tax design follows [PMK 168/2023 (DJP)](https://www.pajak.go.id/id/peraturan/wj1rkowdL2-168-tahun-2023) and the TER framework in [PP 58/2023](https://jdih.kemenkeu.go.id/api/download/e47c3fc4-a912-4bf1-bcad-335fee3f71f8/2023pp058.pdf). Review official rules before publishing a new statutory table version.
