# 12: Keep Indonesian payroll accounting optional

**What to build:** An accountant can install Indonesian payroll accounting integrations through l10n_id_payroll_account, while companies that only run payroll can use l10n_id_payroll without accounting dependencies.

**Blocked by:** 06: Keep BPJS Kesehatan workflows in the payroll addon

**Status:** ready-for-agent

- [ ] Place Indonesian payroll accounting integrations in l10n_id_payroll_account and keep non-accounting payroll behavior in l10n_id_payroll.
- [ ] Depend on the OCA payroll_account engine only from the accounting addon.
- [ ] Keep the BPJS Kesehatan accounting integration and its company configuration available through the accounting addon.
- [ ] Verify l10n_id_payroll installs and computes payroll without payroll_account or l10n_id_payroll_account.
- [ ] Verify l10n_id_payroll_account installs with OCA payroll_account and preserves accounting behavior.
