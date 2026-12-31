from odoo import fields, models


class L10nIdPayrollPph21EmployeeProfile(models.Model):
    _inherit = "l10n.id.payroll.pph21.employee.profile"

    employee_category = fields.Selection(
        [
            ("permanent", "Permanent"),
            ("non_permanent", "Non-Permanent"),
        ],
        string="Employee Category",
        copy=False,
        help="HR-reviewed PPh 21 employee category for this tax year. It is not "
        "derived from the contract.",
    )


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_pph21_payment_method = fields.Selection(
        [
            ("monthly", "Monthly"),
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("unit", "By Unit"),
            ("job_completion", "By Job Completion"),
        ],
        string="PPh 21 Payment Method",
        copy=False,
        help="The explicit payment method used for PPh 21. It is not derived from "
        "payroll period dates.",
    )

    l10n_id_pph21_payment_method_source = fields.Char(
        string="Payment Pattern Evidence",
        copy=False,
        groups="l10n_id_payroll.group_pph21_user",
        help="Document the payroll schedule or agreement supporting this payment pattern.",
    )
