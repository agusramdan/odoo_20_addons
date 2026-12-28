from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    l10n_id_payroll_pph21_employer_mapping_ids = fields.One2many(
        "l10n.id.payroll.pph21.employer.mapping",
        "company_id",
        string="PPh 21 Employer Mappings",
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
