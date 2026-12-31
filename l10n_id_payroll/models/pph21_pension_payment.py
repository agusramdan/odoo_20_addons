import re
from datetime import date

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .npwp import normalize_npwp

_PENSION_PAYMENT_ACTION_TOKEN = object()

_PENSION_PAYMENT_INPUT_FIELDS = {
    "profile_id",
    "classification_id",
    "company_id",
    "employee_id",
    "payment_type",
    "payment_reference",
    "payment_date",
    "source_evidence",
    "gross_amount",
    "withdrawal_program_name",
    "withdrawal_source_evidence",
    "current_employment_evidence",
    "religious_contribution_claimed",
    "religious_contribution_amount",
    "religious_contribution_paid_through_payer",
    "religious_contribution_payment_evidence",
    "religious_contribution_recipient_name",
    "religious_contribution_recipient_npwp",
    "religious_contribution_recipient_authorized",
    "religious_contribution_recipient_authorization_evidence",
    "religious_contribution_obligation_amount",
    "religious_contribution_obligation_evidence",
    "religious_contribution_no_fiscal_loss_reviewed",
    "religious_contribution_no_fiscal_loss_evidence",
}

_PENSION_PAYMENT_RESULT_FIELDS = {
    "employer_mapping_id",
    "employer_npwp_snapshot",
    "nitku_snapshot",
    "calculation_method",
    "is_final_period_snapshot",
    "ter_category",
    "ter_rate_percent",
    "taxable_gross",
    "taxable_base",
    "pension_cost_amount",
    "religious_contribution_claimed_amount",
    "religious_contribution_eligible_amount",
    "religious_contribution_deductible_amount",
    "annual_taxable_gross",
    "annual_permitted_deduction",
    "annual_net_income",
    "annualized_net_income",
    "taxable_amount",
    "tax_subject_months",
    "prior_withholding_amount",
    "ptkp_code_snapshot",
    "ptkp_source_snapshot",
    "ptkp_review_state_snapshot",
    "ptkp_amount_snapshot",
    "tax_id_multiplier",
    "tax_amount_before_multiplier",
    "withholding_amount",
    "result_amount",
    "statutory_version_id",
    "statutory_version_code",
    "legal_basis_snapshot",
    "recipient_partner_snapshot_id",
    "classification_id_snapshot",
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
    "pension_provider_name_snapshot",
    "pension_provider_reference_snapshot",
    "pension_provider_npwp_snapshot",
    "pension_provider_source_snapshot",
    "pension_profile_id_snapshot",
    "pension_period_start_date_snapshot",
    "pension_period_end_date_snapshot",
    "tax_subject_start_date_snapshot",
    "tax_subject_end_date_snapshot",
    "payment_type_snapshot",
    "payment_reference_snapshot",
    "payment_date_snapshot",
    "gross_amount_snapshot",
    "source_evidence_snapshot",
    "employee_id_snapshot",
    "withdrawal_program_name_snapshot",
    "withdrawal_source_evidence_snapshot",
    "current_employment_evidence_snapshot",
    "religious_contribution_claimed_snapshot",
    "religious_contribution_amount_snapshot",
    "religious_contribution_paid_through_payer_snapshot",
    "religious_contribution_payment_evidence_snapshot",
    "religious_contribution_recipient_name_snapshot",
    "religious_contribution_recipient_npwp_snapshot",
    "religious_contribution_recipient_authorized_snapshot",
    "religious_contribution_recipient_authorization_evidence_snapshot",
    "religious_contribution_obligation_amount_snapshot",
    "religious_contribution_obligation_evidence_snapshot",
    "religious_contribution_no_fiscal_loss_evidence_snapshot",
    "religious_contribution_no_fiscal_loss_reviewed_snapshot",
    "calculated_by_id",
    "calculated_at",
    "confirmed_by_id",
    "confirmed_at",
}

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


class L10nIdPayrollPph21RecipientClassification(models.Model):
    _inherit = "l10n.id.payroll.pph21.recipient.classification"

    route_state = fields.Selection(
        selection_add=[
            ("periodic_pension", "Periodic Pension Payment"),
            ("pension_withdrawal", "Pension Benefit Withdrawal"),
        ],
        ondelete={
            "periodic_pension": "set default",
            "pension_withdrawal": "set default",
        },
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
            if classification.review_state != "reviewed":
                continue
            if classification.residency_scope != "domestic_resident":
                continue
            if classification.recipient_category == "ongoing_pension_income":
                if classification.payment_pattern == "monthly":
                    classification.route_state = "periodic_pension"
                    classification.block_reason = (
                        "Use the periodic pension payment workflow for a reviewed "
                        "domestic-resident pensioner."
                    )
                else:
                    classification.route_state = "unsupported"
                    classification.block_reason = (
                        "Periodic pension income is supported only for a monthly "
                        "payment pattern."
                    )
            elif (
                classification.recipient_category
                == "pension_benefit_withdrawal_during_employment"
            ):
                if classification.payment_pattern == "one_time":
                    classification.route_state = "pension_withdrawal"
                    classification.block_reason = (
                        "Use the employee pension-benefit withdrawal workflow with "
                        "the full withdrawal gross."
                    )
                else:
                    classification.route_state = "unsupported"
                    classification.block_reason = (
                        "A pension-benefit withdrawal is supported only as a "
                        "one-time payment."
                    )


class L10nIdPayrollPph21PensionProfile(models.Model):
    _name = "l10n.id.payroll.pph21.pension.profile"
    _description = "PPh 21 Pension Tax Profile"
    _rec_name = "name"
    _order = "partner_id, employer_id, tax_year desc, pension_provider_reference"

    name = fields.Char(compute="_compute_name")
    partner_id = fields.Many2one(
        "res.partner",
        string="Payee",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer",
        string="Periodic Pension Payer",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_year = fields.Integer(required=True, index=True)
    tax_subject_start_date = fields.Date(
        string="Tax Obligation Start Date",
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_subject_end_date = fields.Date(
        string="Tax Obligation End Date",
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    pension_period_start_date = fields.Date(
        string="Pension Period Start Date",
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    pension_period_end_date = fields.Date(
        string="Pension Period End Date",
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    pension_provider_name = fields.Char(
        string="Pension Provider",
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    pension_provider_reference = fields.Char(
        string="Provider Reference",
        required=True,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    pension_provider_npwp = fields.Char(
        string="Provider NPWP",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pension_provider_source = fields.Char(
        string="Provider Evidence",
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    ptkp_code = fields.Char(
        string="PTKP Code",
        groups="l10n_id_payroll.group_pph21_user",
    )
    ptkp_review_state = fields.Selection(
        [("not_reviewed", "Not Reviewed"), ("reviewed", "Reviewed")],
        string="PTKP Review",
        required=True,
        default="not_reviewed",
        groups="l10n_id_payroll.group_pph21_user",
    )
    ptkp_source = fields.Char(
        string="PTKP Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_state = fields.Selection(
        [
            ("not_reviewed", "Not Reviewed"),
            ("valid", "Valid NIK/NPWP"),
            ("no_valid_tax_id", "No Valid Tax ID"),
        ],
        string="Tax ID Review",
        required=True,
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
    withholding_multiplier = fields.Float(
        compute="_compute_withholding_multiplier",
        store=True,
        digits=(16, 4),
    )

    _unique_pension_profile = models.Constraint(
        "UNIQUE(partner_id, employer_id, tax_year, pension_provider_reference)",
        "A payee can have only one pension tax profile per payer, provider, and year.",
    )
    _valid_tax_year = models.Constraint(
        "CHECK (tax_year >= 1900 AND tax_year <= 9999)",
        "The PPh 21 tax year must be a valid calendar year.",
    )

    @api.depends("partner_id.name", "employer_id.name", "tax_year", "pension_provider_reference")
    def _compute_name(self):
        for profile in self:
            profile.name = self.env._(
                "%(payee)s - %(payer)s - %(provider)s - %(year)s",
                payee=profile.partner_id.display_name,
                payer=profile.employer_id.display_name,
                provider=profile.pension_provider_reference or "",
                year=profile.tax_year,
            )

    @api.depends("tax_id_state")
    def _compute_withholding_multiplier(self):
        for profile in self:
            profile.withholding_multiplier = (
                1.2 if profile.tax_id_state == "no_valid_tax_id" else 1.0
            )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            tax_year = values.get("tax_year")
            if tax_year:
                values.setdefault("tax_subject_start_date", date(tax_year, 1, 1))
                values.setdefault("tax_subject_end_date", date(tax_year, 12, 31))
                values.setdefault("pension_period_start_date", date(tax_year, 1, 1))
                values.setdefault("pension_period_end_date", date(tax_year, 12, 31))
            for field_name in (
                "ptkp_code",
                "ptkp_source",
                "tax_id_number",
                "tax_id_source",
                "pension_provider_name",
                "pension_provider_reference",
                "pension_provider_npwp",
                "pension_provider_source",
            ):
                if values.get(field_name):
                    values[field_name] = str(values[field_name]).strip()
        return super().create(vals_list)

    def write(self, values):
        values = dict(values)
        if values.get("pension_provider_reference"):
            values["pension_provider_reference"] = str(
                values["pension_provider_reference"]
            ).strip()
        identity_fields = {
            "partner_id",
            "employer_id",
            "tax_year",
            "pension_provider_reference",
        }
        changed_identity_fields = identity_fields.intersection(values)
        if changed_identity_fields:
            changed_profiles = self.filtered(
                lambda profile: any(
                    (
                        profile[field_name].id or False
                        if self._fields[field_name].type == "many2one"
                        else profile[field_name]
                    )
                    != values[field_name]
                    for field_name in changed_identity_fields
                )
            )
            confirmed_profiles = changed_profiles.filtered(
                lambda profile: self.env[
                    "l10n.id.payroll.pph21.pension.payment"
                ].sudo().search_count(
                    [("profile_id", "=", profile.id), ("state", "=", "confirmed")]
                )
            )
            if confirmed_profiles:
                raise UserError(
                    self.env._(
                        "A confirmed pension profile's payee, payer, provider, and "
                        "year identity cannot change. Create a new pension profile "
                        "for a corrected identity."
                    )
                )
        for field_name in (
            "ptkp_code",
            "ptkp_source",
            "tax_id_number",
            "tax_id_source",
            "pension_provider_name",
            "pension_provider_reference",
            "pension_provider_npwp",
            "pension_provider_source",
        ):
            if values.get(field_name):
                values[field_name] = str(values[field_name]).strip()
        return super().write(values)

    @api.constrains(
        "partner_id",
        "tax_year",
        "tax_subject_start_date",
        "tax_subject_end_date",
        "pension_period_start_date",
        "pension_period_end_date",
    )
    def _check_profile_periods(self):
        for profile in self:
            if profile.partner_id.is_company:
                raise ValidationError(
                    self.env._("A pension recipient must be an individual payee.")
                )
            if not 1900 <= profile.tax_year <= 9999:
                raise ValidationError(
                    self.env._("The PPh 21 tax year must be a valid calendar year.")
                )
            year_start = date(profile.tax_year, 1, 1)
            year_end = date(profile.tax_year, 12, 31)
            for start_field, end_field, label in (
                ("tax_subject_start_date", "tax_subject_end_date", "tax obligation"),
                ("pension_period_start_date", "pension_period_end_date", "pension"),
            ):
                start_date = fields.Date.to_date(profile[start_field])
                end_date = fields.Date.to_date(profile[end_field])
                if (
                    not start_date
                    or not end_date
                    or start_date < year_start
                    or end_date > year_end
                    or start_date > end_date
                ):
                    raise ValidationError(
                        self.env._(
                            "The %(label)s period must fall within its tax year and "
                            "be in order.",
                            label=label,
                        )
                    )

    @api.constrains("ptkp_code", "ptkp_review_state", "ptkp_source")
    def _check_reviewed_ptkp(self):
        for profile in self:
            if profile.ptkp_review_state == "reviewed" and not (
                profile.ptkp_code and profile.ptkp_code.strip()
            ):
                raise ValidationError(
                    self.env._("Enter a PTKP code before marking it reviewed.")
                )

    @api.constrains("tax_id_state", "tax_id_type", "tax_id_number")
    def _check_tax_id(self):
        for profile in self:
            has_type = bool(profile.tax_id_type)
            has_number = bool((profile.tax_id_number or "").strip())
            if profile.tax_id_state == "valid" and not (has_type and has_number):
                raise ValidationError(
                    self.env._("A valid tax ID review requires its type and number.")
                )
            if profile.tax_id_state in ("not_reviewed", "no_valid_tax_id") and (
                has_type or has_number
            ):
                raise ValidationError(
                    self.env._(
                        "Clear the tax ID type and number unless the tax ID is valid."
                    )
                )

    @api.constrains("pension_provider_npwp")
    def _check_provider_npwp(self):
        for profile in self:
            value = (profile.pension_provider_npwp or "").strip()
            if value and not normalize_npwp(value):
                raise ValidationError(
                    self.env._("The pension provider NPWP must contain 15 or 16 digits.")
                )


class L10nIdPayrollPph21Employer(models.Model):
    _inherit = "l10n.id.payroll.pph21.employer"

    def write(self, values):
        values = dict(values)
        if "npwp" in values:
            canonical_npwp = normalize_npwp(values["npwp"])
            self._lock_npwp_identity()
            changed = self.filtered(
                lambda employer: normalize_npwp(employer.npwp) != canonical_npwp
            )
            if changed and self.env[
                "l10n.id.payroll.pph21.pension.payment"
            ].sudo().search_count(
                [
                    ("classification_employer_snapshot_id", "in", changed.ids),
                    ("state", "=", "confirmed"),
                ]
            ):
                raise UserError(
                    self.env._(
                        "The NPWP identity cannot change after a confirmed pension "
                        "payment refers to this employer."
                    )
                )
        return super().write(values)


class L10nIdPayrollPph21PensionPayment(models.Model):
    _name = "l10n.id.payroll.pph21.pension.payment"
    _description = "PPh 21 Pension Payment"
    _order = "payment_date desc, id desc"
    _check_company_auto = True

    _PAYMENT_TYPES = [
        ("periodic_pension", "Periodic Pension Income"),
        ("partial_withdrawal", "Partial Pension Benefit Withdrawal"),
    ]

    profile_id = fields.Many2one(
        "l10n.id.payroll.pph21.pension.profile",
        string="Pension Tax Profile",
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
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
    employee_id = fields.Many2one(
        "hr.employee",
        string="Current Employee",
        ondelete="restrict",
        check_company=True,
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
    payment_type = fields.Selection(
        _PAYMENT_TYPES,
        string="Payment Type",
        required=True,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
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
    source_evidence = fields.Char(
        string="Payment Evidence",
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    gross_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    withdrawal_program_name = fields.Char(
        string="Pension Program",
        groups="l10n_id_payroll.group_pph21_user",
    )
    withdrawal_source_evidence = fields.Char(
        string="Withdrawal Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    current_employment_evidence = fields.Char(
        string="Current Employment Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_claimed = fields.Boolean(
        string="Mandatory Religious Contribution Claimed",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_amount = fields.Monetary(
        string="Mandatory Religious Contribution",
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_paid_through_payer = fields.Boolean(
        string="Paid Through Periodic Pension Payer",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_payment_evidence = fields.Char(
        string="Payment Proof",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_recipient_name = fields.Char(
        string="Receiving Institution",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_recipient_npwp = fields.Char(
        string="Receiving Institution NPWP",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_recipient_authorized = fields.Boolean(
        string="Institution Authorization Reviewed",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_recipient_authorization_evidence = fields.Char(
        string="Institution Authorization Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_obligation_amount = fields.Monetary(
        string="Religious Obligation Amount",
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_obligation_evidence = fields.Char(
        string="Religious Obligation Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_no_fiscal_loss_reviewed = fields.Boolean(
        string="No Fiscal Loss Reviewed",
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_no_fiscal_loss_evidence = fields.Char(
        string="No Fiscal Loss Evidence",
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
    is_final_period = fields.Boolean(compute="_compute_is_final_period", store=True)
    taxable_gross = fields.Monetary(
        string="Taxable Gross",
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    taxable_base = fields.Monetary(
        string="Taxable Base",
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    calculation_method = fields.Selection(
        [
            ("monthly_ter", "Monthly TER on Pension Gross"),
            ("final_reconciliation", "Pension Final Reconciliation"),
            ("article17_full", "Article 17 on Full Withdrawal Gross"),
        ],
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    ter_category = fields.Selection(
        [("a", "A"), ("b", "B"), ("c", "C")],
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    ter_rate_percent = fields.Float(
        digits=(16, 4),
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    pension_cost_amount = fields.Monetary(
        string="Permitted Pension Cost",
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_claimed_amount = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_eligible_amount = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    religious_contribution_deductible_amount = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    annual_taxable_gross = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    annual_permitted_deduction = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    annual_net_income = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    annualized_net_income = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    taxable_amount = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_subject_months = fields.Integer(readonly=True)
    prior_withholding_amount = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    ptkp_code_snapshot = fields.Char(
        readonly=True, groups="l10n_id_payroll.group_pph21_user"
    )
    ptkp_source_snapshot = fields.Char(
        readonly=True, groups="l10n_id_payroll.group_pph21_user"
    )
    ptkp_review_state_snapshot = fields.Char(
        readonly=True, groups="l10n_id_payroll.group_pph21_user"
    )
    ptkp_amount_snapshot = fields.Monetary(
        currency_field="currency_id",
        readonly=True,
        default=0,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_multiplier = fields.Float(
        readonly=True,
        default=0,
        digits=(16, 4),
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
        "l10n.id.payroll.pph21.statutory.year",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    statutory_version_code = fields.Char(
        readonly=True, groups="l10n_id_payroll.group_pph21_user"
    )
    legal_basis_snapshot = fields.Char(
        readonly=True, groups="l10n_id_payroll.group_pph21_user"
    )
    employer_npwp_snapshot = fields.Char(
        readonly=True, groups="l10n_id_payroll.group_pph21_user"
    )
    nitku_snapshot = fields.Char(
        readonly=True, groups="l10n_id_payroll.group_pph21_user"
    )
    recipient_partner_snapshot_id = fields.Many2one(
        "res.partner", readonly=True, ondelete="restrict"
    )
    classification_id_snapshot = fields.Many2one(
        "l10n.id.payroll.pph21.recipient.classification",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    classification_employer_snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    classification_tax_year_snapshot = fields.Integer(readonly=True)
    recipient_category_snapshot = fields.Char(readonly=True)
    residency_scope_snapshot = fields.Char(readonly=True)
    payment_pattern_snapshot = fields.Char(readonly=True)
    residency_source_snapshot = fields.Char(readonly=True)
    recipient_category_source_snapshot = fields.Char(readonly=True)
    payment_pattern_source_snapshot = fields.Char(readonly=True)
    tax_id_state_snapshot = fields.Char(readonly=True)
    tax_id_type_snapshot = fields.Char(readonly=True)
    tax_id_number_snapshot = fields.Char(readonly=True)
    tax_id_source_snapshot = fields.Char(readonly=True)
    pension_provider_name_snapshot = fields.Char(readonly=True)
    pension_provider_reference_snapshot = fields.Char(readonly=True)
    pension_provider_npwp_snapshot = fields.Char(readonly=True)
    pension_provider_source_snapshot = fields.Char(readonly=True)
    pension_profile_id_snapshot = fields.Many2one(
        "l10n.id.payroll.pph21.pension.profile",
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pension_period_start_date_snapshot = fields.Date(readonly=True)
    pension_period_end_date_snapshot = fields.Date(readonly=True)
    tax_subject_start_date_snapshot = fields.Date(readonly=True)
    tax_subject_end_date_snapshot = fields.Date(readonly=True)
    payment_type_snapshot = fields.Char(readonly=True)
    payment_reference_snapshot = fields.Char(readonly=True)
    payment_date_snapshot = fields.Date(readonly=True)
    gross_amount_snapshot = fields.Monetary(
        currency_field="currency_id", readonly=True, default=0
    )
    source_evidence_snapshot = fields.Char(readonly=True)
    employee_id_snapshot = fields.Many2one("hr.employee", readonly=True, ondelete="restrict")
    withdrawal_program_name_snapshot = fields.Char(readonly=True)
    withdrawal_source_evidence_snapshot = fields.Char(readonly=True)
    current_employment_evidence_snapshot = fields.Char(readonly=True)
    religious_contribution_claimed_snapshot = fields.Boolean(readonly=True)
    religious_contribution_amount_snapshot = fields.Monetary(
        currency_field="currency_id", readonly=True, default=0
    )
    religious_contribution_paid_through_payer_snapshot = fields.Boolean(readonly=True)
    religious_contribution_payment_evidence_snapshot = fields.Char(readonly=True)
    religious_contribution_recipient_name_snapshot = fields.Char(readonly=True)
    religious_contribution_recipient_npwp_snapshot = fields.Char(readonly=True)
    religious_contribution_recipient_authorized_snapshot = fields.Boolean(readonly=True)
    religious_contribution_recipient_authorization_evidence_snapshot = fields.Char(
        readonly=True
    )
    religious_contribution_obligation_amount_snapshot = fields.Monetary(
        currency_field="currency_id", readonly=True, default=0
    )
    religious_contribution_obligation_evidence_snapshot = fields.Char(readonly=True)
    religious_contribution_no_fiscal_loss_evidence_snapshot = fields.Char(readonly=True)
    religious_contribution_no_fiscal_loss_reviewed_snapshot = fields.Boolean(readonly=True)
    calculated_by_id = fields.Many2one("res.users", readonly=True)
    calculated_at = fields.Datetime(readonly=True)
    confirmed_by_id = fields.Many2one("res.users", readonly=True)
    confirmed_at = fields.Datetime(readonly=True)

    _unique_payment_reference = models.Constraint(
        "UNIQUE(employer_id, payment_reference)",
        "A pension payment reference must be unique for its PPh 21 payer.",
    )
    _unique_periodic_payment = models.Constraint(
        "UNIQUE(profile_id, payment_type, tax_period)",
        "A payee can have one aggregate periodic pension payment per tax period.",
    )

    @api.depends("payment_date")
    def _compute_tax_period(self):
        for payment in self:
            payment_date = fields.Date.to_date(payment.payment_date)
            payment.tax_period = payment_date.replace(day=1) if payment_date else False
            payment.tax_year = payment_date.year if payment_date else 0

    @api.depends(
        "payment_type",
        "payment_date",
        "profile_id.pension_period_end_date",
        "profile_id.tax_subject_end_date",
    )
    def _compute_is_final_period(self):
        for payment in self:
            payment_date = fields.Date.to_date(payment.payment_date)
            if payment.payment_type != "periodic_pension" or not payment_date:
                payment.is_final_period = False
                continue
            end_dates = [
                fields.Date.to_date(value)
                for value in (
                    payment.profile_id.pension_period_end_date,
                    payment.profile_id.tax_subject_end_date,
                )
                if value
            ]
            final_end = min(end_dates) if end_dates else date(payment_date.year, 12, 31)
            payment.is_final_period = payment_date.month == 12 or (
                payment_date.year == final_end.year
                and payment_date.month == final_end.month
            )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if values.get("state", "draft") != "draft" or any(
                values.get(field_name) for field_name in _PENSION_PAYMENT_RESULT_FIELDS
            ):
                raise UserError(
                    self.env._(
                        "A pension payment starts as a draft; calculate and confirm "
                        "it through the payment actions."
                    )
                )
            values["state"] = "draft"
        return super().create(vals_list)

    def write(self, values):
        action_write = (
            self.env.context.get("l10n_id_pph21_pension_payment_action_token")
            is _PENSION_PAYMENT_ACTION_TOKEN
        )
        if not action_write and (
            "state" in values or _PENSION_PAYMENT_RESULT_FIELDS.intersection(values)
        ):
            raise UserError(
                self.env._("Pension payment results and state are set by payment actions.")
            )
        if not action_write and self.filtered(lambda payment: payment.state == "confirmed"):
            raise UserError(
                self.env._("A confirmed pension payment cannot be changed.")
            )
        if not action_write and _PENSION_PAYMENT_INPUT_FIELDS.intersection(values):
            values = dict(values)
            values.update(
                {
                    "state": "draft",
                    **{field_name: False for field_name in _PENSION_PAYMENT_RESULT_FIELDS},
                    "is_final_period_snapshot": False,
                    "taxable_gross": 0,
                    "taxable_base": 0,
                    "pension_cost_amount": 0,
                    "religious_contribution_claimed_amount": 0,
                    "religious_contribution_eligible_amount": 0,
                    "religious_contribution_deductible_amount": 0,
                    "annual_taxable_gross": 0,
                    "annual_permitted_deduction": 0,
                    "annual_net_income": 0,
                    "annualized_net_income": 0,
                    "taxable_amount": 0,
                    "tax_subject_months": 0,
                    "prior_withholding_amount": 0,
                    "ptkp_amount_snapshot": 0,
                    "tax_id_multiplier": 0,
                    "tax_amount_before_multiplier": 0,
                    "withholding_amount": 0,
                    "result_amount": 0,
                    "gross_amount_snapshot": 0,
                    "religious_contribution_obligation_amount_snapshot": 0,
                }
            )
        return super().write(values)

    def unlink(self):
        if self.filtered(lambda payment: payment.state != "draft"):
            raise UserError(
                self.env._("A calculated or confirmed pension payment cannot be deleted.")
            )
        return super().unlink()

    def action_calculate(self):
        self.ensure_one()
        self.check_access("write")
        self._check_pph21_user()
        if self.state == "confirmed":
            raise UserError(
                self.env._("A confirmed pension payment cannot be recalculated.")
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
            l10n_id_pph21_pension_payment_action_token=_PENSION_PAYMENT_ACTION_TOKEN
        ).write(values)
        return True

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        self._check_pph21_user()
        if self.state != "calculated":
            raise UserError(
                self.env._("Calculate the pension payment before confirming it.")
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
                    "pension payment before confirming it."
                )
            )
        version = self.env[
            "l10n.id.payroll.pph21.statutory.year"
        ]._get_active_version(self.tax_year)
        if version != self.statutory_version_id:
            raise UserError(
                self.env._(
                    "The active PPh 21 statutory table changed after calculation; "
                    "recalculate the pension payment before confirming it."
                )
            )
        mapping.employer_id._lock_npwp_identity()
        self.with_context(
            l10n_id_pph21_pension_payment_action_token=_PENSION_PAYMENT_ACTION_TOKEN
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
                self.env._("Only a PPh 21 officer can process pension payments.")
            )

    def _get_calculation_values(self):
        self.ensure_one()
        classification = self.classification_id
        classification.check_access("read")
        if not self.company_id or not self.payment_date or not (
            self.payment_reference or ""
        ).strip():
            raise UserError(
                self.env._("Set the paying company, payment date, and payment reference.")
            )
        if not (self.source_evidence or "").strip():
            raise UserError(self.env._("Record the source evidence for this payment."))
        if self.tax_year != classification.tax_year:
            raise UserError(
                self.env._("Use a recipient classification reviewed for the payment year.")
            )
        if classification.company_id != self.company_id:
            raise UserError(
                self.env._("The recipient classification belongs to a different company.")
            )
        if classification.review_state != "reviewed":
            raise UserError(
                classification.block_reason
                or self.env._("Review the recipient classification.")
            )
        if classification.partner_id.is_company:
            raise UserError(self.env._("A pension recipient must be an individual payee."))
        if not self.profile_id and self.payment_type == "periodic_pension":
            raise UserError(
                self.env._("Create a reviewed payee-level pension tax profile first.")
            )
        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(self.env._("PPh 21 v1 requires the paying company currency to be IDR."))
        currency = self.company_id.currency_id
        gross_amount = currency.round(self.gross_amount)
        if currency.compare_amounts(gross_amount, 0) <= 0:
            raise UserError(self.env._("The pension payment gross amount must be positive."))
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
        if self.payment_type == "periodic_pension":
            return self._get_periodic_pension_values(
                classification, mapping, version, currency, gross_amount
            )
        if self.payment_type == "partial_withdrawal":
            return self._get_partial_withdrawal_values(
                classification, mapping, version, currency, gross_amount
            )
        raise UserError(
            self.env._("This pension payment type has no supported withholding method.")
        )

    def _get_periodic_pension_values(
        self, classification, mapping, version, currency, gross_amount
    ):
        profile = self.profile_id
        profile.check_access("read")
        if (
            classification.recipient_category != "ongoing_pension_income"
            or classification.residency_scope != "domestic_resident"
            or classification.payment_pattern != "monthly"
            or classification.route_state != "periodic_pension"
        ):
            raise UserError(
                self.env._(
                    "Only a reviewed domestic-resident monthly pensioner "
                    "classification has a supported periodic pension route."
                )
            )
        if (
            profile.partner_id != classification.partner_id
            or profile.employer_id != classification.employer_id
            or profile.tax_year != self.tax_year
        ):
            raise UserError(
                self.env._(
                    "The pension tax profile must match the recipient, payer, and "
                    "payment year."
                )
            )
        if profile.ptkp_review_state != "reviewed" or not (
            profile.ptkp_source or ""
        ).strip():
            raise UserError(
                self.env._("Review the pension payee's PTKP and record its evidence.")
            )
        ptkp_code = (profile.ptkp_code or "").strip()
        ter_category = _PTKP_TER_CATEGORIES.get(ptkp_code)
        statutory_ptkp_code = _PTKP_STATUTORY_CODES.get(ptkp_code)
        if not ter_category or not statutory_ptkp_code:
            raise UserError(
                self.env._("The reviewed PTKP code '%(code)s' is not supported.", code=ptkp_code)
            )
        self._validate_profile_tax_id(profile)
        if not (profile.pension_provider_name or "").strip() or not (
            profile.pension_provider_reference or ""
        ).strip() or not (profile.pension_provider_source or "").strip():
            raise UserError(
                self.env._(
                    "Record the pension provider, provider reference, and provider evidence."
                )
            )
        payment_date = fields.Date.to_date(self.payment_date)
        tax_subject_start = fields.Date.to_date(profile.tax_subject_start_date)
        tax_subject_end = fields.Date.to_date(profile.tax_subject_end_date)
        pension_start = fields.Date.to_date(profile.pension_period_start_date)
        pension_end = fields.Date.to_date(profile.pension_period_end_date)
        if not (
            tax_subject_start <= payment_date <= tax_subject_end
            and pension_start <= payment_date <= pension_end
        ):
            raise UserError(
                self.env._(
                    "The payment date must fall within the reviewed pension and tax "
                    "obligation periods."
                )
            )
        self._check_period_payment_is_unique()
        self._validate_religious_contribution(currency)

        history = self.env[
            "l10n.id.payroll.pph21.pension.payment"
        ].search(
            [
                ("profile_id", "=", profile.id),
                ("payment_type", "=", "periodic_pension"),
                ("state", "=", "confirmed"),
                ("tax_year", "=", self.tax_year),
                ("tax_period", "<", self.tax_period),
            ],
            order="tax_period, id",
        )
        final_period = self.is_final_period
        tax_id_multiplier = profile.withholding_multiplier
        ptkp_amount = version._get_ptkp_amount(statutory_ptkp_code)
        values = self._base_snapshot_values(
            classification,
            mapping,
            version,
            payment_date,
            gross_amount,
            profile=profile,
        )
        if not final_period:
            rate_percent = version._get_ter_rate("monthly", ter_category, gross_amount)
            tax_before_multiplier = currency.round(gross_amount * rate_percent / 100)
            withholding_amount = currency.round(tax_before_multiplier * tax_id_multiplier)
            values.update(
                {
                    "calculation_method": "monthly_ter",
                    "is_final_period_snapshot": False,
                    "ter_category": ter_category,
                    "ter_rate_percent": rate_percent,
                    "taxable_gross": gross_amount,
                    "taxable_base": gross_amount,
                    "religious_contribution_claimed_amount": (
                        self._religious_contribution_amount()
                    ),
                    "religious_contribution_eligible_amount": (
                        self._current_eligible_contribution(currency)
                    ),
                    "religious_contribution_deductible_amount": 0,
                    "ptkp_code_snapshot": ptkp_code,
                    "ptkp_source_snapshot": profile.ptkp_source,
                    "ptkp_amount_snapshot": ptkp_amount,
                    "tax_id_multiplier": tax_id_multiplier,
                    "tax_amount_before_multiplier": tax_before_multiplier,
                    "withholding_amount": withholding_amount,
                    "result_amount": -withholding_amount,
                    "legal_basis_snapshot": (
                        "PMK 168/2023 Annex II.B.I.1 (monthly TER for periodic "
                        "pension income)"
                    ),
                }
            )
            return values

        annual_history_gross = currency.round(
            sum(history.mapped("gross_amount_snapshot")) + gross_amount
        )
        paid_months = len(set(history.mapped("tax_period"))) + 1
        pension_cost = currency.round(
            min(annual_history_gross * 0.05, 200_000 * paid_months, 2_400_000)
        )
        claimed_amount = currency.round(
            sum(history.mapped("religious_contribution_claimed_amount"))
            + self._religious_contribution_amount()
        )
        eligible_amount = currency.round(
            sum(history.mapped("religious_contribution_eligible_amount"))
            + self._current_eligible_contribution(currency)
        )
        annual_before_contribution = max(
            currency.round(annual_history_gross - pension_cost), 0
        )
        deductible_contribution = currency.round(
            min(eligible_amount, annual_before_contribution)
        )
        annual_deduction = currency.round(pension_cost + deductible_contribution)
        annual_net_income = max(
            currency.round(annual_history_gross - annual_deduction), 0
        )
        tax_subject_months = self._inclusive_month_count(
            tax_subject_start, tax_subject_end
        )
        annualized_net_income = currency.round(
            annual_net_income * 12 / tax_subject_months
        )
        taxable_amount = max(currency.round(annualized_net_income - ptkp_amount), 0)
        article17_values = version._l10n_id_pph21_calculate_article17(taxable_amount)
        tax_before_multiplier = currency.round(
            article17_values["tax_due"] * tax_subject_months / 12
        )
        prior_withholding = currency.round(sum(history.mapped("withholding_amount")))
        withholding_amount = currency.round(
            tax_before_multiplier * tax_id_multiplier - prior_withholding
        )
        values.update(
            {
                "calculation_method": "final_reconciliation",
                "is_final_period_snapshot": True,
                "ter_category": ter_category,
                "ter_rate_percent": 0,
                "taxable_gross": gross_amount,
                "taxable_base": article17_values["taxable_base"],
                "pension_cost_amount": pension_cost,
                "religious_contribution_claimed_amount": claimed_amount,
                "religious_contribution_eligible_amount": eligible_amount,
                "religious_contribution_deductible_amount": deductible_contribution,
                "annual_taxable_gross": annual_history_gross,
                "annual_permitted_deduction": annual_deduction,
                "annual_net_income": annual_net_income,
                "annualized_net_income": annualized_net_income,
                "taxable_amount": taxable_amount,
                "tax_subject_months": tax_subject_months,
                "prior_withholding_amount": prior_withholding,
                "ptkp_code_snapshot": ptkp_code,
                "ptkp_source_snapshot": profile.ptkp_source,
                "ptkp_amount_snapshot": ptkp_amount,
                "tax_id_multiplier": tax_id_multiplier,
                "tax_amount_before_multiplier": tax_before_multiplier,
                "withholding_amount": withholding_amount,
                "result_amount": -withholding_amount,
                "legal_basis_snapshot": (
                    "PMK 168/2023 Arts. 11(2)-(3), 15(1)-(3), Annex II.B.I.2; "
                    "PMK 114/2025 Arts. 9 and 12(3)(b)"
                ),
            }
        )
        return values

    def _get_partial_withdrawal_values(
        self, classification, mapping, version, currency, gross_amount
    ):
        if (
            classification.recipient_category
            != "pension_benefit_withdrawal_during_employment"
            or classification.residency_scope != "domestic_resident"
            or classification.payment_pattern != "one_time"
            or classification.route_state != "pension_withdrawal"
        ):
            raise UserError(
                self.env._(
                    "Only a reviewed domestic-resident current-employee pension "
                    "withdrawal classification has a supported route."
                )
            )
        if self.profile_id:
            raise UserError(
                self.env._(
                    "Current-employee pension withdrawals use employee and payment "
                    "evidence, not the pensioner periodic profile."
                )
            )
        if not (self.withdrawal_program_name or "").strip() or not (
            self.withdrawal_source_evidence or ""
        ).strip():
            raise UserError(
                self.env._("Record the pension program and withdrawal source evidence.")
            )
        if not (self.current_employment_evidence or "").strip():
            raise UserError(
                self.env._("Record evidence that the recipient remains employed.")
            )
        employee = self.employee_id
        if (
            not employee
            or not employee.active
            or employee.work_contact_id != classification.partner_id
            or employee.company_id != self.company_id
        ):
            raise UserError(
                self.env._(
                    "Link the recipient to their active employee record in the paying "
                    "company before calculating a pension withdrawal."
                )
            )
        payment_date = fields.Date.to_date(self.payment_date)
        active_versions = employee.version_ids.filtered(
            lambda version_record: (
                version_record.company_id == self.company_id
                and version_record.contract_date_start
                and fields.Date.to_date(version_record.contract_date_start) <= payment_date
                and (
                    not version_record.contract_date_end
                    or fields.Date.to_date(version_record.contract_date_end) >= payment_date
                )
            )
        )
        if len(active_versions) != 1:
            raise UserError(
                self.env._(
                    "The recipient must have one current employee contract version on "
                    "the pension withdrawal date."
                )
            )
        if self._religious_contribution_claimed():
            raise UserError(
                self.env._(
                    "A mandatory religious contribution deduction is supported only "
                    "for final-period periodic pension income."
                )
            )
        self._validate_classification_tax_id(classification)
        article17_values = version._l10n_id_pph21_calculate_article17(gross_amount)
        multiplier = (
            1.2 if classification.tax_id_state == "no_valid_tax_id" else 1.0
        )
        tax_before_multiplier = currency.round(article17_values["tax_due"])
        withholding_amount = currency.round(tax_before_multiplier * multiplier)
        values = self._base_snapshot_values(
            classification,
            mapping,
            version,
            payment_date,
            gross_amount,
        )
        values.update(
            {
                "calculation_method": "article17_full",
                "is_final_period_snapshot": False,
                "taxable_gross": gross_amount,
                "taxable_base": article17_values["taxable_base"],
                "tax_id_multiplier": multiplier,
                "tax_amount_before_multiplier": tax_before_multiplier,
                "withholding_amount": withholding_amount,
                "result_amount": -withholding_amount,
                "legal_basis_snapshot": (
                    "PMK 168/2023 Arts. 5(1)(g), 12(7), 16(5), and Annex II.B.VI"
                ),
            }
        )
        return values

    def _base_snapshot_values(
        self, classification, mapping, version, payment_date, gross_amount, profile=None
    ):
        return {
            "employer_mapping_id": mapping.id,
            "employer_npwp_snapshot": normalize_npwp(mapping.employer_id.npwp),
            "nitku_snapshot": mapping.nitku,
            "statutory_version_id": version.id,
            "statutory_version_code": version.code,
            "recipient_partner_snapshot_id": classification.partner_id.id,
            "classification_id_snapshot": classification.id,
            "classification_employer_snapshot_id": classification.employer_id.id,
            "classification_tax_year_snapshot": classification.tax_year,
            "recipient_category_snapshot": classification.recipient_category,
            "residency_scope_snapshot": classification.residency_scope,
            "payment_pattern_snapshot": classification.payment_pattern,
            "residency_source_snapshot": classification.residency_source,
            "recipient_category_source_snapshot": classification.recipient_category_source,
            "payment_pattern_source_snapshot": classification.payment_pattern_source,
            "payment_type_snapshot": self.payment_type,
            "payment_reference_snapshot": self.payment_reference,
            "payment_date_snapshot": payment_date,
            "gross_amount_snapshot": gross_amount,
            "source_evidence_snapshot": self.source_evidence,
            "employee_id_snapshot": self.employee_id.id or False,
            "withdrawal_program_name_snapshot": self.withdrawal_program_name or False,
            "withdrawal_source_evidence_snapshot": self.withdrawal_source_evidence or False,
            "current_employment_evidence_snapshot": self.current_employment_evidence or False,
            "is_final_period_snapshot": False,
            "pension_provider_name_snapshot": (
                profile.pension_provider_name if profile else False
            ),
            "pension_provider_reference_snapshot": (
                profile.pension_provider_reference if profile else False
            ),
            "pension_provider_npwp_snapshot": (
                normalize_npwp(profile.pension_provider_npwp)
                if profile and profile.pension_provider_npwp
                else False
            ),
            "pension_provider_source_snapshot": (
                profile.pension_provider_source if profile else False
            ),
            "pension_profile_id_snapshot": profile.id if profile else False,
            "pension_period_start_date_snapshot": (
                profile.pension_period_start_date if profile else False
            ),
            "pension_period_end_date_snapshot": (
                profile.pension_period_end_date if profile else False
            ),
            "tax_subject_start_date_snapshot": (
                profile.tax_subject_start_date if profile else False
            ),
            "tax_subject_end_date_snapshot": (
                profile.tax_subject_end_date if profile else False
            ),
            "ptkp_code_snapshot": profile.ptkp_code if profile else False,
            "ptkp_source_snapshot": profile.ptkp_source if profile else False,
            "ptkp_review_state_snapshot": (
                profile.ptkp_review_state if profile else False
            ),
            "ptkp_amount_snapshot": 0,
            "tax_id_state_snapshot": (
                profile.tax_id_state if profile else classification.tax_id_state
            ),
            "tax_id_type_snapshot": (
                profile.tax_id_type if profile else classification.tax_id_type
            ),
            "tax_id_number_snapshot": (
                profile.tax_id_number if profile else classification.tax_id_number
            ),
            "tax_id_source_snapshot": (
                profile.tax_id_source if profile else classification.tax_id_source
            ),
            "religious_contribution_claimed_snapshot": self._religious_contribution_claimed(),
            "religious_contribution_amount_snapshot": self._religious_contribution_amount(),
            "religious_contribution_paid_through_payer_snapshot": (
                self.religious_contribution_paid_through_payer
            ),
            "religious_contribution_payment_evidence_snapshot": (
                self.religious_contribution_payment_evidence or False
            ),
            "religious_contribution_recipient_name_snapshot": (
                self.religious_contribution_recipient_name or False
            ),
            "religious_contribution_recipient_npwp_snapshot": (
                normalize_npwp(self.religious_contribution_recipient_npwp)
                if self.religious_contribution_recipient_npwp
                else False
            ),
            "religious_contribution_recipient_authorized_snapshot": (
                self.religious_contribution_recipient_authorized
            ),
            "religious_contribution_recipient_authorization_evidence_snapshot": (
                self.religious_contribution_recipient_authorization_evidence or False
            ),
            "religious_contribution_obligation_amount_snapshot": (
                self.religious_contribution_obligation_amount
            ),
            "religious_contribution_obligation_evidence_snapshot": (
                self.religious_contribution_obligation_evidence or False
            ),
            "religious_contribution_no_fiscal_loss_evidence_snapshot": (
                self.religious_contribution_no_fiscal_loss_evidence or False
            ),
            "religious_contribution_no_fiscal_loss_reviewed_snapshot": (
                self.religious_contribution_no_fiscal_loss_reviewed
            ),
        }

    def _validate_profile_tax_id(self, profile):
        self._validate_tax_id_fields(
            profile.tax_id_state,
            profile.tax_id_type,
            profile.tax_id_number,
            profile.tax_id_source,
        )

    def _validate_classification_tax_id(self, classification):
        self._validate_tax_id_fields(
            classification.tax_id_state,
            classification.tax_id_type,
            classification.tax_id_number,
            classification.tax_id_source,
        )

    def _validate_tax_id_fields(self, state, id_type, number, source):
        if state == "not_reviewed" or not state:
            raise UserError(
                self.env._("Review the recipient's tax ID before calculating withholding.")
            )
        if not (source or "").strip():
            raise UserError(
                self.env._("Record evidence for the reviewed recipient tax ID.")
            )
        if state == "valid":
            tax_id_number = (number or "").strip()
            if id_type == "nik" and not re.fullmatch(r"[0-9]{16}", tax_id_number):
                raise UserError(self.env._("The reviewed recipient NIK must contain 16 digits."))
            if id_type == "npwp" and not normalize_npwp(number):
                raise UserError(
                    self.env._("The reviewed recipient NPWP must contain 15 or 16 digits.")
                )
            if id_type not in ("nik", "npwp"):
                raise UserError(self.env._("Review the recipient's tax ID type and number."))
        elif state == "no_valid_tax_id":
            if id_type or number:
                raise UserError(
                    self.env._("Clear the tax ID number unless it was reviewed as valid.")
                )
        else:
            raise UserError(self.env._("The recipient tax ID review state is unsupported."))

    def _check_period_payment_is_unique(self):
        duplicate = self.search(
            [
                ("id", "!=", self.id),
                ("profile_id", "=", self.profile_id.id),
                ("payment_type", "=", "periodic_pension"),
                ("tax_period", "=", self.tax_period),
            ],
            limit=1,
        )
        if duplicate:
            raise UserError(
                self.env._(
                    "Record one aggregate periodic pension payment per payee, payer, "
                    "provider, and tax period."
                )
            )

    def _religious_contribution_amount(self):
        self.ensure_one()
        return self.company_id.currency_id.round(self.religious_contribution_amount or 0)

    def _religious_contribution_claimed(self):
        self.ensure_one()
        return bool(
            self.religious_contribution_claimed
            or self._religious_contribution_amount() > 0
        )

    def _validate_religious_contribution(self, currency):
        if not self._religious_contribution_claimed():
            return
        amount = self._religious_contribution_amount()
        if currency.compare_amounts(amount, 0) <= 0:
            raise UserError(
                self.env._("Enter the amount of the claimed mandatory contribution.")
            )
        required_evidence = (
            (self.religious_contribution_payment_evidence, "valid payment proof"),
            (self.religious_contribution_recipient_name, "receiving institution name"),
            (
                self.religious_contribution_recipient_authorization_evidence,
                "institution authorization evidence",
            ),
            (self.religious_contribution_obligation_evidence, "religious obligation evidence"),
            (
                self.religious_contribution_no_fiscal_loss_evidence,
                "no-fiscal-loss review evidence",
            ),
        )
        missing = [label for value, label in required_evidence if not (value or "").strip()]
        recipient_npwp = normalize_npwp(self.religious_contribution_recipient_npwp)
        if not recipient_npwp:
            missing.append("receiving institution NPWP")
        if not self.religious_contribution_recipient_authorized:
            missing.append("review that the institution was formed or authorized by government")
        if not self.religious_contribution_no_fiscal_loss_reviewed:
            missing.append("review that the deduction does not create a fiscal loss")
        obligation_amount = currency.round(
            self.religious_contribution_obligation_amount or 0
        )
        if currency.compare_amounts(obligation_amount, 0) <= 0:
            missing.append("positive mandatory contribution obligation amount")
        elif currency.compare_amounts(amount, obligation_amount) > 0:
            raise UserError(
                self.env._(
                    "The claimed contribution cannot exceed the evidenced religious "
                    "obligation."
                )
            )
        if missing:
            raise UserError(
                self.env._(
                    "Complete the mandatory religious contribution evidence before "
                    "calculating: %(items)s.",
                    items=", ".join(missing),
                )
            )

    def _current_eligible_contribution(self, currency):
        if not self._religious_contribution_claimed():
            return 0
        if not self.religious_contribution_paid_through_payer:
            return 0
        return currency.round(self.religious_contribution_amount)

    def _inclusive_month_count(self, start_date, end_date):
        return (end_date.year - start_date.year) * 12 + end_date.month - start_date.month + 1

    @api.constrains(
        "religious_contribution_claimed",
        "religious_contribution_amount",
        "religious_contribution_obligation_amount",
    )
    def _check_religious_contribution_amounts(self):
        for payment in self:
            if payment.religious_contribution_amount < 0:
                raise ValidationError(
                    self.env._("A mandatory religious contribution cannot be negative.")
                )
            if payment.religious_contribution_obligation_amount < 0:
                raise ValidationError(
                    self.env._("A religious obligation amount cannot be negative.")
                )
            if payment.religious_contribution_claimed and (
                payment.religious_contribution_amount <= 0
            ):
                raise ValidationError(
                    self.env._(
                        "Enter a positive amount for a claimed mandatory contribution."
                    )
                )

    def _validate_calculated_inputs(self):
        self.ensure_one()
        fresh_values = self._get_calculation_values()
        for field_name, expected in fresh_values.items():
            actual = self[field_name]
            if self._fields[field_name].type == "many2one":
                actual = actual.id or False
            if actual != expected:
                raise UserError(
                    self.env._(
                        "Pension payment inputs or history changed after calculation; "
                        "recalculate before confirming it."
                    )
                )

    @api.constrains("classification_id", "company_id")
    def _check_classification_company(self):
        for payment in self:
            if (
                payment.classification_id
                and payment.company_id
                and payment.classification_id.company_id != payment.company_id
            ):
                raise ValidationError(
                    self.env._(
                        "The payment company must match the recipient classification."
                    )
                )
