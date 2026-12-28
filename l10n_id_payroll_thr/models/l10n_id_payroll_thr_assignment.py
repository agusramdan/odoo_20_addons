from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Domain

_ASSIGNMENT_REVIEW_WRITE_TOKEN = object()


class L10nIdPayrollThrAssignment(models.Model):
    _name = "l10n.id.payroll.thr.assignment"
    _description = "Worker Assignment to THR Holiday Occurrence"
    _order = "event_id, employee_id, id"

    event_id = fields.Many2one(
        "l10n.id.payroll.thr.event",
        required=True,
        index=True,
        ondelete="restrict",
    )
    employee_id = fields.Many2one(
        "hr.employee", required=True, index=True, ondelete="restrict"
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
        ondelete="restrict",
    )
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed")],
        required=True,
        default="draft",
        index=True,
        copy=False,
    )
    alternate_date = fields.Date(copy=False)
    assignment_evidence = fields.Text(copy=False)
    agreement_evidence = fields.Text(copy=False)
    continued_service_transfer = fields.Boolean(copy=False)
    transfer_prior_employer = fields.Char(copy=False)
    transfer_prior_service_start_date = fields.Date(copy=False)
    transfer_prior_service_end_date = fields.Date(copy=False)
    transfer_continuity_evidence = fields.Text(copy=False)
    transfer_prior_thr_paid = fields.Boolean(copy=False)
    transfer_prior_thr_payment_date = fields.Date(copy=False)
    transfer_prior_thr_payment_reference = fields.Char(copy=False)
    transfer_prior_thr_payment_evidence = fields.Text(copy=False)
    reviewed_by_id = fields.Many2one("res.users", readonly=True, copy=False)
    reviewed_at = fields.Datetime(readonly=True, copy=False)
    reviewed_event_revision = fields.Integer(readonly=True, copy=False)
    needs_review = fields.Boolean(compute="_compute_needs_review", store=True)

    _unique_event_employee = models.UniqueIndex(
        "(event_id, employee_id)",
        "A worker can only have one assignment for a holiday occurrence.",
    )

    @api.depends("state", "reviewed_event_revision", "event_id.revision")
    def _compute_needs_review(self):
        for assignment in self:
            assignment.needs_review = (
                assignment.state != "reviewed"
                or assignment.reviewed_event_revision != assignment.event_id.revision
            )

    @api.onchange("event_id")
    def _onchange_event_id(self):
        for assignment in self:
            if assignment.event_id:
                assignment.company_id = assignment.event_id.company_id

    @api.constrains("event_id", "employee_id", "company_id")
    def _check_event_employee_company(self):
        for assignment in self:
            if (
                assignment.event_id.company_id != assignment.company_id
                or (
                    assignment.employee_id.company_id
                    and assignment.employee_id.company_id != assignment.company_id
                )
            ):
                raise ValidationError(
                    self.env._(
                        "The worker and holiday occurrence must belong to the "
                        "assignment company."
                    )
                )

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if any(
            values.get("state") != "draft"
            or values.get("reviewed_by_id")
            or values.get("reviewed_at")
            or values.get("reviewed_event_revision")
            for values in vals_list
        ):
            raise UserError(
                self.env._(
                    "Create a draft worker assignment and review it explicitly."
                )
            )
        self._check_unique_event_employee(
            [
                (values.get("event_id"), values.get("employee_id"))
                for values in vals_list
            ]
        )
        return vals_list

    @api.model
    def _check_unique_event_employee(self, pairs, exclude_ids=None):
        pairs = [
            (
                event_id.id if hasattr(event_id, "id") else event_id,
                employee_id.id if hasattr(employee_id, "id") else employee_id,
            )
            for event_id, employee_id in pairs
            if event_id and employee_id
        ]
        if not pairs:
            return

        unique_pairs = set(pairs)
        if len(unique_pairs) != len(pairs):
            raise ValidationError(
                self.env._(
                    "A worker can only have one assignment for a holiday occurrence."
                )
            )

        domain = Domain.OR(
            [
                [("event_id", "=", event_id), ("employee_id", "=", employee_id)]
                for event_id, employee_id in pairs
            ]
        )
        if exclude_ids:
            domain = Domain.AND([domain, [("id", "not in", exclude_ids)]])
        assignments = self.sudo().search(domain)
        occupied_pairs = {
            (assignment.event_id.id, assignment.employee_id.id)
            for assignment in assignments
        }
        if unique_pairs & occupied_pairs:
            raise ValidationError(
                self.env._(
                    "A worker can only have one assignment for a holiday occurrence."
                )
            )

    def write(self, values):
        has_review_token = (
            self.env.context.get("_l10n_id_thr_assignment_review_write_token")
            is _ASSIGNMENT_REVIEW_WRITE_TOKEN
        )
        if not has_review_token and {
            "state",
            "reviewed_by_id",
            "reviewed_at",
            "reviewed_event_revision",
        }.intersection(values):
            raise UserError(
                self.env._("Review a worker assignment through its review action.")
            )
        if not has_review_token and any(
            assignment.state == "reviewed" and not assignment.needs_review
            for assignment in self
        ):
            raise UserError(
                self.env._(
                    "Reviewed worker assignments are frozen. Review the assignment "
                    "again after its holiday occurrence changes."
                )
            )
        if {"event_id", "employee_id"}.intersection(values):
            self._check_unique_event_employee(
                [
                    (
                        values.get("event_id", assignment.event_id.id),
                        values.get("employee_id", assignment.employee_id.id),
                    )
                    for assignment in self
                ],
                exclude_ids=self.ids,
            )
        return super().write(values)

    def action_review(self):
        for assignment in self:
            event = assignment.event_id
            if assignment.state == "reviewed" and not assignment.needs_review:
                raise UserError(
                    self.env._(
                        "Only a draft or stale worker assignment can be reviewed."
                    )
                )
            if event.state != "reviewed":
                raise UserError(
                    self.env._(
                        "Review the holiday occurrence before reviewing worker "
                        "assignments."
                    )
                )
            if (
                not assignment.assignment_evidence
                or not assignment.assignment_evidence.strip()
            ):
                raise ValidationError(
                    self.env._("Enter evidence for the worker assignment review.")
                )
            if assignment.alternate_date:
                if assignment.alternate_date == event.event_date:
                    raise ValidationError(
                        self.env._(
                            "An alternate date must differ from the holiday occurrence."
                        )
                    )
                if (
                    not assignment.agreement_evidence
                    or not assignment.agreement_evidence.strip()
                ):
                    raise ValidationError(
                        self.env._(
                            "Document the employer-worker agreement before reviewing "
                            "an alternate holiday date."
                        )
                    )
            elif assignment.agreement_evidence:
                raise ValidationError(
                    self.env._(
                        "Agreement evidence requires an alternate holiday date."
                    )
                )
            transfer_fields = (
                assignment.transfer_prior_employer,
                assignment.transfer_prior_service_start_date,
                assignment.transfer_prior_service_end_date,
                assignment.transfer_continuity_evidence,
                assignment.transfer_prior_thr_paid,
                assignment.transfer_prior_thr_payment_date,
                assignment.transfer_prior_thr_payment_reference,
                assignment.transfer_prior_thr_payment_evidence,
            )
            if assignment.continued_service_transfer:
                if (
                    not (assignment.transfer_prior_employer or "").strip()
                    or not assignment.transfer_prior_service_start_date
                    or not assignment.transfer_prior_service_end_date
                    or assignment.transfer_prior_service_start_date
                    > assignment.transfer_prior_service_end_date
                    or assignment.transfer_prior_service_end_date >= event.event_date
                    or not (assignment.transfer_continuity_evidence or "").strip()
                ):
                    raise ValidationError(
                        self.env._(
                            "A continued-service transfer needs the prior employer, "
                            "a valid prior service period before the holiday, and "
                            "evidence that service continued."
                        )
                    )
                if assignment.transfer_prior_thr_paid and (
                    not assignment.transfer_prior_thr_payment_date
                    or not (
                        assignment.transfer_prior_thr_payment_reference or ""
                    ).strip()
                    or not (
                        assignment.transfer_prior_thr_payment_evidence or ""
                    ).strip()
                ):
                    raise ValidationError(
                        self.env._(
                            "Record the prior THR payment date, reference, and "
                            "evidence when the prior employer already paid this "
                            "holiday occurrence."
                        )
                    )
                if not assignment.transfer_prior_thr_paid and any(
                    (
                        assignment.transfer_prior_thr_payment_date,
                        assignment.transfer_prior_thr_payment_reference,
                        assignment.transfer_prior_thr_payment_evidence,
                    )
                ):
                    raise ValidationError(
                        self.env._(
                            "Prior THR payment details require a confirmed prior "
                            "payment for this holiday occurrence."
                        )
                    )
            elif any(transfer_fields):
                raise ValidationError(
                    self.env._(
                        "Transfer history details require a continued-service "
                        "transfer."
                    )
                )
            assignment.with_context(
                _l10n_id_thr_assignment_review_write_token=(
                    _ASSIGNMENT_REVIEW_WRITE_TOKEN
                )
            ).write(
                {
                    "state": "reviewed",
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                    "reviewed_event_revision": event.revision,
                }
            )
        return True

    @api.ondelete(at_uninstall=False)
    def _prevent_reviewed_assignment_deletion(self):
        if any(assignment.state == "reviewed" for assignment in self):
            raise UserError(
                self.env._("Reviewed worker assignments cannot be deleted.")
            )
