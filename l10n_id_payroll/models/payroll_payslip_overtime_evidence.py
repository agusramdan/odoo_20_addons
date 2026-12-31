from odoo import fields, models


class HrPayslip(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_overtime_evidence_ids = fields.One2many(
        "l10n.id.payroll.overtime.evidence",
        "payslip_id",
        string="Overtime Evidence",
        copy=False,
    )
