from odoo import fields, models


class PayrollSalaryRule(models.Model):
    _inherit = "payroll.salary.rule"

    l10n_id_fixed_allowance_results = fields.Boolean(
        string="Named Fixed Allowance Results",
        help="Read full monthly entitlements from the employee contract and show "
        "each allowance as its own payslip result.",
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
        copy=True,
        index=True,
    )

    def _compute_rule(self, localdict):
        result = super()._compute_rule(localdict)
        if self.l10n_id_fixed_allowance_results:
            allowances = self.env["l10n.id.payroll.fixed.allowance"].search(
                [("version_id", "=", localdict["contract"].id)]
            )
            result["amount"] = sum(allowances.mapped("monthly_amount"))
        return result
