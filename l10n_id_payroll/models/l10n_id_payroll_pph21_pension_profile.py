from datetime import date

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .npwp import normalize_npwp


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
            # Company rules can hide payments that already fix a profile's identity.
            if changed_profiles and self.env[
                "l10n.id.payroll.pph21.pension.payment"
            ].sudo().search_count(
                [
                    ("profile_id", "in", changed_profiles.ids),
                    ("state", "=", "confirmed"),
                ],
                limit=1,
            ):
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
