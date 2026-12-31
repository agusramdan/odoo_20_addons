from odoo import api, fields, models
from odoo.exceptions import UserError

_SNAPSHOT_CREATE_TOKEN = object()


class L10nIdPayrollThrCalculationSnapshot(models.Model):
    _name = "l10n.id.payroll.thr.calculation.snapshot"
    _description = "THR Payslip Calculation Snapshot"
    _order = "confirmed_at desc, id desc"

    payslip_id = fields.Many2one(
        "payroll.payslip",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    result_kind = fields.Selection(
        [("thr_amount", "THR Allowance")],
        required=True,
        default="thr_amount",
        readonly=True,
    )
    event_id = fields.Many2one(
        "l10n.id.payroll.thr.event",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    event_name = fields.Char(required=True, readonly=True)
    holiday_year = fields.Integer(required=True, readonly=True)
    event_date = fields.Date(required=True, index=True, readonly=True)
    payment_deadline = fields.Date(required=True, readonly=True)
    event_revision = fields.Integer(required=True, readonly=True)
    event_review_evidence = fields.Text(readonly=True)
    event_reviewed_by_id = fields.Many2one(
        "res.users", ondelete="restrict", readonly=True
    )
    assignment_id = fields.Many2one(
        "l10n.id.payroll.thr.assignment",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    assignment_alternate_date = fields.Date(readonly=True)
    assignment_review_evidence = fields.Text(readonly=True)
    assignment_agreement_evidence = fields.Text(readonly=True)
    assignment_reviewed_by_id = fields.Many2one(
        "res.users", ondelete="restrict", readonly=True
    )
    assignment_reviewed_at = fields.Datetime(readonly=True)
    assignment_reviewed_event_revision = fields.Integer(required=True, readonly=True)
    employee_id = fields.Many2one(
        "hr.employee",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    contract_id = fields.Many2one(
        "hr.version",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        ondelete="restrict",
        readonly=True,
    )
    wage_review_id = fields.Many2one(
        "l10n.id.payroll.thr.wage.review",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    wage_reviewed_by_id = fields.Many2one(
        "res.users", required=True, ondelete="restrict", readonly=True
    )
    wage_reviewed_at = fields.Datetime(required=True, readonly=True)
    contract_type = fields.Selection(
        [("pkwtt", "PKWTT"), ("pkwt", "PKWT")], required=True, readonly=True
    )
    contract_start_date = fields.Date(required=True, readonly=True)
    contract_end_date = fields.Date(readonly=True)
    termination_date = fields.Date(readonly=True)
    service_start_date = fields.Date(required=True, readonly=True)
    service_end_date = fields.Date(required=True, readonly=True)
    transfer_service_values = fields.Json(required=True, readonly=True)
    monthly_wage = fields.Monetary(currency_field="currency_id", readonly=True)
    wage_basis_method = fields.Char(required=True, readonly=True)
    wage_source_values = fields.Json(required=True, readonly=True)
    policy_id = fields.Many2one(
        "l10n.id.payroll.thr.employer.policy",
        required=True,
        index=True,
        ondelete="restrict",
        readonly=True,
    )
    policy_name = fields.Char(required=True, readonly=True)
    policy_source_type = fields.Char(required=True, readonly=True)
    policy_source_reference = fields.Char(readonly=True)
    policy_version = fields.Char(required=True, readonly=True)
    policy_reviewed_by_id = fields.Many2one(
        "res.users", required=True, ondelete="restrict", readonly=True
    )
    policy_reviewed_at = fields.Datetime(required=True, readonly=True)
    policy_effective_from = fields.Date(required=True, readonly=True)
    policy_effective_to = fields.Date(readonly=True)
    policy_monthly_thr_amount = fields.Monetary(
        currency_field="currency_id", readonly=True
    )
    statutory_amount = fields.Monetary(currency_field="currency_id", readonly=True)
    policy_amount = fields.Monetary(currency_field="currency_id", readonly=True)
    completed_service_months = fields.Integer(required=True, readonly=True)
    formula_version = fields.Char(required=True, readonly=True)
    result_amount = fields.Monetary(currency_field="currency_id", readonly=True)
    created_by_id = fields.Many2one(
        "res.users", required=True, ondelete="restrict", readonly=True
    )
    confirmed_at = fields.Datetime(required=True, readonly=True)

    _one_snapshot_per_payslip = models.UniqueIndex(
        "(payslip_id)", "A THR payslip can have only one calculation snapshot."
    )

    @api.model_create_multi
    def create(self, vals_list):
        if (
            self.env.context.get("_l10n_id_thr_snapshot_create_token")
            is not _SNAPSHOT_CREATE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "THR snapshots can only be created on payslip confirmation."
                )
            )
        return super().create(vals_list)

    def write(self, values):
        raise UserError(
            self.env._("Confirmed THR calculation snapshots cannot be changed.")
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_snapshot_deletion(self):
        raise UserError(self.env._("THR calculation snapshots cannot be deleted."))
