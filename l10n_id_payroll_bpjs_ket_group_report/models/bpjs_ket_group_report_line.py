from odoo import fields, models


class BpjsKetGroupReportLine(models.TransientModel):
    _name = "l10n.id.bpjs.ket.group.report.line"
    _description = "Cross-company BPJS Ketenagakerjaan Report Row"
    _order = "source_company_id, employee_name, contribution_month, id"
    _rec_name = "source_payslip_reference"

    wizard_id = fields.Many2one(
        "l10n.id.bpjs.ket.group.report", required=True, ondelete="cascade", index=True
    )
    source_company_id = fields.Integer(required=True, readonly=True)
    source_company_name = fields.Char(readonly=True)
    branch_reference = fields.Char(readonly=True)
    employee_name = fields.Char(readonly=True)
    source_employee_id = fields.Integer(readonly=True)
    bpjs_ketenagakerjaan_npp = fields.Char(readonly=True)
    bpjs_ketenagakerjaan_division = fields.Char(readonly=True)
    reporting_month = fields.Date(readonly=True)
    contribution_month = fields.Date(readonly=True)
    source_payslip_id = fields.Integer(readonly=True)
    source_payslip_reference = fields.Char(readonly=True)
    source_record_kind = fields.Selection(
        [("payslip_line", "Finalized payslip result"), ("adjustment", "Adjustment")],
        readonly=True,
    )
    source_record_id = fields.Integer(readonly=True)
    source_record_reference = fields.Char(readonly=True)
    source_result_kind = fields.Char(readonly=True)
    program = fields.Selection(
        [("jht", "JHT"), ("jkk", "JKK"), ("jkm", "JKM"), ("jp", "JP")],
        readonly=True,
    )
    share = fields.Selection(
        [("employee", "Employee"), ("employer", "Employer")], readonly=True
    )
    transaction_kind = fields.Selection(
        [
            ("contribution", "Contribution"),
            ("reversal", "Reversal"),
            ("adjustment", "Adjustment"),
            ("adjustment_reversal", "Adjustment reversal"),
        ],
        readonly=True,
    )
    reverses_reference = fields.Char(readonly=True)
    amount = fields.Monetary(currency_field="currency_id", readonly=True)
    currency_id = fields.Many2one("res.currency", required=True, readonly=True)
