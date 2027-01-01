from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import SQL

from .npwp import normalize_npwp


_FORMER_PAYMENT_ACTION_TOKEN = object()
_FORMER_PAYMENT_INPUT_FIELDS = {
    "classification_id",
    "company_id",
    "former_employment_id",
    "former_employment_evidence",
    "payment_type",
    "payment_type_evidence",
    "payment_date",
    "payment_reference",
    "source_evidence",
    "gross_amount",
}
_FORMER_PAYMENT_RESULT_FIELDS = {
    "employer_mapping_id_snapshot",
    "former_employer_mapping_id_snapshot",
    "employer_mapping_id",
    "former_employer_mapping_id",
    "former_employee_snapshot",
    "former_employment_snapshot",
    "former_employment_company_snapshot",
    "former_employment_start_date_snapshot",
    "former_employment_end_date_snapshot",
    "former_employment_evidence_snapshot",
    "payment_type_snapshot",
    "payment_type_evidence_snapshot",
    "gross_amount_snapshot",
    "source_evidence_snapshot",
    "employer_npwp_snapshot",
    "employer_nitku_snapshot",
    "former_employer_npwp_snapshot",
    "former_employer_nitku_snapshot",
    "recipient_category_snapshot",
    "residency_scope_snapshot",
    "payment_pattern_snapshot",
    "residency_source_snapshot",
    "recipient_category_source_snapshot",
    "payment_pattern_source_snapshot",
    "tax_id_state_snapshot",
    "tax_id_type_snapshot",
    "tax_id_number_snapshot",
    "tax_id_source_snapshot",
    "taxable_gross",
    "calculation_method",
    "tax_id_multiplier",
    "tax_amount_before_multiplier",
    "withholding_amount",
    "result_amount",
    "statutory_version_id",
    "statutory_version_code",
    "legal_basis_snapshot",
    "calculated_by_id",
    "calculated_at",
    "confirmed_by_id",
    "confirmed_at",
}
_FORMER_PAYMENT_RESET_VALUES = {
    **{name: False for name in _FORMER_PAYMENT_RESULT_FIELDS},
    "taxable_gross": 0,
    "tax_id_multiplier": 0,
    "tax_amount_before_multiplier": 0,
    "withholding_amount": 0,
    "result_amount": 0,
}


class L10nIdPayrollPph21FormerEmployeePayment(models.Model):
    _name = "l10n.id.payroll.pph21.former.employee.payment"
    _description = "Former Employee PPh 21 Irregular Payment"
    _order = "payment_date desc, id desc"
    _check_company_auto = True
    classification_id = fields.Many2one(
        "l10n.id.payroll.pph21.recipient.classification",
        string="Recipient Classification",
        required=True,
        ondelete="restrict",
        index=True,
        check_company=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    partner_id = fields.Many2one(
        "res.partner",
        related="classification_id.partner_id",
        store=True,
        readonly=True,
        index=True,
    )
    former_employee_id = fields.Many2one(
        "hr.employee",
        related="classification_id.former_employee_id",
        store=True,
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer",
        related="classification_id.employer_id",
        store=True,
        readonly=True,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    currency_id = fields.Many2one(related="company_id.currency_id", readonly=True)
    former_employment_id = fields.Many2one(
        "hr.version",
        string="Former Employment",
        required=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employment_evidence = fields.Char(
        string="Former Employment Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_type = fields.Selection(
        [
            ("bonus", "Bonus"),
            ("gratification", "Gratification"),
            ("tantiem", "Tantiem"),
            ("production_service", "Production/Service Incentive"),
            ("other_similar_income", "Other Similar Irregular Income"),
            ("severance", "Severance"),
            ("termination_compensation", "Termination Compensation"),
            ("post_termination_thr", "Post-Termination THR"),
        ],
        string="Payment Type",
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_type_evidence = fields.Char(
        string="Payment Type Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_reference = fields.Char(required=True, index=True)
    payment_date = fields.Date(
        required=True,
        default=fields.Date.context_today,
        index=True,
    )
    tax_period = fields.Date(
        string="PPh 21 Tax Period",
        compute="_compute_tax_period",
        store=True,
        required=True,
        index=True,
    )
    tax_year = fields.Integer(
        compute="_compute_tax_period",
        store=True,
        required=True,
        index=True,
    )
    gross_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    source_evidence = fields.Char(
        string="Payment Source Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("calculated", "Calculated"),
            ("confirmed", "Confirmed"),
        ],
        required=True,
        default="draft",
        copy=False,
        index=True,
    )
    employer_mapping_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer.mapping",
        readonly=True,
        ondelete="restrict",
        check_company=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employer_mapping_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer.mapping",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    taxable_gross = fields.Monetary(
        string="Article 17 Taxable Gross",
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    calculation_method = fields.Selection(
        [
            ("article17_full_gross", "Article 17 on Full Gross"),
            ("pph26", "PPh 26 on Former-Employee Gross"),
        ],
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_multiplier = fields.Float(
        readonly=True,
        digits=(4, 2),
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_amount_before_multiplier = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    withholding_amount = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    result_amount = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    statutory_version_id = fields.Many2one(
        "l10n.id.payroll.pph21.statutory.version",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    statutory_version_code = fields.Char(readonly=True)
    employer_mapping_id_snapshot = fields.Many2one(
        "l10n.id.payroll.pph21.employer.mapping",
        string="Paying Company Mapping at Calculation",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employer_mapping_id_snapshot = fields.Many2one(
        "l10n.id.payroll.pph21.employer.mapping",
        string="Former Employer Mapping at Calculation",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employee_snapshot = fields.Many2one(
        "hr.employee",
        string="Former Employee at Calculation",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employment_snapshot = fields.Many2one(
        "hr.version",
        string="Former Employment at Calculation",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employment_company_snapshot = fields.Many2one(
        "res.company",
        string="Former Employment Company at Calculation",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employment_start_date_snapshot = fields.Date(readonly=True)
    former_employment_end_date_snapshot = fields.Date(readonly=True)
    former_employment_evidence_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_type_snapshot = fields.Char(readonly=True)
    payment_type_evidence_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    gross_amount_snapshot = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    source_evidence_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employer_npwp_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employer_nitku_snapshot = fields.Char(
        string="Paying Company NITKU at Calculation",
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employer_npwp_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employer_nitku_snapshot = fields.Char(
        string="Former Company NITKU at Calculation",
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_category_snapshot = fields.Char(readonly=True)
    residency_scope_snapshot = fields.Char(readonly=True)
    payment_pattern_snapshot = fields.Char(readonly=True)
    residency_source_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_category_source_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_pattern_source_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_state_snapshot = fields.Char(readonly=True)
    tax_id_type_snapshot = fields.Char(readonly=True)
    tax_id_number_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_source_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    legal_basis_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    calculated_by_id = fields.Many2one(
        "res.users",
        readonly=True,
        ondelete="restrict",
    )
    calculated_at = fields.Datetime(readonly=True)
    confirmed_by_id = fields.Many2one(
        "res.users",
        readonly=True,
        ondelete="restrict",
    )
    confirmed_at = fields.Datetime(readonly=True)

    @api.depends("payment_date")
    def _compute_tax_period(self):
        for payment in self:
            if payment.payment_date:
                payment.tax_period = payment.payment_date.replace(day=1)
                payment.tax_year = payment.payment_date.year
            else:
                payment.tax_period = False
                payment.tax_year = False

    def write(self, values):
        action_write = (
            self.env.context.get("l10n_id_pph21_former_payment_action_token")
            is _FORMER_PAYMENT_ACTION_TOKEN
        )
        if not action_write and (
            "state" in values or _FORMER_PAYMENT_RESULT_FIELDS.intersection(values)
        ):
            raise UserError(
                self.env._("Payment results and state are set by the payment actions.")
            )
        if not action_write and self.filtered(
            lambda payment: payment.state == "confirmed"
        ):
            raise UserError(
                self.env._("A confirmed former-employee payment cannot be changed.")
            )
        if not action_write and _FORMER_PAYMENT_INPUT_FIELDS.intersection(values):
            values = dict(values)
            values.update(_FORMER_PAYMENT_RESET_VALUES)
            values.update(
                {
                    "state": "draft",
                    "calculated_by_id": False,
                    "calculated_at": False,
                    "confirmed_by_id": False,
                    "confirmed_at": False,
                }
            )
        return super().write(values)

    def _check_pph21_user(self):
        if not self.env.user.has_group("l10n_id_payroll.group_pph21_user"):
            raise AccessError(
                self.env._("Only assigned PPh 21 users can process these payments.")
            )

    def action_calculate(self):
        self.ensure_one()
        self.check_access("write")
        self._check_pph21_user()
        if self.state == "confirmed":
            raise UserError(
                self.env._("A confirmed former-employee payment cannot be recalculated.")
            )
        values = self._get_calculation_values()
        values.update(
            {
                "state": "calculated",
                "calculated_by_id": self.env.user.id,
                "calculated_at": self.env.cr.now(),
            }
        )
        self.with_context(
            l10n_id_pph21_former_payment_action_token=_FORMER_PAYMENT_ACTION_TOKEN
        ).write(values)
        return True

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        self._check_pph21_user()
        if self.state != "calculated":
            raise UserError(
                self.env._("Calculate the former-employee payment before confirming it.")
            )
        mapping_model = self.env["l10n.id.payroll.pph21.employer.mapping"]
        payer = mapping_model._resolve_and_lock_for_period(
            self.company_id, self.payment_date, self.payment_date
        )
        mapping_model._resolve_and_lock_for_period(
            self.former_employment_id.company_id,
            self.former_employment_id.contract_date_end,
            self.former_employment_id.contract_date_end,
        )
        # A row lock alone leaves a repeatable-read transaction with stale
        # branch totals. Force a write conflict on the shared employer so Odoo
        # retries concurrent confirmations without changing audit metadata.
        employer = payer.employer_id
        employer.check_access("write")
        employer.invalidate_recordset(["write_date"])
        self.env.execute_query(
            SQL(
                "UPDATE %s SET write_date = write_date WHERE id = %s",
                SQL.identifier(employer._table),
                employer.id,
            )
        )
        employer.modified(["write_date"])
        current_values = self._get_calculation_values()
        for field_name in _FORMER_PAYMENT_RESULT_FIELDS:
            if field_name not in current_values:
                continue
            field = self._fields[field_name]
            current_value = self[field_name]
            if field.type == "many2one":
                current_value = current_value.id or False
            if current_value != current_values[field_name]:
                raise UserError(
                    self.env._(
                        "Payment inputs or confirmed period totals changed "
                        "after calculation; recalculate before confirming."
                    )
                )
        self.with_context(
            l10n_id_pph21_former_payment_action_token=_FORMER_PAYMENT_ACTION_TOKEN
        ).write(
            {
                "state": "confirmed",
                "confirmed_by_id": self.env.user.id,
                "confirmed_at": self.env.cr.now(),
            }
        )
        return True

    def _get_calculation_values(self):
        self.ensure_one()
        classification = self.classification_id
        classification.check_access("read")
        classification._get_route_state()
        if (
            not self.company_id
            or not self.payment_date
            or not (self.payment_reference or "").strip()
        ):
            raise UserError(
                self.env._("Set the paying company, payment date, and payment reference.")
            )
        if self.tax_year != classification.tax_year:
            raise UserError(
                self.env._(
                    "Use a recipient classification reviewed for the payment year."
                )
            )
        if classification.company_id != self.company_id:
            raise UserError(
                self.env._(
                    "The recipient classification belongs to a different paying company."
                )
            )
        if classification.review_state != "reviewed":
            raise UserError(
                classification.block_reason
                or self.env._("Review the recipient classification.")
            )
        if classification.recipient_category != "former_employee":
            raise UserError(
                self.env._("This record requires a former-employee classification.")
            )
        is_pph26 = (
            classification.residency_scope == "non_resident"
            and classification.route_state == "pph26_former_employee"
        )
        if not is_pph26 and classification.residency_scope != "domestic_resident":
            raise UserError(
                self.env._("Only a domestic-resident former employee is supported.")
            )
        if not classification.former_employee_id:
            raise UserError(
                self.env._("The former-employee identity is required.")
            )
        if classification.payment_pattern != "irregular":
            raise UserError(
                self.env._(
                    "Monthly TER is not supported for former employees; use an "
                    "explicitly supported irregular payment."
                )
            )
        if (
            not is_pph26
            and classification.route_state != "former_employee_irregular_payment"
        ):
            raise UserError(
                classification.block_reason
                or self.env._("Review the former-employee classification.")
            )
        if self.payment_type not in {
            "bonus",
            "gratification",
            "tantiem",
            "production_service",
            "other_similar_income",
        }:
            if self.payment_type in {
                "severance",
                "termination_compensation",
                "post_termination_thr",
            }:
                raise UserError(
                    self.env._(
                        "Severance, termination compensation, and post-termination "
                        "THR are unsupported former-employee payments."
                    )
                )
            raise UserError(self.env._("A supported payment type is required."))
        if not (self.payment_type_evidence or "").strip():
            raise UserError(self.env._("Payment type evidence is required."))
        if not (self.former_employment_evidence or "").strip():
            raise UserError(self.env._("Former employment evidence is required."))
        if not (self.source_evidence or "").strip():
            raise UserError(self.env._("Payment source evidence is required."))

        employment = self.former_employment_id
        former_employee = classification.former_employee_id
        if not employment or employment.employee_id != former_employee:
            raise UserError(
                self.env._(
                    "The former employment record must belong to the classified former employee."
                )
            )
        employment_start = employment.contract_date_start
        employment_end = employment.contract_date_end
        if not employment_start or not employment_end:
            raise UserError(
                self.env._("The former employment start and end dates are required.")
            )
        if employment_end >= self.payment_date:
            raise UserError(
                self.env._("The former employment must end before the payment date.")
            )
        if classification.partner_id != former_employee.work_contact_id:
            raise UserError(
                self.env._(
                    "The recipient identity must match the former employee work contact."
                )
            )
        if classification.partner_id.is_company:
            raise UserError(
                self.env._("Former employees must be individual recipients.")
            )
        if not is_pph26:
            if not (classification.tax_id_source or "").strip():
                raise UserError(
                    self.env._(
                        "Record reviewed tax ID evidence before calculating "
                        "withholding."
                    )
                )
            if classification.tax_id_state not in ("valid", "no_valid_tax_id"):
                raise UserError(
                    self.env._(
                        "Review the recipient tax ID before calculating withholding."
                    )
                )
            if classification.tax_id_state == "valid" and not (
                classification.tax_id_type
                and (classification.tax_id_number or "").strip()
            ):
                raise UserError(
                    self.env._(
                        "A valid recipient tax ID requires its type and number."
                    )
                )
        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(
                self.env._("PPh 21 withholding requires the paying company currency to be IDR.")
            )
        currency = self.company_id.currency_id
        gross_amount = currency.round(self.gross_amount)
        if currency.compare_amounts(gross_amount, 0) <= 0:
            raise UserError(self.env._("The payment gross amount must be positive."))

        mapping_model = self.env["l10n.id.payroll.pph21.employer.mapping"]
        payer_mapping = mapping_model._resolve_for_period(
            self.company_id, self.payment_date, self.payment_date
        )
        former_mapping = mapping_model._resolve_for_period(
            employment.company_id, employment_end, employment_end
        )
        if payer_mapping.employer_id != classification.employer_id:
            raise UserError(
                self.env._(
                    "The paying company employer mapping does not match the "
                    "recipient employer group."
                )
            )
        if former_mapping.employer_id != classification.employer_id:
            raise UserError(
                self.env._(
                    "The former employment company is not mapped to the same "
                    "employer group as the paying company."
                )
            )
        if is_pph26:
            values = classification._get_pph26_result_values(
                self.payment_date,
                gross_amount,
                currency,
            )
            npwp = normalize_npwp(payer_mapping.employer_id.npwp)
            values.update(
                {
                    "employer_mapping_id": payer_mapping.id,
                    "former_employer_mapping_id": former_mapping.id,
                    "employer_mapping_id_snapshot": payer_mapping.id,
                    "former_employer_mapping_id_snapshot": former_mapping.id,
                    "former_employee_snapshot": former_employee.id,
                    "former_employment_snapshot": employment.id,
                    "former_employment_company_snapshot": employment.company_id.id,
                    "former_employment_start_date_snapshot": employment_start,
                    "former_employment_end_date_snapshot": employment_end,
                    "former_employment_evidence_snapshot": (
                        self.former_employment_evidence
                    ),
                    "payment_type_snapshot": self.payment_type,
                    "payment_type_evidence_snapshot": self.payment_type_evidence,
                    "gross_amount_snapshot": gross_amount,
                    "source_evidence_snapshot": self.source_evidence,
                    "employer_npwp_snapshot": npwp,
                    "employer_nitku_snapshot": payer_mapping.nitku,
                    "former_employer_npwp_snapshot": normalize_npwp(
                        former_mapping.employer_id.npwp
                    ),
                    "former_employer_nitku_snapshot": former_mapping.nitku,
                    "recipient_category_snapshot": classification.recipient_category,
                    "residency_scope_snapshot": classification.residency_scope,
                    "payment_pattern_snapshot": classification.payment_pattern,
                    "residency_source_snapshot": classification.residency_source,
                    "recipient_category_source_snapshot": (
                        classification.recipient_category_source
                    ),
                    "payment_pattern_source_snapshot": (
                        classification.payment_pattern_source
                    ),
                    "tax_id_state_snapshot": classification.tax_id_state,
                    "tax_id_type_snapshot": classification.tax_id_type or False,
                    "tax_id_number_snapshot": classification.tax_id_number or False,
                    "tax_id_source_snapshot": classification.tax_id_source,
                    "taxable_gross": gross_amount,
                }
            )
            return values
        version = self.env[
            "l10n.id.payroll.pph21.statutory.year"
        ]._get_active_version(self.tax_year)
        npwp = normalize_npwp(payer_mapping.employer_id.npwp)
        # The reviewed classification and mappings establish employer access.
        # Company rules can hide another branch, so read only period totals.
        [(prior_gross, prior_withholding)] = self.sudo()._read_group(
            [
                ("state", "=", "confirmed"),
                ("partner_id", "=", classification.partner_id.id),
                ("employer_npwp_snapshot", "=", npwp),
                ("tax_period", "=", self.tax_period),
            ],
            aggregates=["gross_amount_snapshot:sum", "withholding_amount:sum"],
        )
        taxable_values = version._l10n_id_pph21_calculate_article17(
            gross_amount + prior_gross
        )
        multiplier = 1.2 if classification.tax_id_state == "no_valid_tax_id" else 1.0
        tax_before_multiplier = currency.round(taxable_values["tax_due"])
        withholding = currency.round(
            tax_before_multiplier * multiplier - prior_withholding
        )
        return {
            "employer_mapping_id": payer_mapping.id,
            "former_employer_mapping_id": former_mapping.id,
            "employer_mapping_id_snapshot": payer_mapping.id,
            "former_employer_mapping_id_snapshot": former_mapping.id,
            "former_employee_snapshot": former_employee.id,
            "former_employment_snapshot": employment.id,
            "former_employment_company_snapshot": employment.company_id.id,
            "former_employment_start_date_snapshot": employment.contract_date_start,
            "former_employment_end_date_snapshot": employment_end,
            "former_employment_evidence_snapshot": self.former_employment_evidence,
            "payment_type_snapshot": self.payment_type,
            "payment_type_evidence_snapshot": self.payment_type_evidence,
            "gross_amount_snapshot": gross_amount,
            "source_evidence_snapshot": self.source_evidence,
            "employer_npwp_snapshot": npwp,
            "employer_nitku_snapshot": payer_mapping.nitku,
            "former_employer_npwp_snapshot": normalize_npwp(former_mapping.employer_id.npwp),
            "former_employer_nitku_snapshot": former_mapping.nitku,
            "recipient_category_snapshot": classification.recipient_category,
            "residency_scope_snapshot": classification.residency_scope,
            "payment_pattern_snapshot": classification.payment_pattern,
            "residency_source_snapshot": classification.residency_source,
            "recipient_category_source_snapshot": classification.recipient_category_source,
            "payment_pattern_source_snapshot": classification.payment_pattern_source,
            "tax_id_state_snapshot": classification.tax_id_state,
            "tax_id_type_snapshot": classification.tax_id_type or False,
            "tax_id_number_snapshot": classification.tax_id_number or False,
            "tax_id_source_snapshot": classification.tax_id_source,
            "taxable_gross": taxable_values["taxable_base"],
            "calculation_method": "article17_full_gross",
            "tax_id_multiplier": multiplier,
            "tax_amount_before_multiplier": tax_before_multiplier,
            "withholding_amount": withholding,
            "result_amount": -withholding,
            "statutory_version_id": version.id,
            "statutory_version_code": version.code,
            "legal_basis_snapshot": (
                "PMK 168/2023 Pasal 5(1)(h), 12(8), 16(6), Lampiran II.VII. "
                "Article 17 on full gross in one Masa Pajak."
            ),
        }

    def _prepare_create_values(self, values_list):
        values_list = super()._prepare_create_values(values_list)
        for values in values_list:
            if values.get("state", "draft") != "draft" or any(
                values.get(name) for name in _FORMER_PAYMENT_RESULT_FIELDS
            ):
                raise UserError(
                    self.env._("Create draft payments and use actions for results.")
                )
        return values_list

    def unlink(self):
        if self.filtered(lambda payment: payment.state != "draft"):
            raise UserError(
                self.env._("Only draft former-employee payments can be deleted.")
            )
        return super().unlink()
