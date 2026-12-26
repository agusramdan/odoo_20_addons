from odoo import fields, models


class PayrollPayslipLine(models.Model):
    _inherit = "payroll.payslip.line"

    l10n_id_bpjs_kes_company_id = fields.Many2one(
        "res.company", string="BPJS Employer", readonly=True, index=True, copy=True
    )
    l10n_id_bpjs_kes_contribution_month = fields.Date(
        string="BPJS Contribution Month", readonly=True, index=True, copy=True
    )
