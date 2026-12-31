from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_REVIEW_WRITE_TOKEN = object()
_PART_TIME_MONTHLY_EQUIVALENT_HOURS = 126


class L10nIdPayrollThrWageReview(models.Model):
    _name = "l10n.id.payroll.thr.wage.review"
    _description = "Reviewed THR Wage Basis"
    _order = "id desc"

    name = fields.Char(compute="_compute_name")
    employee_id = fields.Many2one(
        "hr.employee", required=True, index=True, ondelete="restrict"
    )
    contract_id = fields.Many2one(
        "hr.version", required=True, index=True, ondelete="restrict"
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
        ondelete="restrict",
    )
    event_id = fields.Many2one(
        "l10n.id.payroll.thr.event",
        string="THR Holiday Occurrence",
        index=True,
        ondelete="restrict",
        copy=False,
    )
    currency_id = fields.Many2one(
        related="company_id.currency_id", readonly=True, related_sudo=False
    )
    wage_basis_method = fields.Selection(
        [
            ("monthly_without_allowances", "Monthly Wages Without Allowances"),
            ("basic_plus_fixed_allowances", "Basic Wages Plus Fixed Allowances"),
            ("daily_average", "Daily Wages Averaged Over Service Period"),
            ("unit_result_average", "Unit-Result Wage Average"),
            ("hourly_part_time", "Part-Time Hourly Wage"),
        ],
        required=True,
        default="monthly_without_allowances",
    )
    included_fixed_allowance_ids = fields.Many2many(
        "l10n.id.payroll.fixed.allowance",
        relation="l10n_id_thr_wage_review_fixed_allowance_rel",
        column1="wage_review_id",
        column2="fixed_allowance_id",
        string="Fixed Allowance Components Included",
        groups="hr.group_hr_manager",
        copy=False,
    )
    daily_history_source = fields.Selection(
        [
            ("confirmed_payslips", "Confirmed Payslips"),
            ("manual", "Manual Historical Basis"),
        ],
        required=True,
        default="confirmed_payslips",
        copy=False,
    )
    daily_wage_rule_ids = fields.Many2many(
        "payroll.salary.rule",
        relation="l10n_id_thr_daily_wage_rule_rel",
        column1="wage_review_id",
        column2="salary_rule_id",
        string="Daily Wage Salary Rules",
        groups="hr.group_hr_manager",
        copy=False,
    )
    unit_result_history_source = fields.Selection(
        [
            ("confirmed_payslips", "Confirmed Payslips"),
            ("manual", "Approved Manual Exception"),
        ],
        required=True,
        default="confirmed_payslips",
        copy=False,
    )
    unit_result_wage_rule_ids = fields.Many2many(
        "payroll.salary.rule",
        relation="l10n_id_thr_unit_wage_rule_rel",
        column1="wage_review_id",
        column2="salary_rule_id",
        string="Unit-Result Wage Salary Rules",
        groups="hr.group_hr_manager",
        copy=False,
    )
    unit_result_legal_review_reference = fields.Char(
        string="Legal Review Reference", groups="hr.group_hr_manager", copy=False
    )
    unit_result_legal_reviewer_id = fields.Many2one(
        "res.users",
        string="Legal Reviewer",
        ondelete="restrict",
        groups="hr.group_hr_manager",
        copy=False,
    )
    manual_monthly_wage = fields.Monetary(
        string="Reviewed Historical Monthly Average",
        currency_field="currency_id",
        groups="hr.group_hr_manager",
        copy=False,
    )
    manual_period_start = fields.Date(
        string="Observed Period Start", groups="hr.group_hr_manager", copy=False
    )
    manual_period_end = fields.Date(
        string="Observed Period End", groups="hr.group_hr_manager", copy=False
    )
    manual_reason = fields.Text(groups="hr.group_hr_manager", copy=False)
    manual_evidence = fields.Text(groups="hr.group_hr_manager", copy=False)
    part_time_status = fields.Selection(
        [
            ("unreviewed", "Not Reviewed"),
            ("part_time", "Part-Time"),
            ("not_part_time", "Not Part-Time"),
        ],
        string="Reviewed Part-Time Status",
        required=True,
        default="unreviewed",
        groups="hr.group_hr_manager",
        copy=False,
    )
    hourly_rate = fields.Monetary(
        string="Reviewed Hourly Rate",
        currency_field="currency_id",
        groups="hr.group_hr_manager",
        copy=False,
    )
    fixed_allowance_mapping_reviewed = fields.Boolean(
        string="I reviewed the fixed allowance mapping",
        groups="hr.group_hr_manager",
        copy=False,
    )
    monthly_wage = fields.Monetary(
        string="Reviewed Monthly Wage Basis",
        currency_field="currency_id",
        readonly=True,
        copy=False,
    )
    source_values = fields.Json(readonly=True, copy=False)
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed")],
        required=True,
        default="draft",
        readonly=True,
        copy=False,
    )
    reviewed_by_id = fields.Many2one("res.users", readonly=True, copy=False)
    reviewed_at = fields.Datetime(readonly=True, copy=False)

    @api.depends("employee_id", "contract_id", "monthly_wage")
    def _compute_name(self):
        for review in self:
            review.name = self.env._(
                "%(employee)s · %(wage)s THR wage basis",
                employee=review.employee_id.name or "New",
                wage=review.monthly_wage,
            )

    @api.constrains(
        "employee_id",
        "contract_id",
        "company_id",
        "event_id",
        "wage_basis_method",
        "included_fixed_allowance_ids",
    )
    def _check_employee_contract_company(self):
        for review in self:
            if (
                review.contract_id.employee_id != review.employee_id
                or review.contract_id.company_id != review.company_id
                or (
                    review.employee_id.company_id
                    and review.employee_id.company_id != review.company_id
                )
            ):
                raise ValidationError(
                    self.env._(
                        "The contract and employee must belong to the review company."
                    )
                )
            if review.wage_basis_method in ("daily_average", "unit_result_average"):
                if not review.event_id:
                    raise ValidationError(
                        self.env._(
                            "Select the THR occurrence for this historical wage review."
                        )
                    )
                if review.event_id.company_id != review.company_id:
                    raise ValidationError(
                        self.env._(
                            "The historical wage review event must belong to the "
                            "company."
                        )
                    )
            elif review.event_id:
                raise ValidationError(
                    self.env._(
                        "Only a daily wage review can be linked to a THR occurrence."
                    )
                )
            if (
                review.env.user.has_group("hr.group_hr_manager")
                and review.included_fixed_allowance_ids
                and review.included_fixed_allowance_ids.version_id
                != review.contract_id
            ):
                raise ValidationError(
                    self.env._(
                        "Fixed allowance components must belong to the reviewed "
                        "contract."
                    )
                )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if any(
            values.get("state") != "draft"
            or values.get("reviewed_by_id")
            or values.get("reviewed_at")
            or values.get("monthly_wage")
            or values.get("source_values")
            for values in vals_list
        ):
            raise UserError(
                self.env._("Create a draft wage basis and review it explicitly.")
            )
        return vals_list

    def write(self, values):
        has_review_token = (
            self.env.context.get("_l10n_id_thr_review_write_token")
            is _REVIEW_WRITE_TOKEN
        )
        protected_fields = {
            "state",
            "reviewed_by_id",
            "reviewed_at",
            "monthly_wage",
            "source_values",
        }
        if not has_review_token and (
            protected_fields.intersection(values)
            or any(review.state == "reviewed" for review in self)
        ):
            raise UserError(
                self.env._(
                    "Reviewed THR wage bases are frozen. Create a new review."
                )
            )
        return super().write(values)

    def _l10n_id_thr_daily_observation_period(self):
        self.ensure_one()
        event = self.event_id
        contract_start = self.contract_id.contract_date_start
        event_date = event.event_date
        if event.state != "reviewed":
            raise UserError(
                self.env._(
                    "Review the holiday occurrence before reviewing daily wage history."
                )
            )
        if not contract_start or event_date <= contract_start:
            raise ValidationError(
                self.env._(
                    "The contract must start before the THR event to review daily "
                    "wage history."
                )
            )

        service_months = (event_date.year - contract_start.year) * 12
        service_months += event_date.month - contract_start.month
        if contract_start + relativedelta(months=service_months) > event_date:
            service_months -= 1
        service_months = max(service_months, 0)
        if service_months < 1:
            raise ValidationError(
                self.env._(
                    "A daily wage basis needs at least one completed service month."
                )
            )

        legal_period_start = max(
            contract_start, event_date - relativedelta(months=12)
        )
        legal_period_end = event_date - timedelta(days=1)
        event_month_start = event_date.replace(day=1)
        source_period_start = (
            event_month_start - relativedelta(months=12)
            if service_months >= 12
            else contract_start.replace(day=1)
        )
        source_period_end = event_month_start - timedelta(days=1)
        if source_period_end < source_period_start:
            raise ValidationError(
                self.env._("The daily wage observation period is empty.")
            )
        observation_months = (source_period_end.year - source_period_start.year) * 12
        observation_months += source_period_end.month - source_period_start.month + 1
        return {
            "event": event,
            "event_date": event_date,
            "event_revision": event.revision,
            "completed_service_months": service_months,
            "legal_period_start": legal_period_start,
            "legal_period_end": legal_period_end,
            "source_period_start": source_period_start,
            "source_period_end": source_period_end,
            "observation_months": observation_months,
        }

    def _l10n_id_thr_daily_source_values(self):
        self.ensure_one()
        if not self.env.user.has_group("hr.group_hr_manager"):
            raise UserError(
                self.env._("An HR Manager must review daily wage history.")
            )
        period = self._l10n_id_thr_daily_observation_period()
        currency = self.company_id.currency_id
        period_start = period["source_period_start"]
        period_end = period["source_period_end"]
        if self.daily_history_source == "manual":
            if self.daily_wage_rule_ids:
                raise ValidationError(
                    self.env._(
                        "Remove daily wage salary rules when using a manual historical "
                        "basis."
                    )
                )
            if (
                self.manual_monthly_wage <= 0
                or self.manual_period_start != period_start
                or self.manual_period_end != period_end
                or not (self.manual_reason or "").strip()
                or not (self.manual_evidence or "").strip()
            ):
                raise ValidationError(
                    self.env._(
                        "A manual daily wage basis needs a positive monthly average, "
                        "the full observed period, a reason, and evidence."
                    )
                )
            monthly_wage = currency.round(self.manual_monthly_wage)
            source_values = {
                "method": "daily_average",
                "source": "manual",
                "event_id": self.event_id.id,
                "event_revision": period["event_revision"],
                "contract_version_id": self.contract_id.id,
                "legal_service_period_start": fields.Date.to_string(
                    period["legal_period_start"]
                ),
                "legal_service_period_end": fields.Date.to_string(
                    period["legal_period_end"]
                ),
                "source_period_start": fields.Date.to_string(period_start),
                "source_period_end": fields.Date.to_string(period_end),
                "observed_period_start": fields.Date.to_string(period_start),
                "observed_period_end": fields.Date.to_string(period_end),
                "completed_service_months": period["completed_service_months"],
                "observation_months": period["observation_months"],
                "monthly_wage": monthly_wage,
                "reason": self.manual_reason.strip(),
                "evidence": self.manual_evidence.strip(),
                "currency": currency.name,
            }
            return monthly_wage, source_values

        if not self.daily_wage_rule_ids:
            raise ValidationError(
                self.env._(
                    "Select the salary rules that contain the daily wage history."
                )
            )
        payslips = self.env["payroll.payslip"].search_fetch(
            [
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("state", "=", "done"),
                ("l10n_id_thr_event_id", "=", False),
                ("date_from", "<=", period_end),
                ("date_to", ">=", period_start),
            ],
            ["date_from", "date_to", "line_ids"],
            order="date_from, date_to, id",
        )
        source_payslips = []
        covered_until = period_start
        for payslip in payslips:
            if payslip.date_from < period_start or payslip.date_to > period_end:
                raise UserError(
                    self.env._(
                        "A confirmed payslip period crosses the daily wage observation "
                        "boundary. Use a reviewed manual historical basis."
                    )
                )
            if payslip.date_from < covered_until:
                raise UserError(
                    self.env._(
                        "Confirmed daily wage history has overlapping payslip periods. "
                        "Use a reviewed manual historical basis."
                    )
                )
            if payslip.date_from > covered_until:
                raise UserError(
                    self.env._(
                        "Confirmed daily wage history has a missing period. Use a "
                        "reviewed manual historical basis instead of treating it as "
                        "zero."
                    )
                )
            wage_lines = payslip.line_ids.filtered(
                lambda line: line.salary_rule_id in self.daily_wage_rule_ids
            )
            line_values = [
                {
                    "line_id": line.id,
                    "salary_rule_id": line.salary_rule_id.id,
                    "salary_rule_name": line.salary_rule_id.name,
                    "amount": line.total,
                }
                for line in wage_lines
            ]
            source_payslips.append(
                {
                    "payslip_id": payslip.id,
                    "date_from": fields.Date.to_string(payslip.date_from),
                    "date_to": fields.Date.to_string(payslip.date_to),
                    "wage_lines": line_values,
                    "amount": sum(line["amount"] for line in line_values),
                }
            )
            covered_until = payslip.date_to + timedelta(days=1)
        if covered_until <= period_end:
            raise UserError(
                self.env._(
                    "Confirmed daily wage history does not cover the full observation "
                    "period. Use a reviewed manual historical basis instead of "
                    "treating missing periods as zero."
                )
            )
        source_total = sum(source["amount"] for source in source_payslips)
        monthly_wage = currency.round(source_total / period["observation_months"])
        source_values = {
            "method": "daily_average",
            "source": "confirmed_payslips",
            "event_id": self.event_id.id,
            "event_revision": period["event_revision"],
            "contract_version_id": self.contract_id.id,
            "salary_rule_ids": self.daily_wage_rule_ids.ids,
            "legal_service_period_start": fields.Date.to_string(
                period["legal_period_start"]
            ),
            "legal_service_period_end": fields.Date.to_string(
                period["legal_period_end"]
            ),
            "source_period_start": fields.Date.to_string(period_start),
            "source_period_end": fields.Date.to_string(period_end),
            "observed_period_start": fields.Date.to_string(period_start),
            "observed_period_end": fields.Date.to_string(period_end),
            "completed_service_months": period["completed_service_months"],
            "observation_months": period["observation_months"],
            "source_payslips": source_payslips,
            "source_total": source_total,
            "monthly_wage": monthly_wage,
            "currency": currency.name,
        }
        return monthly_wage, source_values

    def _l10n_id_thr_unit_result_observation_period(self):
        self.ensure_one()
        event = self.event_id
        if event.state != "reviewed":
            raise UserError(
                self.env._(
                    "Review the holiday occurrence before reviewing unit-result wage "
                    "history."
                )
            )
        event_month_start = event.event_date.replace(day=1)
        period_start = event_month_start - relativedelta(months=12)
        period_end = event_month_start - timedelta(days=1)
        return {
            "event": event,
            "event_revision": event.revision,
            "period_start": period_start,
            "period_end": period_end,
            "observation_months": 12,
        }

    def _l10n_id_thr_unit_result_source_values(self):
        self.ensure_one()
        if not self.env.user.has_group("hr.group_hr_manager"):
            raise UserError(
                self.env._("An HR Manager must review unit-result wage history.")
            )
        period = self._l10n_id_thr_unit_result_observation_period()
        period_start = period["period_start"]
        period_end = period["period_end"]
        currency = self.company_id.currency_id
        if self.unit_result_history_source == "manual":
            if self.unit_result_wage_rule_ids:
                raise ValidationError(
                    self.env._(
                        "Remove unit-result salary rules when using a manual "
                        "historical exception."
                    )
                )
            if (
                self.manual_monthly_wage <= 0
                or not self.manual_period_start
                or not self.manual_period_end
                or self.manual_period_start > self.manual_period_end
                or self.manual_period_start < period_start
                or self.manual_period_end > period_end
                or not (self.manual_reason or "").strip()
                or not (self.manual_evidence or "").strip()
                or not (self.unit_result_legal_review_reference or "").strip()
                or not self.unit_result_legal_reviewer_id
            ):
                raise ValidationError(
                    self.env._(
                        "An approved unit-result exception needs a positive average, "
                        "an observed period inside the 12-month window, a reason, "
                        "HR evidence, a legal review reference, and a named legal "
                        "reviewer."
                    )
                )
            monthly_wage = currency.round(self.manual_monthly_wage)
            source_values = {
                "method": "unit_result_average",
                "source": "manual_legal_exception",
                "event_id": self.event_id.id,
                "event_revision": period["event_revision"],
                "contract_version_id": self.contract_id.id,
                "observation_months": period["observation_months"],
                "required_period_start": fields.Date.to_string(period_start),
                "required_period_end": fields.Date.to_string(period_end),
                "source_period_start": fields.Date.to_string(period_start),
                "source_period_end": fields.Date.to_string(period_end),
                "observed_period_start": fields.Date.to_string(
                    self.manual_period_start
                ),
                "observed_period_end": fields.Date.to_string(self.manual_period_end),
                "monthly_wage": monthly_wage,
                "reason": self.manual_reason.strip(),
                "hr_evidence": self.manual_evidence.strip(),
                "legal_review_reference": (
                    self.unit_result_legal_review_reference.strip()
                ),
                "legal_review_reviewer_id": self.unit_result_legal_reviewer_id.id,
                "legal_review_reviewer_name": self.unit_result_legal_reviewer_id.name,
                "currency": currency.name,
            }
            return monthly_wage, source_values

        if not self.unit_result_wage_rule_ids:
            raise ValidationError(
                self.env._(
                    "Select the salary rules that contain unit-result wage history."
                )
            )
        payslips = self.env["payroll.payslip"].search_fetch(
            [
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("state", "=", "done"),
                ("l10n_id_thr_event_id", "=", False),
                ("date_from", "<=", period_end),
                ("date_to", ">=", period_start),
            ],
            ["date_from", "date_to", "line_ids"],
            order="date_from, date_to, id",
        )
        source_payslips = []
        covered_until = period_start
        for payslip in payslips:
            if payslip.date_from < period_start or payslip.date_to > period_end:
                raise UserError(
                    self.env._(
                        "A confirmed payslip period crosses the 12-month unit-result "
                        "window. Use an approved manual legal exception."
                    )
                )
            if payslip.date_from < covered_until:
                raise UserError(
                    self.env._(
                        "Confirmed unit-result history has overlapping payslip "
                        "periods. Use an approved manual legal exception."
                    )
                )
            if payslip.date_from > covered_until:
                raise UserError(
                    self.env._(
                        "Confirmed unit-result history has a missing period. The "
                        "full 12 months are required; use an approved manual legal "
                        "exception if a different period is legally supported."
                    )
                )
            wage_lines = payslip.line_ids.filtered(
                lambda line: line.salary_rule_id in self.unit_result_wage_rule_ids
            )
            line_values = [
                {
                    "line_id": line.id,
                    "salary_rule_id": line.salary_rule_id.id,
                    "salary_rule_name": line.salary_rule_id.name,
                    "amount": line.total,
                }
                for line in wage_lines
            ]
            source_payslips.append(
                {
                    "payslip_id": payslip.id,
                    "date_from": fields.Date.to_string(payslip.date_from),
                    "date_to": fields.Date.to_string(payslip.date_to),
                    "wage_lines": line_values,
                    "amount": sum(line["amount"] for line in line_values),
                }
            )
            covered_until = payslip.date_to + timedelta(days=1)
        if covered_until <= period_end:
            raise UserError(
                self.env._(
                    "Confirmed unit-result history does not cover all 12 months. "
                    "Automatic averaging is blocked; use an approved manual legal "
                    "exception only when another period is legally supported."
                )
            )

        source_total = sum(source["amount"] for source in source_payslips)
        monthly_wage = currency.round(source_total / period["observation_months"])
        source_values = {
            "method": "unit_result_average",
            "source": "confirmed_payslips",
            "event_id": self.event_id.id,
            "event_revision": period["event_revision"],
            "contract_version_id": self.contract_id.id,
            "salary_rule_ids": self.unit_result_wage_rule_ids.ids,
            "mapped_salary_rules": [
                {"id": rule.id, "code": rule.code, "name": rule.name}
                for rule in self.unit_result_wage_rule_ids
            ],
            "required_period_start": fields.Date.to_string(period_start),
            "required_period_end": fields.Date.to_string(period_end),
            "source_period_start": fields.Date.to_string(period_start),
            "source_period_end": fields.Date.to_string(period_end),
            "observed_period_start": fields.Date.to_string(period_start),
            "observed_period_end": fields.Date.to_string(period_end),
            "observation_months": period["observation_months"],
            "source_payslips": source_payslips,
            "source_total": source_total,
            "monthly_wage": monthly_wage,
            "currency": currency.name,
        }
        return monthly_wage, source_values

    def _l10n_id_thr_hourly_source_values(self):
        self.ensure_one()
        if not self.env.user.has_group("hr.group_hr_manager"):
            raise UserError(
                self.env._(
                    "An HR Manager must review part-time status and the hourly rate."
                )
            )
        if self.part_time_status == "unreviewed":
            raise UserError(
                self.env._("Review and confirm the contract's part-time status.")
            )
        if self.part_time_status != "part_time":
            raise UserError(
                self.env._(
                    "The hourly THR wage basis applies only to a reviewed part-time "
                    "contract."
                )
            )
        contract = self.contract_id
        contract_start = contract.contract_date_start
        contract_end = contract.contract_date_end
        if not contract_start:
            raise UserError(
                self.env._(
                    "Set the contract start date before reviewing the hourly wage rate."
                )
            )
        if contract_end and contract_end < contract_start:
            raise ValidationError(
                self.env._(
                    "The hourly rate contract period cannot end before it starts."
                )
            )
        if self.hourly_rate <= 0:
            raise ValidationError(
                self.env._(
                    "Enter a positive hourly rate for the reviewed contract period."
                )
            )

        currency = self.company_id.currency_id
        monthly_wage = currency.round(
            self.hourly_rate * _PART_TIME_MONTHLY_EQUIVALENT_HOURS
        )
        source_values = {
            "method": "hourly_part_time",
            "contract_version_id": contract.id,
            "rate_period_start": fields.Date.to_string(contract_start),
            "rate_period_end": (
                fields.Date.to_string(contract_end) if contract_end else False
            ),
            "part_time_status": self.part_time_status,
            "hourly_rate": self.hourly_rate,
            "monthly_equivalent_multiplier": _PART_TIME_MONTHLY_EQUIVALENT_HOURS,
            "monthly_equivalent_wage": monthly_wage,
            "currency": currency.name,
        }
        return monthly_wage, source_values

    def _l10n_id_thr_source_values(self):
        self.ensure_one()
        if self.wage_basis_method == "daily_average":
            return self._l10n_id_thr_daily_source_values()
        if self.wage_basis_method == "unit_result_average":
            return self._l10n_id_thr_unit_result_source_values()
        if self.wage_basis_method == "hourly_part_time":
            return self._l10n_id_thr_hourly_source_values()
        contract = self.contract_id
        basic_wage = contract.wage
        if basic_wage <= 0:
            raise ValidationError(
                self.env._("The contract must have a basic wage greater than zero.")
            )
        if self.wage_basis_method == "monthly_without_allowances":
            if (
                self.env.user.has_group("hr.group_hr_manager")
                and self.included_fixed_allowance_ids
            ):
                raise UserError(
                    self.env._(
                        "Remove fixed allowance mappings from the wages-without-"
                        "allowances method."
                    )
                )
            fixed_allowances = []
            monthly_wage = basic_wage
        else:
            if not self.env.user.has_group("hr.group_hr_manager"):
                raise UserError(
                    self.env._(
                        "An HR Manager must review fixed allowance components."
                    )
                )
            if not self.fixed_allowance_mapping_reviewed:
                raise UserError(
                    self.env._(
                        "Review and confirm which fixed allowance components form "
                        "the THR wage basis."
                    )
                )
            contract_allowances = contract.l10n_id_fixed_allowance_ids
            if any(
                allowance.monthly_amount < 0
                for allowance in self.included_fixed_allowance_ids
            ):
                raise ValidationError(
                    self.env._(
                        "Correct negative fixed allowance amounts before reviewing "
                        "the THR basis."
                    )
                )
            if self.included_fixed_allowance_ids - contract_allowances:
                raise ValidationError(
                    self.env._(
                        "Only fixed allowances from the reviewed contract can be "
                        "included."
                    )
                )
            selected_allowances = self.included_fixed_allowance_ids
            if contract_allowances - selected_allowances:
                raise UserError(
                    self.env._(
                        "Include every fixed allowance from the reviewed contract "
                        "in the THR wage basis."
                    )
                )
            fixed_allowances = [
                {
                    "id": allowance.id,
                    "name": allowance.name,
                    "amount_type": allowance.amount_type,
                    "amount": allowance.amount,
                    "percentage": allowance.percentage,
                    "monthly_amount": allowance.monthly_amount,
                    "included": allowance in selected_allowances,
                }
                for allowance in contract_allowances
            ]
            monthly_wage = basic_wage + sum(
                selected_allowances.mapped("monthly_amount")
            )
        currency = self.company_id.currency_id
        monthly_wage = currency.round(monthly_wage)
        source_values = {
            "method": self.wage_basis_method,
            "contract_version_id": contract.id,
            "contract_date_start": (
                fields.Date.to_string(contract.contract_date_start)
                if contract.contract_date_start
                else False
            ),
            "contract_date_end": (
                fields.Date.to_string(contract.contract_date_end)
                if contract.contract_date_end
                else False
            ),
            "basic_wage": basic_wage,
            "fixed_allowances": fixed_allowances,
            "monthly_wage": monthly_wage,
            "currency": currency.name,
        }
        return monthly_wage, source_values

    def action_review(self):
        for review in self:
            if review.state != "draft":
                raise UserError(
                    self.env._("Only a draft THR wage basis can be reviewed.")
                )
            monthly_wage, source_values = review._l10n_id_thr_source_values()
            if monthly_wage <= 0:
                raise ValidationError(
                    self.env._(
                        "The reviewed monthly THR wage basis must be greater than zero."
                    )
                )
            review.with_context(
                _l10n_id_thr_review_write_token=_REVIEW_WRITE_TOKEN
            ).write(
                {
                    "monthly_wage": monthly_wage,
                    "source_values": source_values,
                    "state": "reviewed",
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )
        return True
