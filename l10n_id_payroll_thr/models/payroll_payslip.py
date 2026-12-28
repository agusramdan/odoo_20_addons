from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .l10n_id_payroll_thr_calculation_snapshot import _SNAPSHOT_CREATE_TOKEN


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
    l10n_id_thr_payment_deadline = fields.Date(
        compute="_compute_l10n_id_thr_payment_tracking",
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
        return {
            "contract_type": contract_type,
            "contract_start_date": contract_start_date,
            "contract_end_date": contract_end_date,
            "termination_date": termination_date,
            "service_start_date": contract_start_date,
            "service_end_date": service_end_date,
            "completed_service_months": _completed_service_months(
                contract_start_date, service_end_date
            ),
        }

    def _l10n_id_thr_policy_for_calculation(self):
        self.ensure_one()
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

    def _l10n_id_thr_calculation_details(self):
        self.ensure_one()
        policy = self._l10n_id_thr_policy_for_calculation()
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
        pairs = [
            (values.get("l10n_id_thr_event_id"), values.get("employee_id"))
            for values in vals_list
            if values.get("state") != "cancel"
        ]
        self._l10n_id_thr_check_active_pairs(pairs)
        return vals_list

    def write(self, values):
        if {"company_id", "employee_id", "l10n_id_thr_event_id"}.intersection(
            values
        ) and any(payslip.l10n_id_thr_paid_date for payslip in self):
            raise UserError(
                self.env._(
                    "A paid THR payslip cannot change its company, worker, or holiday "
                    "occurrence."
                )
            )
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
        return super().write(values)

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

    def _l10n_id_thr_validate_for_confirmation(self):
        self.ensure_one()
        if not self.l10n_id_thr_event_id:
            return self.env["payroll.salary.rule"]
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
        review = self.l10n_id_thr_wage_review_id
        if not review or review.state != "reviewed":
            raise UserError(
                self.env._(
                    "Review the monthly THR wage basis before confirming the payslip."
                )
            )
        self._l10n_id_thr_policy_for_calculation()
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

    def action_payslip_done(self):
        thr_payslips = self.filtered("l10n_id_thr_event_id")
        thr_rules_and_service_by_payslip = {}
        for payslip in thr_payslips:
            thr_rules_and_service_by_payslip[payslip.id] = (
                payslip._l10n_id_thr_validate_for_confirmation()
            )

        result = super().action_payslip_done()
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
                    "completed_service_months": service_details[
                        "completed_service_months"
                    ],
                    "statutory_amount": calculation_details["statutory_amount"],
                    "policy_amount": calculation_details["policy_amount"],
                    "formula_version": "thr-service-policy-v3",
                    "result_amount": result_lines.total,
                    "created_by_id": self.env.user.id,
                    "confirmed_at": fields.Datetime.now(),
                }
            )
            event._mark_calculation_confirmed()
        return result

    def init(self):
        self.env.cr.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS
                payroll_payslip_thr_active_event_employee_uniq
            ON payroll_payslip (l10n_id_thr_event_id, employee_id)
            WHERE l10n_id_thr_event_id IS NOT NULL AND state != 'cancel'
            """
        )
