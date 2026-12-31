from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .npwp import normalize_npwp

_SERVICE_PAYMENT_ACTION_TOKEN = object()

_CALCULATED_FIELDS = {
    "employer_mapping_id",
    "employer_npwp_snapshot",
    "nitku_snapshot",
    "service_gross_base",
    "taxable_base",
    "calculation_method",
    "tax_id_multiplier",
    "tax_amount_before_multiplier",
    "withholding_amount",
    "result_amount",
    "statutory_version_id",
    "statutory_version_code",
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
    "calculated_by_id",
    "calculated_at",
    "confirmed_by_id",
    "confirmed_at",
}
_PAYMENT_INPUT_FIELDS = {
    "classification_id",
    "company_id",
    "payment_date",
    "payment_reference",
    "service_kind",
    "gross_amount",
    "employee_compensation_amount",
    "employee_contract_evidence",
    "employee_payroll_evidence",
    "materials_amount",
    "materials_invoice_evidence",
    "third_party_service_amount",
    "third_party_separated_in_agreement",
    "third_party_invoice_evidence",
    "third_party_agreement_evidence",
    "third_party_payment_evidence",
}


class L10nIdPayrollPph21RecipientClassification(models.Model):
    _inherit = "l10n.id.payroll.pph21.recipient.classification"

    name = fields.Char(compute="_compute_name")
    route_state = fields.Selection(
        selection_add=[
            ("bukan_pegawai_service_payment", "Bukan Pegawai Service Payment")
        ],
        ondelete={"bukan_pegawai_service_payment": "set default"},
    )
    tax_id_state = fields.Selection(
        [
            ("not_reviewed", "Not Reviewed"),
            ("valid", "Valid NIK/NPWP"),
            ("no_valid_tax_id", "No Valid Tax ID"),
        ],
        string="Tax ID Review",
        default="not_reviewed",
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_type = fields.Selection(
        [("nik", "NIK"), ("npwp", "NPWP")],
        string="Tax ID Type",
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_number = fields.Char(
        string="NIK/NPWP",
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_source = fields.Char(
        string="Tax ID Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )

    @api.depends("partner_id.name", "employer_id.name", "tax_year")
    def _compute_name(self):
        for classification in self:
            classification.name = self.env._(
                "%(recipient)s - %(employer)s - %(year)s",
                recipient=classification.partner_id.display_name,
                employer=classification.employer_id.display_name,
                year=classification.tax_year,
            )

    @api.depends(
        "residency_scope",
        "recipient_category",
        "payment_pattern",
        "residency_source",
        "recipient_category_source",
        "payment_pattern_source",
    )
    def _compute_route_state(self):
        super()._compute_route_state()
        for classification in self:
            if (
                classification.review_state == "reviewed"
                and classification.residency_scope == "domestic_resident"
                and classification.recipient_category == "bukan_pegawai"
            ):
                classification.route_state = "bukan_pegawai_service_payment"
                classification.block_reason = (
                    "Use a Bukan Pegawai service-payment record for the "
                    "supported Article 17 route."
                )

    @api.constrains("tax_id_state", "tax_id_type", "tax_id_number")
    def _check_tax_id_review(self):
        for classification in self:
            has_tax_id_type = bool(classification.tax_id_type)
            has_tax_id_number = bool(
                classification.tax_id_number
                and classification.tax_id_number.strip()
            )
            if classification.tax_id_state == "valid" and not (
                has_tax_id_type and has_tax_id_number
            ):
                raise ValidationError(
                    self.env._(
                        "A valid recipient tax ID review requires its type and "
                        "number."
                    )
                )
            if classification.tax_id_state in ("not_reviewed", "no_valid_tax_id") and (
                has_tax_id_type or has_tax_id_number
            ):
                raise ValidationError(
                    self.env._(
                        "Clear the recipient tax ID type and number unless the "
                        "review state is valid."
                    )
                )


class L10nIdPayrollPph21BukanPegawaiPayment(models.Model):
    _name = "l10n.id.payroll.pph21.bukan.pegawai.payment"
    _description = "Bukan Pegawai PPh 21 Service Payment"
    _order = "payment_date desc, id desc"
    _check_company_auto = True

    _CALCULATION_METHODS = [("article17_half", "Article 17 on Half Service Gross")]
    _SERVICE_KINDS = [
        ("catering", "Catering Service"),
        (
            "other_service",
            "Other Service (Excluding Catering and Hospital Physician Services)",
        ),
        ("hospital_physician", "Physician Service Paid Through a Hospital or Clinic"),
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
        help=(
            "This route supports one aggregate payment per recipient and PPh 21 "
            "tax period. Combine the period's service gross and documented "
            "exclusions in this record."
        ),
    )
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
    service_kind = fields.Selection(_SERVICE_KINDS, required=True)
    gross_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    employee_compensation_amount = fields.Monetary(
        string="Recipient's Employee Compensation Included",
        currency_field="currency_id",
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employee_contract_evidence = fields.Char(
        string="Employee Contract Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    employee_payroll_evidence = fields.Char(
        string="Employee Payroll Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    materials_amount = fields.Monetary(
        string="Materials Included",
        currency_field="currency_id",
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    materials_invoice_evidence = fields.Char(
        string="Materials Purchase Invoice Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    third_party_service_amount = fields.Monetary(
        string="Third-Party Service Payment Included",
        currency_field="currency_id",
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
        help=(
            "This amount is excluded only when the written agreement separates "
            "it and the invoice and onward payment are evidenced."
        ),
    )
    third_party_separated_in_agreement = fields.Boolean(
        string="Third-Party Amount Separated in Written Agreement",
        groups="l10n_id_payroll.group_pph21_user",
    )
    third_party_invoice_evidence = fields.Char(
        string="Third-Party Invoice Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    third_party_agreement_evidence = fields.Char(
        string="Third-Party Written Agreement Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    third_party_payment_evidence = fields.Char(
        string="Third-Party Payment Evidence",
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
    service_gross_base = fields.Monetary(
        string="Supported Service Gross",
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    taxable_base = fields.Monetary(
        string="50% Taxable Base",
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
    _unique_recipient_period = models.UniqueIndex(
        "(partner_id, employer_id, tax_period)",
        "A Bukan Pegawai recipient can have one aggregate payment per withholding "
        "employer and PPh 21 tax period.",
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
                        "The Bukan Pegawai recipient classification must belong to "
                        "the paying company."
                    )
                )

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            if values.get("state", "draft") != "draft" or any(
                values.get(field_name)
                for field_name in _CALCULATED_FIELDS
            ):
                raise UserError(
                    self.env._(
                        "A Bukan Pegawai payment starts as a draft; calculate and "
                        "confirm it through the payment actions."
                    )
                )
            values["state"] = "draft"
        return vals_list

    def write(self, values):
        action_write = (
            self.env.context.get("l10n_id_pph21_service_payment_action_token")
            is _SERVICE_PAYMENT_ACTION_TOKEN
        )
        if not action_write and (
            "state" in values or _CALCULATED_FIELDS.intersection(values)
        ):
            raise UserError(
                self.env._("Payment results and state are set by the payment actions.")
            )
        if not action_write and self.filtered(
            lambda payment: payment.state == "confirmed"
        ):
            raise UserError(
                self.env._("A confirmed Bukan Pegawai payment cannot be changed.")
            )
        if not action_write and _PAYMENT_INPUT_FIELDS.intersection(values):
            values = dict(values)
            values.update(
                {
                    "state": "draft",
                    **{field_name: False for field_name in _CALCULATED_FIELDS},
                    "service_gross_base": 0,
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
                    "A calculated or confirmed Bukan Pegawai payment cannot be "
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
                self.env._("A confirmed Bukan Pegawai payment cannot be recalculated.")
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
            l10n_id_pph21_service_payment_action_token=_SERVICE_PAYMENT_ACTION_TOKEN
        ).write(values)
        return True

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        self._check_pph21_user()
        if self.state != "calculated":
            raise UserError(
                self.env._("Calculate the Bukan Pegawai payment before confirming it.")
            )
        self._validate_calculated_classification()
        mapping = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ]._resolve_and_lock_for_period(
            self.company_id,
            self.payment_date,
            self.payment_date,
        )
        if (
            mapping.id != self.employer_mapping_id.id
            or normalize_npwp(mapping.employer_id.npwp)
            != self.employer_npwp_snapshot
            or mapping.nitku != self.nitku_snapshot
        ):
            raise UserError(
                self.env._(
                    "The employer mapping changed after calculation; recalculate "
                    "the payment before confirming it."
                )
            )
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
            l10n_id_pph21_service_payment_action_token=_SERVICE_PAYMENT_ACTION_TOKEN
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
                self.env._("Only a PPh 21 officer can process Bukan Pegawai payments.")
            )

    def _get_calculation_values(self):
        self.ensure_one()
        classification = self.classification_id
        classification.check_access("read")
        if (
            not self.company_id
            or not self.payment_date
            or not (self.payment_reference or "").strip()
        ):
            raise UserError(
                self.env._(
                    "Set the paying company, payment date, and payment reference."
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
        if (
            classification.recipient_category != "bukan_pegawai"
            or classification.residency_scope != "domestic_resident"
            or classification.route_state != "bukan_pegawai_service_payment"
        ):
            raise UserError(
                self.env._(
                    "Only a reviewed domestic-resident Bukan Pegawai classification "
                    "has a supported Bukan Pegawai service-payment route."
                )
            )
        if classification.partner_id.is_company:
            raise UserError(
                self.env._("Bukan Pegawai must be an individual recipient.")
            )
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
                self.env._("The service payment gross amount must be positive.")
            )
        excluded_amount = self._get_supported_exclusions(currency)
        service_gross_base = currency.round(gross_amount - excluded_amount)
        if currency.compare_amounts(service_gross_base, 0) < 0:
            raise UserError(
                self.env._(
                    "Supported exclusions cannot exceed the service payment gross."
                )
            )
        self._check_period_payment_is_unique()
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
        version = self.env[
            "l10n.id.payroll.pph21.statutory.year"
        ]._get_active_version(self.tax_year)
        # PMK 168/2023 Arts. 12(3)-(5) and 16(3) define this service base and method.
        taxable_values = version._l10n_id_pph21_calculate_article17(
            service_gross_base * 0.5
        )
        multiplier = 1.2 if classification.tax_id_state == "no_valid_tax_id" else 1.0
        tax_amount_before_multiplier = currency.round(taxable_values["tax_due"])
        withholding_amount = currency.round(tax_amount_before_multiplier * multiplier)
        return {
            "employer_mapping_id": mapping.id,
            "employer_npwp_snapshot": normalize_npwp(mapping.employer_id.npwp),
            "nitku_snapshot": mapping.nitku,
            "recipient_partner_snapshot_id": classification.partner_id.id,
            "classification_employer_snapshot_id": classification.employer_id.id,
            "classification_tax_year_snapshot": classification.tax_year,
            "service_gross_base": service_gross_base,
            "taxable_base": taxable_values["taxable_base"],
            "calculation_method": "article17_half",
            "tax_id_multiplier": multiplier,
            "tax_amount_before_multiplier": tax_amount_before_multiplier,
            "withholding_amount": withholding_amount,
            "result_amount": -withholding_amount,
            "statutory_version_id": version.id,
            "statutory_version_code": version.code,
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

    def _validate_tax_id(self, classification):
        if not (classification.tax_id_source or "").strip():
            raise UserError(
                self.env._(
                    "Record the reviewed tax ID evidence before calculating "
                    "withholding."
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
                        self.env._(
                            "The reviewed recipient NIK must contain 16 digits."
                        )
                    )
            elif not normalize_npwp(number):
                raise UserError(
                    self.env._(
                        "The reviewed recipient NPWP has an unsupported number "
                        "format."
                    )
                )
        elif classification.tax_id_state != "no_valid_tax_id":
            raise UserError(
                self.env._(
                    "Review the recipient's tax ID before calculating withholding."
                )
            )

    def _get_supported_exclusions(self, currency):
        self.ensure_one()
        if self.service_kind not in {
            "catering",
            "other_service",
            "hospital_physician",
        }:
            raise UserError(
                self.env._("This Bukan Pegawai service arrangement is not supported.")
            )
        amounts = {
            "employee compensation": currency.round(self.employee_compensation_amount),
            "materials": currency.round(self.materials_amount),
            "third-party service": currency.round(self.third_party_service_amount),
        }
        if any(currency.compare_amounts(amount, 0) < 0 for amount in amounts.values()):
            raise UserError(
                self.env._("Supported exclusion amounts cannot be negative.")
            )
        if self.service_kind == "catering" and any(
            currency.compare_amounts(amount, 0) > 0 for amount in amounts.values()
        ):
            raise UserError(
                self.env._(
                    "Catering service gross is the full amount paid; the listed "
                    "exclusions are supported only for other services."
                )
            )
        if self.service_kind == "hospital_physician":
            raise UserError(
                self.env._(
                    "Physician services paid by patients through a hospital or "
                    "clinic use a separate statutory gross basis and are not "
                    "supported by this service-payment route."
                )
            )
        if self.service_kind == "other_service":
            third_party_amount = amounts["third-party service"]
            third_party_agreement_evidence = (
                self.third_party_agreement_evidence or ""
            ).strip()
            if currency.compare_amounts(third_party_amount, 0) > 0:
                if not third_party_agreement_evidence:
                    raise UserError(
                        self.env._(
                            "Record the written agreement and review whether the "
                            "third-party amount is separately stated."
                        )
                    )
                if self.third_party_separated_in_agreement:
                    if not (
                        (self.third_party_invoice_evidence or "").strip()
                        and (self.third_party_payment_evidence or "").strip()
                    ):
                        raise UserError(
                            self.env._(
                                "Record third-party invoice and onward payment "
                                "evidence before excluding its service amount."
                            )
                        )
                else:
                    amounts["third-party service"] = 0
            evidence = {
                "employee compensation": (
                    amounts["employee compensation"],
                    (self.employee_contract_evidence or "").strip(),
                    (self.employee_payroll_evidence or "").strip(),
                    "employee contract and payroll evidence",
                ),
                "materials": (
                    amounts["materials"],
                    (self.materials_invoice_evidence or "").strip(),
                    "purchase invoice evidence",
                ),
                "third-party service": (
                    amounts["third-party service"],
                    (self.third_party_invoice_evidence or "").strip(),
                    (self.third_party_payment_evidence or "").strip(),
                    "third-party invoice and payment evidence",
                ),
            }
            for category, values in evidence.items():
                amount, *references, required_evidence = values
                if currency.compare_amounts(amount, 0) > 0 and not all(references):
                    raise UserError(
                        self.env._(
                            "Record %(evidence)s before excluding %(category)s from "
                            "the service gross.",
                            evidence=required_evidence,
                            category=category,
                        )
                    )
        total = currency.round(sum(amounts.values()))
        if currency.compare_amounts(total, self.gross_amount) > 0:
            raise UserError(
                self.env._(
                    "Supported exclusions cannot exceed the service payment gross."
                )
            )
        return total

    def _check_period_payment_is_unique(self):
        self.ensure_one()
        duplicate = self.search(
            [
                ("id", "!=", self.id),
                ("partner_id", "=", self.partner_id.id),
                ("employer_id", "=", self.employer_id.id),
                ("tax_period", "=", self.tax_period),
            ],
            limit=1,
        )
        if duplicate:
            raise UserError(
                self.env._(
                    "This route supports one aggregate Bukan Pegawai payment per "
                    "recipient and tax period. Combine the period's service gross "
                    "and exclusions in one payment record."
                )
            )

    def _validate_calculated_classification(self):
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
        current_values = {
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
        if any(
            self[field_name] != value
            for field_name, value in current_values.items()
        ):
            raise UserError(
                self.env._(
                    "The recipient classification changed after calculation; "
                    "recalculate the payment before confirming it."
                )
            )
