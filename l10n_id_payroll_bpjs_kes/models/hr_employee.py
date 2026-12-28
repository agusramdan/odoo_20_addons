from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    l10n_id_bpjs_kes_month_review_ids = fields.One2many(
        "l10n.id.bpjs.kes.month.review",
        "employee_id",
        string="BPJS Contribution Month Reviews",
        copy=False,
    )
