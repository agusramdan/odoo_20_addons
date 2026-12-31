from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


_REVIEW_CONTEXT_KEY = "l10n_id_payroll_overtime_evidence_review_token"
_REVIEW_CONTEXT_TOKEN = object()
_REVIEW_FIELDS = frozenset({"state", "reviewed_by_id", "reviewed_at"})
_EVIDENCE_FIELDS = frozenset(
    {
        "payslip_id",
        "instruction",
        "scheduled_start",
        "scheduled_end",
        "actual_start",
        "actual_end",
        "worker_agreement",
        "worker_agreement_at",
        "worker_agreement_reference",
    }
)


class L10nIdPayrollOvertimeEvidence(models.Model):
    _name = "l10n.id.payroll.overtime.evidence"
    _description = "Payroll Overtime Evidence"
    _inherit = ["mail.thread"]
    _order = "period_start desc, id desc"
    _check_company_auto = True

    name = fields.Char(compute="_compute_name", store=True, index=True)
    payslip_id = fields.Many2one(
        "payroll.payslip",
        string="Payroll Record",
        required=True,
        ondelete="restrict",
        check_company=True,
        index=True,
        tracking=True,
    )
    employee_id = fields.Many2one(
        "hr.employee",
        related="payslip_id.employee_id",
        related_sudo=False,
        string="Worker",
        store=True,
        readonly=True,
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="payslip_id.company_id",
        related_sudo=False,
        store=True,
        readonly=True,
        index=True,
    )
    period_start = fields.Date(
        related="payslip_id.date_from",
        related_sudo=False,
        string="Payroll Period Start",
        store=True,
        readonly=True,
        index=True,
    )
    period_end = fields.Date(
        related="payslip_id.date_to",
        related_sudo=False,
        string="Payroll Period End",
        store=True,
        readonly=True,
    )
    instruction = fields.Text(string="Overtime Instruction", tracking=True)
    scheduled_start = fields.Datetime(string="Scheduled Start", tracking=True)
    scheduled_end = fields.Datetime(string="Scheduled End", tracking=True)
    actual_start = fields.Datetime(string="Actual Start", tracking=True)
    actual_end = fields.Datetime(string="Actual End", tracking=True)
    worker_agreement = fields.Selection(
        [
            ("pending", "Not Recorded"),
            ("agreed", "Agreed"),
            ("declined", "Declined"),
        ],
        string="Worker Agreement",
        required=True,
        default="pending",
        tracking=True,
    )
    worker_agreement_at = fields.Datetime(
        string="Agreement Recorded At",
        tracking=True,
    )
    worker_agreement_reference = fields.Char(
        string="Agreement Evidence Reference",
        tracking=True,
    )
    missing_evidence = fields.Char(compute="_compute_evidence_status")
    evidence_status = fields.Selection(
        [
            ("incomplete", "Incomplete"),
            ("complete", "Complete"),
        ],
        compute="_compute_evidence_status",
        string="Evidence",
    )
    state = fields.Selection(
        [
            ("draft", "To Review"),
            ("reviewed", "Reviewed"),
        ],
        default="draft",
        required=True,
        readonly=True,
        copy=False,
        tracking=True,
        index=True,
    )
    reviewed_by_id = fields.Many2one(
        "res.users",
        string="Reviewed By",
        readonly=True,
        copy=False,
        tracking=True,
    )
    reviewed_at = fields.Datetime(
        string="Reviewed At",
        readonly=True,
        copy=False,
        tracking=True,
    )

    @api.depends("employee_id.name", "period_start")
    def _compute_name(self):
        for evidence in self:
            worker = evidence.employee_id.name or evidence.payslip_id.name
            period = (
                fields.Date.to_string(evidence.period_start)
                if evidence.period_start
                else self.env._("Unassigned period")
            )
            evidence.name = self.env._("%s overtime on %s") % (worker, period)

    @api.depends(
        "instruction",
        "scheduled_start",
        "scheduled_end",
        "actual_start",
        "actual_end",
        "worker_agreement",
        "worker_agreement_at",
        "worker_agreement_reference",
    )
    def _compute_evidence_status(self):
        for evidence in self:
            missing = []
            if not evidence.instruction or not evidence.instruction.strip():
                missing.append(self.env._("Overtime instruction"))
            if not evidence.scheduled_start or not evidence.scheduled_end:
                missing.append(self.env._("Scheduled time"))
            if not evidence.actual_start or not evidence.actual_end:
                missing.append(self.env._("Actual time"))
            if (
                evidence.worker_agreement != "agreed"
                or not evidence.worker_agreement_at
                or not evidence.worker_agreement_reference
                or not evidence.worker_agreement_reference.strip()
            ):
                missing.append(self.env._("Worker agreement"))
            evidence.missing_evidence = ", ".join(missing)
            evidence.evidence_status = "incomplete" if missing else "complete"

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            if (
                values.get("state", "draft") != "draft"
                or values.get("reviewed_by_id")
                or values.get("reviewed_at")
            ):
                raise UserError(
                    self.env._("New overtime evidence must start in To Review.")
                )
        return vals_list

    @api.constrains(
        "scheduled_start",
        "scheduled_end",
        "actual_start",
        "actual_end",
    )
    def _check_time_ranges(self):
        for evidence in self:
            if (
                evidence.scheduled_start
                and evidence.scheduled_end
                and evidence.scheduled_end <= evidence.scheduled_start
            ):
                raise ValidationError(
                    self.env._("Scheduled overtime end must be later than its start.")
                )
            if (
                evidence.actual_start
                and evidence.actual_end
                and evidence.actual_end <= evidence.actual_start
            ):
                raise ValidationError(
                    self.env._("Actual overtime end must be later than its start.")
                )

    def write(self, vals):
        vals = dict(vals)
        if (
            _REVIEW_FIELDS.intersection(vals)
            and self.env.context.get(_REVIEW_CONTEXT_KEY) is not _REVIEW_CONTEXT_TOKEN
        ):
            raise UserError(
                self.env._("Review state and review metadata use the review action.")
            )
        if _EVIDENCE_FIELDS.intersection(vals) and self.filtered(
            lambda evidence: evidence.state == "reviewed"
        ):
            vals.update(
                {
                    "state": "draft",
                    "reviewed_by_id": False,
                    "reviewed_at": False,
                }
            )
            self = self.with_context({_REVIEW_CONTEXT_KEY: _REVIEW_CONTEXT_TOKEN})
        return super().write(vals)

    def action_review(self):
        self.check_access("write")
        for evidence in self:
            if evidence.state == "reviewed":
                continue
            if evidence.missing_evidence:
                raise UserError(
                    self.env._(
                        "Complete the overtime evidence before reviewing it. "
                        "Missing evidence: %s"
                    )
                    % evidence.missing_evidence
                )
        records_to_review = self.filtered(lambda evidence: evidence.state != "reviewed")
        if records_to_review:
            records_to_review.with_context(
                {_REVIEW_CONTEXT_KEY: _REVIEW_CONTEXT_TOKEN}
            ).write(
                {
                    "state": "reviewed",
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )
        return True
