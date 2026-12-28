from odoo import api, fields, models

_BPJS_KES_RESULT_KINDS = [
    ("standard_employee", "Standard employee contribution"),
    ("standard_employer", "Standard employer contribution"),
    ("additional_family_employee", "Additional-family employee contribution"),
    ("adjustment_employee", "Employee contribution adjustment"),
    ("adjustment_employer", "Employer contribution adjustment"),
    (
        "adjustment_additional_family_employee",
        "Additional-family employee contribution adjustment",
    ),
]
_PPH21_CLASSIFICATIONS = [
    ("taxable_income", "Taxable Income"),
    ("non_taxable_income", "Non-Taxable Income"),
    ("permitted_deduction", "Legally Permitted Deduction"),
    ("outside_pph21", "Outside PPh 21"),
]


class L10nIdPayrollPph21BpjsKesClassification(models.Model):
    _name = "l10n.id.payroll.pph21.bpjs.kes.classification"
    _description = "PPh 21 BPJS Kesehatan Result Treatment"
    _order = "employee_category, payment_method, bpjs_result_kind, id"

    _unique_result_treatment = models.UniqueIndex(
        "(employee_category, payment_method, bpjs_result_kind)",
        "A BPJS Kesehatan result can have only one PPh treatment for each employee "
        "category and payment method.",
    )

    employee_category = fields.Selection(
        [("permanent", "Permanent"), ("non_permanent", "Non-Permanent")],
        required=True,
        index=True,
    )
    payment_method = fields.Selection(
        [
            ("monthly", "Monthly"),
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("unit", "By Unit"),
            ("job_completion", "By Job Completion"),
        ],
        required=True,
        index=True,
    )
    bpjs_result_kind = fields.Selection(
        _BPJS_KES_RESULT_KINDS, required=True, index=True
    )
    classification = fields.Selection(_PPH21_CLASSIFICATIONS, required=True)
    active = fields.Boolean(default=True)

    @api.model
    def _get_for_result(self, employee_category, payment_method, bpjs_result_kind):
        return self.search(
            [
                ("employee_category", "=", employee_category),
                ("payment_method", "=", payment_method),
                ("bpjs_result_kind", "=", bpjs_result_kind),
                ("active", "=", True),
            ],
            limit=1,
        )
