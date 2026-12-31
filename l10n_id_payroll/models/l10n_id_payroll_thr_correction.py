from odoo import api, fields, models
from odoo.exceptions import UserError

_CORRECTION_CREATE_TOKEN = object()


class L10nIdPayrollThrCorrection(models.Model):
    _name = "l10n.id.payroll.thr.correction"
    _description = "THR Payslip Correction History"
    _order = "reviewed_at desc, id desc"

    correction_type = fields.Selection(
        [
            ("cancellation", "Cancellation"),
            ("refund", "Refund"),
            ("replacement", "Replacement"),
        ],
        required=True,
        index=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company", required=True, index=True, ondelete="restrict", readonly=True
    )
    employee_id = fields.Many2one(
        "hr.employee", required=True, index=True, ondelete="restrict", readonly=True
    )
    event_id = fields.Many2one(
        "l10n.id.payroll.thr.event",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    source_payslip_id = fields.Many2one(
        "payroll.payslip",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    source_snapshot_id = fields.Many2one(
        "l10n.id.payroll.thr.calculation.snapshot",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    correction_payslip_id = fields.Many2one(
        "payroll.payslip", index=True, ondelete="restrict", readonly=True
    )
    reason = fields.Text(required=True, readonly=True)
    reviewed_by_id = fields.Many2one(
        "res.users", required=True, ondelete="restrict", readonly=True
    )
    reviewed_at = fields.Datetime(required=True, readonly=True)

    _one_correction_of_each_type_per_source = models.UniqueIndex(
        "(source_payslip_id, correction_type)",
        "A THR payslip can have only one correction of each type.",
    )
    _one_source_per_correction_payslip = models.UniqueIndex(
        "(correction_payslip_id)",
        "A THR correction payslip can only reverse one source payslip.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        if (
            self.env.context.get("_l10n_id_thr_correction_create_token")
            is not _CORRECTION_CREATE_TOKEN
        ):
            raise UserError(
                self.env._("THR correction history is created by the payslip workflow.")
            )
        return super().create(vals_list)

    def write(self, values):
        raise UserError(self.env._("THR correction history cannot be changed."))

    @api.ondelete(at_uninstall=False)
    def _prevent_correction_deletion(self):
        raise UserError(self.env._("THR correction history cannot be deleted."))
