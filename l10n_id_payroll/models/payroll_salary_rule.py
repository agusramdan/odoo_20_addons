from odoo import fields, models


class PayrollSalaryRule(models.Model):
    _inherit = "payroll.salary.rule"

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
        copy=True,
        index=True,
    )
