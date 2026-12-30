# BPJS Kesehatan operations

Install `l10n_id_payroll_bpjs_kes_operations` with `l10n_id_payroll_bpjs_kes`.
HR officers and BPJS Kesehatan administrators can open **Payroll > BPJS
Kesehatan Operations** to track employer and participant enrollment, participant
data updates, and wage changes. The BPJS administrator role does not grant
payroll access. Records and history follow each user's allowed companies and
employee access.

Create an operation with its effective date, responsible user, description, and
source evidence reference. Select an employee for participant operations; an
employer operation does not need an employee. A wage change requires a positive
monthly IDR wage. The operation type, employee, and company are fixed after
creation.

For participant-data and wage changes, the deadline is seven days after the
entered effective date, based on Article 26(2) of Perpres 117/2026. Use the
date the worker's data changed as the effective date. Odoo does not adjust the
displayed date for weekends or holidays.

Submit the information in the agency portal yourself. Enter the agency
reference and evidence, then record submission, validation, and finalization
in Odoo. Update portal evidence as outcomes arrive; each save adds a history
snapshot. Rejected and finalized records are closed. Odoo does not connect to
BPJS or initiate payment.

The seven-day rule is described in the official [Perpres 117/2026, Article
26(2)](https://jdih.setneg.go.id/api/hukumproduk/pdf?f=Salinan+Perpres+Nomor+117+Tahun+2026.pdf&fl=P20672&l=uploads).
