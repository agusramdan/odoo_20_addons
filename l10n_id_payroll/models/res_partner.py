from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    l10n_id_pph21_recipient_classification_ids = fields.One2many(
        "l10n.id.payroll.pph21.recipient.classification",
        "partner_id",
        string="PPh 21 Recipient Classifications",
        groups="l10n_id_payroll.group_pph21_user",
    )
