from odoo import fields, models


class BpjsKesOperationHistory(models.Model):
    _name = "l10n.id.bpjs.kes.operation.history"
    _inherit = "l10n.id.bpjs.kes.operation.data"
    _description = "BPJS Kesehatan Operation History"
    _rec_name = "description"

    operation_id = fields.Many2one(
        "l10n.id.bpjs.kes.operation", required=True, ondelete="restrict", index=True,
    )
