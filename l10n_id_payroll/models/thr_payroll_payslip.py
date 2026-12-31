from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .l10n_id_payroll_thr_calculation_snapshot import _SNAPSHOT_CREATE_TOKEN
from .l10n_id_payroll_thr_correction import _CORRECTION_CREATE_TOKEN

_THR_CORRECTION_WRITE_TOKEN = object()
_THR_REFUND_WORKFLOW_KEY = "_l10n_id_thr_refund_workflow"
_THR_REFUND_WORKFLOW_TOKEN = object()
_THR_CONFIRMATION_WORKFLOW_KEY = "_l10n_id_thr_confirmation_workflow"
_THR_CONFIRMATION_WORKFLOW_TOKEN = object()
_THR_CANCELLATION_WORKFLOW_KEY = "_l10n_id_thr_cancellation_workflow"
_THR_CANCELLATION_WORKFLOW_TOKEN = object()


def _completed_service_months(start_date, end_date):
    if not start_date or not end_date or end_date < start_date:
        return 0
    months = (end_date.year - start_date.year) * 12
    months += end_date.month - start_date.month
    if start_date + relativedelta(months=months) > end_date:
        months -= 1
    return max(months, 0)


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_thr_event_id = fields.Many2one(
        "l10n.id.payroll.thr.event",
        string="THR Holiday Occurrence",
        index=True,
        ondelete="restrict",
        copy=False,
    )
    l10n_id_thr_assignment_id = fields.Many2one(
        "l10n.id.payroll.thr.assignment",
        string="THR Worker Assignment",
        index=True,
        ondelete="restrict",
        copy=False,
    )
    l10n_id_thr_wage_review_id = fields.Many2one(
        "l10n.id.payroll.thr.wage.review",
        string="Reviewed THR Wage Basis",
        index=True,
        ondelete="restrict",
        copy=False,
    )
    l10n_id_thr_snapshot_ids = fields.One2many(
        "l10n.id.payroll.thr.calculation.snapshot",
        "payslip_id",
        string="THR Calculation Snapshot",
        readonly=True,
        copy=False,
    )
    l10n_id_thr_correction_ids = fields.One2many(
        "l10n.id.payroll.thr.correction",
        "source_payslip_id",
        string="THR Corrections",
        readonly=True,
        copy=False,
    )
    l10n_id_thr_correction_of_id = fields.Many2one(
        "payroll.payslip",
        string="Corrects THR Payslip",
        index="btree_not_null",
        ondelete="restrict",
        copy=False,
    )
    l10n_id_thr_correction_snapshot_id = fields.Many2one(
        "l10n.id.payroll.thr.calculation.snapshot",
        string="Original THR Snapshot",
        index="btree_not_null",
        ondelete="restrict",
        readonly=True,
        copy=False,
    )
    l10n_id_thr_correction_reason = fields.Text(
        string="Correction Reason", copy=False
    )
    l10n_id_thr_correction_type = fields.Selection(
        [
            ("cancellation", "Cancellation"),
            ("refund", "Refund"),
            ("replacement", "Replacement"),
        ],
        string="Last THR Correction",
        readonly=True,
        copy=False,
    )
    l10n_id_thr_correction_reviewed_by_id = fields.Many2one(
        "res.users", string="Correction Reviewed By", readonly=True, copy=False
    )
    l10n_id_thr_payment_deadline = fields.Date(
        compute="_compute_l10n_id_thr_payment_tracking",
        store=True,
        string="THR Payment Deadline",
    )
    l10n_id_thr_paid_date = fields.Date(
        string="Full THR Payment Date",
        copy=False,
        help="Recording this date confirms that the full THR amount was paid once.",
    )
    l10n_id_thr_payment_status = fields.Selection(
        [
            ("unpaid", "Unpaid"),
            ("paid_on_time", "Paid on Time"),
            ("paid_late", "Paid Late"),
        ],
        compute="_compute_l10n_id_thr_payment_tracking",
        store=True,
        string="THR Payment Status",
    )
    l10n_id_thr_contract_type = fields.Selection(
        [("pkwtt", "PKWTT"), ("pkwt", "PKWT")],
        compute="_compute_l10n_id_thr_service",
        string="THR Contract Type",
    )
    l10n_id_thr_contract_start_date = fields.Date(
        compute="_compute_l10n_id_thr_service", string="Contract Start Date"
    )
    l10n_id_thr_contract_end_date = fields.Date(
        compute="_compute_l10n_id_thr_service", string="Contract End Date"
    )
    l10n_id_thr_termination_date = fields.Date(
        compute="_compute_l10n_id_thr_service", string="Termination Date"
    )
    l10n_id_thr_service_start_date = fields.Date(
        compute="_compute_l10n_id_thr_service", string="THR Service Start"
    )
    l10n_id_thr_service_end_date = fields.Date(
        compute="_compute_l10n_id_thr_service", string="THR Service End"
    )
    l10n_id_thr_completed_service_months = fields.Integer(
        compute="_compute_l10n_id_thr_service",
        string="Completed THR Service Months",
    )

    @api.depends(
        "l10n_id_thr_assignment_id.continued_service_transfer",
        "l10n_id_thr_assignment_id.needs_review",
        "l10n_id_thr_assignment_id.reviewed_event_revision",
        "l10n_id_thr_assignment_id.state",
        "l10n_id_thr_assignment_id.transfer_prior_service_start_date",
        "l10n_id_thr_assignment_id.transfer_prior_service_end_date",
        "l10n_id_thr_event_id.event_date",
        "contract_id.contract_date_start",
        "contract_id.contract_date_end",
        "contract_id.fixed_term",
        "contract_id.departure_date",
    )
    def _compute_l10n_id_thr_service(self):
        for payslip in self:
            details = payslip._l10n_id_thr_service_values()
            payslip.l10n_id_thr_contract_type = details["contract_type"]
            payslip.l10n_id_thr_contract_start_date = details["contract_start_date"]
            payslip.l10n_id_thr_contract_end_date = details["contract_end_date"]
            payslip.l10n_id_thr_termination_date = details["termination_date"]
            payslip.l10n_id_thr_service_start_date = details["service_start_date"]
            payslip.l10n_id_thr_service_end_date = details["service_end_date"]
            payslip.l10n_id_thr_completed_service_months = details[
                "completed_service_months"
            ]

    @api.depends(
        "l10n_id_thr_event_id.payment_deadline",
        "l10n_id_thr_snapshot_ids.payment_deadline",
        "l10n_id_thr_paid_date",
    )
    def _compute_l10n_id_thr_payment_tracking(self):
        for payslip in self:
            snapshot = payslip.l10n_id_thr_snapshot_ids[:1]
            deadline = (
                snapshot.payment_deadline
                if snapshot
                else payslip.l10n_id_thr_event_id.payment_deadline
            )
            payslip.l10n_id_thr_payment_deadline = deadline
            if not payslip.l10n_id_thr_event_id:
                payslip.l10n_id_thr_payment_status = False
            elif not payslip.l10n_id_thr_paid_date:
                payslip.l10n_id_thr_payment_status = "unpaid"
            elif payslip.l10n_id_thr_paid_date <= deadline:
                payslip.l10n_id_thr_payment_status = "paid_on_time"
            else:
                payslip.l10n_id_thr_payment_status = "paid_late"

    def _l10n_id_thr_service_values(self):
        self.ensure_one()
        contract = self.contract_id
        event = self.l10n_id_thr_event_id
        contract_start_date = contract.contract_date_start if contract else False
        contract_end_date = contract.contract_date_end if contract else False
        termination_date = contract.departure_date if contract else False
        contract_type = False
        service_end_date = event.event_date if event else False
        assignment = self.l10n_id_thr_assignment_id
        service_start_date = contract_start_date
        transfer_service_values = {"continued_service_transfer": False}
        if contract:
            contract_type = "pkwt" if contract.fixed_term else "pkwtt"
            if contract.fixed_term:
                end_dates = [
                    end_date
                    for end_date in (contract_end_date, termination_date)
                    if end_date
                    and (not service_end_date or end_date < service_end_date)
                ]
                if end_dates:
                    service_end_date = min(end_dates)
            elif termination_date and event and termination_date < event.event_date:
                service_end_date = termination_date
        if (
            assignment
            and assignment.continued_service_transfer
            and not assignment.needs_review
        ):
            service_start_date = assignment.transfer_prior_service_start_date
            transfer_service_values = {
                "continued_service_transfer": True,
                "assignment_id": assignment.id,
                "event_id": event.id,
                "event_revision": assignment.reviewed_event_revision,
                "receiving_company_id": self.company_id.id,
                "receiving_company_name": self.company_id.name,
                "current_contract_start_date": fields.Date.to_string(
                    contract_start_date
                ),
                "prior_employer": assignment.transfer_prior_employer,
                "prior_service_start_date": fields.Date.to_string(
                    assignment.transfer_prior_service_start_date
                ),
                "prior_service_end_date": fields.Date.to_string(
                    assignment.transfer_prior_service_end_date
                ),
                "continuity_evidence": assignment.transfer_continuity_evidence,
                "prior_thr_paid": assignment.transfer_prior_thr_paid,
                "prior_thr_payment_date": (
                    fields.Date.to_string(assignment.transfer_prior_thr_payment_date)
                    if assignment.transfer_prior_thr_payment_date
                    else False
                ),
                "prior_thr_payment_reference": (
                    assignment.transfer_prior_thr_payment_reference
                ),
                "prior_thr_payment_evidence": (
                    assignment.transfer_prior_thr_payment_evidence
                ),
                "reviewed_by_id": assignment.reviewed_by_id.id,
                "reviewed_at": fields.Datetime.to_string(assignment.reviewed_at),
            }
        return {
            "contract_type": contract_type,
            "contract_start_date": contract_start_date,
            "contract_end_date": contract_end_date,
            "termination_date": termination_date,
            "service_start_date": service_start_date,
            "service_end_date": service_end_date,
            "transfer_service_values": transfer_service_values,
            "completed_service_months": _completed_service_months(
                service_start_date, service_end_date
            ),
        }

    def _l10n_id_thr_policy_for_calculation(self, policy=None):
        self.ensure_one()
        if policy:
            return policy
        event_date = self.l10n_id_thr_event_id.event_date
        Policy = self.env["l10n.id.payroll.thr.employer.policy"]
        domain = (
            fields.Domain("company_id", "=", self.company_id.id)
            & fields.Domain("active", "=", True)
            & fields.Domain("effective_from", "<=", event_date)
            & (
                fields.Domain("effective_to", "=", False)
                | fields.Domain("effective_to", ">=", event_date)
            )
            & (
                fields.Domain("contract_id", "=", False)
                | fields.Domain("contract_id", "=", self.contract_id.id)
            )
        )
        candidates = Policy.search(domain)
        contract_policies = candidates.filtered(
            lambda policy: policy.contract_id == self.contract_id
        )
        applicable = contract_policies or candidates.filtered(
            lambda policy: not policy.contract_id
        )
        if not applicable:
            raise UserError(
                self.env._(
                    "No active THR employer policy covers this holiday date. "
                    "Review a statutory or more-generous policy first."
                )
            )
        if len(applicable) != 1:
            raise UserError(
                self.env._(
                    "Several THR employer policies apply to this contract and "
                    "holiday date. Resolve overlapping policies before calculation."
                )
            )
        policy = applicable
        if policy.state != "reviewed":
            raise UserError(
                self.env._(
                    "Review the effective THR employer policy before calculation."
                )
            )
        return policy

    def _l10n_id_thr_calculation_details(self, policy=None):
        self.ensure_one()
        policy = policy or self._l10n_id_thr_policy_for_calculation()
        service_months = min(
            self._l10n_id_thr_service_values()["completed_service_months"], 12
        )
        service_ratio = service_months / 12
        currency = self.company_id.currency_id
        statutory_amount = currency.round(
            self.l10n_id_thr_wage_review_id.monthly_wage * service_ratio
        )
        policy_amount = currency.round(policy.monthly_thr_amount * service_ratio)
        return {
            "policy": policy,
            "statutory_amount": statutory_amount,
            "policy_amount": policy_amount,
            "result_amount": max(statutory_amount, policy_amount),
        }

    def _l10n_id_thr_result_amount(self):
        self.ensure_one()
        if self.credit_note:
            return self.l10n_id_thr_correction_snapshot_id.result_amount
        return self._l10n_id_thr_calculation_details()["result_amount"]

    def _l10n_id_thr_check_active_pairs(self, pairs, excluded_ids=()):
        pairs = [
            (event_id, employee_id)
            for event_id, employee_id in pairs
            if event_id and employee_id
        ]
        if not pairs:
            return
        message = self.env._(
            "This employee already has an active payslip for this THR occurrence."
        )
        if len(pairs) != len(set(pairs)):
            raise ValidationError(message)
        domain = fields.Domain.OR(
            [
                fields.Domain("l10n_id_thr_event_id", "=", event_id)
                & fields.Domain("employee_id", "=", employee_id)
                for event_id, employee_id in pairs
            ]
        ) & fields.Domain("state", "!=", "cancel")
        domain &= fields.Domain("credit_note", "=", False)
        domain &= fields.Domain("refunded_id", "=", False)
        if excluded_ids:
            domain &= fields.Domain("id", "not in", list(excluded_ids))
        if self.search_count(domain):
            raise ValidationError(message)

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if any(values.get("l10n_id_thr_paid_date") for values in vals_list):
            raise UserError(
                self.env._("Record a full payment date on a confirmed THR payslip.")
            )
        active_pairs = []
        unlinked_pairs = []
        for values in vals_list:
            event_id = values.get("l10n_id_thr_event_id")
            employee_id = values.get("employee_id")
            if any(
                values.get(field_name)
                for field_name in (
                    "l10n_id_thr_correction_snapshot_id",
                    "l10n_id_thr_correction_type",
                    "l10n_id_thr_correction_reviewed_by_id",
                    "l10n_id_thr_correction_ids",
                )
            ):
                raise UserError(
                    self.env._(
                        "THR correction links and review details are managed by the "
                        "payslip workflow."
                    )
                )
            if not event_id:
                continue
            assignment_id = values.get("l10n_id_thr_assignment_id")
            if assignment_id:
                assignment = self.env[
                    "l10n.id.payroll.thr.assignment"
                ].browse(assignment_id)
                if (
                    assignment.event_id.id == event_id
                    and assignment.employee_id.id == employee_id
                    and assignment.continued_service_transfer
                    and assignment.transfer_prior_thr_paid
                ):
                    raise ValidationError(
                        self.env._(
                            "Transfer evidence shows that the prior employer already "
                            "paid THR for this holiday occurrence. Do not create "
                            "another entitlement."
                        )
                    )
            if values.get("state") != "draft":
                raise UserError(
                    self.env._(
                        "Create THR payslips as drafts and confirm them through the "
                        "payroll workflow."
                    )
                )
            if values.get("credit_note"):
                if (
                    self.env.context.get(_THR_REFUND_WORKFLOW_KEY)
                    is not _THR_REFUND_WORKFLOW_TOKEN
                ):
                    raise UserError(
                        self.env._(
                            "THR refunds can only be created through the payslip "
                            "refund workflow."
                        )
                    )
            else:
                active_pairs.append((event_id, employee_id))

            correction_of_id = values.get("l10n_id_thr_correction_of_id")
            if correction_of_id:
                original = self.env["payroll.payslip"].browse(correction_of_id)
                snapshot = original.l10n_id_thr_snapshot_ids
                if len(snapshot) != 1:
                    raise ValidationError(
                        self.env._(
                            "A THR correction must link to one confirmed original "
                            "calculation snapshot."
                        )
                    )
                is_refund = bool(values.get("credit_note"))
                internal_refund = (
                    self.env.context.get(_THR_REFUND_WORKFLOW_KEY)
                    is _THR_REFUND_WORKFLOW_TOKEN
                )
                refund_source_is_valid = (
                    is_refund
                    and internal_refund
                    and original.state == "done"
                    and not original.credit_note
                )
                replacement_source_is_valid = (
                    not is_refund
                    and (
                        original.state == "cancel"
                        or (
                            original.refunded_id
                            and original.refunded_id.state == "done"
                        )
                    )
                )
                if not (refund_source_is_valid or replacement_source_is_valid):
                    raise ValidationError(
                        self.env._(
                            "A THR replacement requires a canceled or fully refunded "
                            "original payslip."
                        )
                    )
                if not is_refund and self.env[
                    "l10n.id.payroll.thr.correction"
                ].search_count(
                    [
                        ("source_payslip_id", "=", original.id),
                        ("correction_type", "=", "replacement"),
                    ]
                ):
                    raise ValidationError(
                        self.env._(
                            "This THR payslip already has a replacement. Link the new "
                            "payslip to the latest canceled replacement."
                        )
                    )
                if (
                    original.employee_id.id != employee_id
                    or original.l10n_id_thr_event_id.id != event_id
                    or original.company_id.id != values.get("company_id")
                ):
                    raise ValidationError(
                        self.env._(
                            "A THR correction must keep the original employee, "
                            "occurrence, and paying company."
                        )
                    )
                if not (values.get("l10n_id_thr_correction_reason") or "").strip():
                    raise ValidationError(
                        self.env._("Enter the reason for the THR correction.")
                    )
                values["l10n_id_thr_correction_snapshot_id"] = snapshot.id
            elif not values.get("credit_note"):
                unlinked_pairs.append((event_id, employee_id))

        self._l10n_id_thr_check_active_pairs(active_pairs)
        for event_id, employee_id in unlinked_pairs:
            has_prior_snapshot = self.env[
                "l10n.id.payroll.thr.calculation.snapshot"
            ].search_count(
                [
                    ("event_id", "=", event_id),
                    ("employee_id", "=", employee_id),
                ]
            )
            if has_prior_snapshot:
                raise ValidationError(
                    self.env._(
                        "A new THR payslip for a previously confirmed occurrence "
                        "must link to its original payslip and snapshot."
                    )
                )
        return vals_list

    def write(self, values):
        correction_token = (
            self.env.context.get("_l10n_id_thr_correction_write_token")
            is _THR_CORRECTION_WRITE_TOKEN
        )
        internal_refund = (
            self.env.context.get(_THR_REFUND_WORKFLOW_KEY)
            is _THR_REFUND_WORKFLOW_TOKEN
        )
        confirmation_workflow = (
            self.env.context.get(_THR_CONFIRMATION_WORKFLOW_KEY)
            is _THR_CONFIRMATION_WORKFLOW_TOKEN
        )
        cancellation_workflow = (
            self.env.context.get(_THR_CANCELLATION_WORKFLOW_KEY)
            is _THR_CANCELLATION_WORKFLOW_TOKEN
        )
        if not correction_token:
            if (
                {"credit_note", "refunded_id"}.intersection(values)
                and self.filtered("l10n_id_thr_event_id")
                and not internal_refund
            ):
                raise UserError(
                    self.env._("THR refund links are managed by the refund workflow.")
                )
            managed_correction_fields = {
                "l10n_id_thr_correction_snapshot_id",
                "l10n_id_thr_correction_type",
                "l10n_id_thr_correction_reviewed_by_id",
                "l10n_id_thr_correction_ids",
            }
            if managed_correction_fields.intersection(values):
                raise UserError(
                    self.env._(
                        "THR correction links and review details are managed by the "
                        "payslip workflow."
                    )
                )
            protected_fields = {
                "employee_id",
                "company_id",
                "contract_id",
                "struct_id",
                "date_from",
                "date_to",
                "l10n_id_thr_event_id",
                "l10n_id_thr_assignment_id",
                "l10n_id_thr_wage_review_id",
                "l10n_id_thr_correction_of_id",
                "l10n_id_thr_correction_snapshot_id",
                "l10n_id_thr_correction_type",
                "l10n_id_thr_correction_reviewed_by_id",
                "credit_note",
                "refunded_id",
            }
            confirmed_payslips = self.filtered(
                lambda payslip: payslip.state in ("done", "cancel")
                or payslip.credit_note
            )
            confirmed_payslips &= self.filtered("l10n_id_thr_event_id")
            if {"company_id", "employee_id", "l10n_id_thr_event_id"}.intersection(
                values
            ) and any(payslip.l10n_id_thr_paid_date for payslip in self):
                raise UserError(
                    self.env._(
                        "A paid THR payslip cannot change its company, worker, "
                        "or holiday "
                        "occurrence."
                    )
                )
            if values.get("state") == "done" and any(
                payslip.l10n_id_thr_event_id and payslip.state != "done"
                for payslip in self
            ) and not confirmation_workflow:
                raise UserError(
                    self.env._(
                        "Confirm THR payslips through the regular payroll workflow."
                    )
                )
            if values.get("state") == "cancel" and any(
                payslip.l10n_id_thr_snapshot_ids for payslip in self
            ) and not cancellation_workflow:
                raise UserError(
                    self.env._(
                        "Cancel confirmed THR payslips through the payroll workflow."
                    )
                )
            protected_changes = protected_fields.intersection(values)
            refund_fields = {"credit_note", "refunded_id"}
            if protected_changes and confirmed_payslips and not (
                internal_refund and protected_changes <= refund_fields
            ):
                raise UserError(
                    self.env._(
                        "Confirmed THR employee, occurrence, wage basis, period, and "
                        "correction links cannot be changed."
                    )
                )
            if values.get("state") == "draft" and self.filtered(
                "l10n_id_thr_snapshot_ids"
            ):
                raise UserError(
                    self.env._(
                        "A confirmed THR payslip cannot be reopened for recalculation. "
                        "Use an explicit linked correction or replacement."
                    )
                )
            if values.get("state") in ("cancel", "draft") and any(
                payslip.l10n_id_thr_event_id
                and payslip.credit_note
                and payslip.state == "done"
                for payslip in self
            ):
                raise UserError(
                    self.env._(
                        "A confirmed THR refund cannot be canceled or reopened. "
                        "Create an explicit linked replacement if another payment is "
                        "required."
                    )
                )
            if values.get("state") == "cancel" and any(
                payslip.l10n_id_thr_event_id
                and payslip.refunded_id
                and payslip.refunded_id.state == "done"
                for payslip in self
            ):
                raise UserError(
                    self.env._(
                        "A fully refunded THR payslip cannot be canceled again."
                    )
                )
            if "l10n_id_thr_correction_reason" in values and any(
                payslip.state == "cancel"
                or payslip.credit_note
                or (
                    payslip.l10n_id_thr_correction_of_id
                    and payslip.state != "draft"
                )
                or payslip.l10n_id_thr_correction_ids
                for payslip in self
            ):
                raise UserError(
                    self.env._("A completed THR correction reason cannot be changed.")
                )

        canceling_payslips = self.filtered(
            lambda payslip: (
                values.get("state") == "cancel"
                and payslip.state == "done"
                and payslip.l10n_id_thr_snapshot_ids
                and not payslip.credit_note
            )
        )
        if not correction_token and any(
            not (payslip.l10n_id_thr_correction_reason or "").strip()
            for payslip in canceling_payslips
        ):
            raise UserError(
                self.env._("Enter a reason before canceling a confirmed THR payslip.")
            )

        previous_states = {payslip.id: payslip.state for payslip in self}
        if "l10n_id_thr_paid_date" in values:
            paid_date = fields.Date.to_date(values["l10n_id_thr_paid_date"])
            for payslip in self:
                if not paid_date:
                    if payslip.l10n_id_thr_paid_date:
                        raise UserError(
                            self.env._(
                                "The full THR payment is already recorded and cannot "
                                "be cleared."
                            )
                        )
                    continue
                if not payslip.l10n_id_thr_event_id:
                    raise UserError(
                        self.env._(
                            "A full payment date is only valid on a THR payslip."
                        )
                    )
                if payslip.credit_note:
                    raise UserError(
                        self.env._(
                            "A full THR payment date cannot be recorded on a refund "
                            "payslip."
                        )
                    )
                if payslip.state != "done":
                    raise UserError(
                        self.env._(
                            "Record a full payment date only on a confirmed THR "
                            "payslip."
                        )
                    )
                if (
                    payslip.l10n_id_thr_paid_date
                    and payslip.l10n_id_thr_paid_date != paid_date
                ):
                    raise UserError(
                        self.env._(
                            "The full THR payment is already recorded and cannot be "
                            "changed."
                        )
                    )
        if {"l10n_id_thr_event_id", "employee_id", "state"}.intersection(values):
            pairs = []
            for payslip in self:
                if values.get("state", payslip.state) == "cancel":
                    continue
                if not payslip.credit_note:
                    pairs.append(
                        (
                            values.get(
                                "l10n_id_thr_event_id",
                                payslip.l10n_id_thr_event_id.id,
                            ),
                            values.get("employee_id", payslip.employee_id.id),
                        )
                    )
            self._l10n_id_thr_check_active_pairs(pairs, excluded_ids=self.ids)
        result = super().write(values)
        if not correction_token:
            for payslip in self:
                prior_state = previous_states[payslip.id]
                if (
                    payslip.state == "cancel"
                    and prior_state != "cancel"
                    and payslip.l10n_id_thr_snapshot_ids
                    and not payslip.credit_note
                ):
                    payslip._l10n_id_thr_create_correction_record("cancellation")
                elif (
                    payslip.state == "done"
                    and prior_state != "done"
                    and payslip.l10n_id_thr_event_id
                ):
                    if payslip.credit_note:
                        payslip._l10n_id_thr_create_correction_record("refund")
                    elif payslip.l10n_id_thr_correction_of_id:
                        payslip._l10n_id_thr_create_correction_record("replacement")
        return result

    def _l10n_id_thr_create_correction_record(self, correction_type):
        self.ensure_one()
        if not (self.l10n_id_thr_correction_reason or "").strip():
            raise UserError(self.env._("Enter the reason for the THR correction."))
        if correction_type == "cancellation":
            source = self
            correction = self.env["payroll.payslip"]
        else:
            source = self.l10n_id_thr_correction_of_id
            correction = self
        snapshot = (
            self.l10n_id_thr_correction_snapshot_id
            if correction_type != "cancellation"
            else self.l10n_id_thr_snapshot_ids
        )
        if not source or len(snapshot) != 1:
            raise UserError(
                self.env._("The THR correction is missing its original snapshot.")
            )
        self.env["l10n.id.payroll.thr.correction"].with_context(
            _l10n_id_thr_correction_create_token=_CORRECTION_CREATE_TOKEN
        ).create(
            {
                "correction_type": correction_type,
                "company_id": source.company_id.id,
                "employee_id": source.employee_id.id,
                "event_id": source.l10n_id_thr_event_id.id,
                "source_payslip_id": source.id,
                "source_snapshot_id": snapshot.id,
                "correction_payslip_id": correction.id or False,
                "reason": self.l10n_id_thr_correction_reason,
                "reviewed_by_id": self.env.user.id,
                "reviewed_at": fields.Datetime.now(),
            }
        )
        self.with_context(
            _l10n_id_thr_correction_write_token=_THR_CORRECTION_WRITE_TOKEN
        ).write(
            {
                "l10n_id_thr_correction_type": correction_type,
                "l10n_id_thr_correction_reviewed_by_id": self.env.user.id,
            }
        )

    def copy(self, default=None):
        default = dict(default or {})
        is_thr_refund = bool(
            default.get("credit_note") and self.l10n_id_thr_event_id
        )
        internal_refund = (
            self.env.context.get(_THR_REFUND_WORKFLOW_KEY)
            is _THR_REFUND_WORKFLOW_TOKEN
        )
        if is_thr_refund:
            if not internal_refund or self.state != "done" or self.credit_note:
                raise UserError(
                    self.env._("Use the payslip refund workflow for a THR reversal.")
                )
            if not (self.l10n_id_thr_correction_reason or "").strip():
                raise UserError(
                    self.env._(
                        "Enter a reason before refunding a confirmed THR payslip."
                    )
                )
            default.update(
                {
                    "employee_id": self.employee_id.id,
                    "contract_id": self.contract_id.id,
                    "struct_id": self.struct_id.id,
                    "company_id": self.company_id.id,
                    "date_from": self.date_from,
                    "date_to": self.date_to,
                    "l10n_id_thr_event_id": self.l10n_id_thr_event_id.id,
                    "l10n_id_thr_assignment_id": self.l10n_id_thr_assignment_id.id,
                    "l10n_id_thr_wage_review_id": (
                        self.l10n_id_thr_wage_review_id.id
                    ),
                    "l10n_id_thr_correction_of_id": self.id,
                    "l10n_id_thr_correction_reason": (
                        self.l10n_id_thr_correction_reason
                    ),
                }
            )
        copied_payslip = super().copy(default)
        return copied_payslip

    def refund_sheet(self):
        thr_payslips = self.filtered("l10n_id_thr_event_id")
        for payslip in thr_payslips:
            if payslip.credit_note or payslip.state != "done":
                raise UserError(
                    self.env._("Only a confirmed regular THR payslip can be refunded.")
                )
            if payslip.refunded_id:
                raise UserError(self.env._("A THR payslip can be refunded only once."))
            if not (payslip.l10n_id_thr_correction_reason or "").strip():
                raise UserError(
                    self.env._(
                        "Enter a reason before refunding a confirmed THR payslip."
                    )
                )
        if not thr_payslips:
            return super().refund_sheet()
        refund_self = self.with_context(
            **{_THR_REFUND_WORKFLOW_KEY: _THR_REFUND_WORKFLOW_TOKEN}
        )
        return super(PayrollPayslip, refund_self).refund_sheet()

    @api.constrains(
        "l10n_id_thr_event_id",
        "l10n_id_thr_assignment_id",
        "l10n_id_thr_correction_of_id",
        "l10n_id_thr_correction_snapshot_id",
        "l10n_id_thr_correction_reason",
        "employee_id",
        "company_id",
        "credit_note",
        "state",
    )
    def _check_thr_correction(self):
        for payslip in self:
            original = payslip.l10n_id_thr_correction_of_id
            if not original:
                if payslip.l10n_id_thr_correction_snapshot_id:
                    raise ValidationError(
                        self.env._(
                            "An original THR snapshot requires a linked source payslip."
                        )
                    )
                if (
                    payslip.l10n_id_thr_event_id
                    and not payslip.credit_note
                    and not payslip.l10n_id_thr_snapshot_ids
                ):
                    prior_snapshot = self.env[
                        "l10n.id.payroll.thr.calculation.snapshot"
                    ].search_count(
                        [
                            ("event_id", "=", payslip.l10n_id_thr_event_id.id),
                            ("employee_id", "=", payslip.employee_id.id),
                            ("payslip_id", "!=", payslip.id),
                        ]
                    )
                    if prior_snapshot:
                        raise ValidationError(
                            self.env._(
                                "A new THR payslip for a previously confirmed "
                                "occurrence must link to its original payslip and "
                                "snapshot."
                            )
                        )
                continue
            snapshot = original.l10n_id_thr_snapshot_ids
            if (
                len(snapshot) != 1
                or payslip.l10n_id_thr_correction_snapshot_id != snapshot
                or payslip.employee_id != original.employee_id
                or payslip.company_id != original.company_id
                or payslip.l10n_id_thr_event_id != original.l10n_id_thr_event_id
                or payslip.l10n_id_thr_assignment_id
                != original.l10n_id_thr_assignment_id
            ):
                raise ValidationError(
                    self.env._(
                        "A THR correction must retain the original employee, "
                        "occurrence, company, and calculation snapshot."
                    )
                )
            if not (payslip.l10n_id_thr_correction_reason or "").strip():
                raise ValidationError(
                    self.env._("Enter the reason for the THR correction.")
                )
            if payslip.credit_note:
                if original.state != "done" or original.credit_note:
                    raise ValidationError(
                        self.env._(
                            "A THR refund must reverse a confirmed regular payslip."
                        )
                    )
            elif original.state != "cancel" and not (
                original.refunded_id and original.refunded_id.state == "done"
            ):
                raise ValidationError(
                    self.env._(
                        "A THR replacement requires a canceled or fully refunded "
                        "original payslip."
                    )
                )

    @api.constrains(
        "l10n_id_thr_event_id",
        "l10n_id_thr_assignment_id",
        "l10n_id_thr_wage_review_id",
        "company_id",
        "employee_id",
        "contract_id",
        "state",
    )
    def _check_thr_inputs(self):
        for payslip in self:
            event = payslip.l10n_id_thr_event_id
            assignment = payslip.l10n_id_thr_assignment_id
            review = payslip.l10n_id_thr_wage_review_id
            if not event and not assignment and not review:
                continue
            if not event or not review:
                raise ValidationError(
                    self.env._(
                        "Select a THR occurrence and its reviewed wage basis."
                    )
                )
            if (
                event.company_id != payslip.company_id
                or review.company_id != payslip.company_id
                or review.employee_id != payslip.employee_id
                or review.contract_id != payslip.contract_id
            ):
                raise ValidationError(
                    self.env._(
                        "The THR event, wage review, employee, contract, and payslip "
                        "must belong to the same company and worker."
                    )
                )
            if (
                review.wage_basis_method == "daily_average"
                and review.event_id != event
            ):
                raise ValidationError(
                    self.env._(
                        "The daily wage review must use this THR holiday occurrence."
                    )
                )
            if (
                review.wage_basis_method == "unit_result_average"
                and review.event_id != event
            ):
                raise ValidationError(
                    self.env._(
                        "The unit-result wage review must use this THR holiday "
                        "occurrence."
                    )
                )
            if assignment and (
                assignment.event_id != event
                or assignment.employee_id != payslip.employee_id
                or assignment.company_id != payslip.company_id
            ):
                raise ValidationError(
                    self.env._(
                        "The THR assignment, event, employee, and payslip must belong "
                        "to the same company and worker."
                    )
                )

    def _l10n_id_thr_validate_service(self):
        self.ensure_one()
        contract = self.contract_id
        event_date = self.l10n_id_thr_event_id.event_date
        if not contract or not contract.contract_date_start:
            raise UserError(
                self.env._(
                    "Enter a contract start date before calculating THR eligibility."
                )
            )
        if contract.contract_date_start > event_date:
            raise UserError(
                self.env._(
                    "The contract cannot start after the THR holiday occurrence."
                )
            )
        termination_date = contract.departure_date
        if termination_date and termination_date < contract.contract_date_start:
            raise UserError(
                self.env._(
                    "The termination date cannot be before the contract start date."
                )
            )
        if contract.fixed_term:
            if not contract.contract_date_end:
                raise UserError(
                    self.env._("Enter the end date for this PKWT contract.")
                )
            if contract.contract_date_end < event_date or (
                termination_date and termination_date < event_date
            ):
                raise UserError(
                    self.env._(
                        "A PKWT contract that ends before the holiday is not eligible "
                        "for the PKWTT termination exception."
                    )
                )
        elif contract.contract_date_end and (
            contract.contract_date_end != termination_date
        ):
            raise UserError(
                self.env._(
                    "The contract type and contract end date conflict. Review the "
                    "contract as PKWT or clear its end date before calculating THR."
                )
            )
        if (
            not contract.fixed_term
            and termination_date
            and termination_date < event_date
        ):
            days_before_event = (event_date - termination_date).days
            if days_before_event > 30:
                raise UserError(
                    self.env._(
                        "A PKWTT termination more than 30 days before the holiday "
                        "is not eligible for THR."
                    )
                )
        details = self._l10n_id_thr_service_values()
        if details["completed_service_months"] < 1:
            raise UserError(
                self.env._(
                    "A worker must complete at least one month of continuous service "
                    "to be eligible for THR."
                )
            )
        return details

    def _l10n_id_thr_validate_for_confirmation(self, policy=None):
        self.ensure_one()
        if not self.l10n_id_thr_event_id:
            return self.env["payroll.salary.rule"]
        if self.credit_note:
            return self._l10n_id_thr_validate_refund()
        if self.company_id.currency_id.name != "IDR":
            raise UserError(
                self.env._("THR calculation is available for IDR companies only.")
            )
        event = self.l10n_id_thr_event_id
        assignment = self.l10n_id_thr_assignment_id
        if event.state != "reviewed":
            raise UserError(
                self.env._(
                    "Review the THR holiday occurrence before confirming the payslip."
                )
            )
        if not assignment or assignment.needs_review:
            raise UserError(
                self.env._(
                    "Assign and review this worker's holiday occurrence before "
                    "confirming the THR payslip. Review it again after occurrence "
                    "details change."
                )
            )
        if (
            assignment.continued_service_transfer
            and self.contract_id.contract_date_start
            and (
                assignment.transfer_prior_service_end_date
                >= self.contract_id.contract_date_start
            )
        ):
            raise UserError(
                self.env._(
                    "The verified prior service period must end before the current "
                    "company contract starts."
                )
            )
        if assignment.continued_service_transfer and assignment.transfer_prior_thr_paid:
            raise UserError(
                self.env._(
                    "Transfer evidence shows that the prior employer already paid "
                    "THR for this holiday occurrence. Do not create another "
                    "entitlement."
                )
            )
        review = self.l10n_id_thr_wage_review_id
        if not review or review.state != "reviewed":
            raise UserError(
                self.env._(
                    "Review the monthly THR wage basis before confirming the payslip."
                )
            )
        if review.wage_basis_method == "daily_average" and (
            review.event_id != event
            or review.source_values.get("event_revision") != event.revision
        ):
            raise UserError(
                self.env._(
                    "Review the daily wage basis again after the THR occurrence "
                    "changes."
                )
            )
        if review.wage_basis_method == "unit_result_average" and (
            review.event_id != event
            or review.source_values.get("event_revision") != event.revision
        ):
            raise UserError(
                self.env._(
                    "Review the unit-result wage history again after the THR "
                    "occurrence changes."
                )
            )
        if review.wage_basis_method == "hourly_part_time":
            rate_period = review.source_values
            contract = self.contract_id
            if (
                rate_period.get("rate_period_start")
                != fields.Date.to_string(contract.contract_date_start)
                or rate_period.get("rate_period_end")
                != (
                    fields.Date.to_string(contract.contract_date_end)
                    if contract.contract_date_end
                    else False
                )
            ):
                raise UserError(
                    self.env._(
                        "The contract period changed after the hourly wage review. "
                        "Review the hourly wage basis again."
                    )
                )
        self._l10n_id_thr_policy_for_calculation(policy=policy)
        if not (self.date_from <= event.event_date <= self.date_to):
            raise ValidationError(
                self.env._(
                    "The payslip period must include the THR holiday occurrence date."
                )
            )
        service_details = self._l10n_id_thr_validate_service()
        rules = self._get_salary_rules().filtered(
            lambda rule: rule.l10n_id_thr_result_kind == "thr_amount"
        )
        if len(rules) != 1:
            raise UserError(
                self.env._(
                    "The payslip structure must contain exactly one THR result rule."
                )
            )
        return rules, service_details

    def _l10n_id_thr_validate_refund(self):
        self.ensure_one()
        original = self.l10n_id_thr_correction_of_id
        snapshot = self.l10n_id_thr_correction_snapshot_id
        if (
            not original
            or original.state != "done"
            or original.credit_note
            or not snapshot
            or snapshot != original.l10n_id_thr_snapshot_ids
            or not self.l10n_id_thr_correction_reason
        ):
            raise UserError(
                self.env._(
                    "A THR refund must link to its confirmed original snapshot and "
                    "include a correction reason."
                )
            )
        if self.company_id.currency_id.name != "IDR":
            raise UserError(
                self.env._("THR calculation is available for IDR companies only.")
            )
        rules = self._get_salary_rules().filtered(
            lambda rule: rule.l10n_id_thr_result_kind == "thr_amount"
        )
        if len(rules) != 1:
            raise UserError(
                self.env._(
                    "The payslip structure must contain exactly one THR result rule."
                )
            )
        return rules, False

    def action_payslip_done(self):
        thr_payslips = self.filtered("l10n_id_thr_event_id")
        thr_rules_and_service_by_payslip = {}
        for payslip in thr_payslips:
            thr_rules_and_service_by_payslip[payslip.id] = (
                payslip._l10n_id_thr_validate_for_confirmation()
            )

        confirmation_self = self.with_context(
            **{
                _THR_CONFIRMATION_WORKFLOW_KEY: _THR_CONFIRMATION_WORKFLOW_TOKEN,
            }
        )
        result = super(PayrollPayslip, confirmation_self).action_payslip_done()
        for payslip in thr_payslips:
            rule, service_details = thr_rules_and_service_by_payslip[payslip.id]
            result_lines = payslip.line_ids.filtered(
                lambda line: line.salary_rule_id == rule
            )
            if len(result_lines) != 1:
                raise UserError(
                    self.env._(
                        "The confirmed payslip must contain one THR result line."
                    )
                )
            if payslip.credit_note:
                continue
            event = payslip.l10n_id_thr_event_id
            assignment = payslip.l10n_id_thr_assignment_id
            review = payslip.l10n_id_thr_wage_review_id
            calculation_details = payslip._l10n_id_thr_calculation_details()
            policy = calculation_details["policy"]
            payslip.env["l10n.id.payroll.thr.calculation.snapshot"].with_context(
                _l10n_id_thr_snapshot_create_token=_SNAPSHOT_CREATE_TOKEN
            ).create(
                {
                    "payslip_id": payslip.id,
                    "result_kind": "thr_amount",
                    "event_id": event.id,
                    "event_name": event.name,
                    "holiday_year": event.holiday_year,
                    "event_date": event.event_date,
                    "payment_deadline": event.payment_deadline,
                    "event_revision": event.revision,
                    "event_review_evidence": event.review_evidence,
                    "event_reviewed_by_id": event.reviewed_by_id.id,
                    "assignment_id": assignment.id,
                    "assignment_alternate_date": assignment.alternate_date,
                    "assignment_review_evidence": assignment.assignment_evidence,
                    "assignment_agreement_evidence": assignment.agreement_evidence,
                    "assignment_reviewed_by_id": assignment.reviewed_by_id.id,
                    "assignment_reviewed_at": assignment.reviewed_at,
                    "assignment_reviewed_event_revision": (
                        assignment.reviewed_event_revision
                    ),
                    "employee_id": payslip.employee_id.id,
                    "contract_id": payslip.contract_id.id,
                    "company_id": payslip.company_id.id,
                    "currency_id": payslip.company_id.currency_id.id,
                    "wage_review_id": review.id,
                    "wage_reviewed_by_id": review.reviewed_by_id.id,
                    "wage_reviewed_at": review.reviewed_at,
                    "monthly_wage": review.monthly_wage,
                    "wage_basis_method": review.wage_basis_method,
                    "wage_source_values": review.source_values,
                    "policy_id": policy.id,
                    "policy_name": policy.name,
                    "policy_source_type": policy.source_type,
                    "policy_source_reference": policy.source_reference,
                    "policy_version": policy.version,
                    "policy_reviewed_by_id": policy.reviewed_by_id.id,
                    "policy_reviewed_at": policy.reviewed_at,
                    "policy_effective_from": policy.effective_from,
                    "policy_effective_to": policy.effective_to,
                    "policy_monthly_thr_amount": policy.monthly_thr_amount,
                    "contract_type": service_details["contract_type"],
                    "contract_start_date": service_details["contract_start_date"],
                    "contract_end_date": service_details["contract_end_date"],
                    "termination_date": service_details["termination_date"],
                    "service_start_date": service_details["service_start_date"],
                    "service_end_date": service_details["service_end_date"],
                    "transfer_service_values": service_details[
                        "transfer_service_values"
                    ],
                    "completed_service_months": service_details[
                        "completed_service_months"
                    ],
                    "statutory_amount": calculation_details["statutory_amount"],
                    "policy_amount": calculation_details["policy_amount"],
                    "formula_version": (
                        "thr-service-policy-v4"
                        if service_details["transfer_service_values"].get(
                            "continued_service_transfer"
                        )
                        else "thr-service-policy-v3"
                    ),
                    "result_amount": result_lines.total,
                    "created_by_id": self.env.user.id,
                    "confirmed_at": fields.Datetime.now(),
                }
            )
            event._mark_calculation_confirmed()
        return result

    def action_payslip_cancel(self):
        cancellation_self = self.with_context(
            **{
                _THR_CANCELLATION_WORKFLOW_KEY: _THR_CANCELLATION_WORKFLOW_TOKEN,
            }
        )
        return super(PayrollPayslip, cancellation_self).action_payslip_cancel()

    def init(self):
        self.env.cr.execute(
            """
            DROP INDEX IF EXISTS payroll_payslip_thr_active_event_employee_uniq
            """
        )
        self.env.cr.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS
                payroll_payslip_thr_active_event_employee_uniq
            ON payroll_payslip (l10n_id_thr_event_id, employee_id)
            WHERE l10n_id_thr_event_id IS NOT NULL
                AND state != 'cancel'
                AND credit_note IS FALSE
                AND refunded_id IS NULL
            """
        )
