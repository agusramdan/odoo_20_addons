from odoo import fields, models


class BpjsKetOperationHistory(models.Model):
    _name = "l10n.id.bpjs.ket.operation.history"
    _inherit = "l10n.id.bpjs.ket.operation.data"
    _description = "BPJS Ketenagakerjaan Operation History"
    _rec_name = "description"

    operation_id = fields.Many2one(
        "l10n.id.bpjs.ket.operation", required=True, ondelete="restrict", index=True,
    )
