from dateutil.relativedelta import relativedelta
from psycopg2 import IntegrityError
from psycopg2.errors import SerializationFailure

from odoo import Command, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .bpjs_ket_helpers import _bpjs_ket_decimal, _bpjs_ket_round_rupiah
from .bpjs_ket_refund_constants import (
    REFUND_CLAIM_IDS_CONTEXT_KEY,
    REFUND_WORKFLOW_CONTEXT_KEY,
    REFUND_WORKFLOW_CONTEXT_TOKEN,
)

_RESULT_PROGRAMS = {
    "jht_employee": ("jht", "employee"),
    "jht_employer": ("jht", "employer"),
    "jkk_employer": ("jkk", "employer"),
    "jkm_employer": ("jkm", "employer"),
    "jp_employee": ("jp", "employee"),
    "jp_employer": ("jp", "employer"),
}

_ADJUSTMENT_RESULT_PROGRAMS = {
    "jht_employee_adjustment": ("jht", "employee"),
    "jht_employer_adjustment": ("jht", "employer"),
    "jkk_employer_adjustment": ("jkk", "employer"),
    "jkm_employer_adjustment": ("jkm", "employer"),
    "jp_employee_adjustment": ("jp", "employee"),
    "jp_employer_adjustment": ("jp", "employer"),
}

_PARTICIPATION_REVIEW_FIELDS = {
    "jht": "jht_participation_id",
    "jkk": "jkk_participation_id",
    "jkm": "jkm_participation_id",
    "jp": "jp_participation_id",
    "jkp": "jkp_participation_id",
}


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_bpjs_ket_reporting_month = fields.Date(
        string="BPJS Ketenagakerjaan Reporting Month",
        index=True,
        copy=True,
    )
    l10n_id_bpjs_ket_snapshot_ids = fields.One2many(
        "l10n.id.bpjs.ket.calculation.snapshot",
        "payslip_id",
        string="BPJS Ketenagakerjaan Calculation History",
        copy=False,
    )
    l10n_id_bpjs_ket_contribution_adjustment_ids = fields.One2many(
        "l10n.id.bpjs.ket.contribution.adjustment",
        "payslip_id",
        string="BPJS Ketenagakerjaan Contribution Adjustments",
        copy=False,
    )
    l10n_id_bpjs_ket_refund_original_id = fields.Many2one(
        "payroll.payslip",
        string="BPJS Ketenagakerjaan Refund of",
        readonly=True,
        copy=False,
        ondelete="restrict",
        index=True,
    )

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            reporting_month = values.get("l10n_id_bpjs_ket_reporting_month")
            if reporting_month:
                reporting_month = fields.Date.to_date(reporting_month)
            elif values.get("date_from"):
                reporting_month = fields.Date.to_date(values["date_from"])
            if reporting_month:
                if reporting_month.day != 1 and values.get(
                    "l10n_id_bpjs_ket_reporting_month"
                ):
                    raise ValidationError(
                        self.env._("Select the first day of the BPJS reporting month.")
                    )
                values["l10n_id_bpjs_ket_reporting_month"] = reporting_month.replace(
                    day=1
                )
        return vals_list

    @api.onchange("date_from")
    def _onchange_l10n_id_bpjs_ket_reporting_month(self):
        for payslip in self:
            if payslip.date_from:
                payslip.l10n_id_bpjs_ket_reporting_month = payslip.date_from.replace(
                    day=1
                )

    @api.constrains("l10n_id_bpjs_ket_reporting_month")
    def _check_l10n_id_bpjs_ket_reporting_month(self):
        for payslip in self:
            reporting_month = payslip.l10n_id_bpjs_ket_reporting_month
            if reporting_month and reporting_month.day != 1:
                raise ValidationError(
                    self.env._("Select the first day of the BPJS reporting month.")
                )

    def get_payroll_dict(self, contracts):
        result = super().get_payroll_dict(contracts)
        self.ensure_one()
        rules = self._get_salary_rules().filtered("l10n_id_bpjs_ket_result_kind")
        standard_rules = rules.filtered(
            lambda rule: rule.l10n_id_bpjs_ket_result_kind in _RESULT_PROGRAMS
        )
        adjustment_rules = rules.filtered(
            lambda rule: (
                rule.l10n_id_bpjs_ket_result_kind in _ADJUSTMENT_RESULT_PROGRAMS
            )
        )
        if not standard_rules and not adjustment_rules:
            return result

        target_contract_id = self.contract_id.id
        adjustments = self.l10n_id_bpjs_ket_contribution_adjustment_ids
        adjustments_by_kind = {}
        for (program, share), kind in self.env[
            "l10n.id.bpjs.ket.contribution.adjustment"
        ]._adjustment_result_kinds():
            selected = adjustments.filtered(
                lambda adjustment, program=program, share=share: (
                    adjustment.program == program and adjustment.share == share
                )
            )
            if selected:
                sign = -1 if share == "employee" else 1
                adjustments_by_kind[kind] = {
                    "amount": sign * sum(selected.mapped("amount"))
                }
        result["bpjs_ket_adjustments_by_contract"] = {
            contract.id: adjustments_by_kind
            if contract.id == target_contract_id
            else {}
            for contract in contracts
        }

        if not standard_rules:
            return result
        if self.contract_id not in contracts:
            raise UserError(
                self.env._(
                    "Choose the reviewed contract version for the contribution month."
                )
            )
        values = self._l10n_id_bpjs_ket_standard_contribution_values()
        participation = {
            program: values["participation"][program]
            for program in ("jht", "jkk", "jkm", "jp")
        }
        result.update(
            {
                "bpjs_ket_standard_contract_id": target_contract_id,
                "bpjs_ket_participation_by_contract": {
                    contract.id: participation
                    if contract.id == target_contract_id
                    else {}
                    for contract in contracts
                },
                **{
                    f"bpjs_ket_{kind}_by_contract": {
                        contract.id: values["amounts"][kind]
                        if contract.id == target_contract_id
                        else 0
                        for contract in contracts
                    }
                    for kind in _RESULT_PROGRAMS
                },
            }
        )
        return result

    def get_lines_dict(self):
        lines_dict = super().get_lines_dict()
        rules_by_id = {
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
            rule = rules_by_id.get(line["salary_rule_id"])
            kind = rule.l10n_id_bpjs_ket_result_kind if rule else False
            if kind in _RESULT_PROGRAMS or kind in _ADJUSTMENT_RESULT_PROGRAMS:
                payslip = payslips_by_employee_contract.get(
                    (line["employee_id"], line["contract_id"])
                ) or payslips_by_employee.get(line["employee_id"])
                program, share = (
                    _RESULT_PROGRAMS.get(kind) or _ADJUSTMENT_RESULT_PROGRAMS[kind]
                )
                contribution_month = fields.Date.to_date(payslip.date_from).replace(
                    day=1
                )
                line.update(
                    {
                        "l10n_id_bpjs_ket_result_kind": kind,
                        "l10n_id_bpjs_ket_program": program,
                        "l10n_id_bpjs_ket_share": share,
                        "l10n_id_bpjs_ket_company_id": payslip.company_id.id,
                        "l10n_id_bpjs_ket_contribution_month": contribution_month,
                    }
                )
                if kind in _ADJUSTMENT_RESULT_PROGRAMS:
                    adjustment_ids = (
                        payslip.l10n_id_bpjs_ket_contribution_adjustment_ids.filtered(
                            lambda adjustment, program=program, share=share: (
                                adjustment.program == program
                                and adjustment.share == share
                            )
                        ).ids
                    )
                    line["l10n_id_bpjs_ket_adjustment_ids"] = [
                        Command.set(adjustment_ids)
                    ]
        return lines_dict

    def compute_sheet(self):
        if any(
            payslip.credit_note and payslip._l10n_id_bpjs_ket_has_contribution_results()
            for payslip in self
        ):
            raise UserError(
                self.env._(
                    "A BPJS refund uses the original payslip values and cannot be "
                    "recalculated."
                )
            )
        self._l10n_id_bpjs_ket_check_adjustment_salary_rules()
        result = super().compute_sheet()
        for payslip in self.filtered(lambda slip: slip.state == "draft"):
            if payslip._l10n_id_bpjs_ket_has_standard_result_rules():
                values = payslip._l10n_id_bpjs_ket_standard_contribution_values()
                payslip._l10n_id_bpjs_ket_store_calculation_snapshot(values)
        return result

    def _l10n_id_bpjs_ket_store_calculation_snapshot(self, values):
        self.ensure_one()
        now = self.env.cr.now()
        employer_size_values = values["source_values"]["company"]["employer_size"]
        snapshot_values = {
            "payslip_id": self.id,
            "employee_id": self.employee_id.id,
            "company_id": self.company_id.id,
            "contribution_month": fields.Date.to_date(self.date_from).replace(day=1),
            "employee_review_id": values["employee_review"].id,
            "company_review_id": values["company_review"].id,
            "version_id": values["version"].id,
            "employer_size_id": values["employer_size"].id,
            "risk_class_id": values["risk_class"].id,
            "parameter_id": values["parameter"].id,
            "monthly_basic_wage": values["monthly_basic_wage"],
            "fixed_allowance_total": values["fixed_allowance_total"],
            "contribution_wage": values["contribution_wage"],
            "employer_size": employer_size_values["value"]
            if employer_size_values
            else False,
            "risk_class": values["source_values"]["company"]["risk_class"]["value"],
            "jp_wage_ceiling": values["jp_wage_ceiling"],
            "rates": values["rates"],
            "contribution_bases": values["bases"],
            "amounts": {
                kind: int(amount) for kind, amount in values["amounts"].items()
            },
            "source_values": values["source_values"],
            "created_by_id": self.env.user.id,
            "calculated_at": now,
        }
        # Snapshot ACLs are read-only; this payroll calculation hook owns draft writes
        # and finalization.
        Snapshot = self.env["l10n.id.bpjs.ket.calculation.snapshot"].sudo()
        snapshot = Snapshot.search([("payslip_id", "=", self.id)], limit=1)
        if snapshot and snapshot.state == "finalized":
            return snapshot
        if snapshot:
            snapshot.write(snapshot_values)
            snapshot.line_ids.unlink()
        else:
            snapshot = Snapshot.create(snapshot_values)
        result_lines = self.line_ids.filtered(
            lambda line: line.l10n_id_bpjs_ket_result_kind in _RESULT_PROGRAMS
        )
        snapshot.line_ids = [
            Command.create(
                {
                    "employee_id": self.employee_id.id,
                    "company_id": self.company_id.id,
                    "source_line_id": line.id,
                    "program": line.l10n_id_bpjs_ket_program,
                    "share": line.l10n_id_bpjs_ket_share,
                    "contribution_base": values["bases"][
                        line.l10n_id_bpjs_ket_result_kind
                    ],
                    "rate": values["rates"][line.l10n_id_bpjs_ket_result_kind],
                    "amount": line.total,
                }
            )
            for line in result_lines
        ]
        return snapshot

    def _l10n_id_bpjs_ket_finalize_calculation_snapshot(self):
        self.ensure_one()
        # Snapshot ACLs are read-only; this payroll calculation hook owns draft writes
        # and finalization.
        Snapshot = self.env["l10n.id.bpjs.ket.calculation.snapshot"].sudo()
        snapshot = Snapshot.search([("payslip_id", "=", self.id)], limit=1)
        if not snapshot:
            values = self._l10n_id_bpjs_ket_standard_contribution_values()
            snapshot = self._l10n_id_bpjs_ket_store_calculation_snapshot(values)
        if snapshot.state != "finalized":
            now = self.env.cr.now()
            snapshot.write(
                {
                    "state": "finalized",
                    "finalized_by_id": self.env.user.id,
                    "finalized_at": now,
                }
            )
        return snapshot

    def _l10n_id_bpjs_ket_overlapping_periods(
        self, model_name, month_start, month_end, domain=()
    ):
        return self.env[model_name].search(
            fields.Domain(domain)
            & fields.Domain("date_start", "<=", month_end)
            & (
                fields.Domain("date_end", "=", False)
                | fields.Domain("date_end", ">=", month_start)
            )
        )

    def _l10n_id_bpjs_ket_covers_month(self, record, month_start, month_end):
        return record.date_start <= month_start and (
            not record.date_end or record.date_end >= month_end
        )

    def _l10n_id_bpjs_ket_resolve_month_period(
        self, records, month_start, month_end, reviewer
    ):
        if len(records) == 1 and self._l10n_id_bpjs_ket_covers_month(
            records, month_start, month_end
        ):
            return records
        if not records:
            return records
        if reviewer == "hr":
            raise UserError(
                self.env._(
                    "BPJS employee inputs change during this contribution month; HR "
                    "must record a "
                    "contribution-month review before payroll."
                )
            )
        raise UserError(
            self.env._(
                "BPJS employer settings change during this contribution month; a "
                "Payroll Manager must "
                "record a contribution-month review before payroll."
            )
        )

    def _l10n_id_bpjs_ket_standard_contribution_values(self):  # noqa: C901
        self.ensure_one()
        if not self.date_from or not self.date_to:
            raise UserError(
                self.env._(
                    "Set a complete calendar-month period for BPJS Ketenagakerjaan "
                    "payroll."
                )
            )
        month_start = fields.Date.to_date(self.date_from).replace(day=1)
        month_end = month_start + relativedelta(months=1, days=-1)
        if self.date_from != month_start or self.date_to != month_end:
            raise UserError(
                self.env._(
                    "BPJS Ketenagakerjaan standard contributions require a "
                    "calendar-month payslip."
                )
            )
        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(
                self.env._(
                    "BPJS Ketenagakerjaan contributions require an IDR company "
                    "currency."
                )
            )

        EmployeeReview = self.env["l10n.id.bpjs.ket.employee.month.review"]
        employee_reviews = EmployeeReview.search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("contribution_month", "=", month_start),
            ],
            order="id desc",
            limit=1,
        )
        employee_review = employee_reviews
        versions = self.employee_id._get_versions_with_contract_overlap_with_period(
            month_start, month_end
        )
        versions = versions.filtered(lambda item: item.company_id == self.company_id)
        if not versions:
            raise UserError(
                self.env._(
                    "No contract version covers this employee and contribution month."
                )
            )
        if employee_review:
            version = employee_review.version_id
            wage_values = employee_review.source_values["version"]
            monthly_basic_wage = _bpjs_ket_decimal(employee_review.monthly_basic_wage)
            fixed_allowance_total = _bpjs_ket_decimal(
                employee_review.fixed_allowance_total
            )
            wage = _bpjs_ket_decimal(employee_review.contribution_wage)
        else:
            if len(versions) != 1:
                raise UserError(
                    self.env._(
                        "BPJS employee inputs change during this contribution month; "
                        "HR must record a "
                        "contribution-month review before payroll."
                    )
                )
            version = versions
            if not version.contract_date_start:
                raise UserError(
                    self.env._(
                        "Set the employee contract start date before calculating BPJS "
                        "contributions."
                    )
                )
            if version.contract_date_start > month_start or (
                version.contract_date_end and version.contract_date_end < month_end
            ):
                raise UserError(
                    self.env._(
                        "BPJS employee inputs change during this contribution month; "
                        "HR must record a "
                        "contribution-month review before payroll."
                    )
                )
            if not version.l10n_id_bpjs_ket_wage_reviewed:
                raise UserError(
                    self.env._(
                        "Review the employee's monthly basic wage and fixed allowances "
                        "before payroll."
                    )
                )
            monthly_basic_wage = _bpjs_ket_decimal(
                version.wage
                if version.l10n_id_bpjs_ket_wage_frequency == "monthly"
                else version.l10n_id_bpjs_ket_monthly_basic_wage
            )
            fixed_allowance_total = _bpjs_ket_decimal(
                version.l10n_id_bpjs_ket_fixed_allowance_total
            )
            wage = _bpjs_ket_decimal(
                version.l10n_id_bpjs_ket_reviewed_contribution_wage
            )
            wage_values = {
                "id": version.id,
                "contract_date_start": fields.Date.to_string(
                    version.contract_date_start
                )
                if version.contract_date_start
                else False,
                "contract_date_end": fields.Date.to_string(version.contract_date_end)
                if version.contract_date_end
                else False,
                "wage_frequency": version.l10n_id_bpjs_ket_wage_frequency,
                "monthly_basic_wage": float(monthly_basic_wage),
                "fixed_allowances": [
                    {
                        "id": allowance.id,
                        "name": allowance.name,
                        "amount_type": allowance.amount_type,
                        "amount": float(allowance.amount),
                        "percentage": float(allowance.percentage),
                        "monthly_amount": float(allowance.monthly_amount),
                    }
                    for allowance in version.l10n_id_fixed_allowance_ids
                ],
                "fixed_allowance_total": float(fixed_allowance_total),
                "contribution_wage": float(wage),
            }
        if version not in versions or version != self.contract_id:
            raise UserError(
                self.env._(
                    "Use the contract version selected by the HR contribution month "
                    "review on this payslip."
                )
            )
        if wage < 0:
            raise UserError(
                self.env._("The reviewed BPJS contribution wage cannot be negative.")
            )

        Participation = self.env["l10n.id.bpjs.ket.participation"]
        participation_sources = {}
        participation_states = {}
        for program, field_name in _PARTICIPATION_REVIEW_FIELDS.items():
            if employee_review:
                source = employee_review[field_name]
                state_values = employee_review.source_values["participation"].get(
                    program
                )
                if program != "jkp" and (not source or not state_values):
                    raise UserError(
                        self.env._(
                            "Record an explicit applicable or not-applicable "
                            "%(program)s participation "
                            "state before payroll.",
                            program=program.upper(),
                        )
                    )
                participation_sources[program] = source
                participation_states[program] = (
                    state_values["status"] if state_values else False
                )
                continue
            records = self._l10n_id_bpjs_ket_overlapping_periods(
                Participation._name,
                month_start,
                month_end,
                [
                    ("employee_id", "=", self.employee_id.id),
                    ("company_id", "=", self.company_id.id),
                    ("program", "=", program),
                ],
            )
            if program == "jkp" and not records:
                participation_sources[program] = Participation
                participation_states[program] = False
                continue
            if not records and program != "jkp":
                Participation._get_for_month(
                    self.employee_id, self.company_id, program, month_start
                )
            source = self._l10n_id_bpjs_ket_resolve_month_period(
                records, month_start, month_end, "hr"
            )
            if not source and program == "jkp":
                participation_sources[program] = Participation
                participation_states[program] = False
                continue
            if len(source) != 1:
                raise UserError(
                    self.env._(
                        "Record one BPJS %(program)s participation status for this "
                        "employee, employer, "
                        "and contribution month.",
                        program=program.upper(),
                    )
                )
            participation_sources[program] = source
            participation_states[program] = source.status

        participation = {
            program: participation_states[program] == "applicable"
            for program in ("jht", "jkk", "jkm", "jp")
        }
        jkp_record = participation_sources["jkp"]
        jkp_active = participation_states["jkp"] == "applicable"

        CompanyReview = self.env["l10n.id.bpjs.ket.company.month.review"]
        company_reviews = CompanyReview.search(
            [
                ("company_id", "=", self.company_id.id),
                ("contribution_month", "=", month_start),
            ],
            order="id desc",
            limit=1,
        )
        company_review = company_reviews
        EmployerSize = self.env["l10n.id.bpjs.ket.employer.size"]
        RiskClass = self.env["l10n.id.bpjs.ket.risk.class"]
        Parameter = self.env["l10n.id.bpjs.ket.parameter"]
        if company_review:
            employer_size = company_review.employer_size_id
            risk_classes = company_review.risk_class_id
            parameter = company_review.parameter_id
            employer_size_values = company_review.source_values["employer_size"]
            employer_size_value = (
                employer_size_values["value"] if employer_size_values else False
            )
            risk_class_value = company_review.source_values["risk_class"]["value"]
            parameter_values = company_review.source_values["parameter"]
        else:
            employer_sizes = self._l10n_id_bpjs_ket_overlapping_periods(
                EmployerSize._name,
                month_start,
                month_end,
                [("company_id", "=", self.company_id.id)],
            )
            employer_size = (
                self._l10n_id_bpjs_ket_resolve_month_period(
                    employer_sizes, month_start, month_end, "payroll"
                )
                if employer_sizes
                else EmployerSize
            )
            risk_classes = self._l10n_id_bpjs_ket_overlapping_periods(
                RiskClass._name,
                month_start,
                month_end,
                [("company_id", "=", self.company_id.id)],
            )
            risk_classes = self._l10n_id_bpjs_ket_resolve_month_period(
                risk_classes, month_start, month_end, "payroll"
            )
            parameters = self._l10n_id_bpjs_ket_overlapping_periods(
                Parameter._name, month_start, month_end
            )
            parameters = self._l10n_id_bpjs_ket_resolve_month_period(
                parameters, month_start, month_end, "payroll"
            )
            if not risk_classes:
                raise UserError(
                    self.env._(
                        "Configure exactly one JKK risk class for the full "
                        "contribution month."
                    )
                )
            if not parameters:
                raise UserError(
                    self.env._(
                        "Configure BPJS Ketenagakerjaan statutory parameters for this "
                        "contribution month."
                    )
                )
            parameter = parameters
            employer_size_value = (
                employer_size.employer_size if employer_size else False
            )
            risk_class_value = risk_classes.risk_class
            parameter_values = parameter._get_parameter_snapshot()

        jkn_source = employee_review.jkn_enrollment_id if employee_review else False
        if employee_review:
            jkn_state_values = employee_review.source_values["jkn_enrollment"]
            jkn_status = jkn_state_values["status"] if jkn_state_values else False
        else:
            JknEnrollment = self.env["l10n.id.bpjs.ket.jkn.enrollment"]
            jkn_records = self._l10n_id_bpjs_ket_overlapping_periods(
                JknEnrollment._name,
                month_start,
                month_end,
                [
                    ("employee_id", "=", self.employee_id.id),
                    ("company_id", "=", self.company_id.id),
                ],
            )
            jkn_source = self._l10n_id_bpjs_ket_resolve_month_period(
                jkn_records, month_start, month_end, "hr"
            )
            jkn_status = jkn_source.status if jkn_source else False

        if jkp_active:
            jkp_record._validate_jkp_for_contribution_month(
                month_start,
                month_end,
                employee_month_review=employee_review,
                employer_size_value=employer_size_value,
                jkn_status=jkn_status,
                participation_states=participation_states,
            )
        elif self._l10n_id_bpjs_ket_should_require_jkp_registration(
            month_start,
            month_end,
            participation,
            employer_size_value=employer_size_value,
            jkn_status=jkn_status,
        ):
            raise UserError(
                self.env._(
                    "This employee meets the JKP eligibility conditions but has no "
                    "active JKP registration "
                    "for the contribution month. Ask HR to record or correct the JKP "
                    "enrollment."
                )
            )

        risk_rate_field = f"jkk_standard_rate_class_{risk_class_value}"
        if jkp_active:
            risk_rate_field = f"jkk_jkp_rate_class_{risk_class_value}"
        jp_wage_ceiling = _bpjs_ket_decimal(parameter_values["jp_wage_ceiling"])
        jp_wage = min(wage, jp_wage_ceiling)
        rates = {
            "jht_employee": _bpjs_ket_decimal(parameter_values["jht_employee_rate"]),
            "jht_employer": _bpjs_ket_decimal(parameter_values["jht_employer_rate"]),
            "jkk_employer": _bpjs_ket_decimal(parameter_values[risk_rate_field]),
            "jkm_employer": _bpjs_ket_decimal(
                parameter_values["jkm_jkp_rate"]
                if jkp_active
                else parameter_values["jkm_standard_rate"]
            ),
            "jp_employee": _bpjs_ket_decimal(parameter_values["jp_employee_rate"]),
            "jp_employer": _bpjs_ket_decimal(parameter_values["jp_employer_rate"]),
        }
        amounts = {}
        bases = {}
        for kind, rate in rates.items():
            base = jp_wage if kind.startswith("jp_") else wage
            bases[kind] = base
            amounts[kind] = _bpjs_ket_round_rupiah(base * rate / 100)
            if not participation[_RESULT_PROGRAMS[kind][0]]:
                amounts[kind] = 0
            elif _RESULT_PROGRAMS[kind][1] == "employee":
                amounts[kind] = -amounts[kind]
        employee_sources = {
            program: self._l10n_id_bpjs_ket_participation_source_values(
                participation_sources[program], participation_states[program]
            )
            for program in _PARTICIPATION_REVIEW_FIELDS
        }
        if employee_review:
            employee_sources = employee_review.source_values["participation"]
            employee_wage_source = employee_review.source_values["version"]
            employee_review_values = employee_review.source_values["review"]
            jkn_source_values = employee_review.source_values["jkn_enrollment"]
        else:
            employee_wage_source = wage_values
            employee_review_values = False
            jkn_source_values = self._l10n_id_bpjs_ket_jkn_source_values(
                jkn_source, jkn_status
            )
        if company_review:
            company_source_values = company_review.source_values
        else:
            company_source_values = {
                "company_id": self.company_id.id,
                "contribution_month": fields.Date.to_string(month_start),
                "employer_size": {
                    "id": employer_size.id,
                    "value": employer_size_value,
                    "date_start": fields.Date.to_string(employer_size.date_start),
                    "date_end": fields.Date.to_string(employer_size.date_end)
                    if employer_size.date_end
                    else False,
                }
                if employer_size
                else False,
                "risk_class": {
                    "id": risk_classes.id,
                    "value": risk_class_value,
                    "date_start": fields.Date.to_string(risk_classes.date_start),
                    "date_end": fields.Date.to_string(risk_classes.date_end)
                    if risk_classes.date_end
                    else False,
                },
                "parameter": {"id": parameter.id, **parameter_values},
                "review": False,
            }
        return {
            "participation": participation,
            "amounts": amounts,
            "rates": {kind: float(rate) for kind, rate in rates.items()},
            "bases": {kind: float(base) for kind, base in bases.items()},
            "version": version,
            "employee_review": employee_review,
            "company_review": company_review,
            "employer_size": employer_size,
            "risk_class": risk_classes,
            "parameter": parameter,
            "monthly_basic_wage": float(monthly_basic_wage),
            "fixed_allowance_total": float(fixed_allowance_total),
            "contribution_wage": float(wage),
            "jp_wage_ceiling": float(jp_wage_ceiling),
            "source_values": {
                "employee": {
                    "employee_id": self.employee_id.id,
                    "company_id": self.company_id.id,
                    "contribution_month": fields.Date.to_string(month_start),
                    "version": employee_wage_source,
                    "participation": employee_sources,
                    "jkn_enrollment": jkn_source_values,
                    "review": employee_review_values,
                },
                "company": company_source_values,
            },
        }

    def _l10n_id_bpjs_ket_participation_source_values(self, participation, status):
        if not participation:
            return False
        return {
            "id": participation.id,
            "status": status,
            "date_start": fields.Date.to_string(participation.date_start),
            "date_end": fields.Date.to_string(participation.date_end)
            if participation.date_end
            else False,
            "registration_date": fields.Date.to_string(participation.registration_date)
            if participation.registration_date
            else False,
        }

    def _l10n_id_bpjs_ket_jkn_source_values(self, enrollment, status):
        if not enrollment:
            return False
        return {
            "id": enrollment.id,
            "status": status,
            "date_start": fields.Date.to_string(enrollment.date_start),
            "date_end": fields.Date.to_string(enrollment.date_end)
            if enrollment.date_end
            else False,
        }

    def _l10n_id_bpjs_ket_should_require_jkp_registration(
        self,
        month_start,
        month_end,
        participation,
        employer_size_value=None,
        jkn_status=None,
    ):
        self.ensure_one()
        employee = self.employee_id
        employee.check_access("read")
        # Birthday is HR-restricted; elevate only this field after checking employee
        # read access.
        birthday = employee.sudo().birthday
        if not birthday or relativedelta(month_start, birthday).years >= 54:
            return False
        version = self.contract_id.sudo(False)
        version.check_access("read")
        # Nationality is HR-only; employee and contract access checks have already
        # passed.
        nationality = version.sudo().country_id
        if not nationality or nationality.code != "ID":
            return False

        if employer_size_value is None:
            employer_sizes = self.env["l10n.id.bpjs.ket.employer.size"].search(
                [
                    ("company_id", "=", self.company_id.id),
                    ("date_start", "<=", month_start),
                    "|",
                    ("date_end", "=", False),
                    ("date_end", ">=", month_end),
                ],
                limit=2,
            )
            if len(employer_sizes) != 1:
                return False
            employer_size_value = employer_sizes.employer_size
        if jkn_status is None:
            jkn = self.env["l10n.id.bpjs.ket.jkn.enrollment"].search(
                [
                    ("employee_id", "=", employee.id),
                    ("company_id", "=", self.company_id.id),
                    ("status", "=", "applicable"),
                    ("date_start", "<=", month_start),
                    "|",
                    ("date_end", "=", False),
                    ("date_end", ">=", month_end),
                ],
                limit=1,
            )
            jkn_status = jkn.status if jkn else False
        if not employer_size_value:
            if jkn_status == "applicable" and all(
                participation[program] for program in ("jht", "jkk", "jkm")
            ):
                raise UserError(
                    self.env._(
                        "Configure the employer size to determine this employee's JKP "
                        "eligibility."
                    )
                )
            return False
        if jkn_status != "applicable" or not all(
            participation[program] for program in ("jht", "jkk", "jkm")
        ):
            return False
        return employer_size_value not in ("medium", "large") or participation["jp"]

    def _l10n_id_bpjs_ket_has_standard_result_rules(self):
        self.ensure_one()
        return (
            not self.credit_note
            and self._l10n_id_bpjs_ket_has_contribution_result_rules()
        )

    def _l10n_id_bpjs_ket_has_contribution_result_rules(self):
        self.ensure_one()
        return bool(
            self._get_salary_rules().filtered(
                lambda rule: rule.l10n_id_bpjs_ket_result_kind in _RESULT_PROGRAMS
            )
        )

    def _l10n_id_bpjs_ket_has_contribution_results(self):
        self.ensure_one()
        return (
            self._l10n_id_bpjs_ket_has_contribution_result_rules()
            or bool(self.l10n_id_bpjs_ket_refund_original_id)
            or bool(
                self.line_ids.filtered(
                    lambda line: line.l10n_id_bpjs_ket_result_kind in _RESULT_PROGRAMS
                )
            )
        )

    def _l10n_id_bpjs_ket_check_adjustment_salary_rules(self):
        Adjustment = self.env["l10n.id.bpjs.ket.contribution.adjustment"]
        for payslip in self:
            rules = payslip._get_salary_rules()
            result_kinds = set(rules.mapped("l10n_id_bpjs_ket_result_kind"))
            adjustments = payslip.l10n_id_bpjs_ket_contribution_adjustment_ids
            if (
                adjustments
                and not payslip._l10n_id_bpjs_ket_has_standard_result_rules()
            ):
                raise UserError(
                    self.env._(
                        "Enter BPJS adjustments on a regular BPJS contribution payslip."
                    )
                )
            for adjustment in adjustments:
                kind = Adjustment._adjustment_result_kind(
                    adjustment.program, adjustment.share
                )
                if kind not in result_kinds:
                    raise UserError(
                        self.env._(
                            "Add the matching BPJS adjustment salary rule to the "
                            "payslip structure."
                        )
                    )

    def _l10n_id_bpjs_ket_claim_active_contribution(self):
        self.ensure_one()
        if not self._l10n_id_bpjs_ket_has_standard_result_rules():
            return
        month_start = fields.Date.to_date(self.date_from).replace(day=1)
        # Active claims are internal uniqueness records; this operation is scoped to
        # this payslip.
        Claim = self.env["l10n.id.bpjs.ket.active.contribution"].sudo()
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
                    "An active BPJS Ketenagakerjaan contribution already exists for "
                    "this employee, employer, and month."
                )
            ) from None

    def _l10n_id_bpjs_ket_release_active_contribution(self):
        self.ensure_one()
        # Payroll users cannot access internal claims; remove only this payslip's claim.
        self.env["l10n.id.bpjs.ket.active.contribution"].sudo().search(
            [
                ("payslip_id", "=", self.id),
            ]
        ).unlink()

    def _l10n_id_bpjs_ket_active_claim_for_month(self):
        self.ensure_one()
        month_start = fields.Date.to_date(self.date_from).replace(day=1)
        # Read the internal claim for this employee, company, and contribution month
        # only.
        return (
            self.env["l10n.id.bpjs.ket.active.contribution"]
            .sudo()
            .search(
                [
                    ("employee_id", "=", self.employee_id.id),
                    ("company_id", "=", self.company_id.id),
                    ("contribution_month", "=", month_start),
                ],
                limit=1,
            )
        )

    def _l10n_id_bpjs_ket_refund_claim(self):
        self.ensure_one()
        original = self.l10n_id_bpjs_ket_refund_original_id
        if (
            not self.credit_note
            or not original
            or not self._l10n_id_bpjs_ket_has_contribution_results()
        ):
            raise UserError(
                self.env._("Use the payslip refund workflow for a BPJS reversal.")
            )
        # Refund claims are private workflow state; validate only this original/refund
        # pair.
        claim = (
            self.env["l10n.id.bpjs.ket.refund.claim"]
            .sudo()
            .search(
                [
                    ("original_payslip_id", "=", original.id),
                    ("refund_payslip_id", "=", self.id),
                ],
                limit=1,
            )
        )
        if not claim:
            raise UserError(
                self.env._("Use the payslip refund workflow for a BPJS reversal.")
            )
        if original.state != "done" or (
            original.refunded_id and original.refunded_id != self
        ):
            raise UserError(
                self.env._(
                    "The original BPJS contribution is not eligible for this refund."
                )
            )
        return claim

    def _l10n_id_bpjs_ket_prepare_refund_confirmation(self):
        self.ensure_one()
        original = self.l10n_id_bpjs_ket_refund_original_id
        self._l10n_id_bpjs_ket_refund_claim()
        active_claim = original._l10n_id_bpjs_ket_active_claim_for_month()
        if active_claim and active_claim.payslip_id != original:
            raise UserError(
                self.env._(
                    "A BPJS refund cannot be confirmed while a replacement "
                    "contribution is active."
                )
            )
        if active_claim:
            original._l10n_id_bpjs_ket_release_active_contribution()

    def _l10n_id_bpjs_ket_restore_original_after_refund_undo(self):
        self.ensure_one()
        original = self.l10n_id_bpjs_ket_refund_original_id
        if not original or original.state != "done":
            return
        active_claim = original._l10n_id_bpjs_ket_active_claim_for_month()
        if active_claim and active_claim.payslip_id != original:
            raise UserError(
                self.env._(
                    "A BPJS refund cannot be undone while a replacement contribution "
                    "is active."
                )
            )
        if not active_claim:
            original._l10n_id_bpjs_ket_claim_active_contribution()

    def copy(self, default=None):
        self.check_access("read")
        default = dict(default or {})
        is_bpjs_refund = bool(
            default.get("credit_note")
            and self._l10n_id_bpjs_ket_has_contribution_results()
        )
        internal_refund = (
            self.env.context.get(REFUND_WORKFLOW_CONTEXT_KEY)
            is REFUND_WORKFLOW_CONTEXT_TOKEN
        )
        if is_bpjs_refund:
            if self.credit_note or not internal_refund:
                raise UserError(
                    self.env._("Use the payslip refund workflow for a BPJS reversal.")
                )
            default["l10n_id_bpjs_ket_refund_original_id"] = self.id
        elif default.get("l10n_id_bpjs_ket_refund_original_id") and not internal_refund:
            raise UserError(
                self.env._(
                    "BPJS refund links are managed by the payslip refund workflow."
                )
            )

        copied_payslip = super().copy(default)
        if not is_bpjs_refund:
            return copied_payslip

        claim_ids = self.env.context.get(REFUND_CLAIM_IDS_CONTEXT_KEY, {})
        # The internal refund token authorizes this lookup; the checks below bind it to
        # this original.
        refund_claim = (
            self.env["l10n.id.bpjs.ket.refund.claim"]
            .sudo()
            .browse(claim_ids.get(self.id))
            .exists()
        )
        if (
            not refund_claim
            or refund_claim.original_payslip_id != self
            or refund_claim.refund_payslip_id
        ):
            raise UserError(
                self.env._(
                    "The BPJS refund claim is missing or already linked to a refund "
                    "payslip."
                )
            )
        refund_claim.write({"refund_payslip_id": copied_payslip.id})

        original_adjustments = (
            self.l10n_id_bpjs_ket_contribution_adjustment_ids.filtered(
                lambda adjustment: not adjustment.reversal_of_id
            )
        )
        if original_adjustments:
            # Create protected reversal rows from this original payslip's adjustments
            # only.
            reversals = (
                self.env["l10n.id.bpjs.ket.contribution.adjustment"]
                .sudo()
                .with_context(
                    **{REFUND_WORKFLOW_CONTEXT_KEY: REFUND_WORKFLOW_CONTEXT_TOKEN}
                )
                .create(
                    [
                        {
                            "payslip_id": copied_payslip.id,
                            "program": adjustment.program,
                            "share": adjustment.share,
                            "amount": adjustment.amount,
                            "contribution_month": adjustment.contribution_month,
                            "reason": adjustment.reason,
                            "reversal_of_id": adjustment.id,
                        }
                        for adjustment in original_adjustments
                    ]
                )
            )
            for line in copied_payslip.line_ids.filtered(
                lambda item: (
                    item.l10n_id_bpjs_ket_result_kind in _ADJUSTMENT_RESULT_PROGRAMS
                )
            ):
                reversal_lines = reversals.filtered(
                    lambda item, line=line: (
                        item.program == line.l10n_id_bpjs_ket_program
                        and item.share == line.l10n_id_bpjs_ket_share
                    )
                )
                # Salary rule lines are system-managed; link only matching reversals on
                # this copied slip.
                line.sudo().write(
                    {
                        "l10n_id_bpjs_ket_adjustment_ids": [
                            Command.set(reversal_lines.ids)
                        ],
                    }
                )
        return copied_payslip

    def refund_sheet(self):
        self.check_access("write")
        bpjs_payslips = self.filtered(
            lambda payslip: (
                not payslip.credit_note
                and payslip._l10n_id_bpjs_ket_has_contribution_results()
            )
        )
        bpjs_refunds = self.filtered(
            lambda payslip: (
                payslip.credit_note
                and payslip._l10n_id_bpjs_ket_has_contribution_results()
            )
        )
        if bpjs_refunds:
            raise UserError(
                self.env._("A BPJS contribution can be fully refunded only once.")
            )
        if not bpjs_payslips:
            return super().refund_sheet()
        if any(payslip.state != "done" for payslip in bpjs_payslips):
            raise UserError(
                self.env._(
                    "Only a confirmed regular BPJS contribution can be fully refunded."
                )
            )
        if any(payslip.refunded_id for payslip in bpjs_payslips):
            raise UserError(
                self.env._("A BPJS contribution can be fully refunded only once.")
            )

        for payslip in bpjs_payslips:
            month_start = fields.Date.to_date(payslip.date_from).replace(day=1)
            month_end = month_start + relativedelta(months=1, days=-1)
            if payslip.date_from != month_start or payslip.date_to != month_end:
                raise UserError(
                    self.env._(
                        "BPJS Ketenagakerjaan contributions require a calendar-month "
                        "payslip."
                    )
                )

        # Refund claims are system-managed; selected payslips were access-checked above.
        RefundClaim = self.env["l10n.id.bpjs.ket.refund.claim"].sudo()
        existing_claim = RefundClaim.search(
            [
                ("original_payslip_id", "in", bpjs_payslips.ids),
            ],
            limit=1,
        )
        if existing_claim:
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
        try:
            with self.env.cr.savepoint():
                refund_claims = RefundClaim.create(
                    [
                        {"original_payslip_id": payslip.id}
                        for payslip in ordered_payslips
                    ]
                )
        except (IntegrityError, SerializationFailure):
            raise UserError(
                self.env._("A BPJS contribution can be fully refunded only once.")
            ) from None

        claim_ids = dict(zip(ordered_payslips.ids, refund_claims.ids, strict=False))
        for payslip in ordered_payslips:
            payslip._l10n_id_bpjs_ket_claim_active_contribution()
            payslip._l10n_id_bpjs_ket_release_active_contribution()
        refund_self = self.with_context(
            **{
                REFUND_WORKFLOW_CONTEXT_KEY: REFUND_WORKFLOW_CONTEXT_TOKEN,
                REFUND_CLAIM_IDS_CONTEXT_KEY: claim_ids,
            }
        )
        return super(PayrollPayslip, refund_self).refund_sheet()

    def write(self, values):  # noqa: C901
        if "date_from" in values and "l10n_id_bpjs_ket_reporting_month" not in values:
            date_from = fields.Date.to_date(values["date_from"])
            values = {
                **values,
                "l10n_id_bpjs_ket_reporting_month": date_from.replace(day=1)
                if date_from
                else False,
            }
        if values.get("l10n_id_bpjs_ket_reporting_month"):
            reporting_month = fields.Date.to_date(
                values["l10n_id_bpjs_ket_reporting_month"]
            )
            if reporting_month.day != 1:
                raise ValidationError(
                    self.env._("Select the first day of the BPJS reporting month.")
                )
            values = {**values, "l10n_id_bpjs_ket_reporting_month": reporting_month}
        self.check_access("write")
        result_payslips = self.filtered(
            lambda payslip: payslip._l10n_id_bpjs_ket_has_contribution_results()
        )
        refund_payslips = result_payslips.filtered("credit_note")
        regular_payslips = result_payslips - refund_payslips
        if {"credit_note", "l10n_id_bpjs_ket_refund_original_id"}.intersection(
            values
        ) and result_payslips:
            raise UserError(
                self.env._(
                    "BPJS refund context is managed by the payslip refund workflow."
                )
            )
        protected_fields = {
            "employee_id",
            "company_id",
            "date_from",
            "date_to",
            "contract_id",
            "struct_id",
        }
        if protected_fields.intersection(values) and any(
            payslip.state in ("done", "cancel") or payslip.credit_note
            for payslip in result_payslips
        ):
            raise UserError(
                self.env._(
                    "BPJS employee, employer, period, structure, and refund context "
                    "cannot be changed."
                )
            )

        target_state = values.get("state")
        if target_state == "done":
            for refund in refund_payslips.sorted(
                key=lambda slip: (
                    slip.company_id.id,
                    slip.employee_id.id,
                    slip.date_from,
                    slip.id,
                )
            ):
                refund._l10n_id_bpjs_ket_prepare_refund_confirmation()
            for payslip in regular_payslips:
                if payslip.refunded_id and payslip.refunded_id.state == "done":
                    raise UserError(
                        self.env._(
                            "A fully refunded BPJS contribution cannot be reactivated."
                        )
                    )
        elif target_state in ("draft", "cancel"):
            for refund in refund_payslips.filtered(lambda slip: slip.state == "done"):
                refund._l10n_id_bpjs_ket_restore_original_after_refund_undo()

        payslips = regular_payslips
        if payslips and target_state in ("draft", "done"):
            # Snapshot rows are private workflow state; limit this check to the selected
            # payslips.
            finalized_snapshots = (
                self.env["l10n.id.bpjs.ket.calculation.snapshot"]
                .sudo()
                .search(
                    [
                        ("payslip_id", "in", payslips.ids),
                        ("state", "=", "finalized"),
                    ]
                )
            )
            if target_state == "draft" and finalized_snapshots:
                raise UserError(
                    self.env._(
                        "A finalized BPJS Ketenagakerjaan payslip cannot be reopened "
                        "for recalculation."
                    )
                )
            if target_state == "done" and any(
                payslip.state != "done" and payslip in finalized_snapshots.payslip_id
                for payslip in payslips
            ):
                raise UserError(
                    self.env._(
                        "A canceled BPJS Ketenagakerjaan payslip with a finalized "
                        "snapshot cannot be reactivated."
                    )
                )
        if target_state == "done":
            for payslip in payslips.sorted(
                key=lambda slip: (
                    slip.company_id.id,
                    slip.employee_id.id,
                    slip.date_from,
                    slip.id,
                )
            ):
                if payslip.credit_note:
                    raise UserError(
                        self.env._(
                            "BPJS Ketenagakerjaan standard contributions require a "
                            "regular payslip."
                        )
                    )
                if payslip.state != "done":
                    payslip.compute_sheet()
                payslip._l10n_id_bpjs_ket_claim_active_contribution()

        result = super().write(values)
        if target_state == "done":
            for payslip in payslips.filtered(lambda slip: slip.state == "done"):
                payslip._l10n_id_bpjs_ket_finalize_calculation_snapshot()
        if target_state and target_state != "done":
            for payslip in payslips:
                payslip._l10n_id_bpjs_ket_release_active_contribution()
        return result
