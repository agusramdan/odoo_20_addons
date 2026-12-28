from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .l10n_id_payroll_thr_calculation_snapshot import _SNAPSHOT_CREATE_TOKEN


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_thr_event_id = fields.Many2one(
        "l10n.id.payroll.thr.event",
        string="THR Holiday Occurrence",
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

    @api.constrains(
        "l10n_id_thr_event_id",
        "l10n_id_thr_wage_review_id",
        "company_id",
        "employee_id",
        "contract_id",
        "state",
    )
    def _check_thr_inputs(self):
        for payslip in self:
            event = payslip.l10n_id_thr_event_id
            review = payslip.l10n_id_thr_wage_review_id
            if not event and not review:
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
            duplicates = self.search_count(
                [
                    ("id", "not in", payslip.ids),
                    ("l10n_id_thr_event_id", "=", event.id),
                    ("employee_id", "=", payslip.employee_id.id),
                    ("state", "!=", "cancel"),
                ]
            )
            if duplicates:
                raise ValidationError(
                    self.env._(
                        "This employee already has an active payslip for this THR "
                        "occurrence."
                    )
                )

    def _l10n_id_thr_completed_service_months(self):
        self.ensure_one()
        start_date = self.contract_id.contract_date_start
        event_date = self.l10n_id_thr_event_id.event_date
        if not start_date or start_date > event_date:
            return 0
        months = (event_date.year - start_date.year) * 12
        months += event_date.month - start_date.month
        if event_date.day < start_date.day:
            months -= 1
        return months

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
        service_months = min(self._l10n_id_thr_completed_service_months(), 12)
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

    def _l10n_id_thr_validate_for_confirmation(self):
        self.ensure_one()
        if not self.l10n_id_thr_event_id:
            return self.env["payroll.salary.rule"]
        if self.company_id.currency_id.name != "IDR":
            raise UserError(
                self.env._("THR calculation is available for IDR companies only.")
            )
        review = self.l10n_id_thr_wage_review_id
        if not review or review.state != "reviewed":
            raise UserError(
                self.env._(
                    "Review the monthly THR wage basis before confirming the payslip."
                )
            )
        self._l10n_id_thr_policy_for_calculation()
        if not (self.date_from <= self.l10n_id_thr_event_id.event_date <= self.date_to):
            raise ValidationError(
                self.env._(
                    "The payslip period must include the THR holiday occurrence date."
                )
            )
        service_months = self._l10n_id_thr_completed_service_months()
        if service_months < 12:
            raise UserError(
                self.env._(
                    "This first THR workflow requires at least 12 completed months "
                    "of service by the holiday date."
                )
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
        return rules

    def action_payslip_done(self):
        thr_payslips = self.filtered("l10n_id_thr_event_id")
        thr_rules_by_payslip = {}
        for payslip in thr_payslips:
            thr_rules_by_payslip[payslip.id] = (
                payslip._l10n_id_thr_validate_for_confirmation()
            )

        result = super().action_payslip_done()
        for payslip in thr_payslips:
            rule = thr_rules_by_payslip[payslip.id]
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
                    "event_date": event.event_date,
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
                    "completed_service_months": (
                        payslip._l10n_id_thr_completed_service_months()
                    ),
                    "statutory_amount": calculation_details["statutory_amount"],
                    "policy_amount": calculation_details["policy_amount"],
                    "formula_version": "thr-monthly-v2",
                    "result_amount": result_lines.total,
                    "created_by_id": self.env.user.id,
                    "confirmed_at": fields.Datetime.now(),
                }
            )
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
