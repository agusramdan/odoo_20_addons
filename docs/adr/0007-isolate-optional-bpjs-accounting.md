# Isolate optional BPJS accounting

Status: superseded by ADR-0010. This historical decision placed the integration in a separate addon; the current release places it in `l10n_id_payroll_account` under the two-addon boundary.

The BPJS payroll calculation must work without accounting, while companies that post BPJS amounts need account validation and traceable reversals. A companion addon, `l10n_id_payroll_bpjs_kes_account`, will be automatically installed when both the BPJS payroll addon and `payroll_account` are present. Each company explicitly chooses whether BPJS amounts are posted, allowing payroll-only and accounting configurations to coexist in the same database.
