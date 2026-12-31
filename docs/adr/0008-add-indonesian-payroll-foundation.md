# Add a shared Indonesian payroll foundation

Status: superseded by ADR-0010. This historical decision used a separate BPJS Kesehatan addon; the current release places non-accounting BPJS capabilities in `l10n_id_payroll`.

The first Indonesian payroll feature is BPJS Kesehatan, and its fixed-allowance entitlements and regional minimum-wage references can also serve other Indonesian payroll features. `l10n_id_payroll` will own these shared concepts and depend on `payroll`; `l10n_id_payroll_bpjs_kes` will depend on that foundation and own BPJS Kesehatan rules. The optional accounting bridge remains separate, so the payroll foundation does not require the Indonesian accounting localization.
