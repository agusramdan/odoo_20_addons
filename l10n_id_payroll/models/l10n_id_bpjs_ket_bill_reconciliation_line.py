from odoo import api, fields, models
from odoo.exceptions import UserError


class BpjsKetBillReconciliationLine(models.Model):
    _name = "l10n.id.bpjs.ket.bill.reconciliation.line"
    _description = "BPJS Ketenagakerjaan Bill Reconciliation Source"
    _order = "source_kind, program, share, id"

    reconciliation_id = fields.Many2one(
        "l10n.id.bpjs.ket.bill.reconciliation",
        required=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    currency_id = fields.Many2one(
        related="reconciliation_id.currency_id", related_sudo=False, readonly=True
    )
    source_kind = fields.Selection(
        [
            ("component", "Finalized Component"),
            ("adjustment", "Adjustment"),
            ("reversal", "Reversal"),
        ], required=True, readonly=True, index=True,
    )
    program = fields.Selection(
        [("jht", "JHT"), ("jkk", "JKK"), ("jkm", "JKM"), ("jp", "JP")],
        required=True, readonly=True, index=True,
    )
    share = fields.Selection(
        [("employee", "Employee"), ("employer", "Employer")],
        required=True, readonly=True, index=True,
    )
    amount = fields.Monetary(required=True, readonly=True, currency_field="currency_id")
    source_reference = fields.Char(required=True, readonly=True)
    reason = fields.Text(readonly=True)

    def write(self, values):
        raise UserError(self.env._("BPJS bill source details cannot be changed."))

    @api.ondelete(at_uninstall=False)
    def _prevent_line_deletion(self):
        raise UserError(self.env._("BPJS bill source details cannot be deleted."))
