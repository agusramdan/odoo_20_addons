# Use OCA country prefixes for Indonesian payroll add-ons

The Indonesian payroll add-ons use the `l10n_id_` prefix, following the OCA localization convention `l10n_CC_`, where `CC` is the ISO country code. The foundation is `l10n_id_payroll`; its current business add-on is `l10n_id_payroll_bpjs_kes`, with the optional accounting bridge `l10n_id_payroll_bpjs_kes_account`. Future add-ons are named `l10n_id_payroll_bpjs_ket`, `l10n_id_payroll_pph21`, and `l10n_id_payroll_thr`.

This corrects the technical names before the suite's first publication. Development databases created under the previous names must be recreated to use these add-ons; no in-place migration is provided for the pre-release names. Any technical rename after publication must include a migration plan and the required migration scripts.

Reference: [OCA Contribution Guidelines, module naming and migration](https://github.com/OCA/odoo-community.org/blob/master/website/Contribution/CONTRIBUTING.rst).
