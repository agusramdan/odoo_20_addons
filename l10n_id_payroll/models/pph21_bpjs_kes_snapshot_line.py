from odoo import fields, models


class L10nIdPayrollPph21CalculationSnapshotLine(models.Model):
    _inherit = "l10n.id.payroll.pph21.calculation.snapshot.line"

    bpjs_result_kind = fields.Selection(
        selection=[
            ("standard_employee", "Standard employee contribution"),
            ("standard_employer", "Standard employer contribution"),
            ("additional_family_employee", "Additional-family employee contribution"),
            ("adjustment_employee", "Employee contribution adjustment"),
            ("adjustment_employer", "Employer contribution adjustment"),
            (
                "adjustment_additional_family_employee",
                "Additional-family employee contribution adjustment",
            ),
        ],
        string="BPJS Kesehatan Result",
        readonly=True,
        index=True,
    )
    source_employee_id = fields.Many2one(
        "hr.employee", readonly=True, ondelete="restrict", index=True
    )
    source_company_id = fields.Many2one(
        "res.company", readonly=True, ondelete="restrict", index=True
    )
    bpjs_contribution_month = fields.Date(
        string="BPJS Contribution Month", readonly=True, index=True
    )
    bpjs_reporting_month = fields.Date(
        string="BPJS Reporting Month", readonly=True, index=True
    )
    bpjs_is_reversal = fields.Boolean(string="BPJS Reversal", readonly=True)
    bpjs_adjustment_details = fields.Json(
        string="BPJS Adjustment Context", readonly=True
    )
