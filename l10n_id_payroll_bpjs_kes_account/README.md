# BPJS Kesehatan Accounting

`l10n_id_payroll_bpjs_kes_account` is the optional accounting bridge for the
BPJS Kesehatan payroll addon. It depends on `l10n_id_payroll_bpjs_kes` and
`payroll_account`; it installs automatically when both are installed. BPJS
payroll calculation does not require this bridge.

## Configure a company

An Accounting Manager selects **BPJS Kesehatan Accounting** on the company
form:

- **Do not post BPJS amounts** omits BPJS-specific amounts from new payroll
  journal entries while other payroll accounting remains active.
- **Post BPJS amounts** requires both a debit and a credit account for each
  applicable BPJS salary rule in the company's **BPJS Kesehatan Account
  Mappings**. Select accounts available to the company. The addon does not
  prescribe chart-of-account numbers.

The choice is per company. Leaving it unset blocks confirmation of a BPJS
payslip. When enabled, missing account pairs also block confirmation.

## Refunds and replacement

The bridge records original BPJS journal postings against the payslip. A
refund reverses the original BPJS accounts and amounts even after account
mappings or the company posting choice change. A refund of a contribution
that had no BPJS-specific posting does not create a BPJS accounting reversal.

Before replacing an accounted BPJS contribution or recalculating an accounted
payslip in place, cancel the original payroll journal entry or fully reverse
it and post the reversal. A draft reversal does not release the safeguard.

For the end-to-end payroll setup, reviews, adjustments, refund flow, and
reconciliation, see the [BPJS Kesehatan payroll guide](../l10n_id_payroll_bpjs_kes/README.md).
