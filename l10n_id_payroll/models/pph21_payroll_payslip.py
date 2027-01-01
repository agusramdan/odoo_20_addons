from odoo import Command, api, fields, models
from odoo.exceptions import UserError

from .l10n_id_payroll_pph26_calculation_snapshot import (
    _PPH26_SNAPSHOT_CREATE_TOKEN,
)
from .npwp import normalize_npwp
from .pph21_calculation_snapshot import _PPH21_SNAPSHOT_CREATE_TOKEN

_PPH21_PAYSLIP_REFERENCE_TOKEN = object()


_PTKP_TER_CATEGORIES = {
    "TK/0": "a",
    "TK/1": "a",
    "K/0": "a",
    "TK/2": "b",
    "TK/3": "b",
    "K/1": "b",
    "K/2": "b",
    "K/3": "c",
}
_PTKP_STATUTORY_CODES = {
    "TK/0": "tk_0",
    "TK/1": "tk_1",
    "TK/2": "tk_2",
    "TK/3": "tk_3",
    "K/0": "k_0",
    "K/1": "k_1",
    "K/2": "k_2",
    "K/3": "k_3",
}


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_pph21_currency_id = fields.Many2one(
        "res.currency",
        related="company_id.currency_id",
    )
    l10n_id_pph21_payment_date = fields.Date(
        string="PPh 21 Payment or Due Date",
        copy=True,
        help="The date the payroll income is paid or becomes due. It determines the "
        "PPh 21 tax period.",
    )
    l10n_id_pph21_tax_period = fields.Date(
        string="PPh 21 Tax Period",
        compute="_compute_l10n_id_pph21_tax_period",
        store=True,
        index=True,
    )
    l10n_id_pph21_tax_year = fields.Integer(
        string="PPh 21 Tax Year",
        compute="_compute_l10n_id_pph21_tax_period",
        store=True,
        index=True,
    )
    l10n_id_pph21_taxable_gross = fields.Monetary(
        string="PPh 21 Taxable Gross",
        currency_field="l10n_id_pph21_currency_id",
        compute="_compute_l10n_id_pph21_taxable_gross",
    )
    l10n_id_pph21_snapshot_ids = fields.One2many(
        "l10n.id.payroll.pph21.calculation.snapshot",
        "payslip_id",
        string="PPh 21 Calculation History",
        copy=False,
    )
    l10n_id_pph26_snapshot_ids = fields.One2many(
        "l10n.id.payroll.pph26.calculation.snapshot",
        "payslip_id",
        string="PPh 26 Calculation History",
        groups="l10n_id_payroll.group_pph21_user",
        copy=False,
    )
    l10n_id_pph21_reversal_snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot",
        string="Reversed PPh 21 Snapshot",
        readonly=True,
        copy=False,
        ondelete="restrict",
    )
    l10n_id_pph21_recalculation_of_snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot",
        string="Recalculated From PPh 21 Snapshot",
        readonly=True,
        copy=False,
        ondelete="restrict",
    )
    l10n_id_pph21_recalculation_reason = fields.Char(
        string="PPh 21 Recalculation Reason",
        copy=False,
    )
    l10n_id_pph21_can_create_replacement = fields.Boolean(
        compute="_compute_l10n_id_pph21_can_create_replacement",
    )

    @api.depends(
        "l10n_id_pph21_payment_date",
        "l10n_id_pph21_reversal_snapshot_id.tax_period",
        "l10n_id_pph21_reversal_snapshot_id.tax_year",
    )
    def _compute_l10n_id_pph21_tax_period(self):
        for payslip in self:
            reversal_snapshot = payslip.l10n_id_pph21_reversal_snapshot_id
            if reversal_snapshot:
                payslip.l10n_id_pph21_tax_period = reversal_snapshot.tax_period
                payslip.l10n_id_pph21_tax_year = reversal_snapshot.tax_year
                continue
            payment_date = fields.Date.to_date(payslip.l10n_id_pph21_payment_date)
            payslip.l10n_id_pph21_tax_period = (
                payment_date.replace(day=1) if payment_date else False
            )
            payslip.l10n_id_pph21_tax_year = payment_date.year if payment_date else 0

    @api.depends("line_ids.total", "line_ids.l10n_id_pph21_classification")
    def _compute_l10n_id_pph21_taxable_gross(self):
        for payslip in self:
            taxable_lines = payslip.line_ids.filtered(
                lambda line: (
                    line.l10n_id_pph21_classification == "taxable_income"
                    and not line.l10n_id_pph21_result_kind
                )
            )
            payslip.l10n_id_pph21_taxable_gross = sum(taxable_lines.mapped("total"))

    @api.depends(
        "state",
        "credit_note",
        "refunded_id.state",
        "l10n_id_pph21_snapshot_ids",
    )
    def _compute_l10n_id_pph21_can_create_replacement(self):
        for payslip in self:
            snapshot = payslip.l10n_id_pph21_snapshot_ids[:1]
            source_is_inactive = payslip.state == "cancel" or (
                payslip.state == "done" and payslip.refunded_id.state == "done"
            )
            payslip.l10n_id_pph21_can_create_replacement = bool(
                snapshot
                and not payslip.credit_note
                and source_is_inactive
                and not payslip._l10n_id_pph21_has_active_replacement(snapshot)
            )

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            payment_date = values.get("l10n_id_pph21_payment_date")
            if payment_date:
                values["l10n_id_pph21_payment_date"] = fields.Date.to_date(payment_date)
        if (
            any(
                values.get("l10n_id_pph21_reversal_snapshot_id")
                or values.get("l10n_id_pph21_recalculation_of_snapshot_id")
                for values in vals_list
            )
            and self.env.context.get("l10n_id_pph21_payslip_reference_token")
            is not _PPH21_PAYSLIP_REFERENCE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "PPh 21 refund and replacement references are set by payroll "
                    "actions."
                )
            )
        return vals_list

    def write(self, values):
        tax_context_fields = {
            "date_from",
            "date_to",
            "l10n_id_pph21_payment_date",
            "l10n_id_pph21_payment_method",
        }
        reference_fields = {
            "l10n_id_pph21_reversal_snapshot_id",
            "l10n_id_pph21_recalculation_of_snapshot_id",
        }
        if (
            reference_fields.intersection(values)
            and self.env.context.get("l10n_id_pph21_payslip_reference_token")
            is not _PPH21_PAYSLIP_REFERENCE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "PPh 21 refund and replacement references are set by payroll "
                    "actions."
                )
            )
        if "l10n_id_pph21_recalculation_reason" in values and self.filtered(
            lambda payslip: (
                payslip.state != "draft"
                or not payslip.l10n_id_pph21_recalculation_of_snapshot_id
            )
        ):
            raise UserError(
                self.env._(
                    "A recalculation reason can only be set on a draft PPh 21 "
                    "replacement."
                )
            )
        if tax_context_fields.intersection(values) and self.filtered(
            lambda payslip: (
                payslip.l10n_id_pph21_snapshot_ids
                or payslip.l10n_id_pph21_reversal_snapshot_id
            )
        ):
            raise UserError(
                self.env._(
                    "A confirmed PPh 21 calculation or refund cannot change its "
                    "payment method or period."
                )
            )
        return super().write(values)

    def refund_sheet(self):
        result = super().refund_sheet()
        for payslip in self:
            snapshot = payslip.l10n_id_pph21_snapshot_ids[:1]
            refund = payslip.refunded_id
            if snapshot and refund:
                refund.with_context(
                    l10n_id_pph21_payslip_reference_token=_PPH21_PAYSLIP_REFERENCE_TOKEN,
                ).write({"l10n_id_pph21_reversal_snapshot_id": snapshot.id})
        return result

    def _l10n_id_pph21_has_active_replacement(self, snapshot, exclude_replacement=None):
        self.ensure_one()
        domain = [
            ("l10n_id_pph21_recalculation_of_snapshot_id", "=", snapshot.id),
            ("state", "!=", "cancel"),
        ]
        if exclude_replacement:
            domain.append(("id", "!=", exclude_replacement.id))
        replacements = self.env["payroll.payslip"].search(domain)
        return any(
            not replacement.refunded_id or replacement.refunded_id.state != "done"
            for replacement in replacements
        )

    def action_l10n_id_pph21_create_replacement(self):
        self.ensure_one()
        self.check_access("read")
        snapshot = self.l10n_id_pph21_snapshot_ids[:1]
        if self.state not in ("done", "cancel") or self.credit_note or not snapshot:
            raise UserError(
                self.env._(
                    "Create a PPh 21 replacement from a confirmed or canceled original "
                    "payslip with a calculation snapshot."
                )
            )
        if self.state == "done" and self.refunded_id.state != "done":
            raise UserError(
                self.env._(
                    "A confirmed PPh 21 payslip must be fully refunded before creating "
                    "a replacement."
                )
            )
        snapshot.check_access("read")
        if self._l10n_id_pph21_has_active_replacement(snapshot):
            raise UserError(
                self.env._(
                    "Cancel or fully refund the existing PPh 21 replacement before "
                    "creating another."
                )
            )
        replacement = self.with_context(
            l10n_id_pph21_payslip_reference_token=_PPH21_PAYSLIP_REFERENCE_TOKEN,
        ).copy(
            {
                "state": "draft",
                "credit_note": False,
                "refunded_id": False,
                "line_ids": [Command.clear()],
                "l10n_id_pph21_recalculation_of_snapshot_id": snapshot.id,
                "l10n_id_pph21_recalculation_reason": False,
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("PPh 21 Replacement"),
            "res_model": "payroll.payslip",
            "res_id": replacement.id,
            "view_mode": "form",
            "target": "current",
        }

    def get_lines_dict(self):
        lines_dict = super().get_lines_dict()
        rule_ids = {line["salary_rule_id"] for line in lines_dict.values()}
        rules_by_id = {
            rule.id: rule
            for rule in self.env["payroll.salary.rule"].browse(list(rule_ids))
        }
        for line in lines_dict.values():
            rule = rules_by_id.get(line["salary_rule_id"])
            if rule:
                line["l10n_id_pph21_classification"] = rule.l10n_id_pph21_classification
                line["l10n_id_pph21_result_kind"] = rule.l10n_id_pph21_result_kind
                line["l10n_id_pph26_result_kind"] = rule.l10n_id_pph26_result_kind
        return lines_dict

    def get_payroll_dict(self, contracts):
        payroll_dict = super().get_payroll_dict(contracts)
        result_rules = self._get_salary_rules().filtered(
            lambda rule: rule.l10n_id_pph21_result_kind
            or rule.l10n_id_pph26_result_kind
        )
        if result_rules:
            target_contract = (
                self.contract_id if self.contract_id in contracts else contracts[:1]
            )
            payroll_dict.update(
                {
                    "l10n_id_pph21_withholding_contract_id": target_contract.id,
                    "l10n_id_pph21_signed_by_contract": {target_contract.id: 0}
                    if target_contract
                    else {},
                }
            )
        return payroll_dict

    def _compute_payslip_line(self, rule, localdict, lines_dict):
        if (
            rule.l10n_id_pph21_result_kind == "withholding"
            or rule.l10n_id_pph26_result_kind == "withholding"
        ):
            payslip = localdict["payslip"]
            target_contract_id = localdict[
                "payroll"
            ].l10n_id_pph21_withholding_contract_id
            if localdict["contract"].id == target_contract_id:
                values = payslip._l10n_id_pph21_withholding_values(lines_dict)
                localdict["payroll"].dict["l10n_id_pph21_signed_by_contract"] = {
                    target_contract_id: -values["withholding_amount"],
                }
        return super()._compute_payslip_line(rule, localdict, lines_dict)

    def _l10n_id_pph21_result_rules(self):
        self.ensure_one()
        return self._get_salary_rules().filtered(
            lambda rule: rule.l10n_id_pph21_result_kind
            or rule.l10n_id_pph26_result_kind
        )

    def _l10n_id_pph21_source_line_values(self, lines_dict):
        self.ensure_one()
        line_values = [
            values
            for values in lines_dict.values()
            if values.get("employee_id") == self.employee_id.id
        ]
        rules = self.env["payroll.salary.rule"].browse(
            list({values["salary_rule_id"] for values in line_values})
        )
        rules_by_id = {rule.id: rule for rule in rules}
        result = []
        taxable_gross = 0
        for values in line_values:
            rule = rules_by_id[values["salary_rule_id"]]
            if rule.l10n_id_pph21_result_kind or rule.l10n_id_pph26_result_kind:
                continue
            classification = rule.l10n_id_pph21_classification
            amount = values["total"]
            result.append(
                {
                    "salary_rule_id": rule.id,
                    "contract_id": values.get("contract_id"),
                    "rule_code": rule.code,
                    "rule_name": rule.name,
                    "classification": classification,
                    "amount": amount,
                    "sequence": rule.sequence,
                }
            )
            if classification == "taxable_income":
                taxable_gross += amount
        return result, self.company_id.currency_id.round(taxable_gross)

    def _l10n_id_pph21_withholding_values(self, lines_dict):
        self._l10n_id_pph21_check_former_employee()
        return self._l10n_id_pph21_route_withholding(lines_dict)

    def _l10n_id_pph21_route_withholding(self, lines_dict):
        self.ensure_one()
        payment_method = self.l10n_id_pph21_payment_method
        if not payment_method:
            raise UserError(
                self.env._(
                    "Set the payment method before calculating withholding."
                )
            )
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            raise UserError(
                self.env._(
                    "Set the payment or due date before calculating withholding."
                )
            )
        profile_model = self.env["l10n.id.payroll.pph21.employee.profile"]
        profiles = profile_model.search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("tax_year", "=", payment_date.year),
            ],
            limit=2,
        )
        if len(profiles) != 1:
            raise UserError(
                self.env._(
                    "Create one employee tax profile for this employee and "
                    "payment year before calculating withholding."
                )
            )
        if profiles.residency_scope == "non_resident":
            profile = profile_model._get_for_pph26_employee(
                self.employee_id,
                payment_date,
            )
            classification, employer_mapping = (
                self._l10n_id_pph26_recipient_classification(profile, payment_date)
            )
            return self._l10n_id_pph26_withholding_values(
                lines_dict,
                profile,
                classification,
                employer_mapping,
            )
        if payment_method != "monthly":
            raise UserError(
                self.env._(
                    "PPh 21 v1 supports monthly payment contexts here; use the "
                    "daily or weekly employee route for non-monthly payments."
                )
            )
        profile = profile_model._get_for_employee(
            self.employee_id,
            payment_date.year,
        )
        classifications = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ].search(
            [
                ("partner_id", "=", self.employee_id.work_contact_id.id),
                ("company_id", "=", self.company_id.id),
                ("tax_year", "=", payment_date.year),
            ]
        )
        if classifications:
            employer_mapping = self.env[
                "l10n.id.payroll.pph21.employer.mapping"
            ]._resolve_for_period(
                self.company_id,
                payment_date,
                payment_date,
            )
            classification = classifications.filtered(
                lambda item: item.employer_id == employer_mapping.employer_id
            )
            if (
                classification
                and classification.residency_scope
                and classification.residency_scope != profile.residency_scope
            ):
                raise UserError(
                    self.env._(
                        "The PPh recipient classification conflicts with the employee "
                        "tax profile. Review the employee's tax residency before "
                        "calculating withholding."
                    )
                )
            if not classification and classifications.filtered(
                lambda item: (
                    item.recipient_category == "commissioner_supervisor"
                    or item.payment_pattern == "irregular"
                )
            ):
                raise UserError(
                    self.env._(
                        "The commissioner classification does not match the active "
                        "PPh 21 employer for this payment."
                    )
                )
            if classification and (
                classification.recipient_category == "commissioner_supervisor"
                or classification.payment_pattern == "irregular"
            ):
                classification.ensure_one()
                if classification.route_state != "commissioner_monthly_ter":
                    raise UserError(classification.block_reason)
                if not (self.l10n_id_pph21_payment_method_source or "").strip():
                    raise UserError(
                        self.env._(
                            "Record the source supporting the monthly PPh 21 method "
                            "before calculating irregular commissioner withholding."
                        )
                    )
                values = self._l10n_id_pph21_calculate_monthly_ter_values(
                    lines_dict,
                    profile,
                    check_permanent_final_period=False,
                )
                values.update(
                    {
                        "recipient_category": classification.recipient_category,
                        "residency_scope": classification.residency_scope,
                        "residency_source": classification.residency_source,
                        "recipient_category_source": (
                            classification.recipient_category_source
                        ),
                        "payment_pattern": classification.payment_pattern,
                        "payment_pattern_source": (
                            classification.payment_pattern_source
                        ),
                    }
                )
                return values
        if profile.employee_category == "permanent":
            return self._l10n_id_pph21_permanent_monthly_ter_values(lines_dict, profile)
        if profile.employee_category == "non_permanent":
            return self._l10n_id_pph21_nonpermanent_monthly_ter_values(
                lines_dict, profile
            )
        raise UserError(
            self.env._("Review the employee category before calculating PPh 21.")
        )

    def _l10n_id_pph26_recipient_classification(self, profile, payment_date):
        self.ensure_one()
        employer_mapping = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ]._resolve_for_period(
            self.company_id,
            payment_date,
            payment_date,
        )
        classification_model = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ]
        classification_domain = [
            ("partner_id", "=", self.employee_id.work_contact_id.id),
            ("company_id", "=", self.company_id.id),
            ("tax_year", "=", payment_date.year),
        ]
        classifications = classification_model.search(
            classification_domain
            + [("employer_id", "=", employer_mapping.employer_id.id)],
            limit=2,
        )
        if not classifications:
            other_employer_classification = classification_model.search(
                classification_domain,
                limit=1,
            )
            if other_employer_classification:
                raise UserError(
                    self.env._(
                        "The PPh recipient classification does not match the active "
                        "employer for this payment."
                    )
                )
            raise UserError(
                self.env._(
                    "Record a PPh recipient classification for the employee's work "
                    "contact, active employer, and payment year before calculating "
                    "PPh 26."
                )
            )
        if len(classifications) > 1:
            raise UserError(
                self.env._(
                    "More than one PPh recipient classification matches the active "
                    "employer and payment year."
                )
            )

        classification = classifications
        route_state = classification._get_route_state()
        expected_category = {
            "permanent": "permanent_employee",
            "non_permanent": "non_permanent_employee",
        }.get(profile.employee_category)
        is_commissioner = (
            classification.recipient_category == "commissioner_supervisor"
        )
        if is_commissioner:
            if self.l10n_id_pph21_payment_method != "monthly":
                raise UserError(
                    self.env._(
                        "Irregular commissioner or supervisor PPh 26 uses a monthly "
                        "payslip payment method."
                    )
                )
            expected_category = "commissioner_supervisor"
            expected_pattern = "irregular"
            expected_route = "pph26_commissioner"
        else:
            expected_pattern = self.l10n_id_pph21_payment_method
            expected_route = (
                "pph26_monthly"
                if expected_pattern == "monthly"
                else "pph26_nonmonthly_employee"
            )
        if (
            classification.residency_scope != profile.residency_scope
            or classification.recipient_category != expected_category
            or classification.payment_pattern != expected_pattern
            or route_state != expected_route
        ):
            raise UserError(
                self.env._(
                    "The PPh recipient classification conflicts with the employee "
                    "tax profile. Review the employee's residency and category "
                    "before calculating PPh 26."
                )
            )
        if not all(
            (
                (classification.residency_source or "").strip(),
                (classification.recipient_category_source or "").strip(),
                (classification.payment_pattern_source or "").strip(),
            )
        ):
            raise UserError(
                self.env._(
                    "Record tax residency, recipient category, payment pattern, and "
                    "evidence sources on the PPh recipient classification before "
                    "calculating withholding."
                )
            )
        return classification, employer_mapping

    def _l10n_id_pph26_withholding_values(
        self, lines_dict, profile, classification, employer_mapping
    ):
        self.ensure_one()
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        payment_method_source = (
            self.l10n_id_pph21_payment_method_source or ""
        ).strip()
        if not payment_method_source:
            raise UserError(
                self.env._(
                    "Record the source for the monthly payment method before "
                    "calculating PPh 26."
                )
            )
        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(
                self.env._("PPh 26 v1 requires the paying company currency to be IDR.")
            )
        source_lines, _ = self._l10n_id_pph21_source_line_values(lines_dict)
        taxable_gross = 0
        for source_line in source_lines:
            amount = source_line["amount"]
            if amount > 0 and source_line["classification"] != "taxable_income":
                raise UserError(
                    self.env._(
                        "PPh 26 v1 requires every positive payroll line to be "
                        "classified as taxable gross. Review salary rule "
                        "'%(rule)s'.",
                        rule=source_line["rule_name"],
                    )
                )
            if amount < 0 and source_line["classification"] == "taxable_income":
                raise UserError(
                    self.env._(
                        "PPh 26 v1 does not support negative gross income line "
                        "'%(rule)s'.",
                        rule=source_line["rule_name"],
                    )
                )
            if amount > 0:
                taxable_gross += amount
        currency = self.company_id.currency_id
        taxable_gross = currency.round(taxable_gross)
        treatment = profile.pph26_treatment
        rate_percent = (
            20.0
            if treatment == "domestic_law"
            else profile.pph26_treaty_rate_percent
        )
        amount_before_multiplier = currency.round(taxable_gross * rate_percent / 100)
        return {
            "profile": profile,
            "employee_category": profile.employee_category,
            "payment_method": self.l10n_id_pph21_payment_method,
            "payment_date": payment_date,
            "tax_period": payment_date.replace(day=1),
            "tax_year": payment_date.year,
            "tax_subject_start_date": profile.tax_subject_start_date,
            "tax_subject_end_date": profile.tax_subject_end_date,
            "employer_mapping": employer_mapping,
            "calculation_method": "pph26",
            "recipient_category": classification.recipient_category,
            "pph26_treatment": treatment,
            "pph26_rate_percent": rate_percent,
            "pph26_residency_country_id": profile.residency_country_id.id,
            "pph26_treaty_article": profile.pph26_treaty_article,
            "pph26_treaty_document_type": profile.pph26_treaty_document_type,
            "pph26_treaty_document_reference": profile.pph26_treaty_document_reference,
            "pph26_treaty_valid_from": profile.pph26_treaty_valid_from,
            "pph26_treaty_valid_to": profile.pph26_treaty_valid_to,
            "pph26_treaty_eligibility_reviewed": (
                profile.pph26_treaty_eligibility_reviewed
            ),
            "residency_scope": classification.residency_scope,
            "residency_source": profile.residency_source,
            "recipient_category_source": profile.recipient_category_source,
            "recipient_classification_residency_source": (
                classification.residency_source
            ),
            "recipient_classification_category_source": (
                classification.recipient_category_source
            ),
            "recipient_classification_payment_pattern": (
                classification.payment_pattern
            ),
            "recipient_classification_payment_pattern_source": (
                classification.payment_pattern_source
            ),
            "taxable_gross": taxable_gross,
            "taxable_base": taxable_gross,
            "withholding_multiplier": 1.0,
            "tax_amount_before_multiplier": amount_before_multiplier,
            "withholding_amount": amount_before_multiplier,
            "result_amount": -amount_before_multiplier,
            "source_lines": source_lines,
        }

    def _l10n_id_pph21_permanent_monthly_ter_values(self, lines_dict, profile):
        self.ensure_one()
        if profile.employee_category != "permanent":
            raise UserError(
                self.env._(
                    "Permanent monthly TER requires a permanent employee profile."
                )
            )
        return self._l10n_id_pph21_calculate_monthly_ter_values(
            lines_dict,
            profile,
            check_permanent_final_period=True,
        )

    def _l10n_id_pph21_nonpermanent_monthly_ter_values(self, lines_dict, profile):
        self.ensure_one()
        if profile.employee_category != "non_permanent":
            raise UserError(
                self.env._(
                    "Non-permanent monthly TER requires a non-permanent employee "
                    "profile."
                )
            )
        return self._l10n_id_pph21_calculate_monthly_ter_values(
            lines_dict,
            profile,
            check_permanent_final_period=False,
        )

    def _l10n_id_pph21_calculate_monthly_ter_values(
        self, lines_dict, profile, check_permanent_final_period
    ):
        self.ensure_one()
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            raise UserError(
                self.env._(
                    "Set the payment or due date before calculating withholding."
                )
            )
        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(
                self.env._("PPh 21 v1 requires the paying company currency to be IDR.")
            )

        tax_period = payment_date.replace(day=1)
        tax_year = payment_date.year
        employer_mapping = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ]._resolve_for_period(
            self.company_id,
            payment_date,
            payment_date,
        )
        if check_permanent_final_period and self._l10n_id_pph21_is_final_period(
            payment_date,
            employer_mapping.employer_id,
        ):
            return self._l10n_id_pph21_final_period_values(
                lines_dict,
                profile,
                payment_date,
                employer_mapping,
            )

        category = _PTKP_TER_CATEGORIES.get(profile.ptkp_code)
        statutory_code = _PTKP_STATUTORY_CODES.get(profile.ptkp_code)
        if not category or not statutory_code:
            raise UserError(
                self.env._(
                    "The reviewed PTKP code '%(code)s' is not supported for monthly "
                    "PPh 21 TER.",
                    code=profile.ptkp_code,
                )
            )
        version = self.env["l10n.id.payroll.pph21.statutory.year"]._get_active_version(
            tax_year
        )
        source_lines, taxable_gross = self._l10n_id_pph21_source_line_values(lines_dict)
        currency = self.company_id.currency_id
        if currency.compare_amounts(taxable_gross, 0) < 0:
            raise UserError(
                self.env._("PPh 21 taxable monthly gross cannot be negative.")
            )
        rate_percent = version._get_ter_rate("monthly", category, taxable_gross)
        ptkp_amount = version._get_ptkp_amount(statutory_code)
        amount_before_multiplier = currency.round(taxable_gross * rate_percent / 100)
        withholding_amount = currency.round(
            amount_before_multiplier * profile.withholding_multiplier
        )
        return {
            "profile": profile,
            "employee_category": profile.employee_category,
            "payment_method": self.l10n_id_pph21_payment_method,
            "version": version,
            "employer_mapping": employer_mapping,
            "tax_period": tax_period,
            "tax_year": tax_year,
            "payment_date": payment_date,
            "tax_subject_start_date": profile.tax_subject_start_date,
            "tax_subject_end_date": profile.tax_subject_end_date,
            "ptkp_code": profile.ptkp_code,
            "ptkp_amount": ptkp_amount,
            "tax_id_state": profile.tax_id_state,
            "tax_id_type": profile.tax_id_type,
            "tax_id_number": profile.tax_id_number,
            "withholding_multiplier": profile.withholding_multiplier,
            "ter_category": category,
            "ter_rate_percent": rate_percent,
            "taxable_gross": taxable_gross,
            "tax_amount_before_multiplier": amount_before_multiplier,
            "withholding_amount": withholding_amount,
            "result_amount": -withholding_amount,
            "source_lines": source_lines,
        }

    def _l10n_id_pph21_is_final_period(self, payment_date, employer):
        self.ensure_one()
        if payment_date.month == 12:
            return True

        versions = self.employee_id.version_ids
        ended_versions = versions.filtered(
            lambda version: (
                version.contract_date_end
                and version.contract_date_end.year == payment_date.year
                and version.contract_date_end <= payment_date
            )
        )
        if not ended_versions:
            return False

        mapping_model = self.env["l10n.id.payroll.pph21.employer.mapping"]
        for ended_version in ended_versions:
            end_date = fields.Date.to_date(ended_version.contract_date_end)
            ended_mapping = self._l10n_id_pph21_mapping_for_contract_date(
                mapping_model,
                ended_version,
                end_date,
            )
            if not ended_mapping or ended_mapping.employer_id != employer:
                continue

            successor_versions = versions.filtered(
                lambda version, ended_version=ended_version, end_date=end_date: (
                    version.id != ended_version.id
                    and version.contract_date_start
                    and end_date < version.contract_date_start <= payment_date
                )
            )
            has_same_employer_successor = False
            for successor in successor_versions:
                successor_mapping = self._l10n_id_pph21_mapping_for_contract_date(
                    mapping_model,
                    successor,
                    fields.Date.to_date(successor.contract_date_start),
                )
                if successor_mapping and successor_mapping.employer_id == employer:
                    has_same_employer_successor = True
                    break
            if not has_same_employer_successor:
                return True
        return False

    def _l10n_id_pph21_mapping_for_contract_date(
        self, mapping_model, contract, effective_date
    ):
        mappings = mapping_model.search(
            [
                ("company_id", "=", contract.company_id.id),
                ("date_start", "<=", effective_date),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", effective_date),
            ],
            limit=2,
        )
        if len(mappings) > 1:
            raise UserError(
                self.env._(
                    "More than one PPh 21 employer mapping applies to an employee's "
                    "contract period."
                )
            )
        return mappings

    def _l10n_id_pph21_final_period_values(
        self, lines_dict, profile, payment_date, employer_mapping
    ):
        self.ensure_one()
        tax_period = payment_date.replace(day=1)
        tax_year = payment_date.year
        currency = self.company_id.currency_id
        version = self.env["l10n.id.payroll.pph21.statutory.year"]._get_active_version(
            tax_year
        )
        source_lines, taxable_gross = self._l10n_id_pph21_source_line_values(lines_dict)
        if currency.compare_amounts(taxable_gross, 0) < 0:
            raise UserError(
                self.env._(
                    "PPh 21 taxable income for the final period cannot be negative."
                )
            )

        statutory_code = _PTKP_STATUTORY_CODES.get(profile.ptkp_code)
        ter_category = _PTKP_TER_CATEGORIES.get(profile.ptkp_code)
        if not statutory_code or not ter_category:
            raise UserError(
                self.env._(
                    "The reviewed PTKP code '%(code)s' is not supported for the PPh "
                    "21 final reconciliation.",
                    code=profile.ptkp_code,
                )
            )
        ptkp_amount = version._get_ptkp_amount(statutory_code)

        history = self.env["l10n.id.payroll.pph21.calculation.snapshot"].search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("employer_id", "=", employer_mapping.employer_id.id),
                ("tax_year", "=", tax_year),
                ("tax_period", "<=", tax_period),
            ]
        )
        history = history.filtered(
            lambda snapshot: (
                snapshot.payslip_id.state == "done"
                and snapshot.payslip_id.refunded_id.state != "done"
            )
        )
        superseding_snapshots = self.env[
            "l10n.id.payroll.pph21.calculation.snapshot"
        ].search([("recalculation_of_snapshot_id", "in", history.ids)])
        superseded_snapshots = superseding_snapshots.mapped(
            "recalculation_of_snapshot_id"
        )
        if self.l10n_id_pph21_recalculation_of_snapshot_id in history:
            superseded_snapshots |= self.l10n_id_pph21_recalculation_of_snapshot_id
        history -= superseded_snapshots
        if history.filtered(
            lambda snapshot: snapshot.calculation_method == "final_reconciliation"
        ):
            raise UserError(
                self.env._(
                    "A final PPh 21 reconciliation is already confirmed for this "
                    "employee, employer, and tax year."
                )
            )

        certificates = profile.prior_employer_certificate_ids
        if certificates.filtered(lambda certificate: certificate.tax_year != tax_year):
            raise UserError(
                self.env._(
                    "A prior-employer certificate tax year must match the final PPh 21 "
                    "tax year."
                )
            )
        employer_npwp = normalize_npwp(employer_mapping.employer_id.npwp)
        if certificates.filtered(
            lambda certificate: normalize_npwp(certificate.prior_employer_npwp)
            == employer_npwp
        ):
            raise UserError(
                self.env._(
                    "A prior-employer certificate NPWP must differ from the current "
                    "PPh 21 employer NPWP."
                )
            )
        if certificates.filtered(
            lambda certificate: certificate.combine_choice == "pending"
        ):
            raise UserError(
                self.env._(
                    "Record the employee's include or exclude choice for each "
                    "prior-employer certificate."
                )
            )
        included_certificates = certificates.filtered(
            lambda certificate: certificate.combine_choice == "include"
        )
        if included_certificates.filtered("special_facility_manual_review"):
            raise UserError(
                self.env._(
                    "A prior-employer certificate marked for special-facility manual "
                    "review "
                    "cannot be included automatically."
                )
            )
        prior_employer_net_income_amount = currency.round(
            sum(included_certificates.mapped("net_income_amount"))
        )
        prior_employer_withholding_amount = currency.round(
            sum(included_certificates.mapped("pph21_withheld_amount"))
        )

        historical_lines = history.mapped("source_line_ids")
        historical_taxable_gross = sum(
            historical_lines.filtered(
                lambda line: line.classification == "taxable_income"
            ).mapped("amount")
        )
        historical_deductions = sum(
            historical_lines.filtered(
                lambda line: line.classification == "permitted_deduction"
            ).mapped("amount")
        )
        current_deductions = sum(
            line["amount"]
            for line in source_lines
            if line["classification"] == "permitted_deduction"
        )
        annual_taxable_gross = currency.round(
            historical_taxable_gross + taxable_gross + prior_employer_net_income_amount
        )
        annual_permitted_deduction = currency.round(
            historical_deductions + current_deductions
        )
        annual_net_income = max(
            currency.round(annual_taxable_gross + annual_permitted_deduction), 0
        )

        tax_subject_start_date = fields.Date.to_date(profile.tax_subject_start_date)
        tax_subject_end_date = fields.Date.to_date(profile.tax_subject_end_date)
        tax_subject_months = (
            (tax_subject_end_date.year - tax_subject_start_date.year) * 12
            + tax_subject_end_date.month
            - tax_subject_start_date.month
            + 1
        )
        annualization_factor = 12 / tax_subject_months
        annualized_net_income = currency.round(annual_net_income * annualization_factor)
        taxable_amount = max(currency.round(annualized_net_income - ptkp_amount), 0)
        article17_values = version._l10n_id_pph21_calculate_article17(taxable_amount)
        tax_amount_before_multiplier = currency.round(
            article17_values["tax_due"] * tax_subject_months / 12
        )
        prior_withholding_amount = currency.round(
            sum(history.mapped("withholding_amount"))
            + prior_employer_withholding_amount
        )
        final_tax_due = currency.round(
            tax_amount_before_multiplier * profile.withholding_multiplier
        )
        withholding_amount = currency.round(final_tax_due - prior_withholding_amount)

        return {
            "profile": profile,
            "employee_category": profile.employee_category,
            "payment_method": self.l10n_id_pph21_payment_method,
            "version": version,
            "employer_mapping": employer_mapping,
            "tax_period": tax_period,
            "tax_year": tax_year,
            "payment_date": payment_date,
            "tax_subject_start_date": tax_subject_start_date,
            "tax_subject_end_date": tax_subject_end_date,
            "tax_subject_months": tax_subject_months,
            "annualization_factor": annualization_factor,
            "annualized_net_income": annualized_net_income,
            "annual_taxable_gross": annual_taxable_gross,
            "annual_permitted_deduction": annual_permitted_deduction,
            "annual_net_income": annual_net_income,
            "prior_withholding_amount": prior_withholding_amount,
            "prior_employer_net_income_amount": prior_employer_net_income_amount,
            "prior_employer_withholding_amount": prior_employer_withholding_amount,
            "prior_employer_certificates": certificates,
            "ptkp_code": profile.ptkp_code,
            "ptkp_amount": ptkp_amount,
            "tax_id_state": profile.tax_id_state,
            "tax_id_type": profile.tax_id_type,
            "tax_id_number": profile.tax_id_number,
            "withholding_multiplier": profile.withholding_multiplier,
            "ter_category": ter_category,
            "ter_rate_percent": 0,
            "calculation_method": "final_reconciliation",
            "taxable_gross": taxable_gross,
            "taxable_base": article17_values["taxable_base"],
            "taxable_amount": taxable_amount,
            "tax_amount_before_multiplier": tax_amount_before_multiplier,
            "withholding_amount": withholding_amount,
            "result_amount": -withholding_amount,
            "source_lines": source_lines,
        }

    def _l10n_id_pph21_validate_setup(self):
        self.ensure_one()
        if (
            self.l10n_id_pph21_recalculation_of_snapshot_id
            and not (self.l10n_id_pph21_recalculation_reason or "").strip()
        ):
            raise UserError(
                self.env._(
                    "Enter a reason before calculating a PPh 21 replacement payslip."
                )
            )
        result_rules = self._l10n_id_pph21_result_rules()
        if not result_rules and not self.env.user.has_group(
            "l10n_id_payroll.group_pph21_user"
        ):
            return False
        profile_exists = self.env[
            "l10n.id.payroll.pph21.employee.profile"
        ].search_count(
            [
                ("employee_id", "=", self.employee_id.id),
                ("tax_year", "=", self.l10n_id_pph21_tax_year),
            ]
        )
        if not result_rules and not profile_exists:
            return False
        if not result_rules:
            raise UserError(
                self.env._(
                    "Add the PPh 21 withholding result rule to this salary structure "
                    "before confirming the payslip."
                )
            )
        if len(result_rules) != 1:
            raise UserError(
                self.env._(
                    "Use exactly one PPh 21 or PPh 26 withholding result rule in "
                    "this salary structure."
                )
            )
        result_rule = result_rules
        if bool(result_rule.l10n_id_pph21_result_kind) == bool(
            result_rule.l10n_id_pph26_result_kind
        ):
            raise UserError(
                self.env._(
                    "A withholding salary rule must select exactly one tax route."
                )
            )
        profile = self.env[
            "l10n.id.payroll.pph21.employee.profile"
        ].search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("tax_year", "=", self.l10n_id_pph21_tax_year),
            ],
            limit=2,
        )
        if len(profile) == 1:
            is_nonresident = profile.residency_scope == "non_resident"
            uses_pph26 = bool(result_rule.l10n_id_pph26_result_kind)
            if is_nonresident != uses_pph26:
                raise UserError(
                    self.env._(
                        "Non-residents require the PPh 26 result rule; domestic "
                        "residents require the PPh 21 result rule."
                    )
                )
        self._l10n_id_pph21_withholding_values({})
        return True

    def _l10n_id_pph21_check_result_classifications(self):
        for payslip in self:
            if (
                not payslip._l10n_id_pph21_result_rules()
                and not payslip.env.user.has_group(
                    "l10n_id_payroll.group_pph21_user"
                )
            ):
                continue
            currency = payslip.company_id.currency_id
            unclassified_lines = payslip.line_ids.filtered(
                lambda line, currency=currency: (
                    not line.l10n_id_pph21_classification
                    and not line.l10n_id_pph21_result_kind
                    and not line.l10n_id_pph26_result_kind
                    and not currency.is_zero(line.total)
                )
            )
            if unclassified_lines:
                line = unclassified_lines[:1]
                raise UserError(
                    self.env._(
                        "Set a PPh 21 classification on salary rule '%(rule)s' before "
                        "calculating this payslip.",
                        rule=line.salary_rule_id.display_name,
                    )
                )

    def compute_sheet(self):
        for payslip in self:
            pph_result_rules = payslip._l10n_id_pph21_result_rules()
            has_pph_context = bool(
                pph_result_rules
                or payslip.l10n_id_pph21_snapshot_ids
                or payslip._l10n_id_pph26_has_snapshot()
                or payslip.l10n_id_pph21_reversal_snapshot_id
                or payslip.l10n_id_pph21_recalculation_of_snapshot_id
                or payslip.l10n_id_pph21_payment_date
                or payslip.l10n_id_pph21_payment_method
                or payslip.env.user.has_group("l10n_id_payroll.group_pph21_user")
            )
            if not has_pph_context:
                continue
            if (
                payslip.l10n_id_pph21_snapshot_ids
                or payslip._l10n_id_pph26_has_snapshot()
            ):
                raise UserError(
                    self.env._(
                        "A confirmed PPh 21 calculation cannot be recomputed; create a "
                        "replacement payslip."
                    )
                )
            if payslip.l10n_id_pph21_reversal_snapshot_id:
                raise UserError(
                    self.env._(
                        "A PPh 21 refund keeps the original calculation and cannot be "
                        "recomputed."
                    )
                )
            if payslip.state in ("done", "cancel"):
                continue
            payslip._l10n_id_pph21_validate_setup()
        result = super().compute_sheet()
        self.filtered(
            lambda payslip: payslip.state not in ("done", "cancel")
        )._l10n_id_pph21_check_result_classifications()
        return result

    def action_payslip_done(self):
        for payslip in self:
            if (
                (
                    payslip.l10n_id_pph21_snapshot_ids
                    or payslip._l10n_id_pph26_has_snapshot()
                )
                and payslip.state != "done"
            ):
                raise UserError(
                    self.env._(
                        "A cancelled PPh 21 payslip cannot be confirmed again; create "
                        "a replacement payslip."
                    )
                )
            if (
                payslip.l10n_id_pph21_recalculation_of_snapshot_id
                and not (payslip.l10n_id_pph21_recalculation_reason or "").strip()
            ):
                raise UserError(
                    self.env._(
                        "Enter a reason before confirming a PPh 21 replacement payslip."
                    )
                )
            if (
                payslip.l10n_id_pph21_recalculation_of_snapshot_id
                and payslip._l10n_id_pph21_has_active_replacement(
                    payslip.l10n_id_pph21_recalculation_of_snapshot_id,
                    exclude_replacement=payslip,
                )
            ):
                raise UserError(
                    self.env._(
                        "Cancel or fully refund the existing PPh 21 replacement before "
                        "confirming another."
                    )
                )
        pending_employer_mappings = []
        for payslip in self:
            if (
                payslip.credit_note
                or payslip.l10n_id_pph21_snapshot_ids
                or not payslip._l10n_id_pph21_result_rules()
            ):
                continue
            payment_date = fields.Date.to_date(payslip.l10n_id_pph21_payment_date)
            if not payment_date:
                continue
            pending_employer_mappings.append(
                (payslip.company_id.id, payment_date, payslip.id, payslip)
            )
        employer_ids = set()
        for _, payment_date, _, payslip in sorted(pending_employer_mappings):
            employer_mapping = self.env[
                "l10n.id.payroll.pph21.employer.mapping"
            ]._resolve_and_lock_for_period(
                payslip.company_id,
                payment_date,
                payment_date,
            )
            employer_ids.add(employer_mapping.employer_id.id)
        self.env["l10n.id.payroll.pph21.employer"].browse(
            sorted(employer_ids)
        )._lock_npwp_identity()
        result = super().action_payslip_done()
        self._l10n_id_pph21_create_snapshots()
        return result

    def _l10n_id_pph26_has_snapshot(self):
        self.ensure_one()
        # A hidden snapshot must still prevent duplicate creation. Only
        # disclose whether this payslip already has one.
        return bool(
            self.env["l10n.id.payroll.pph26.calculation.snapshot"]
            .sudo()
            .search_count([("payslip_id", "=", self.id)])
        )

    def _l10n_id_pph21_create_snapshots(self):
        for payslip in self.filtered(
            lambda slip: (
                slip.state == "done"
                and not slip.credit_note
                and not slip.l10n_id_pph21_snapshot_ids
                and not slip._l10n_id_pph26_has_snapshot()
            )
        ):
            result_lines = payslip.line_ids.filtered(
                lambda line: (
                    line.l10n_id_pph21_result_kind == "withholding"
                    or line.l10n_id_pph26_result_kind == "withholding"
                )
            )
            if not result_lines:
                continue
            # Rebuilding lines here would recalculate bridge mappings and can
            # mutate payroll state after confirmation. Snapshot the semantic
            # values stored on the confirmed payslip lines instead.
            lines_dict = {
                line.id: {
                    "employee_id": line.employee_id.id,
                    "contract_id": line.contract_id.id,
                    "salary_rule_id": line.salary_rule_id.id,
                    "total": line.total,
                    "l10n_id_pph21_classification": (
                        line.l10n_id_pph21_classification
                    ),
                    "l10n_id_pph21_result_kind": line.l10n_id_pph21_result_kind,
                    "l10n_id_pph26_result_kind": line.l10n_id_pph26_result_kind,
                    "l10n_id_bpjs_kes_result_kind": (
                        line.l10n_id_bpjs_kes_result_kind
                    ),
                    "l10n_id_bpjs_kes_company_id": (
                        line.l10n_id_bpjs_kes_company_id.id
                    ),
                    "l10n_id_bpjs_kes_contribution_month": (
                        line.l10n_id_bpjs_kes_contribution_month
                    ),
                    "l10n_id_bpjs_ket_result_kind": (
                        line.l10n_id_bpjs_ket_result_kind
                    ),
                    "l10n_id_bpjs_ket_program": line.l10n_id_bpjs_ket_program,
                    "l10n_id_bpjs_ket_share": line.l10n_id_bpjs_ket_share,
                    "l10n_id_bpjs_ket_company_id": (
                        line.l10n_id_bpjs_ket_company_id.id
                    ),
                    "l10n_id_bpjs_ket_contribution_month": (
                        line.l10n_id_bpjs_ket_contribution_month
                    ),
                    "l10n_id_bpjs_ket_adjustment_ids": [
                        Command.set(line.l10n_id_bpjs_ket_adjustment_ids.ids)
                    ],
                }
                for line in payslip.line_ids
            }
            values = payslip._l10n_id_pph21_withholding_values(lines_dict)
            if values.get("calculation_method") == "pph26":
                snapshot_model = payslip.env[
                    "l10n.id.payroll.pph26.calculation.snapshot"
                ].with_context(
                    l10n_id_pph26_snapshot_create_token=_PPH26_SNAPSHOT_CREATE_TOKEN,
                )
                snapshot_model.create(
                    payslip._l10n_id_pph26_snapshot_values(values)
                )
                continue
            snapshot_model = payslip.env[
                "l10n.id.payroll.pph21.calculation.snapshot"
            ].with_context(
                l10n_id_pph21_snapshot_create_token=_PPH21_SNAPSHOT_CREATE_TOKEN,
            )
            snapshot_model.create(payslip._l10n_id_pph21_snapshot_values(values))

    def _l10n_id_pph26_snapshot_values(self, values):
        self.ensure_one()
        profile = values["profile"]
        employer_mapping = values["employer_mapping"]
        return {
            "payslip_id": self.id,
            "employee_id": self.employee_id.id,
            "employee_profile_id": profile.id,
            "employer_id": employer_mapping.employer_id.id,
            "employer_npwp": employer_mapping.employer_id.npwp,
            "paying_company_id": self.company_id.id,
            "nitku": employer_mapping.nitku,
            "payment_date": values["payment_date"],
            "tax_period": values["tax_period"],
            "tax_year": values["tax_year"],
            "employee_category": values["employee_category"],
            "recipient_category": values["recipient_category"],
            "payment_method": values["payment_method"],
            "payment_method_source": (
                self.l10n_id_pph21_payment_method_source or ""
            ).strip(),
            "residency_scope": values["residency_scope"],
            "residency_source": values["residency_source"],
            "residency_country_id": values["pph26_residency_country_id"],
            "recipient_category_source": values["recipient_category_source"],
            "recipient_classification_residency_source": values[
                "recipient_classification_residency_source"
            ],
            "recipient_classification_category_source": values[
                "recipient_classification_category_source"
            ],
            "recipient_classification_payment_pattern": values[
                "recipient_classification_payment_pattern"
            ],
            "recipient_classification_payment_pattern_source": values[
                "recipient_classification_payment_pattern_source"
            ],
            "pph26_treatment": values["pph26_treatment"],
            "legal_basis": (
                "PMK 168/2023 Article 14"
                if values["pph26_treatment"] == "domestic_law"
                else "PMK 168/2023 Article 14; PMK 112/2025"
            ),
            "pph26_rate_percent": values["pph26_rate_percent"],
            "pph26_treaty_article": values["pph26_treaty_article"],
            "pph26_treaty_document_type": values["pph26_treaty_document_type"],
            "pph26_treaty_document_reference": values[
                "pph26_treaty_document_reference"
            ],
            "pph26_treaty_valid_from": values["pph26_treaty_valid_from"],
            "pph26_treaty_valid_to": values["pph26_treaty_valid_to"],
            "pph26_treaty_eligibility_reviewed": values[
                "pph26_treaty_eligibility_reviewed"
            ],
            "taxable_gross": values["taxable_gross"],
            "withholding_amount": values["withholding_amount"],
            "result_amount": values["result_amount"],
            "source_line_ids": [
                Command.create(
                    {
                        "salary_rule_id": line["salary_rule_id"],
                        "contract_id": line["contract_id"] or False,
                        "rule_code": line["rule_code"],
                        "rule_name": line["rule_name"],
                        "classification": line["classification"] or False,
                        "amount": line["amount"],
                        "sequence": line["sequence"],
                    }
                )
                for line in values["source_lines"]
            ],
            "created_by_id": self.env.user.id,
            "confirmed_at": self.env.cr.now(),
        }

    def _l10n_id_pph21_snapshot_values(self, values):
        self.ensure_one()
        employer_mapping = values["employer_mapping"]
        return {
            "payslip_id": self.id,
            "bpmp_position": (
                (self.contract_id.job_id.name or "").strip() or False
            ),
            "employee_id": self.employee_id.id,
            "employee_profile_id": values["profile"].id,
            "employer_id": employer_mapping.employer_id.id,
            "employer_npwp": employer_mapping.employer_id.npwp,
            "paying_company_id": self.company_id.id,
            "nitku": employer_mapping.nitku,
            "payment_date": values["payment_date"],
            "tax_period": values["tax_period"],
            "tax_year": values["tax_year"],
            "tax_subject_start_date": values.get(
                "tax_subject_start_date", values["profile"].tax_subject_start_date
            ),
            "tax_subject_end_date": values.get(
                "tax_subject_end_date", values["profile"].tax_subject_end_date
            ),
            "employee_category": values["employee_category"],
            "payment_method": values["payment_method"],
            "recipient_category": values.get(
                "recipient_category",
                "permanent_employee"
                if values["employee_category"] == "permanent"
                else "non_permanent_employee",
            ),
            "residency_scope": values.get(
                "residency_scope", values["profile"].residency_scope
            ),
            "residency_source": values.get(
                "residency_source", values["profile"].residency_source
            ),
            "recipient_category_source": values.get(
                "recipient_category_source",
                values["profile"].recipient_category_source,
            ),
            "payment_pattern": values.get("payment_pattern", False),
            "payment_pattern_source": values.get("payment_pattern_source", False),
            "payment_method_source": self.l10n_id_pph21_payment_method_source,
            "ptkp_code": values["ptkp_code"],
            "ptkp_amount": values["ptkp_amount"],
            "tax_id_state": values["tax_id_state"],
            "tax_id_type": values["tax_id_type"],
            "tax_id_number": values["tax_id_number"],
            "bp21_recipient_nitku": values["profile"].bp21_recipient_nitku,
            "bp21_recipient_nitku_source": (
                values["profile"].bp21_recipient_nitku_source
            ),
            "bp21_recipient_nitku_reviewed": (
                values["profile"].bp21_recipient_nitku_reviewed
            ),
            "statutory_version_id": values["version"].id,
            "statutory_version_code": values["version"].code,
            "ter_category": values["ter_category"],
            "ter_rate_percent": values["ter_rate_percent"],
            "taxable_gross": values["taxable_gross"],
            "tax_amount_before_multiplier": values["tax_amount_before_multiplier"],
            "withholding_multiplier": values["withholding_multiplier"],
            "withholding_amount": values["withholding_amount"],
            "result_amount": values["result_amount"],
            "recalculation_of_snaps"
            "hot_id": self.l10n_id_pph21_recalculation_of_snapshot_id.id or False,
            "recalculation_reason": (
                self.l10n_id_pph21_recalculation_reason or ""
            ).strip()
            or False,
            "calculation_method": values.get("calculation_method", "monthly_ter"),
            "taxable_base": values.get("taxable_base", values["taxable_gross"]),
            "taxable_amount": values.get("taxable_amount", 0),
            "tax_subject_months": values.get("tax_subject_months", 0),
            "annualization_factor": values.get("annualization_factor", 1.0),
            "annualized_net_income": values.get("annualized_net_income", 0),
            "annual_taxable_gross": values.get("annual_taxable_gross", 0),
            "annual_permitted_deduction": values.get("annual_permitted_deduction", 0),
            "annual_net_income": values.get("annual_net_income", 0),
            "prior_withholding_amount": values.get("prior_withholding_amount", 0),
            "prior_employer_net_income_amount": values.get(
                "prior_employer_net_income_amount", 0
            ),
            "prior_employer_withholding_amount": values.get(
                "prior_employer_withholding_amount", 0
            ),
            "created_by_id": self.env.user.id,
            "confirmed_at": self.env.cr.now(),
            "source_line_ids": [
                Command.create(
                    {
                        "salary_rule_id": line["salary_rule_id"],
                        "contract_id": line["contract_id"],
                        "rule_code": line["rule_code"],
                        "rule_name": line["rule_name"],
                        "classification": line["classification"],
                        "amount": line["amount"],
                        "sequence": line["sequence"],
                    }
                )
                for line in values["source_lines"]
            ],
            "prior_employer_certificate_ids": [
                Command.create(
                    {
                        "source_certificate_id": certificate.id,
                        "certificate_type": certificate.certificate_type,
                        "certificate_number": certificate.certificate_number,
                        "prior_employer_npwp": certificate.prior_employer_npwp,
                        "tax_year": certificate.tax_year,
                        "net_income_amount": certificate.net_income_amount,
                        "pph21_withheld_amount": certificate.pph21_withheld_amount,
                        "combine_choice": certificate.combine_choice,
                        "special_facility_"
                        "manual_review": certificate.special_facility_manual_review,
                    }
                )
                for certificate in values.get(
                    "prior_employer_certificates",
                    self.env["l10n.id.payroll.pph21.prior.employer.certificate"],
                )
            ],
        }

    def get_l10n_id_payroll_pph21_employer_context(self):
        self.ensure_one()
        self.check_access("read")
        if not self.company_id or not self.date_from or not self.date_to:
            raise UserError(
                self.env._(
                    "Set a paying company and complete payroll period before PPh 21 "
                    "calculation."
                )
            )
        mapping = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ]._resolve_for_period(
            self.company_id,
            self.date_from,
            self.date_to,
        )
        return {
            "employer_id": mapping.employer_id.id,
            "employer_npwp": mapping.employer_id.npwp,
            "company_id": mapping.company_id.id,
            "nitku": mapping.nitku,
            "effective_from": fields.Date.to_string(mapping.date_start),
            "effective_through": fields.Date.to_string(mapping.date_end)
            if mapping.date_end
            else False,
        }
