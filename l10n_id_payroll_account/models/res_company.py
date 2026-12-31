from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    l10n_id_bpjs_kes_accounting_mode = fields.Selection(
        [
            ("disabled", "Do not post BPJS amounts"),
            ("enabled", "Post BPJS amounts"),
        ],
        string="BPJS Kesehatan Accounting",
        copy=False,
    )
    l10n_id_bpjs_kes_account_mapping_ids = fields.One2many(
        "l10n.id.bpjs.kes.account.mapping",
        "company_id",
        string="BPJS Kesehatan Account Mappings",
    )
