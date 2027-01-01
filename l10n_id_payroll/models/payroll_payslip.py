from collections import defaultdict
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from psycopg2 import IntegrityError
from psycopg2.errors import SerializationFailure

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .bpjs_helpers import (
    BpjsContributionValues,
    _bpjs_decimal,
    _bpjs_eligible_wage,
    _bpjs_month_period,
    _bpjs_round_rupiah,
    _bpjs_versions,
)

_REFUND_CLAIM_IDS_CONTEXT_KEY = "l10n_id_bpjs_kes_refund_claim_ids"
_REFUND_CLAIM_WORKFLOW_CONTEXT_KEY = "l10n_id_bpjs_kes_refund_claim_workflow"
_REFUND_CLAIM_WORKFLOW_CONTEXT_TOKEN = object()


class HrPayslip(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_overtime_evidence_ids = fields.One2many(
        "l10n.id.payroll.overtime.evidence",
        "payslip_id",
        string="Overtime Evidence",
        copy=False,
    )

    l10n_id_wage_basis = fields.Selection(
        related="contract_id.l10n_id_wage_basis",
        string="Wage Basis",
        readonly=True,
        copy=False,
        groups="payroll.group_payroll_user",
    )

    l10n_id_bpjs_kes_reporting_month = fields.Date(
        string="BPJS Reporting Month",
        index=True,
        copy=True,
    )
    l10n_id_bpjs_kes_month_review_ids = fields.Many2many(
        "l10n.id.bpjs.kes.month.review",
        compute="_compute_l10n_id_bpjs_kes_month_review_ids",
        string="Contribution Month Reviews",
        copy=False,
    )
    l10n_id_bpjs_kes_parameter_review_ids = fields.One2many(
        "l10n.id.bpjs.kes.parameter.review",
        "payslip_id",
        string="Contribution Parameter Reviews",
        copy=False,
    )
    l10n_id_bpjs_kes_snapshot_ids = fields.One2many(
        "l10n.id.bpjs.kes.calculation.snapshot",
        "payslip_id",
        string="BPJS Calculation History",
        copy=False,
    )
    l10n_id_bpjs_kes_adjustment_ids = fields.One2many(
        "l10n.id.bpjs.kes.contribution.adjustment", "payslip_id", copy=False
    )
    l10n_id_bpjs_kes_currency_id = fields.Many2one(
        "res.currency", related="company_id.currency_id"
    )
    l10n_id_bpjs_kes_has_regular_result_rules = fields.Boolean(
        compute="_compute_l10n_id_bpjs_kes_has_regular_result_rules"
    )
    l10n_id_bpjs_kes_net_contribution_amount = fields.Monetary(
        string="BPJS Amount Due / (Credit)",
        currency_field="l10n_id_bpjs_kes_currency_id",
        compute="_compute_l10n_id_bpjs_kes_net_contribution",
    )
    l10n_id_bpjs_kes_contribution_is_credit = fields.Boolean(
        string="BPJS Balance Is a Credit",
        compute="_compute_l10n_id_bpjs_kes_net_contribution",
    )
    l10n_id_bpjs_kes_refund_original_id = fields.Many2one(
        "payroll.payslip",
        string="Original BPJS Payslip",
        readonly=True,
        copy=False,
        ondelete="restrict",
        index=True,
    )

    @api.depends("employee_id", "company_id", "date_from")
    def _compute_l10n_id_bpjs_kes_month_review_ids(self):
        Review = self.env["l10n.id.bpjs.kes.month.review"]
        payslips = self.filtered(
            lambda payslip: (
                payslip.employee_id and payslip.company_id and payslip.date_from
            )
        )
        domains = [
            fields.Domain("employee_id", "=", payslip.employee_id.id)
            & fields.Domain("company_id", "=", payslip.company_id.id)
            & fields.Domain("contribution_month", "=", payslip.date_from.replace(day=1))
            for payslip in payslips
        ]
        reviews_by_key = defaultdict(lambda: Review)
        if domains:
            reviews = Review.search(fields.Domain.OR(domains))
            for review in reviews:
                key = (
                    review.employee_id.id,
                    review.company_id.id,
                    review.contribution_month,
                )
                reviews_by_key[key] |= review
        for payslip in self:
            if payslip.employee_id and payslip.company_id and payslip.date_from:
                key = (
                    payslip.employee_id.id,
                    payslip.company_id.id,
                    payslip.date_from.replace(day=1),
                )
                payslip.l10n_id_bpjs_kes_month_review_ids = reviews_by_key[key]
            else:
                payslip.l10n_id_bpjs_kes_month_review_ids = Review

    @api.depends("employee_id", "contract_id", "struct_id", "date_from", "date_to")
    def _compute_l10n_id_bpjs_kes_has_regular_result_rules(self):
        for payslip in self:
            payslip.l10n_id_bpjs_kes_has_regular_result_rules = bool(
                payslip._l10n_id_bpjs_kes_has_regular_result_rules()
            )

    @api.depends(
        "line_ids.total", "line_ids.l10n_id_bpjs_kes_result_kind", "credit_note"
    )
    def _compute_l10n_id_bpjs_kes_net_contribution(self):
        employee_kinds = {
            "standard_employee",
            "additional_family_employee",
            "adjustment_employee",
            "adjustment_additional_family_employee",
        }
        employer_kinds = {"standard_employer", "adjustment_employer"}
        for payslip in self:
            amount_due = 0
            for line in payslip.line_ids.filtered("l10n_id_bpjs_kes_result_kind"):
                if line.l10n_id_bpjs_kes_result_kind in employee_kinds:
                    amount_due -= line.total
                elif line.l10n_id_bpjs_kes_result_kind in employer_kinds:
                    amount_due += line.total
            if payslip.credit_note:
                amount_due = -amount_due
            payslip.l10n_id_bpjs_kes_net_contribution_amount = amount_due
            payslip.l10n_id_bpjs_kes_contribution_is_credit = (
                payslip.company_id.currency_id.compare_amounts(amount_due, 0) < 0
            )

    def get_lines_dict(self):
        lines_dict = super().get_lines_dict()
        rules = {
            rule.id: rule
            for rule in self.env["payroll.salary.rule"].browse(
                list({line["salary_rule_id"] for line in lines_dict.values()})
            )
        }
        payslips_by_employee_contract = {}
        payslips_by_employee = {}
        for payslip in self:
            payslips_by_employee[payslip.employee_id.id] = payslip
            contract_ids = (
                payslip.contract_id.ids or payslip._get_employee_contracts().ids
            )
            for contract_id in contract_ids:
                payslips_by_employee_contract[(payslip.employee_id.id, contract_id)] = (
                    payslip
                )

        for line in lines_dict.values():
            rule = rules.get(line["salary_rule_id"])
            if rule and rule.l10n_id_bpjs_kes_result_kind:
                payslip = payslips_by_employee_contract.get(
                    (line["employee_id"], line["contract_id"])
                ) or payslips_by_employee.get(line["employee_id"])
                if not payslip:
                    raise UserError(
                        self.env._(
                            "Could not identify the payslip for a BPJS Kesehatan "
                            "result line."
                        )
                    )
                line.update(
                    {
                        "l10n_id_bpjs_kes_result_ki"
                        "nd": rule.l10n_id_bpjs_kes_result_kind,
                        "l10n_id_bpjs_kes_company_id": payslip.company_id.id,
                        "l10n_id_bpjs_kes_contribution_month": payslip.date_from,
                    }
                )
        return lines_dict

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            if values.get("l10n_id_bpjs_kes_reporting_month"):
                values["l10n_id_bpjs_kes_reporting_month"] = fields.Date.to_date(
                    values["l10n_id_bpjs_kes_reporting_month"]
                )
            elif values.get("date_from"):
                values["l10n_id_bpjs_kes_reporting_month"] = fields.Date.to_date(
                    values["date_from"]
                ).replace(day=1)
        return vals_list

    @api.onchange("date_from")
    def _onchange_l10n_id_bpjs_kes_reporting_month(self):
        for payslip in self.filtered("date_from"):
            payslip.l10n_id_bpjs_kes_reporting_month = payslip.date_from.replace(day=1)

    @api.constrains("l10n_id_bpjs_kes_reporting_month")
    def _check_l10n_id_bpjs_kes_reporting_month(self):
        for payslip in self:
            month = payslip.l10n_id_bpjs_kes_reporting_month
            if month and month.day != 1:
                raise ValidationError(
                    self.env._(
                        "The BPJS reporting month must start on the first day of a "
                        "month."
                    )
                )

    def _l10n_id_bpjs_kes_review_period(self):
        self.ensure_one()
        month_start, month_end = _bpjs_month_period(
            self.env, self.date_from.replace(day=1)
        )
        if self.date_from != month_start or self.date_to != month_end:
            raise UserError(
                self.env._(
                    "BPJS Kesehatan standard contributions require a calendar-month "
                    "payslip."
                )
            )
        return month_start, month_end

    def _l10n_id_bpjs_kes_versions(self, month_start, month_end):
        self.ensure_one()
        versions = _bpjs_versions(
            self.employee_id, self.company_id, month_start, month_end
        )
        if not versions:
            raise UserError(
                self.env._(
                    "No contract version covers this employee and contribution month."
                )
            )
        return versions

    def _l10n_id_bpjs_kes_overlapping(
        self, model_name, month_start, month_end, domain=()
    ):
        return self.env[model_name].search(
            fields.Domain.AND(
                [
                    fields.Domain(domain),
                    fields.Domain("date_start", "<=", month_end),
                    fields.Domain("date_end", "=", False)
                    | fields.Domain("date_end", ">=", month_start),
                ]
            )
        )

    def _l10n_id_bpjs_kes_covers_month(self, record, month_start, month_end):
        return record.date_start <= month_start and (
            not record.date_end or record.date_end >= month_end
        )

    def _l10n_id_bpjs_kes_regional_wages(self, version, month_start, month_end):
        return self._l10n_id_bpjs_kes_overlapping(
            "l10n.id.payroll.minimum.wage",
            month_start,
            month_end,
            [
                ("company_id", "=", self.company_id.id),
                ("work_location_id", "=", version.work_location_id.id),
            ],
        )

    def _l10n_id_bpjs_kes_parameter_review_reason(
        self, versions, month_start, month_end
    ):
        parameters = self._l10n_id_bpjs_kes_overlapping(
            "l10n.id.bpjs.kes.parameter", month_start, month_end
        )
        if len(parameters) != 1 or not self._l10n_id_bpjs_kes_covers_month(
            parameters, month_start, month_end
        ):
            return self.env._(
                "BPJS statutory parameters change during this contribution month; a "
                "Payroll Manager must review the period before calculating payroll."
            )
        policies = self._l10n_id_bpjs_kes_overlapping(
            "l10n.id.bpjs.kes.floor.policy",
            month_start,
            month_end,
            [("company_id", "=", self.company_id.id)],
        )
        if len(policies) != 1 or not self._l10n_id_bpjs_kes_covers_month(
            policies, month_start, month_end
        ):
            return self.env._(
                "The BPJS Kesehatan wage floor policy changes during this contribution "
                "month; a Payroll Manager must review the period before calculating "
                "payroll."
            )
        policy = policies
        if policy.floor_type == "micro_small":
            if not policy.micro_small_floor_confirmed:
                return self.env._(
                    "Confirm the micro or small employer floor before calculating BPJS "
                    "Kesehatan."
                )
            return ""
        WorkLocationWage = self.env["l10n.id.payroll.minimum.wage"]
        work_location_ids = versions.work_location_id.ids
        regional_wages = WorkLocationWage.search(
            fields.Domain("company_id", "=", self.company_id.id)
            & fields.Domain("work_location_id", "in", work_location_ids)
            & fields.Domain("date_start", "<=", month_end)
            & (
                fields.Domain("date_end", "=", False)
                | fields.Domain("date_end", ">=", month_start)
            )
        )
        wages_by_location = regional_wages.grouped("work_location_id")
        floor_amounts = set()
        for version in versions:
            if not version.work_location_id:
                return self.env._(
                    "Select a workplace with an applicable UMP or UMK before "
                    "calculating BPJS Kesehatan."
                )
            version_wages = wages_by_location.get(
                version.work_location_id, WorkLocationWage
            )
            if not version_wages:
                return self.env._(
                    "Configure the selected UMP or UMK for this workplace and "
                    "contribution month."
                )
            if len(version_wages) != 1 or not self._l10n_id_bpjs_kes_covers_month(
                version_wages, month_start, month_end
            ):
                return self.env._(
                    "The selected UMP or UMK changes during this contribution month; a "
                    "Payroll Manager must review the period before calculating payroll."
                )
            floor_amounts.add(_bpjs_decimal(version_wages.amount))
        if len(floor_amounts) > 1:
            return self.env._(
                "The applicable workplace floor changes during this contribution "
                "month; a Payroll Manager must review the period before calculating "
                "payroll."
            )
        return ""

    def _l10n_id_bpjs_kes_snapshot_values(self, snapshot):
        self.ensure_one()
        return BpjsContributionValues(
            participation_applicable=snapshot.participation_applicable,
            wage_version=snapshot.wage_version_id,
            floor_version=snapshot.floor_version_id,
            parameter=snapshot.parameter_id,
            floor_policy=snapshot.floor_policy_id,
            minimum_wage=snapshot.minimum_wage_id,
            eligible_wage=_bpjs_decimal(snapshot.eligible_wage),
            floor_amount=_bpjs_decimal(snapshot.floor_amount),
            wage_ceiling=_bpjs_decimal(snapshot.wage_ceiling),
            contribution_base=_bpjs_decimal(snapshot.contribution_base),
            employee_rate=_bpjs_decimal(snapshot.employee_rate),
            employer_rate=_bpjs_decimal(snapshot.employer_rate),
            additional_family_rate=_bpjs_decimal(snapshot.additional_family_rate),
            employee_amount=snapshot.employee_amount,
            employer_amount=snapshot.employer_amount,
            month_review=snapshot.month_review_id,
            parameter_review=snapshot.parameter_review_id,
        )

    def _l10n_id_bpjs_kes_reviewed_contribution_values(self):  # noqa: C901
        self.ensure_one()
        month_start, month_end = self._l10n_id_bpjs_kes_review_period()
        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(
                self.env._(
                    "BPJS Kesehatan contributions can only be calculated for an IDR "
                    "company."
                )
            )
        participation = self.env["l10n.id.bpjs.kes.participation"]._get_for_month(
            self.employee_id, self.company_id, month_start
        )
        snapshots = self.env["l10n.id.bpjs.kes.calculation.snapshot"].search(
            [("payslip_id", "=", self.id)], order="id desc", limit=1
        )
        snapshot = snapshots
        month_reviews = self.env["l10n.id.bpjs.kes.month.review"].search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("contribution_month", "=", month_start),
            ],
            order="id desc",
            limit=1,
        )
        parameter_reviews = self.env["l10n.id.bpjs.kes.parameter.review"].search(
            [("payslip_id", "=", self.id)], order="id desc", limit=1
        )
        new_month_review = month_reviews and (
            not snapshot or month_reviews.id > snapshot.month_review_id.id
        )
        new_parameter_review = parameter_reviews and (
            not snapshot or parameter_reviews.id > snapshot.parameter_review_id.id
        )
        if snapshot and not new_month_review and not new_parameter_review:
            return self._l10n_id_bpjs_kes_snapshot_values(snapshot)

        if participation.status == "not_applicable":
            return BpjsContributionValues(
                participation_applicable=False,
                wage_version=self.env["hr.version"],
                floor_version=self.env["hr.version"],
                parameter=self.env["l10n.id.bpjs.kes.parameter"],
                floor_policy=self.env["l10n.id.bpjs.kes.floor.policy"],
                minimum_wage=self.env["l10n.id.payroll.minimum.wage"],
                eligible_wage=Decimal(0),
                floor_amount=Decimal(0),
                wage_ceiling=Decimal(0),
                contribution_base=Decimal(0),
                employee_rate=Decimal(0),
                employer_rate=Decimal(0),
                additional_family_rate=Decimal(0),
                employee_amount=0,
                employer_amount=0,
                month_review=self.env["l10n.id.bpjs.kes.month.review"],
                parameter_review=self.env["l10n.id.bpjs.kes.parameter.review"],
            )

        versions = self._l10n_id_bpjs_kes_versions(month_start, month_end)
        eligible_by_version = {
            version.id: _bpjs_eligible_wage(version) for version in versions
        }
        wage_changed = len(set(eligible_by_version.values())) > 1
        workplaces = versions.mapped("work_location_id")
        workplace_changed = len(workplaces) > 1
        if (wage_changed or workplace_changed) and not month_reviews:
            raise UserError(
                self.env._(
                    "The BPJS eligible wage or workplace changes during this "
                    "contribution month; HR must review the period before "
                    "calculating payroll."
                )
            )
        if new_month_review or (month_reviews and not snapshot):
            wage_version = month_reviews.wage_version_id
            floor_version = month_reviews.floor_version_id
            eligible_wage = _bpjs_decimal(month_reviews.eligible_wage)
            month_review = month_reviews
        elif snapshot:
            wage_version = snapshot.wage_version_id
            floor_version = snapshot.floor_version_id
            eligible_wage = _bpjs_decimal(snapshot.eligible_wage)
            month_review = snapshot.month_review_id
        else:
            wage_version = (
                self.contract_id if self.contract_id in versions else versions[:1]
            )
            floor_version = wage_version
            eligible_wage = eligible_by_version[wage_version.id]
            month_review = self.env["l10n.id.bpjs.kes.month.review"]

        parameters = self._l10n_id_bpjs_kes_overlapping(
            "l10n.id.bpjs.kes.parameter", month_start, month_end
        )
        policies = self._l10n_id_bpjs_kes_overlapping(
            "l10n.id.bpjs.kes.floor.policy",
            month_start,
            month_end,
            [("company_id", "=", self.company_id.id)],
        )
        if not parameters:
            raise UserError(
                self.env._(
                    "Configure BPJS Kesehatan rates and ceiling for this contribution "
                    "month."
                )
            )
        if not policies:
            raise UserError(
                self.env._(
                    "Configure a BPJS Kesehatan wage floor policy for this company and "
                    "contribution month."
                )
            )
        parameter_review_reason = self._l10n_id_bpjs_kes_parameter_review_reason(
            versions, month_start, month_end
        )
        needs_parameter_review = bool(parameter_review_reason)
        if needs_parameter_review and not parameter_reviews:
            raise UserError(parameter_review_reason)
        if (
            needs_parameter_review
            and month_review
            and parameter_reviews
            and parameter_reviews.month_review_id != month_review
        ):
            raise UserError(
                self.env._(
                    "The Payroll Manager review must confirm the latest HR "
                    "contribution month review."
                )
            )

        if new_parameter_review or (parameter_reviews and not snapshot):
            parameter = parameter_reviews.parameter_id
            floor_policy = parameter_reviews.floor_policy_id
            floor_version = parameter_reviews.floor_version_id
            minimum_wage = parameter_reviews.minimum_wage_id
            floor_amount = _bpjs_decimal(parameter_reviews.floor_amount)
            employee_rate = _bpjs_decimal(parameter_reviews.employee_rate)
            employer_rate = _bpjs_decimal(parameter_reviews.employer_rate)
            additional_family_rate = _bpjs_decimal(
                parameter_reviews.additional_family_rate
            )
            wage_ceiling = _bpjs_decimal(parameter_reviews.wage_ceiling)
            parameter_review = parameter_reviews
        elif snapshot:
            parameter = snapshot.parameter_id
            floor_policy = snapshot.floor_policy_id
            minimum_wage = snapshot.minimum_wage_id
            employee_rate = _bpjs_decimal(snapshot.employee_rate)
            employer_rate = _bpjs_decimal(snapshot.employer_rate)
            additional_family_rate = _bpjs_decimal(snapshot.additional_family_rate)
            wage_ceiling = _bpjs_decimal(snapshot.wage_ceiling)
            parameter_review = snapshot.parameter_review_id
            if not new_month_review:
                floor_version = snapshot.floor_version_id
                floor_amount = _bpjs_decimal(snapshot.floor_amount)
            else:
                floor_version = month_reviews.floor_version_id
                floor_policy = policies.filtered(
                    lambda policy: self._l10n_id_bpjs_kes_covers_month(
                        policy, month_start, month_end
                    )
                )[:1]
                if not floor_policy:
                    raise UserError(
                        self.env._(
                            "The workplace floor changed during this contribution "
                            "month; a Payroll Manager must review the period before "
                            "calculating payroll."
                        )
                    )
                if floor_policy.floor_type == "micro_small":
                    floor_amount = _bpjs_decimal(floor_policy.micro_small_floor_amount)
                    minimum_wage = self.env["l10n.id.payroll.minimum.wage"]
                else:
                    regional_wages = self._l10n_id_bpjs_kes_regional_wages(
                        floor_version, month_start, month_end
                    )
                    if len(
                        regional_wages
                    ) != 1 or not self._l10n_id_bpjs_kes_covers_month(
                        regional_wages, month_start, month_end
                    ):
                        raise UserError(
                            self.env._(
                                "The workplace floor changed during this contribution "
                                "month; a Payroll Manager must review the period "
                                "before calculating payroll."
                            )
                        )
                    minimum_wage = regional_wages
                    floor_amount = _bpjs_decimal(minimum_wage.amount)
        else:
            parameter = parameters.filtered(
                lambda item: self._l10n_id_bpjs_kes_covers_month(
                    item, month_start, month_end
                )
            )[:1]
            floor_policy = policies.filtered(
                lambda item: self._l10n_id_bpjs_kes_covers_month(
                    item, month_start, month_end
                )
            )[:1]
            if not parameter or not floor_policy:
                raise UserError(
                    self.env._(
                        "BPJS rates, ceiling, or workplace floor change during this "
                        "contribution month; a Payroll Manager must review the period "
                        "before calculating payroll."
                    )
                )
            employee_rate = _bpjs_decimal(parameter.employee_rate)
            employer_rate = _bpjs_decimal(parameter.employer_rate)
            additional_family_rate = _bpjs_decimal(parameter.additional_family_rate)
            wage_ceiling = _bpjs_decimal(parameter.wage_ceiling)
            parameter_review = self.env["l10n.id.bpjs.kes.parameter.review"]
            if floor_policy.floor_type == "micro_small":
                if not floor_policy.micro_small_floor_confirmed:
                    raise UserError(
                        self.env._(
                            "Confirm the micro or small employer floor before "
                            "calculating BPJS Kesehatan."
                        )
                    )
                floor_amount = _bpjs_decimal(floor_policy.micro_small_floor_amount)
                minimum_wage = self.env["l10n.id.payroll.minimum.wage"]
            else:
                regional_wages = self._l10n_id_bpjs_kes_regional_wages(
                    floor_version, month_start, month_end
                )
                if not regional_wages:
                    raise UserError(
                        self.env._(
                            "Configure the selected UMP or UMK for this workplace and "
                            "contribution month."
                        )
                    )
                if len(regional_wages) != 1 or not self._l10n_id_bpjs_kes_covers_month(
                    regional_wages, month_start, month_end
                ):
                    raise UserError(
                        self.env._(
                            "The selected UMP or UMK changes during this contribution "
                            "month; a Payroll Manager must review the period before "
                            "calculating payroll."
                        )
                    )
                minimum_wage = regional_wages
                floor_amount = _bpjs_decimal(minimum_wage.amount)

        if floor_amount < 0 or floor_amount > wage_ceiling:
            raise UserError(
                self.env._(
                    "The configured BPJS wage floor must be nonnegative and no greater "
                    "than the statutory wage ceiling."
                )
            )
        contribution_base = min(max(eligible_wage, floor_amount), wage_ceiling)
        employee_amount = _bpjs_round_rupiah(
            contribution_base * employee_rate / Decimal(100)
        )
        combined_amount = _bpjs_round_rupiah(
            contribution_base * (employee_rate + employer_rate) / Decimal(100)
        )
        return BpjsContributionValues(
            participation_applicable=True,
            wage_version=wage_version,
            floor_version=floor_version,
            parameter=parameter,
            floor_policy=floor_policy,
            minimum_wage=minimum_wage,
            eligible_wage=eligible_wage,
            floor_amount=floor_amount,
            wage_ceiling=wage_ceiling,
            contribution_base=contribution_base,
            employee_rate=employee_rate,
            employer_rate=employer_rate,
            additional_family_rate=additional_family_rate,
            employee_amount=employee_amount,
            employer_amount=combined_amount - employee_amount,
            month_review=month_review,
            parameter_review=parameter_review,
        )

    def _l10n_id_bpjs_kes_create_snapshot(self, values):
        self.ensure_one()
        # Payroll users cannot create or edit snapshots; sudo stores the exact
        # inputs captured by this calculation.
        return (
            self.env["l10n.id.bpjs.kes.calculation.snapshot"]
            .sudo()
            .create(
                {
                    "payslip_id": self.id,
                    "month_review_id": values.month_review.id,
                    "parameter_review_id": values.parameter_review.id,
                    "wage_version_id": values.wage_version.id,
                    "floor_version_id": values.floor_version.id,
                    "parameter_id": values.parameter.id,
                    "floor_policy_id": values.floor_policy.id,
                    "minimum_wage_id": values.minimum_wage.id,
                    "participation_applicable": values.participation_applicable,
                    "eligible_wage": float(values.eligible_wage),
                    "floor_amount": float(values.floor_amount),
                    "wage_ceiling": float(values.wage_ceiling),
                    "contribution_base": float(values.contribution_base),
                    "employee_rate": float(values.employee_rate),
                    "employer_rate": float(values.employer_rate),
                    "additional_family_rate": float(values.additional_family_rate),
                    "employee_amount": values.employee_amount,
                    "employer_amount": values.employer_amount,
                    "created_by_id": self.env.user.id,
                    "calculated_at": self.env.cr.now(),
                }
            )
        )

    def _l10n_id_validate_hourly_supported_hours(self):
        for payslip in self.filtered(
            lambda slip: slip.l10n_id_wage_basis == "hourly"
        ):
            work_lines = payslip.worked_days_line_ids.filtered(
                lambda line: line.code == "WORK100"
            )
            supported_hours = sum(work_lines.mapped("number_of_hours"))
            if (
                not work_lines
                or any(line.number_of_hours < 0 for line in work_lines)
                or supported_hours <= 0
            ):
                raise UserError(
                    self.env._(
                        "Enter positive supported regular hours on the WORK100 "
                        "line before computing an hourly payslip."
                    )
                )

    def _l10n_id_validate_unit_result_supported_output(self):
        for payslip in self.filtered(
            lambda slip: slip.l10n_id_wage_basis == "unit_result"
        ):
            output_lines = payslip.worked_days_line_ids.filtered(
                lambda line: line.code == "UNIT_RESULT"
            )
            supported_output = sum(output_lines.mapped("number_of_days"))
            if (
                len(output_lines) != 1
                or any(line.number_of_days < 0 for line in output_lines)
                or supported_output <= 0
            ):
                raise UserError(
                    self.env._(
                        "Enter exactly one positive supported "
                        "unit/result output on the UNIT_RESULT line before computing "
                        "a unit/result payslip."
                    )
                )

    def compute_sheet(self):
        for payslip in self:
            if payslip.state == "done":
                continue
            payslip._l10n_id_validate_hourly_supported_hours()
            payslip._l10n_id_validate_unit_result_supported_output()
            rules = payslip._get_salary_rules().filtered("l10n_id_bpjs_kes_result_kind")
            if rules:
                values = payslip._l10n_id_bpjs_kes_reviewed_contribution_values()
                payslip._l10n_id_bpjs_kes_create_snapshot(values)
            super(HrPayslip, payslip).compute_sheet()
        return True

    def get_payroll_dict(self, contracts):
        result = super().get_payroll_dict(contracts)
        self.ensure_one()
        rules = self._get_salary_rules().filtered("l10n_id_bpjs_kes_result_kind")
        if not rules:
            return result
        values = self._l10n_id_bpjs_kes_reviewed_contribution_values()
        target_contract = (
            self.contract_id if self.contract_id in contracts else contracts[:1]
        )
        result.update(
            {
                "bpjs_standard_contract_id": target_contract.id,
                "bpjs_participation_applicable": values.participation_applicable,
                "bpjs_standard_employee_by_contract": {
                    contract.id: -values.employee_amount
                    if contract == target_contract
                    else 0
                    for contract in contracts
                },
                "bpjs_standard_employer_by_contract": {
                    contract.id: values.employer_amount
                    if contract == target_contract
                    else 0
                    for contract in contracts
                },
                "bpjs_standard_contribution_base": float(values.contribution_base),
                "bpjs_standard_additional_family_rate": float(
                    values.additional_family_rate
                ),
            }
        )
        result = self._l10n_id_bpjs_kes_add_family_payroll_values(result, contracts)
        result = self._l10n_id_bpjs_kes_add_adjustment_payroll_values(result, contracts)
        return result

    def action_l10n_id_bpjs_kes_reopen(self):
        if not self.env.user.has_group("payroll.group_payroll_manager"):
            raise AccessError(
                self.env._("Only Payroll Managers can reopen finalized BPJS payslips.")
            )
        for payslip in self:
            if payslip.state != "done":
                raise UserError(
                    self.env._(
                        "Only finalized payslips can be reopened for BPJS "
                        "recalculation."
                    )
                )
        return self.write({"state": "draft"})

    def _l10n_id_bpjs_kes_add_family_payroll_values(self, result, contracts):
        self.ensure_one()
        family_rules = self._get_salary_rules().filtered(
            lambda rule: (
                rule.l10n_id_bpjs_kes_result_kind == "additional_family_employee"
            )
        )
        if not family_rules:
            return result

        family_count = 0
        family_amount = 0
        if result["bpjs_participation_applicable"]:
            month_start = self.date_from.replace(day=1)
            coverage = self.env["l10n.id.bpjs.kes.additional.family"]._get_for_month(
                self.employee_id, self.company_id, month_start
            )
            family_count = coverage.additional_family_count
            if family_count and not coverage.written_authorization_on_file:
                raise UserError(
                    self.env._(
                        "Record the employee's written additional-family deduction "
                        "authorization "
                        "before calculating payroll."
                    )
                )
            if family_count:
                base = Decimal(str(result["bpjs_standard_contribution_base"]))
                rate = Decimal(str(result["bpjs_standard_additional_family_rate"]))
                per_person_amount = _bpjs_round_rupiah(base * rate / Decimal(100))
                family_amount = per_person_amount * family_count

        target_contract_id = result["bpjs_standard_contract_id"]
        result.update(
            {
                "bpjs_additional_family_count": family_count,
                "bpjs_additional_family_employee_by_contract": {
                    contract.id: -family_amount
                    if contract.id == target_contract_id
                    else 0
                    for contract in contracts
                },
            }
        )
        return result

    def _l10n_id_bpjs_kes_add_adjustment_payroll_values(self, result, contracts):
        self.ensure_one()
        adjustments = self.l10n_id_bpjs_kes_adjustment_ids
        adjustments._check_salary_rules(self, set(adjustments.mapped("share")))
        adjustments._check_authorization()
        amounts = {
            share: sum(
                adjustment.amount
                for adjustment in adjustments
                if adjustment.share == share
            )
            for share in ("employee", "employer", "additional_family_employee")
        }
        target_contract_id = result["bpjs_standard_contract_id"]
        result.update(
            {
                f"bpjs_{share}_by_contract": {
                    contract.id: amount if contract.id == target_contract_id else 0
                    for contract in contracts
                }
                for share, amount in (
                    ("adjustment_employee", -amounts["employee"]),
                    ("adjustment_employer", amounts["employer"]),
                    (
                        "adjustment_additional_family_employee",
                        -amounts["additional_family_employee"],
                    ),
                )
            }
        )
        return result

    def _l10n_id_bpjs_kes_has_regular_result_rules(self):
        self.ensure_one()
        return bool(
            self._get_salary_rules().filtered(
                lambda rule: (
                    rule.l10n_id_bpjs_kes_result_kind
                    in {
                        "standard_employee",
                        "standard_employer",
                        "additional_family_employee",
                    }
                )
            )
        )

    def _l10n_id_bpjs_kes_active_claim_domain(self):
        self.ensure_one()
        month_start = self.date_from.replace(day=1)
        return [
            ("employee_id", "=", self.employee_id.id),
            ("company_id", "=", self.company_id.id),
            ("contribution_month", "=", month_start),
        ]

    def _l10n_id_bpjs_kes_claim_active_contribution(self):
        self.ensure_one()
        if not self._l10n_id_bpjs_kes_has_regular_result_rules():
            return
        month_start = self.date_from.replace(day=1)
        month_end = month_start + relativedelta(months=1, days=-1)
        if self.date_from != month_start or self.date_to != month_end:
            raise UserError(
                self.env._(
                    "BPJS Kesehatan standard contributions require a calendar-month "
                    "payslip."
                )
            )

        # Active contribution claims are private workflow records with no direct payroll
        # ACL.
        Claim = self.env["l10n.id.bpjs.kes.active.contribution"].sudo()
        if Claim.search_count([("payslip_id", "=", self.id)]):
            return
        try:
            with self.env.cr.savepoint():
                Claim.create(
                    {
                        "employee_id": self.employee_id.id,
                        "company_id": self.company_id.id,
                        "contribution_month": month_start,
                        "payslip_id": self.id,
                    }
                )
        except (IntegrityError, SerializationFailure):
            raise UserError(
                self.env._(
                    "An active BPJS contribution already exists for this employee, "
                    "company, and contribution month."
                )
            ) from None

    def _l10n_id_bpjs_kes_release_active_contribution(self):
        self.ensure_one()
        # Only this internal state transition may remove the system-owned active claim.
        self.env["l10n.id.bpjs.kes.active.contribution"].sudo().search(
            [
                ("payslip_id", "=", self.id),
            ]
        ).unlink()

    def _l10n_id_bpjs_kes_block_cancel_undo_with_replacement(self):
        self.ensure_one()
        # Read the private active claim to prevent reactivation beside a replacement.
        claim = (
            self.env["l10n.id.bpjs.kes.active.contribution"]
            .sudo()
            .search(self._l10n_id_bpjs_kes_active_claim_domain(), limit=1)
        )
        if claim and claim.payslip_id != self:
            raise UserError(
                self.env._(
                    "A cancelled BPJS contribution cannot be reactivated while a "
                    "replacement is active."
                )
            )

    def copy(self, default=None):
        default = dict(default or {})
        if (
            default.get("credit_note")
            and self._l10n_id_bpjs_kes_has_regular_result_rules()
        ):
            default["l10n_id_bpjs_kes_refund_original_id"] = self.id
        copied_payslip = super().copy(default)
        original_id = default.get("l10n_id_bpjs_kes_refund_original_id")
        if original_id:
            # Only the internal refund-copy flow can pass a claim ID in context.
            Claim = self.env["l10n.id.bpjs.kes.refund.claim"].sudo()
            internal_refund = (
                self.env.context.get(_REFUND_CLAIM_WORKFLOW_CONTEXT_KEY)
                is _REFUND_CLAIM_WORKFLOW_CONTEXT_TOKEN
            )
            claim_ids = self.env.context.get(_REFUND_CLAIM_IDS_CONTEXT_KEY, {})
            claim = (
                Claim.browse(claim_ids.get(original_id))
                if internal_refund
                else Claim.search(
                    [
                        ("original_payslip_id", "=", original_id),
                        ("refund_payslip_id", "=", False),
                    ],
                    limit=1,
                )
            )
            if claim:
                claim.write({"refund_payslip_id": copied_payslip.id})
        if (
            default.get("credit_note")
            and self._l10n_id_bpjs_kes_has_regular_result_rules()
        ):
            self.ensure_one()
            adjustments = self.l10n_id_bpjs_kes_adjustment_ids
            if adjustments:
                self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
                    [
                        {
                            "payslip_id": copied_payslip.id,
                            "share": adjustment.share,
                            "amount": adjustment.amount,
                            "contribution_month": adjustment.contribution_month,
                            "reason": adjustment.reason,
                            "reversal_of_id": adjustment.id,
                        }
                        for adjustment in adjustments
                    ]
                )
        return copied_payslip

    def refund_sheet(self):
        bpjs_payslips = self.filtered(
            lambda payslip: payslip._l10n_id_bpjs_kes_has_regular_result_rules()
        )
        if not bpjs_payslips:
            return super().refund_sheet()
        if any(
            payslip.credit_note or payslip.state != "done" for payslip in bpjs_payslips
        ):
            raise UserError(
                self.env._(
                    "Only a confirmed regular BPJS contribution can be fully refunded."
                )
            )
        if any(payslip.refunded_id for payslip in bpjs_payslips):
            raise UserError(
                self.env._("A BPJS contribution can be fully refunded only once.")
            )

        # Refund claims are internal workflow links and are not directly editable by
        # payroll users.
        RefundClaim = self.env["l10n.id.bpjs.kes.refund.claim"].sudo()
        with self.env.cr.savepoint():
            existing_claims = RefundClaim.search(
                [
                    ("original_payslip_id", "in", bpjs_payslips.ids),
                ],
                limit=1,
            )
            if existing_claims:
                raise UserError(
                    self.env._("A BPJS contribution can be fully refunded only once.")
                )
            ordered_payslips = bpjs_payslips.sorted(
                key=lambda slip: (
                    slip.company_id.id,
                    slip.employee_id.id,
                    slip.date_from,
                    slip.id,
                )
            )
            for payslip in ordered_payslips:
                month_start = payslip.date_from.replace(day=1)
                month_end = month_start + relativedelta(months=1, days=-1)
                if payslip.date_from != month_start or payslip.date_to != month_end:
                    raise UserError(
                        self.env._(
                            "BPJS Kesehatan standard contributions require a "
                            "calendar-month payslip."
                        )
                    )
            try:
                with self.env.cr.savepoint():
                    claims = RefundClaim.create(
                        [
                            {"original_payslip_id": payslip.id}
                            for payslip in ordered_payslips
                        ]
                    )
            except (IntegrityError, SerializationFailure):
                raise UserError(
                    self.env._("A BPJS contribution can be fully refunded only once.")
                ) from None
            claim_ids = dict(zip(ordered_payslips.ids, claims.ids, strict=False))
            for payslip in ordered_payslips:
                payslip._l10n_id_bpjs_kes_claim_active_contribution()
                payslip._l10n_id_bpjs_kes_release_active_contribution()

            refund_context_key = _REFUND_CLAIM_WORKFLOW_CONTEXT_KEY
            refund_context_token = _REFUND_CLAIM_WORKFLOW_CONTEXT_TOKEN
            refund_context = {
                refund_context_key: refund_context_token,
                _REFUND_CLAIM_IDS_CONTEXT_KEY: claim_ids,
            }
            refund_self = self.with_context(refund_context)
            result = super(HrPayslip, refund_self).refund_sheet()
        return result

    def write(self, values):  # noqa: C901
        if "date_from" in values and "l10n_id_bpjs_kes_reporting_month" not in values:
            date_from = fields.Date.to_date(values["date_from"])
            if date_from:
                values = {
                    **values,
                    "l10n_id_bpjs_kes_reporting_month": date_from.replace(day=1),
                }
        if not values.get("state"):
            bpjs_payslips = self.filtered(
                lambda payslip: payslip._l10n_id_bpjs_kes_has_regular_result_rules()
            )
            protected_fields = {
                "employee_id",
                "company_id",
                "date_from",
                "date_to",
                "contract_id",
                "struct_id",
                "credit_note",
                "l10n_id_bpjs_kes_refund_original_id",
            }
            if protected_fields.intersection(values) and any(
                payslip.state in ("done", "cancel") for payslip in bpjs_payslips
            ):
                raise UserError(
                    self.env._(
                        "Confirmed BPJS employee, company, period, result, and refund "
                        "context cannot be changed."
                    )
                )
            return super().write(values)

        self.check_access("write")
        target_state = values["state"]
        bpjs_payslips = self.filtered(
            lambda payslip: payslip._l10n_id_bpjs_kes_has_regular_result_rules()
        )
        context_fields = {
            "employee_id",
            "company_id",
            "date_from",
            "date_to",
            "contract_id",
            "struct_id",
            "credit_note",
            "l10n_id_bpjs_kes_refund_original_id",
        }
        if context_fields.intersection(values) and any(
            payslip.state == "done" for payslip in bpjs_payslips
        ):
            raise UserError(
                self.env._(
                    "Confirmed BPJS employee, company, period, and structure context "
                    "cannot be changed."
                )
            )

        ordered_payslips = bpjs_payslips.sorted(
            key=lambda slip: (
                slip.company_id.id,
                slip.employee_id.id,
                slip.date_from,
                slip.id,
            )
        )
        if target_state == "done":
            refund_payslips = ordered_payslips.filtered("credit_note")
            refund_claim_pairs = set()
            if refund_payslips:
                # Resolve all refunds in one query; their claims are hidden from payroll
                # ACLs.
                refund_claims = (
                    self.env["l10n.id.bpjs.kes.refund.claim"]
                    .sudo()
                    .search(
                        fields.Domain(
                            "original_payslip_id",
                            "in",
                            refund_payslips.mapped(
                                "l10n_id_bpjs_kes_refund_original_id"
                            ).ids,
                        )
                        & fields.Domain("refund_payslip_id", "in", refund_payslips.ids)
                    )
                )
                refund_claim_pairs = {
                    (claim.original_payslip_id.id, claim.refund_payslip_id.id)
                    for claim in refund_claims
                }
            for payslip in ordered_payslips:
                if payslip.credit_note:
                    if not payslip.l10n_id_bpjs_kes_refund_original_id:
                        raise UserError(
                            self.env._(
                                "Use the payslip refund workflow for a BPJS reversal."
                            )
                        )
                    if (
                        payslip.l10n_id_bpjs_kes_refund_original_id.id,
                        payslip.id,
                    ) not in refund_claim_pairs:
                        raise UserError(
                            self.env._(
                                "Use the payslip refund workflow for a BPJS reversal."
                            )
                        )
                    continue
                if payslip.refunded_id and payslip.refunded_id.state == "done":
                    raise UserError(
                        self.env._(
                            "A fully refunded BPJS contribution cannot be reactivated."
                        )
                    )
                payslip._l10n_id_bpjs_kes_claim_active_contribution()
        else:
            if target_state == "draft":
                for payslip in ordered_payslips.filtered(
                    lambda slip: slip.state == "done"
                ):
                    if payslip.refunded_id and payslip.refunded_id.state == "done":
                        raise UserError(
                            self.env._(
                                "A fully refunded BPJS contribution cannot be returned "
                                "to draft."
                            )
                        )
                for payslip in ordered_payslips.filtered(
                    lambda slip: slip.state == "cancel"
                ):
                    payslip._l10n_id_bpjs_kes_block_cancel_undo_with_replacement()
            for refund in ordered_payslips.filtered(
                lambda slip: slip.credit_note and slip.state == "done"
            ):
                original = refund.l10n_id_bpjs_kes_refund_original_id
                if original and original not in self and original.state == "done":
                    original._l10n_id_bpjs_kes_claim_active_contribution()
            for payslip in ordered_payslips:
                if not payslip.credit_note:
                    payslip._l10n_id_bpjs_kes_release_active_contribution()

        return super().write(values)

    def _get_lines_dict(
        self, rule, localdict, lines_dict, key, values, previous_amount
    ):
        localdict, lines_dict = super()._get_lines_dict(
            rule, localdict, lines_dict, key, values, previous_amount
        )
        if not rule.l10n_id_fixed_allowance_results:
            return localdict, lines_dict

        aggregate_line = lines_dict[key]
        aggregate_line["appears_on_payslip"] = False
        for allowance in self.env["l10n.id.payroll.fixed.allowance"].search(
            [("version_id", "=", localdict["contract"].id)]
        ):
            line_dict = aggregate_line.copy()
            line_dict.update(
                {
                    "name": allowance.name,
                    "appears_on_payslip": rule.appears_on_payslip,
                    "amount": allowance.monthly_amount,
                    "l10n_id_full_monthly_amount": allowance.monthly_amount,
                }
            )
            lines_dict[f"{key}-allowance-{allowance.id}"] = line_dict
        return localdict, lines_dict

    def _l10n_id_pph21_check_former_employee(self):
        self.ensure_one()
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        contract_end = self.contract_id.contract_date_end
        contract_ended_before_payment = bool(
            payment_date and contract_end and contract_end < payment_date
        )
        classification_model = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ]
        former_classification = classification_model.browse([])
        if payment_date and not contract_ended_before_payment:
            employer_mapping = self.env[
                "l10n.id.payroll.pph21.employer.mapping"
            ]._resolve_for_period(
                self.company_id, payment_date, payment_date
            )
            former_classification = classification_model.search(
                [
                    ("partner_id", "=", self.employee_id.work_contact_id.id),
                    ("company_id", "=", self.company_id.id),
                    ("employer_id", "=", employer_mapping.employer_id.id),
                    ("tax_year", "=", payment_date.year),
                    ("recipient_category", "=", "former_employee"),
                ],
                limit=1,
            )
        if former_classification or contract_ended_before_payment:
            raise UserError(
                self.env._(
                    "Former-employee payments must use the reviewed irregular "
                    "payment record; monthly TER and PPh26 fallbacks are unsupported."
                )
            )
