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
        pairs = [
            (values.get("l10n_id_thr_event_id"), values.get("employee_id"))
            for values in vals_list
            if values.get("state") != "cancel"
        ]
        self._l10n_id_thr_check_active_pairs(pairs)
        return vals_list

    def write(self, values):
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
                    "monthly_wage": review.monthly_wage,
                    "completed_service_months": (
                        payslip._l10n_id_thr_completed_service_months()
                    ),
                    "formula_version": "thr-monthly-v1",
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
