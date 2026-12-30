# BPJS Ketenagakerjaan operations

Install `l10n_id_payroll_bpjs_ket_operations` with the Community BPJS
Ketenagakerjaan payroll addon. Open **Payroll > BPJS Ketenagakerjaan
Operations** as an HR officer or BPJS Ketenagakerjaan Administrator.
The latter group grants operations access within allowed companies.
Worker records also require access to the corresponding employee.

1. Select the company and operation. Enter the effective date, responsible
   user, change description and a source document reference. For worker
   changes select the employee. Record the new monthly IDR wage for wage
   changes. The company, operation type and employee are fixed on first save.
2. Copy the NPP and division exactly from the employer's agency records,
   including leading zeros. For initial employer registration these may be
   entered after submission and must be present by validation.
3. Leave the deadline empty unless you have verified a current BPJS
   Ketenagakerjaan rule or agency instruction for this operation. Enter
   the verified date, cite the source and calculation, and tick the
   verification box. Check the applicable trigger and working calendar.
   Odoo records the operator's verification and does no date calculation.
4. Submit manually in the agency portal. Enter the agency reference and
   portal evidence, then choose **Record Submission**. Update the evidence
   with each outcome. Record validation and finalization, or rejection.
   Use references to controlled records. Never enter portal credentials.
5. Review **Operation History** for the user, time and evidence on each save.
   Finalized and rejected records are closed. Record a correction separately
   and cite the earlier agency reference in its description.

This workflow leaves payroll, participation records, bills and payments
unchanged. It has no portal connection or file exchange.
