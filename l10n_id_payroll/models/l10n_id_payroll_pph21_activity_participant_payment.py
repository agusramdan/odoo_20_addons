from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .npwp import normalize_npwp

_ACTIVITY_PAYMENT_ACTION_TOKEN = object()

_ACTIVITY_PAYMENT_INPUT_FIELDS = {
    "classification_id",
    "company_id",
    "payment_reference",
    "payment_date",
    "activity_title",
    "activity_date",
    "activity_source",
    "participant_role",
    "participant_role_source",
    "payment_claim",
    "payment_claim_source",
    "gross_amount",
}
_ACTIVITY_PAYMENT_RESULT_FIELDS = {
    "employer_mapping_id",
    "employer_npwp_snapshot",
    "nitku_snapshot",
    "taxable_gross",
    "taxable_base",
    "calculation_method",
    "tax_id_multiplier",
    "tax_amount_before_multiplier",
    "withholding_amount",
    "result_amount",
    "statutory_version_id",
    "statutory_version_code",
    "legal_basis_snapshot",
    "recipient_partner_snapshot_id",
    "classification_employer_snapshot_id",
    "classification_tax_year_snapshot",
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
    "payment_reference_snapshot",
    "payment_date_snapshot",
    "gross_amount_snapshot",
    "activity_title_snapshot",
    "activity_date_snapshot",
    "activity_source_snapshot",
    "participant_role_snapshot",
    "participant_role_source_snapshot",
    "payment_claim_snapshot",
    "payment_claim_source_snapshot",
    "calculated_by_id",
    "calculated_at",
    "confirmed_by_id",
    "confirmed_at",
}


class L10nIdPayrollPph21ActivityParticipantPayment(models.Model):
    _name = "l10n.id.payroll.pph21.activity.participant.payment"
    _description = "PPh 21 Activity Participant Payment"
    _order = "payment_date desc, id desc"
    _check_company_auto = True

    _CALCULATION_METHODS = [
        ("article17_full", "Article 17 on Full Activity Gross"),
        ("pph26", "PPh 26 on Activity Gross"),
    ]
    _PARTICIPANT_ROLES = [
        ("activity_participant", "Activity Participant / Award Recipient"),
        ("speaker", "Speaker or Presenter"),
        ("service_provider", "Service Provider"),
        ("other", "Other or Ambiguous Role"),
    ]
    _PAYMENT_CLAIMS = [
        ("activity_award", "Prize or Award for Activity Participation"),
        ("expense_reimbursement", "Expense Reimbursement"),
        ("other", "Other Claim"),
    ]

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
    employer_mapping_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer.mapping",
        string="PPh 21 Employer Mapping",
        readonly=True,
        ondelete="restrict",
        check_company=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    currency_id = fields.Many2one(related="company_id.currency_id", readonly=True)
    payment_reference = fields.Char(
        required=True,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_date = fields.Date(
        required=True,
        default=fields.Date.context_today,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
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
    activity_title = fields.Char(groups="l10n_id_payroll.group_pph21_user")
    activity_date = fields.Date(groups="l10n_id_payroll.group_pph21_user")
    activity_source = fields.Char(
        string="Activity Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    participant_role = fields.Selection(
        _PARTICIPANT_ROLES,
        string="Recipient Role",
        groups="l10n_id_payroll.group_pph21_user",
    )
    participant_role_source = fields.Char(
        string="Recipient Role Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_claim = fields.Selection(
        _PAYMENT_CLAIMS,
        string="Payment Claim",
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_claim_source = fields.Char(
        string="Payment Claim Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    gross_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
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
    taxable_gross = fields.Monetary(
        string="Activity Gross",
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    taxable_base = fields.Monetary(
        string="Article 17 Taxable Base",
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    calculation_method = fields.Selection(
        _CALCULATION_METHODS,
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
    statutory_version_code = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    legal_basis_snapshot = fields.Char(readonly=True)
    recipient_partner_snapshot_id = fields.Many2one(
        "res.partner",
        string="Recipient at Calculation",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    classification_employer_snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer",
        string="Classification Employer at Calculation",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    classification_tax_year_snapshot = fields.Integer(
        string="Classification Tax Year at Calculation",
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employer_npwp_snapshot = fields.Char(
        string="Employer NPWP at Calculation",
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    nitku_snapshot = fields.Char(
        string="Employer NITKU at Calculation",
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
    tax_id_state_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_type_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_number_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_source_snapshot = fields.Char(
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_reference_snapshot = fields.Char(readonly=True)
    payment_date_snapshot = fields.Date(readonly=True)
    gross_amount_snapshot = fields.Monetary(
        currency_field="currency_id", readonly=True
    )
    activity_title_snapshot = fields.Char(readonly=True)
    activity_date_snapshot = fields.Date(readonly=True)
    activity_source_snapshot = fields.Char(readonly=True)
    participant_role_snapshot = fields.Char(readonly=True)
    participant_role_source_snapshot = fields.Char(readonly=True)
    payment_claim_snapshot = fields.Char(readonly=True)
    payment_claim_source_snapshot = fields.Char(readonly=True)
    calculated_by_id = fields.Many2one(
        "res.users",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    calculated_at = fields.Datetime(readonly=True)
    confirmed_by_id = fields.Many2one(
        "res.users",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    confirmed_at = fields.Datetime(readonly=True)

    _valid_tax_year = models.Constraint(
        "CHECK (tax_year IS NULL OR (tax_year >= 1900 AND tax_year <= 9999))",
        "The PPh 21 tax year must be a valid calendar year.",
    )

    @api.depends("payment_date")
    def _compute_tax_period(self):
        for payment in self:
            payment_date = fields.Date.to_date(payment.payment_date)
            payment.tax_period = payment_date.replace(day=1) if payment_date else False
            payment.tax_year = payment_date.year if payment_date else 0

    @api.constrains("classification_id", "company_id")
    def _check_classification_company(self):
        for payment in self:
            if payment.classification_id.company_id != payment.company_id:
                raise ValidationError(
                    self.env._(
                        "The activity-participant classification must belong to the "
                        "paying company."
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [dict(values) for values in vals_list]
        for values in vals_list:
            if values.get("state", "draft") != "draft" or any(
                values.get(field_name) for field_name in _ACTIVITY_PAYMENT_RESULT_FIELDS
            ):
                raise UserError(
                    self.env._(
                        "An activity-participant payment starts as a draft; calculate "
                        "and confirm it through the payment actions."
                    )
                )
            values["state"] = "draft"
        return super().create(vals_list)

    def write(self, values):
        action_write = (
            self.env.context.get("l10n_id_pph21_activity_payment_action_token")
            is _ACTIVITY_PAYMENT_ACTION_TOKEN
        )
        if not action_write and (
            "state" in values or _ACTIVITY_PAYMENT_RESULT_FIELDS.intersection(values)
        ):
            raise UserError(
                self.env._("Payment results and state are set by the payment actions.")
            )
        if not action_write and self.filtered(
            lambda payment: payment.state == "confirmed"
        ):
            raise UserError(
                self.env._(
                    "A confirmed activity-participant payment cannot be changed."
                )
            )
        if not action_write and _ACTIVITY_PAYMENT_INPUT_FIELDS.intersection(values):
            values = dict(values)
            values.update(
                {
                    "state": "draft",
                    **{
                        field_name: False
                        for field_name in _ACTIVITY_PAYMENT_RESULT_FIELDS
                    },
                    "taxable_gross": 0,
                    "taxable_base": 0,
                    "tax_id_multiplier": 0,
                    "tax_amount_before_multiplier": 0,
                    "withholding_amount": 0,
                    "result_amount": 0,
                }
            )
        return super().write(values)

    def unlink(self):
        if self.filtered(lambda payment: payment.state != "draft"):
            raise UserError(
                self.env._(
                    "A calculated or confirmed activity-participant payment cannot be "
                    "deleted."
                )
            )
        return super().unlink()

    def action_calculate(self):
        self.ensure_one()
        self.check_access("write")
        self._check_pph21_user()
        if self.state == "confirmed":
            raise UserError(
                self.env._(
                    "A confirmed activity-participant payment cannot be recalculated."
                )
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
            l10n_id_pph21_activity_payment_action_token=_ACTIVITY_PAYMENT_ACTION_TOKEN
        ).write(values)
        return True

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        self._check_pph21_user()
        if self.state != "calculated":
            raise UserError(
                self.env._(
                    "Calculate the activity-participant payment before confirming it."
                )
            )
        self._validate_calculated_inputs()
        mapping = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ]._resolve_and_lock_for_period(
            self.company_id,
            self.payment_date,
            self.payment_date,
        )
        if (
            mapping.id != self.employer_mapping_id.id
            or normalize_npwp(mapping.employer_id.npwp) != self.employer_npwp_snapshot
            or mapping.nitku != self.nitku_snapshot
        ):
            raise UserError(
                self.env._(
                    "The employer mapping changed after calculation; recalculate the "
                    "payment before confirming it."
                )
            )
        self._check_same_payer_permanent_employee(mapping.employer_id)
        if self.calculation_method != "pph26":
            version = self.env[
                "l10n.id.payroll.pph21.statutory.year"
            ]._get_active_version(self.tax_year)
            if version != self.statutory_version_id:
                raise UserError(
                    self.env._(
                        "The active PPh 21 statutory table changed after calculation; "
                        "recalculate the payment before confirming it."
                    )
                )
        mapping.employer_id._lock_npwp_identity()
        self.with_context(
            l10n_id_pph21_activity_payment_action_token=_ACTIVITY_PAYMENT_ACTION_TOKEN
        ).write(
            {
                "state": "confirmed",
                "confirmed_by_id": self.env.user.id,
                "confirmed_at": self.env.cr.now(),
            }
        )
        return True

    def _check_pph21_user(self):
        if not self.env.user.has_group("l10n_id_payroll.group_pph21_user"):
            raise AccessError(
                self.env._(
                    "Only a PPh 21 officer can process activity-participant payments."
                )
            )

    def _get_calculation_values(self):
        self.ensure_one()
        classification = self.classification_id
        classification.check_access("read")
        if not self.company_id or not self.payment_date or not (
            self.payment_reference or ""
        ).strip():
            raise UserError(
                self.env._(
                    "Set the paying company, payment date, and payment reference."
                )
            )
        if not (self.activity_title or "").strip() or not self.activity_date or not (
            self.activity_source or ""
        ).strip():
            raise UserError(
                self.env._("Record the activity name, date, and activity evidence.")
            )
        if self.participant_role != "activity_participant":
            if self.participant_role in ("speaker", "service_provider"):
                raise UserError(
                    self.env._(
                        "Speaker and service-provider roles are not supported by the "
                        "activity-participant route; use the reviewed route for that "
                        "recipient."
                    )
                )
            raise UserError(
                self.env._(
                    "The recipient role is missing, ambiguous, or unsupported for the "
                    "activity-participant route."
                )
            )
        if not (self.participant_role_source or "").strip():
            raise UserError(
                self.env._("Record evidence for the recipient's activity role.")
            )
        if self.payment_claim != "activity_award":
            raise UserError(
                self.env._(
                    "This route supports only a documented activity award; expense "
                    "reimbursements and other claims require a reviewed withholding "
                    "method."
                )
            )
        if not (self.payment_claim_source or "").strip():
            raise UserError(
                self.env._(
                    "Record the decision or document supporting the activity award."
                )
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
                    "The recipient classification belongs to a different company."
                )
            )
        if classification.review_state != "reviewed":
            raise UserError(
                classification.block_reason
                or self.env._("Review the recipient classification.")
            )
        route_state = classification._get_route_state()
        is_pph26 = (
            classification.recipient_category == "activity_participant"
            and classification.residency_scope == "non_resident"
            and route_state == "pph26_activity_participant"
        )
        if not is_pph26 and (
            classification.recipient_category != "activity_participant"
            or classification.residency_scope != "domestic_resident"
            or route_state != "activity_participant"
        ):
            raise UserError(
                self.env._(
                    "Only a reviewed activity-participant classification has a "
                    "supported activity-participant route."
                )
            )
        if classification.partner_id.is_company:
            raise UserError(
                self.env._("An activity participant must be an individual recipient.")
            )
        if not is_pph26:
            self._validate_tax_id(classification)
        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(
                self.env._("PPh 21 v1 requires the paying company currency to be IDR.")
            )
        currency = self.company_id.currency_id
        gross_amount = currency.round(self.gross_amount)
        if currency.compare_amounts(gross_amount, 0) <= 0:
            raise UserError(
                self.env._("The activity-participant gross amount must be positive.")
            )
        mapping = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ]._resolve_for_period(
            self.company_id,
            self.payment_date,
            self.payment_date,
        )
        if mapping.employer_id != classification.employer_id:
            raise UserError(
                self.env._(
                    "The paying company's active PPh 21 employer does not match the "
                    "recipient classification."
                )
            )
        self._check_same_payer_permanent_employee(mapping.employer_id)
        if is_pph26:
            values = classification._get_pph26_result_values(
                self.payment_date,
                gross_amount,
                currency,
            )
            values.update(
                {
                    "employer_mapping_id": mapping.id,
                    "employer_npwp_snapshot": normalize_npwp(
                        mapping.employer_id.npwp
                    ),
                    "nitku_snapshot": mapping.nitku,
                    "taxable_gross": gross_amount,
                    "recipient_partner_snapshot_id": classification.partner_id.id,
                    "classification_employer_snapshot_id": (
                        classification.employer_id.id
                    ),
                    "classification_tax_year_snapshot": classification.tax_year,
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
                    "payment_reference_snapshot": self.payment_reference,
                    "payment_date_snapshot": self.payment_date,
                    "gross_amount_snapshot": gross_amount,
                    "activity_title_snapshot": self.activity_title,
                    "activity_date_snapshot": self.activity_date,
                    "activity_source_snapshot": self.activity_source,
                    "participant_role_snapshot": self.participant_role,
                    "participant_role_source_snapshot": self.participant_role_source,
                    "payment_claim_snapshot": self.payment_claim,
                    "payment_claim_source_snapshot": self.payment_claim_source,
                }
            )
            return values
        version = self.env[
            "l10n.id.payroll.pph21.statutory.year"
        ]._get_active_version(self.tax_year)
        # PMK 168/2023 Article 5(1)(f), Article 12(6), Article 16(4), and
        # Annex II.V apply Article 17 to the full activity award gross.
        article17_values = version._l10n_id_pph21_calculate_article17(gross_amount)
        multiplier = 1.2 if classification.tax_id_state == "no_valid_tax_id" else 1.0
        tax_amount_before_multiplier = currency.round(article17_values["tax_due"])
        withholding_amount = currency.round(tax_amount_before_multiplier * multiplier)
        return {
            "employer_mapping_id": mapping.id,
            "employer_npwp_snapshot": normalize_npwp(mapping.employer_id.npwp),
            "nitku_snapshot": mapping.nitku,
            "taxable_gross": gross_amount,
            "taxable_base": article17_values["taxable_base"],
            "calculation_method": "article17_full",
            "tax_id_multiplier": multiplier,
            "tax_amount_before_multiplier": tax_amount_before_multiplier,
            "withholding_amount": withholding_amount,
            "result_amount": -withholding_amount,
            "statutory_version_id": version.id,
            "statutory_version_code": version.code,
            "legal_basis_snapshot": (
                "PMK 168/2023 Article 5(1)(f), Article 12(6), Article 16(4), "
                "and Annex II.V"
            ),
            "recipient_partner_snapshot_id": classification.partner_id.id,
            "classification_employer_snapshot_id": classification.employer_id.id,
            "classification_tax_year_snapshot": classification.tax_year,
            "recipient_category_snapshot": classification.recipient_category,
            "residency_scope_snapshot": classification.residency_scope,
            "payment_pattern_snapshot": classification.payment_pattern,
            "residency_source_snapshot": classification.residency_source,
            "recipient_category_source_snapshot": (
                classification.recipient_category_source
            ),
            "payment_pattern_source_snapshot": classification.payment_pattern_source,
            "tax_id_state_snapshot": classification.tax_id_state,
            "tax_id_type_snapshot": classification.tax_id_type or False,
            "tax_id_number_snapshot": classification.tax_id_number or False,
            "tax_id_source_snapshot": classification.tax_id_source,
            "payment_reference_snapshot": self.payment_reference,
            "payment_date_snapshot": self.payment_date,
            "gross_amount_snapshot": gross_amount,
            "activity_title_snapshot": self.activity_title,
            "activity_date_snapshot": self.activity_date,
            "activity_source_snapshot": self.activity_source,
            "participant_role_snapshot": self.participant_role,
            "participant_role_source_snapshot": self.participant_role_source,
            "payment_claim_snapshot": self.payment_claim,
            "payment_claim_source_snapshot": self.payment_claim_source,
        }

    def _validate_tax_id(self, classification):
        if not (classification.tax_id_source or "").strip():
            raise UserError(
                self.env._(
                    "Record the reviewed tax ID evidence before calculating "
                    "activity-participant withholding."
                )
            )
        if classification.tax_id_state == "valid":
            if not classification.tax_id_type or not (
                classification.tax_id_number or ""
            ).strip():
                raise UserError(
                    self.env._(
                        "Review the recipient's tax ID type and number before "
                        "calculating."
                    )
                )
            number = classification.tax_id_number
            if classification.tax_id_type == "nik":
                if not (number.isascii() and number.isdigit() and len(number) == 16):
                    raise UserError(
                        self.env._("The reviewed recipient NIK must contain 16 digits.")
                    )
            elif not normalize_npwp(number):
                raise UserError(
                    self.env._(
                        "The reviewed recipient NPWP has an unsupported number format."
                    )
                )
        elif classification.tax_id_state != "no_valid_tax_id":
            raise UserError(
                self.env._(
                    "Review the recipient's tax ID before calculating withholding."
                )
            )

    def _check_same_payer_permanent_employee(self, employer):
        self.ensure_one()
        # PPh employer scope can span branches; inspect only this contact's profile
        # and return no employee details in the payment result or error message.
        Employee = self.env["hr.employee"].sudo()
        employees = Employee.search(
            [
                ("work_contact_id", "=", self.partner_id.id),
                ("active", "=", True),
            ]
        )
        if not employees:
            return
        mapping_model = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ].sudo()
        mappings = mapping_model.search(
            [
                ("company_id", "in", employees.company_id.ids),
                ("employer_id", "=", employer.id),
                ("date_start", "<=", self.payment_date),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", self.payment_date),
            ]
        )
        same_payer_employees = employees.filtered(
            lambda employee: employee.company_id in mappings.company_id
        )
        if not same_payer_employees:
            return
        permanent_profiles = self.env[
            "l10n.id.payroll.pph21.employee.profile"
        ].sudo().search(
            [
                ("employee_id", "in", same_payer_employees.ids),
                ("tax_year", "=", self.tax_year),
                ("employee_category", "=", "permanent"),
            ],
            limit=1,
        )
        if permanent_profiles:
            raise UserError(
                self.env._(
                    "This recipient is a permanent employee of this PPh 21 payer. "
                    "Add the activity award to the employee payslip for this tax "
                    "period; standalone activity-participant withholding is blocked "
                    "until it is combined in that employee route."
                )
            )

    def _validate_calculated_inputs(self):
        self.ensure_one()
        classification = self.classification_id
        if (
            classification.partner_id != self.recipient_partner_snapshot_id
            or classification.company_id != self.company_id
            or classification.employer_id != self.classification_employer_snapshot_id
            or classification.tax_year != self.classification_tax_year_snapshot
        ):
            raise UserError(
                self.env._(
                    "The recipient, company, employer, or tax year changed after "
                    "calculation; recalculate the payment before confirming it."
                )
            )
        classification_values = {
            "recipient_category_snapshot": classification.recipient_category,
            "residency_scope_snapshot": classification.residency_scope,
            "payment_pattern_snapshot": classification.payment_pattern,
            "residency_source_snapshot": classification.residency_source,
            "recipient_category_source_snapshot": (
                classification.recipient_category_source
            ),
            "payment_pattern_source_snapshot": classification.payment_pattern_source,
            "tax_id_state_snapshot": classification.tax_id_state,
            "tax_id_type_snapshot": classification.tax_id_type or False,
            "tax_id_number_snapshot": classification.tax_id_number or False,
            "tax_id_source_snapshot": classification.tax_id_source,
        }
        input_values = {
            "payment_reference_snapshot": self.payment_reference,
            "payment_date_snapshot": self.payment_date,
            "gross_amount_snapshot": self.company_id.currency_id.round(
                self.gross_amount
            ),
            "activity_title_snapshot": self.activity_title,
            "activity_date_snapshot": self.activity_date,
            "activity_source_snapshot": self.activity_source,
            "participant_role_snapshot": self.participant_role,
            "participant_role_source_snapshot": self.participant_role_source,
            "payment_claim_snapshot": self.payment_claim,
            "payment_claim_source_snapshot": self.payment_claim_source,
        }
        if any(
            self[field_name] != value
            for field_name, value in {**classification_values, **input_values}.items()
        ):
            raise UserError(
                self.env._(
                    "The activity payment or recipient classification changed after "
                    "calculation; recalculate the payment before confirming it."
                )
            )
