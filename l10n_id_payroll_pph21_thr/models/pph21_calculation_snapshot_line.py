from odoo import api, fields, models
from odoo.exceptions import ValidationError


class L10nIdPayrollPph21CalculationSnapshotLine(models.Model):
    _inherit = "l10n.id.payroll.pph21.calculation.snapshot.line"

    source_kind = fields.Selection(
        [("salary_rule", "Salary Rule"), ("thr_result", "THR Result")],
        required=True,
        default="salary_rule",
    )
    thr_result_kind = fields.Selection(
        [("thr_amount", "THR Allowance")],
    )
    thr_source_company_id = fields.Many2one("res.company", ondelete="restrict")
    thr_event_reference = fields.Integer()
    thr_payslip_reference = fields.Integer()
    thr_snapshot_reference = fields.Integer()

    @api.constrains(
        "source_kind",
        "thr_result_kind",
        "thr_source_company_id",
        "thr_event_reference",
        "thr_payslip_reference",
        "thr_snapshot_reference",
    )
    def _check_thr_source_provenance(self):
        for line in self:
            if line.source_kind == "thr_result" and not all(
                (
                    line.thr_result_kind,
                    line.thr_source_company_id,
                    line.thr_event_reference,
                    line.thr_payslip_reference,
                    line.thr_snapshot_reference,
                )
            ):
                raise ValidationError(
                    self.env._(
                        "A PPh 21 THR source must retain its result kind, paying "
                        "company, event, payslip, and THR snapshot references."
                    )
                )
