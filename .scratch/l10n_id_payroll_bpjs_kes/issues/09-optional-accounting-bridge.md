# 09. Optional BPJS accounting bridge

Status: resolved
Type: task
Blocked by: 07

## Goal

Introduce **l10n_id_payroll_bpjs_kes_account** so companies can post BPJS amounts and reverse the original BPJS journal postings safely.

## Scope

- Depend on **l10n_id_payroll_bpjs_kes** and **payroll_account**, and install automatically when both dependencies are present.
- Require each company to choose explicitly whether BPJS-specific amounts are posted. An unset choice blocks BPJS payslip confirmation.
- When enabled, require both debit and credit accounts for applicable BPJS salary rules and use company-configured mappings. Do not prescribe chart-of-account numbers.
- When disabled, omit BPJS-specific salary-rule lines on new payslips while allowing other payroll accounting to continue; other lines can still reflect net-pay effects.
- Record traceability to the original BPJS journal postings. Refund using original accounts and amounts even if account mappings or the company's BPJS accounting mode change.
- If the original had BPJS postings, reverse them even after posting is disabled; if it had none, do not create a BPJS accounting reversal merely because posting was later enabled.
- Before an accounted contribution is replaced, or an accounted payslip is recalculated and confirmed in place, require the original payroll journal entry to be canceled or fully reversed with the reversal posted. Preserve posting history and the one-active-contribution invariant.

## Acceptance checks

- The main BPJS addon works without the accounting addon. With both dependencies installed, the bridge is available and each company can select its own mode.
- An unset mode or missing required account pair blocks confirmation with a clear message. Enabled mode creates the expected company-specific BPJS journal lines.
- Disabled mode omits BPJS-specific lines for new payslips without disabling other payroll accounting.
- A refund reverses the original BPJS accounts and amounts after mappings change or the company disables posting.
- Refunding an originally unposted BPJS contribution does not invent BPJS reversal lines after the company enables posting.
- A replacement or in-place recalculation cannot produce a second posted payroll entry while the original is still active or its reversal is only a draft, including with a hash-restricted journal.
- Accounting settings and posting history remain isolated by company.

## Tests

Use the full Odoo payroll and accounting workflow on an isolated test database. Cover installation and auto-install, company modes, account pairs, original-posting traceability, mode and mapping changes, refunds, cancellations, posted reversals, and in-place recalculation.

Reference: [full specification](../spec.md) and [accounting reversal decision](../../../docs/adr/0005-preserve-bpjs-accounting-on-reversal.md).

## Answer

- Fast-forward merged commit `51fc9ff4b310b97ea8ed731424467677489a6d8d` into `20.0-bpjs-kesehatan-integration-03d3ncrq`.
- Added the optional `l10n_id_payroll_bpjs_kes_account` bridge, depending on `l10n_id_payroll_bpjs_kes` and `payroll_account`, with auto-install enabled. Each company chooses whether BPJS-specific amounts are posted and configures applicable account pairs. The bridge traces its BPJS entries and reverses the original posted accounts and amounts, while guarding cancellation, replacement, and in-place recalculation until the prior payroll posting is canceled or fully reversed and posted.
- Implementer-reported native bridge verification: auto-install was true; 10 selected bridge tests, exit 0, zero failures or errors. Implementer-reported native core-only verification: 49 post-tests, exit 0, zero failures or errors. Logs were not retained, so these results could not be independently re-opened.
