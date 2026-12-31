from odoo import fields, models


class PayrollSalaryRule(models.Model):
    _inherit = "payroll.salary.rule"

    l10n_id_thr_result_kind = fields.Selection(
        [("thr_amount", "THR Allowance")],
        string="THR Result",
        copy=True,
        index=True,
    )
