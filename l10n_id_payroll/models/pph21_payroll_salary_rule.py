from odoo import fields, models


class PayrollSalaryRule(models.Model):
    _inherit = "payroll.salary.rule"

    l10n_id_pph21_classification = fields.Selection(
        selection=[
            ("taxable_income", "Taxable Income"),
            ("non_taxable_income", "Non-Taxable Income"),
            ("permitted_deduction", "Legally Permitted Deduction"),
            ("outside_pph21", "Outside PPh 21"),
        ],
        string="PPh 21 Classification",
        copy=True,
        help=(
            "Classify this rule's result for PPh 21. Leave it unset until reviewed; "
            "Outside PPh 21 is an explicit exclusion."
        ),
    )
    l10n_id_pph21_result_kind = fields.Selection(
        [("withholding", "PPh 21 Withholding")],
        string="PPh 21 Result",
        copy=True,
        index=True,
    )
    l10n_id_pph26_result_kind = fields.Selection(
        [("withholding", "PPh 26 Withholding")],
        string="PPh 26 Result",
        copy=True,
        index=True,
    )
