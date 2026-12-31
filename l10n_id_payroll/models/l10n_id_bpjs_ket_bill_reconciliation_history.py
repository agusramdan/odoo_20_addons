from odoo import api, fields, models
from odoo.exceptions import UserError


class BpjsKetBillReconciliationHistory(models.Model):
    _name = "l10n.id.bpjs.ket.bill.reconciliation.history"
    _description = "BPJS Ketenagakerjaan Bill Reconciliation History"
    _order = "id"

    reconciliation_id = fields.Many2one(
        "l10n.id.bpjs.ket.bill.reconciliation",
        required=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company", required=True, readonly=True, index=True
    )
    recorded_by_id = fields.Many2one(
        "res.users", required=True, readonly=True, ondelete="restrict"
    )
    recorded_at = fields.Datetime(required=True, readonly=True)
    npp = fields.Char(required=True, readonly=True)
    division = fields.Char(required=True, readonly=True)
    npp_verified = fields.Boolean(readonly=True)
    npp_evidence = fields.Text(readonly=True)
    contribution_month = fields.Date(required=True, readonly=True, index=True)
    bill_reference = fields.Char(required=True, readonly=True)
    bill_date = fields.Date(required=True, readonly=True)
    bill_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    currency_id = fields.Many2one("res.currency", required=True, readonly=True)
    jht_employee_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    jht_employer_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    jkk_employer_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    jkm_employer_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    jp_employee_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    jp_employer_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    adjustment_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    reversal_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    expected_total = fields.Monetary(readonly=True, currency_field="currency_id")
    variance_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    source_payslip_count = fields.Integer(readonly=True)
    variance_reason = fields.Text(readonly=True)
    resolution_status = fields.Selection(
        [
            ("not_required", "No Variance"),
            ("open", "Open"),
            ("in_progress", "In Progress"),
            ("resolved", "Resolved"),
        ], readonly=True,
    )
    resolution_note = fields.Text(readonly=True)
    payment_status = fields.Selection(
        [("unpaid", "Unpaid"), ("paid", "Paid")], readonly=True
    )
    payment_date = fields.Date(readonly=True)
    payment_channel = fields.Char(readonly=True)
    payment_reference = fields.Char(readonly=True)
    payment_receipt = fields.Binary(readonly=True, attachment=True)
    payment_receipt_filename = fields.Char(readonly=True)

    def write(self, values):
        raise UserError(
            self.env._("BPJS bill reconciliation history cannot be changed.")
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_history_deletion(self):
        raise UserError(
            self.env._("BPJS bill reconciliation history cannot be deleted.")
        )
