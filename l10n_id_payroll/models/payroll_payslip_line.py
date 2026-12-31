from odoo import fields, models


class PayrollPayslipLine(models.Model):
    _inherit = "payroll.payslip.line"

    l10n_id_currency_id = fields.Many2one(
        "res.currency", related="contract_id.currency_id"
    )
    l10n_id_full_monthly_amount = fields.Monetary(
        string="Full Monthly Entitlement",
        currency_field="l10n_id_currency_id",
        readonly=True,
        copy=True,
    )
    l10n_id_bpjs_kes_result_kind = fields.Selection(
        selection=[
            ("standard_employee", "Standard employee contribution"),
            ("standard_employer", "Standard employer contribution"),
            ("additional_family_employee", "Additional-family employee contribution"),
            ("adjustment_employee", "Employee contribution adjustment"),
            ("adjustment_employer", "Employer contribution adjustment"),
            (
                "adjustment_additional_family_employee",
                "Additional-family contribution adjustment",
            ),
        ],
        string="BPJS Kesehatan Result",
        readonly=True,
        copy=True,
        index=True,
    )
    l10n_id_bpjs_kes_company_id = fields.Many2one(
        "res.company", string="BPJS Employer", readonly=True, index=True, copy=True
    )
    l10n_id_bpjs_kes_contribution_month = fields.Date(
        string="BPJS Contribution Month", readonly=True, index=True, copy=True
    )
