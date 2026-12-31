from odoo import api, fields, models
from odoo.exceptions import UserError


class BpjsKesBillReconciliationHistory(models.Model):
    _name = "l10n.id.bpjs.kes.bill.reconciliation.history"
    _description = "BPJS Kesehatan Bill Reconciliation History"
    _order = "id"

    reconciliation_id = fields.Many2one(
        "l10n.id.bpjs.kes.bill.reconciliation",
        required=True,
        ondelete="restrict",
        index=True,
    )
    employer_account = fields.Char(required=True, readonly=True)
    employer_account_verified = fields.Boolean(readonly=True)
    account_evidence = fields.Text(readonly=True)
    company_ids = fields.Many2many("res.company", readonly=True)
    currency_id = fields.Many2one("res.currency", required=True, readonly=True)
    contribution_month = fields.Date(required=True, readonly=True, index=True)
    bill_reference = fields.Char(required=True, readonly=True)
    bill_date = fields.Date(required=True, readonly=True)
    bill_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    employee_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    employer_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    additional_family_amount = fields.Monetary(
        readonly=True, currency_field="currency_id"
    )
    adjustment_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    reversal_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    expected_total = fields.Monetary(readonly=True, currency_field="currency_id")
    variance_amount = fields.Monetary(readonly=True, currency_field="currency_id")
    source_payslip_count = fields.Integer(readonly=True)
    variance_reason = fields.Text(readonly=True)
    resolution_status = fields.Selection(
        [
            ("not_required", "No variance"),
            ("open", "Open"),
            ("in_progress", "In Progress"),
            ("resolved", "Resolved"),
        ],
        required=True,
        readonly=True,
    )
    resolution_note = fields.Text(readonly=True)
    payment_status = fields.Selection(
        [("unpaid", "Unpaid"), ("paid", "Paid")], required=True, readonly=True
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
