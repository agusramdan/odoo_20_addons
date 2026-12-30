# Statutory employer mapping and access

Install `l10n_id_payroll_statutory_reporting` with the Indonesian payroll
foundation. The companion does not install BPJS, THR, accounting, or another
payroll feature. Assign **Statutory Reporting User** only to staff who need a
verified program scope. **Statutory Reporting Manager** reviews employer and
company mappings, program identities, and access assignments.

Review the legal employer and its evidence first. Add each Odoo company or
branch only after confirming that it belongs to that legal employer. A shared
NPWP, corporate parent, brand, or payroll service is not enough. A separate
subsidiary remains a separate employer. Then verify each company mapping and
create a separate program scope using the current agency identity:

- BPJS Kesehatan: confirmed employer account and reviewed company mappings.
- BPJS Ketenagakerjaan: exact NPP and division, kept as the program reporting
  unit.
- THR: employer relationship reference and HR-reviewed continuity evidence.
  Do not store religion in this mapping.

Only a complete, verified scope can receive active user assignments. Changing
its employer, identity, company mappings, or evidence returns it to unverified
and deactivates its assignments. Managers must review it again and create a
fresh assignment with evidence. Reporting users can read only verified scopes
assigned to them and their mapped employer/company detail. The role does not
add payroll or employee-record access and does not change ordinary
company-scoped payroll access.

All review, identity, and assignment changes use Odoo chatter tracking. Keep
evidence fields to references to controlled source records; do not place
credentials or unnecessary worker personal data here.
