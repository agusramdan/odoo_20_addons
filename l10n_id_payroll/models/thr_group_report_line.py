from odoo import fields, models


class ThrGroupReportLine(models.TransientModel):
    _name = "l10n.id.thr.group.report.line"
    _description = "Cross-company THR Keagamaan Report Row"
    _order = "source_company_id, source_event_date, employee_name, id"
    _rec_name = "source_payslip_reference"

    wizard_id = fields.Many2one(
        "l10n.id.thr.group.report", required=True, ondelete="cascade", index=True
    )
    source_company_id = fields.Integer(required=True, readonly=True)
    source_company_name = fields.Char(readonly=True)
    branch_reference = fields.Char(readonly=True)
    source_employee_id = fields.Integer(readonly=True)
    employee_name = fields.Char(readonly=True)
    holiday_year = fields.Integer(readonly=True)
    source_event_id = fields.Integer(readonly=True)
    source_event_name = fields.Char(readonly=True)
    source_event_date = fields.Date(readonly=True)
    source_payslip_id = fields.Integer(readonly=True)
    source_payslip_reference = fields.Char(readonly=True)
    source_snapshot_id = fields.Integer(readonly=True)
    source_result_kind = fields.Selection(
        [("thr_amount", "THR Keagamaan Result")], readonly=True
    )
    transaction_kind = fields.Selection(
        [("result", "Finalized THR Result"), ("refund", "THR Refund")],
        readonly=True,
    )
    service_start_date = fields.Date(readonly=True)
    service_end_date = fields.Date(readonly=True)
    completed_service_months = fields.Integer(readonly=True)
    continued_service_transfer = fields.Boolean(readonly=True)
    transfer_prior_employer = fields.Char(readonly=True)
    transfer_prior_service_start_date = fields.Date(readonly=True)
    transfer_prior_service_end_date = fields.Date(readonly=True)
    transfer_continuity_evidence = fields.Text(readonly=True)
    transfer_prior_thr_paid = fields.Boolean(readonly=True)
    amount = fields.Monetary(currency_field="currency_id", readonly=True)
    currency_id = fields.Many2one("res.currency", required=True, readonly=True)
