# 01: Define the supported two-addon migration path

**What to build:** Existing employers can identify how their current Indonesian payroll installation will move to the two-addon package while retaining payroll history and posted accounting entries.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Inventory current localized addon names, dependencies, released/installable states, and the capabilities each addon owns.
- [ ] Map each capability to l10n_id_payroll or l10n_id_payroll_account, including shared employer reporting, cross-program bridges, and accounting.
- [ ] Recommend a supported path for unreleased databases and any already released or installed databases, including whether compatibility addons or upgrade scripts are required.
- [ ] Record the selected migration contract and align ADR-0010 and ADR-0011 with the two-addon boundary and supported upgrade commitment.
- [ ] State how the path preserves payroll history, configuration, and posted accounting records.
