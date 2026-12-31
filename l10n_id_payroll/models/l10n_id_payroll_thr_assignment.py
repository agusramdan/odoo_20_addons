from datetime import timedelta

from dateutil.relativedelta import relativedelta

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
    reconciliation_currency_id = fields.Many2one(
        related="company_id.currency_id", readonly=True, related_sudo=False
    )
    reconciliation_eligibility = fields.Selection(
        [
            ("blocked", "Blocked"),
            ("ineligible", "Ineligible"),
            ("eligible", "Eligible"),
        ],
        compute="_compute_event_reconciliation",
    )
    reconciliation_service_start_date = fields.Date(
        compute="_compute_event_reconciliation"
    )
    reconciliation_service_end_date = fields.Date(
        compute="_compute_event_reconciliation"
    )
    reconciliation_completed_service_months = fields.Integer(
        compute="_compute_event_reconciliation"
    )
    reconciliation_wage_review_id = fields.Many2one(
        "l10n.id.payroll.thr.wage.review",
        compute="_compute_event_reconciliation",
    )
    reconciliation_wage_basis_method = fields.Selection(
        [
            ("monthly_without_allowances", "Monthly Wages Without Allowances"),
            ("basic_plus_fixed_allowances", "Basic Wages Plus Fixed Allowances"),
            ("daily_average", "Daily Wages Averaged Over Service Period"),
            ("unit_result_average", "Unit-Result Wage Average"),
            ("hourly_part_time", "Part-Time Hourly Wage"),
        ],
        compute="_compute_event_reconciliation",
    )
    reconciliation_monthly_wage = fields.Monetary(
        currency_field="reconciliation_currency_id",
        compute="_compute_event_reconciliation",
    )
    reconciliation_amount_available = fields.Boolean(
        compute="_compute_event_reconciliation"
    )
    reconciliation_amount = fields.Monetary(
        currency_field="reconciliation_currency_id",
        compute="_compute_event_reconciliation",
    )
    reconciliation_payslip_id = fields.Many2one(
        "payroll.payslip", compute="_compute_event_reconciliation"
    )
    reconciliation_due_date = fields.Date(compute="_compute_event_reconciliation")
    reconciliation_paid_date = fields.Date(compute="_compute_event_reconciliation")
    reconciliation_payment_status = fields.Selection(
        [
            ("not_created", "Not Created"),
            ("unpaid", "Unpaid"),
            ("paid_on_time", "Paid on Time"),
            ("paid_late", "Paid Late"),
            ("prior_paid", "Paid by Prior Employer"),
            ("cancelled", "Cancelled"),
            ("refunded", "Refunded"),
        ],
        compute="_compute_event_reconciliation",
    )
    reconciliation_exception = fields.Text(
        compute="_compute_event_reconciliation"
    )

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

    @api.depends(
        "state",
        "needs_review",
        "event_id.state",
        "event_id.revision",
        "event_id.event_date",
        "event_id.payment_deadline",
        "company_id",
        "employee_id.version_id",
        "employee_id.version_id.contract_date_start",
        "employee_id.version_id.contract_date_end",
        "employee_id.version_id.fixed_term",
        "employee_id.version_id.departure_date",
        "continued_service_transfer",
        "transfer_prior_service_start_date",
        "transfer_prior_service_end_date",
        "transfer_prior_thr_paid",
    )
    def _compute_event_reconciliation(self):
        for assignment in self:
            assignment.reconciliation_eligibility = "blocked"
            assignment.reconciliation_service_start_date = False
            assignment.reconciliation_service_end_date = False
            assignment.reconciliation_completed_service_months = 0
            assignment.reconciliation_wage_review_id = False
            assignment.reconciliation_wage_basis_method = False
            assignment.reconciliation_monthly_wage = 0
            assignment.reconciliation_amount_available = False
            assignment.reconciliation_amount = 0
            assignment.reconciliation_payslip_id = False
            assignment.reconciliation_due_date = assignment.event_id.payment_deadline
            assignment.reconciliation_paid_date = False
            assignment.reconciliation_payment_status = "not_created"
            assignment.reconciliation_exception = False

        groups = {}
        for assignment in self:
            group_key = (assignment.event_id.id, assignment.company_id.id)
            groups.setdefault(group_key, []).append(assignment)

        for assignments in groups.values():
            event = assignments[0].event_id
            company = assignments[0].company_id
            employee_ids = list(
                {assignment.employee_id.id for assignment in assignments}
            )
            contracts_by_employee = {
                assignment.employee_id.id: assignment.employee_id.version_id
                for assignment in assignments
            }
            reviews = self.env["l10n.id.payroll.thr.wage.review"].search_fetch(
                Domain("company_id", "=", company.id)
                & Domain("state", "=", "reviewed")
                & Domain("employee_id", "in", employee_ids)
                & (
                    Domain("event_id", "=", False)
                    | Domain("event_id", "=", event.id)
                ),
                [
                    "employee_id",
                    "contract_id",
                    "event_id",
                    "wage_basis_method",
                    "monthly_wage",
                    "source_values",
                    "state",
                ],
                order="id desc",
            )
            event_reviews_by_employee_contract = {}
            general_reviews_by_employee_contract = {}
            for review in reviews:
                key = (review.employee_id.id, review.contract_id.id)
                review_map = (
                    event_reviews_by_employee_contract
                    if review.event_id
                    else general_reviews_by_employee_contract
                )
                review_map.setdefault(key, review)

            payslips = self.env["payroll.payslip"].search_fetch(
                [
                    ("company_id", "=", company.id),
                    ("l10n_id_thr_event_id", "=", event.id),
                    ("employee_id", "in", employee_ids),
                    ("credit_note", "=", False),
                ],
                [
                    "employee_id",
                    "state",
                    "refunded_id",
                    "l10n_id_thr_paid_date",
                    "l10n_id_thr_payment_status",
                    "l10n_id_thr_snapshot_ids",
                    "l10n_id_thr_wage_review_id",
                ],
                order="id desc",
            )
            payslips_by_employee = {}
            for payslip in payslips:
                payslips_by_employee.setdefault(payslip.employee_id.id, []).append(
                    payslip
                )

            policies = self.env[
                "l10n.id.payroll.thr.employer.policy"
            ].search_fetch(
                Domain("company_id", "=", company.id)
                & Domain("active", "=", True)
                & Domain("state", "=", "reviewed")
                & Domain("effective_from", "<=", event.event_date)
                & (
                    Domain("effective_to", "=", False)
                    | Domain("effective_to", ">=", event.event_date)
                ),
                [
                    "contract_id",
                    "monthly_thr_amount",
                    "state",
                    "effective_from",
                    "effective_to",
                ],
                order="id",
            )
            Payslip = self.env["payroll.payslip"]
            for assignment in assignments:
                assignment.reconciliation_due_date = event.payment_deadline
                if event.state != "reviewed":
                    assignment.reconciliation_exception = self.env._(
                        "Review the holiday occurrence before calculating THR."
                    )
                    continue
                if assignment.needs_review:
                    assignment.reconciliation_exception = self.env._(
                        "Review this worker's holiday assignment."
                    )
                    continue
                if (
                    assignment.continued_service_transfer
                    and assignment.transfer_prior_thr_paid
                ):
                    assignment.reconciliation_payment_status = "prior_paid"
                    assignment.reconciliation_exception = self.env._(
                        "The prior employer already paid THR for this occurrence. "
                        "A new entitlement is blocked."
                    )
                    continue

                employee_id = assignment.employee_id.id
                contract = contracts_by_employee[employee_id]
                if not contract or contract.company_id != company:
                    assignment.reconciliation_exception = self.env._(
                        "Select an active contract in the paying company."
                    )
                    continue
                service_preview = Payslip.new(
                    {
                        "employee_id": assignment.employee_id.id,
                        "company_id": company.id,
                        "contract_id": contract.id,
                        "l10n_id_thr_event_id": event.id,
                        "l10n_id_thr_assignment_id": assignment.id,
                    }
                )
                try:
                    service_details = service_preview._l10n_id_thr_validate_service()
                except UserError as error:
                    message = str(error)
                    assignment.reconciliation_eligibility = (
                        "ineligible"
                        if "not eligible for THR" in message
                        or "complete at least one month" in message
                        else "blocked"
                    )
                    assignment.reconciliation_exception = message
                    continue
                assignment.reconciliation_service_start_date = service_details[
                    "service_start_date"
                ]
                assignment.reconciliation_service_end_date = service_details[
                    "service_end_date"
                ]
                assignment.reconciliation_completed_service_months = service_details[
                    "completed_service_months"
                ]
                slips_for_employee = payslips_by_employee.get(employee_id, [])
                active_payslip = next(
                    (
                        payslip
                        for payslip in slips_for_employee
                        if payslip.state != "cancel" and not payslip.refunded_id
                    ),
                    Payslip,
                )
                latest_source = slips_for_employee[:1]
                if active_payslip and active_payslip.state == "done":
                    snapshot = active_payslip.l10n_id_thr_snapshot_ids[:1]
                    if not snapshot:
                        assignment.reconciliation_payslip_id = active_payslip
                        assignment.reconciliation_exception = self.env._(
                            "The confirmed THR payslip has no calculation snapshot."
                        )
                        continue
                    assignment.reconciliation_eligibility = "eligible"
                    assignment.reconciliation_service_start_date = (
                        snapshot.service_start_date
                    )
                    assignment.reconciliation_service_end_date = (
                        snapshot.service_end_date
                    )
                    assignment.reconciliation_completed_service_months = (
                        snapshot.completed_service_months
                    )
                    assignment.reconciliation_wage_review_id = snapshot.wage_review_id
                    assignment.reconciliation_wage_basis_method = (
                        snapshot.wage_basis_method
                    )
                    assignment.reconciliation_monthly_wage = snapshot.monthly_wage
                    assignment.reconciliation_amount_available = True
                    assignment.reconciliation_amount = snapshot.result_amount
                    assignment.reconciliation_payslip_id = active_payslip
                    assignment.reconciliation_paid_date = (
                        active_payslip.l10n_id_thr_paid_date
                    )
                    assignment.reconciliation_payment_status = (
                        active_payslip.l10n_id_thr_payment_status
                    )
                    continue
                if not active_payslip and latest_source:
                    source = latest_source[0]
                    snapshot = source.l10n_id_thr_snapshot_ids[:1]
                    assignment.reconciliation_payslip_id = source
                    if snapshot:
                        assignment.reconciliation_service_start_date = (
                            snapshot.service_start_date
                        )
                        assignment.reconciliation_service_end_date = (
                            snapshot.service_end_date
                        )
                        assignment.reconciliation_completed_service_months = (
                            snapshot.completed_service_months
                        )
                        assignment.reconciliation_wage_review_id = (
                            snapshot.wage_review_id
                        )
                        assignment.reconciliation_wage_basis_method = (
                            snapshot.wage_basis_method
                        )
                        assignment.reconciliation_monthly_wage = snapshot.monthly_wage
                    if source.refunded_id:
                        assignment.reconciliation_payment_status = "refunded"
                        assignment.reconciliation_exception = self.env._(
                            "The THR payslip was refunded. Create a reviewed "
                            "replacement if the worker remains entitled."
                        )
                    else:
                        assignment.reconciliation_payment_status = "cancelled"
                        assignment.reconciliation_exception = self.env._(
                            "The THR payslip was cancelled. Create a reviewed "
                            "replacement if the worker remains entitled."
                        )
                    continue

                review = (
                    active_payslip.l10n_id_thr_wage_review_id
                    if active_payslip
                    else event_reviews_by_employee_contract.get(
                        (employee_id, contract.id)
                    )
                    or general_reviews_by_employee_contract.get(
                        (employee_id, contract.id)
                    )
                )
                if not review or review.state != "reviewed":
                    assignment.reconciliation_exception = self.env._(
                        "Review a THR wage basis for this worker and contract."
                    )
                    continue
                assignment.reconciliation_wage_review_id = review
                assignment.reconciliation_wage_basis_method = review.wage_basis_method
                assignment.reconciliation_monthly_wage = review.monthly_wage
                policies_for_contract = policies.filtered(
                    lambda policy: policy.contract_id == contract
                )
                applicable_policies = policies_for_contract or policies.filtered(
                    lambda policy: not policy.contract_id
                )
                if not applicable_policies:
                    assignment.reconciliation_exception = self.env._(
                        "Review an effective THR employer policy for this contract."
                    )
                    continue
                if len(applicable_policies) != 1:
                    assignment.reconciliation_exception = self.env._(
                        "Resolve overlapping THR employer policies for this contract."
                    )
                    continue
                payslip = active_payslip or Payslip.new(
                    {
                        "employee_id": assignment.employee_id.id,
                        "company_id": company.id,
                        "contract_id": contract.id,
                        "struct_id": contract.payroll_struct_id.id,
                        "date_from": event.event_date.replace(day=1),
                        "date_to": event.event_date.replace(day=1)
                        + relativedelta(months=1)
                        - timedelta(days=1),
                        "l10n_id_thr_event_id": event.id,
                        "l10n_id_thr_assignment_id": assignment.id,
                        "l10n_id_thr_wage_review_id": review.id,
                    }
                )
                try:
                    _rules, service_details = (
                        payslip._l10n_id_thr_validate_for_confirmation(
                            policy=applicable_policies
                        )
                    )
                except UserError as error:
                    message = str(error)
                    assignment.reconciliation_eligibility = (
                        "ineligible"
                        if "not eligible for THR" in message
                        or "complete at least one month" in message
                        else "blocked"
                    )
                    assignment.reconciliation_exception = message
                    continue
                calculation_details = payslip._l10n_id_thr_calculation_details(
                    policy=applicable_policies
                )
                assignment.reconciliation_eligibility = "eligible"
                assignment.reconciliation_service_start_date = service_details[
                    "service_start_date"
                ]
                assignment.reconciliation_service_end_date = service_details[
                    "service_end_date"
                ]
                assignment.reconciliation_completed_service_months = service_details[
                    "completed_service_months"
                ]
                assignment.reconciliation_amount_available = True
                assignment.reconciliation_amount = calculation_details["result_amount"]
                assignment.reconciliation_payslip_id = active_payslip
                if active_payslip:
                    assignment.reconciliation_payment_status = (
                        active_payslip.l10n_id_thr_payment_status or "unpaid"
                    )
                    assignment.reconciliation_paid_date = (
                        active_payslip.l10n_id_thr_paid_date
                    )
                else:
                    assignment.reconciliation_payment_status = "not_created"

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

        event_ids = list({event_id for event_id, _employee_id in pairs})
        employee_ids = list({employee_id for _event_id, employee_id in pairs})
        self.env["l10n.id.payroll.thr.event"].browse(event_ids).check_access("read")
        self.env["hr.employee"].browse(employee_ids).check_access("read")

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
