import re
from datetime import date

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class L10nIdPayrollPph21EmployeeProfile(models.Model):
    _name = "l10n.id.payroll.pph21.employee.profile"
    _description = "PPh 21 Employee Tax Profile"
    _rec_name = "employee_id"
    _order = "employee_id, tax_year desc, id"

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        ondelete="cascade",
        index=True,
    )
    prior_employer_certificate_ids = fields.One2many(
        "l10n.id.payroll.pph21.prior.employer.certificate",
        "employee_profile_id",
        string="Prior-Employer Certificates",
        groups="l10n_id_payroll.group_pph21_user",
    )
    company_id = fields.Many2one(
        "res.company",
        related="employee_id.company_id",
        store=True,
        readonly=True,
        index=True,
    )
    tax_year = fields.Integer(required=True, index=True)
    tax_subject_start_date = fields.Date(
        string="Tax Obligation Start Date",
        required=True,
        help="The date the employee's domestic tax obligation began. Full-year "
        "obligation starts on January 1.",
    )
    tax_subject_end_date = fields.Date(
        string="Tax Obligation End Date",
        required=True,
        help="The date the employee's domestic tax obligation ended. Full-year "
        "obligation ends on December 31.",
    )
    ptkp_code = fields.Char(
        string="PTKP Code",
        help="Enter the reviewed code for this tax year, such as TK/0 or K/1.",
    )
    ptkp_review_state = fields.Selection(
        [("not_reviewed", "Not Reviewed"), ("reviewed", "Reviewed")],
        string="PTKP Review",
        required=True,
        default="not_reviewed",
    )
    residency_scope = fields.Selection(
        [
            ("domestic_resident", "Domestic Resident Individual"),
            ("non_resident", "Non-Resident Individual"),
        ],
        string="Tax Residency",
        help="Tax residency must be recorded explicitly. It is never inferred from nationality.",

    )
    residency_source = fields.Char(
        string="Tax Residency Evidence",
        groups="l10n_id_payroll.group_pph21_user",
        help="Document the reviewed tax residence evidence, such as a certificate or declaration.",
    )
    residency_country_id = fields.Many2one(
        "res.country",
        string="Tax Residence Country",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treatment = fields.Selection(
        [
            ("domestic_law", "Domestic Law (20%)"),
            ("treaty", "Tax Treaty Rate"),
        ],
        string="PPh 26 Treatment",
        required=True,
        default="domestic_law",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_article = fields.Char(
        string="Treaty Article",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_rate_percent = fields.Float(
        string="Treaty Rate (%)",
        digits=(16, 4),
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_document_type = fields.Selection(
        [
            ("form_dgt", "Form DGT"),
            ("skd_wpln", "SKD WPLN"),
        ],
        string="Treaty Document Type",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_document_reference = fields.Char(
        string="Treaty Document Reference",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_valid_from = fields.Date(
        string="Treaty Evidence Valid From",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_valid_to = fields.Date(
        string="Treaty Evidence Valid To",
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_eligibility_reviewed = fields.Boolean(
        string="Treaty Eligibility Reviewed",
        groups="l10n_id_payroll.group_pph21_user",
        help=(
            "Confirm the treaty eligibility and required supporting documents "
            "were reviewed. Residency alone does not establish treaty relief."
        ),
    )
    recipient_category_source = fields.Char(
        string="Recipient Category Evidence",
        groups="l10n_id_payroll.group_pph21_user",
        help="Document the HR or legal record supporting the employee category.",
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
    )
    tax_id_type = fields.Selection(
        [("nik", "NIK"), ("npwp", "NPWP")],
        string="Tax ID Type",
    )
    tax_id_number = fields.Char(string="NIK/NPWP")
    bp21_recipient_nitku = fields.Char(
        string="BP21 Recipient NITKU",
        groups="l10n_id_payroll.group_pph21_user",
        help="Enter the recipient's NITKU from reviewed tax records. BP21 exports "
        "do not derive it from the NIK/NPWP.",
    )
    bp21_recipient_nitku_source = fields.Char(
        string="BP21 Recipient NITKU Source Record",
        groups="l10n_id_payroll.group_pph21_user",
        help="Record the document or registry reference used to verify the "
        "recipient NITKU.",
    )
    bp21_recipient_nitku_reviewed = fields.Boolean(
        string="BP21 Recipient NITKU Reviewed",
        groups="l10n_id_payroll.group_pph21_user",
        help="Confirm that the recipient NITKU was checked against the recipient's "
        "tax records.",
    )
    review_state = fields.Selection(
        [("needs_review", "Needs Review"), ("reviewed", "Reviewed")],
        compute="_compute_review_state",
        store=True,
        index=True,
    )
    calculation_status = fields.Selection(
        [
            ("needs_review", "Needs Review"),
            ("ready", "Ready for PPh 21"),
            ("unsupported_residency", "Unsupported Taxpayer Scope"),
        ],
        compute="_compute_review_state",
        store=True,
        index=True,
    )
    withholding_multiplier = fields.Float(
        string="Tax ID Withholding Multiplier",
        compute="_compute_review_state",
        store=True,
        help="The applicable tax ID factor: 1.0 for a valid NIK/NPWP and 1.2 when no "
        "valid tax ID is recorded.",
    )

    _unique_employee_year = models.Constraint(
        "UNIQUE(employee_id, tax_year)",
        "An employee can have only one PPh 21 tax profile per tax year.",
    )
    _valid_tax_year = models.Constraint(
        "CHECK (tax_year >= 1900 AND tax_year <= 9999)",
        "The PPh 21 tax year must be a valid calendar year.",
    )

    @api.depends(
        "tax_year",
        "employee_category",
        "tax_subject_start_date",
        "tax_subject_end_date",
        "ptkp_code",
        "ptkp_review_state",
        "residency_scope",
        "tax_id_state",
        "tax_id_type",
        "tax_id_number",
    )
    def _compute_review_state(self):
        for profile in self:
            tax_id_is_reviewed = profile.tax_id_state in ("valid", "no_valid_tax_id")
            employee_category_is_reviewed = profile.employee_category in (
                "permanent",
                "non_permanent",
            )
            has_ptkp = bool(profile.ptkp_code and profile.ptkp_code.strip())
            subject_period_is_valid = (
                profile._l10n_id_pph21_has_valid_tax_subject_period()
            )
            profile.review_state = (
                "reviewed"
                if (
                    employee_category_is_reviewed
                    and subject_period_is_valid
                    and has_ptkp
                    and profile.ptkp_review_state == "reviewed"
                    and tax_id_is_reviewed
                    and bool(profile.residency_scope)
                )
                else "needs_review"
            )
            if not profile.residency_scope:
                profile.calculation_status = "needs_review"
                profile.withholding_multiplier = 0.0
            elif profile.residency_scope != "domestic_resident":
                profile.calculation_status = "unsupported_residency"
                profile.withholding_multiplier = 0.0
            elif profile.review_state != "reviewed":
                profile.calculation_status = "needs_review"
                profile.withholding_multiplier = 0.0
            else:
                profile.calculation_status = "ready"
                profile.withholding_multiplier = (
                    1.2 if profile.tax_id_state == "no_valid_tax_id" else 1.0
                )

    @api.constrains("tax_year")
    def _check_tax_year(self):
        for profile in self:
            if not 1900 <= profile.tax_year <= 9999:
                raise ValidationError(
                    self.env._("The PPh 21 tax year must be a valid calendar year.")
                )

    @api.constrains("tax_year", "tax_subject_start_date", "tax_subject_end_date")
    def _check_tax_subject_period(self):
        for profile in self:
            start_date = fields.Date.to_date(profile.tax_subject_start_date)
            end_date = fields.Date.to_date(profile.tax_subject_end_date)
            if not start_date or not end_date:
                raise ValidationError(
                    self.env._("Enter the PPh 21 tax obligation start and end dates.")
                )
            if not 1900 <= profile.tax_year <= 9999:
                continue
            year_start = date(profile.tax_year, 1, 1)
            year_end = date(profile.tax_year, 12, 31)
            if start_date < year_start or end_date > year_end or start_date > end_date:
                raise ValidationError(
                    self.env._(
                        "The PPh 21 tax obligation period must fall within its tax "
                        "year and be in order."
                    )
                )

    @api.constrains("ptkp_code", "ptkp_review_state")
    def _check_reviewed_ptkp_code(self):
        for profile in self:
            if profile.ptkp_review_state == "reviewed" and not (
                profile.ptkp_code and profile.ptkp_code.strip()
            ):
                raise ValidationError(
                    self.env._(
                        "Enter a PTKP code before marking the PTKP profile as reviewed."
                    )
                )

    @api.constrains("tax_id_state", "tax_id_type", "tax_id_number")
    def _check_tax_id_review(self):
        for profile in self:
            has_tax_id_type = bool(profile.tax_id_type)
            has_tax_id_number = bool(
                profile.tax_id_number and profile.tax_id_number.strip()
            )
            if profile.tax_id_state == "valid" and not (
                has_tax_id_type and has_tax_id_number
            ):
                raise ValidationError(
                    self.env._("A valid tax ID review requires its type and number.")
                )
            if profile.tax_id_state == "no_valid_tax_id" and (
                has_tax_id_type or has_tax_id_number
            ):
                raise ValidationError(
                    self.env._(
                        "Clear the tax ID type and number when no valid tax ID is "
                        "recorded."
                    )
                )

    @api.constrains(
        "tax_id_state",
        "tax_id_number",
        "bp21_recipient_nitku",
        "bp21_recipient_nitku_source",
        "bp21_recipient_nitku_reviewed",
    )
    def _check_bp21_recipient_nitku(self):
        for profile in self:
            nitku = (profile.bp21_recipient_nitku or "").strip()
            if not nitku:
                if profile.bp21_recipient_nitku_reviewed:
                    raise ValidationError(
                        self.env._("Enter a recipient NITKU before marking it reviewed.")
                    )
                continue
            if profile.bp21_recipient_nitku_reviewed and not (
                profile.bp21_recipient_nitku_source or ""
            ).strip():
                raise ValidationError(
                    self.env._(
                        "Enter the tax record reference used to review the BP21 "
                        "recipient NITKU."
                    )
                )
            if not re.fullmatch(r"[0-9]{22}", nitku):
                raise ValidationError(
                    self.env._("The BP21 recipient NITKU must contain 22 digits.")
                )
            if (
                profile.tax_id_state != "valid"
                or not re.fullmatch(r"[0-9]{16}", profile.tax_id_number or "")
                or not nitku.startswith(profile.tax_id_number)
            ):
                raise ValidationError(
                    self.env._(
                        "The BP21 recipient NITKU must match the reviewed recipient "
                        "NIK/NPWP."
                    )
                )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            tax_year = vals.get("tax_year")
            if tax_year:
                if not vals.get("tax_subject_start_date"):
                    vals["tax_subject_start_date"] = date(tax_year, 1, 1)
                if not vals.get("tax_subject_end_date"):
                    vals["tax_subject_end_date"] = date(tax_year, 12, 31)
            if vals.get("ptkp_code"):
                vals["ptkp_code"] = str(vals["ptkp_code"]).strip()
            if vals.get("tax_id_number"):
                vals["tax_id_number"] = str(vals["tax_id_number"]).strip()
            if vals.get("bp21_recipient_nitku"):
                vals["bp21_recipient_nitku"] = str(
                    vals["bp21_recipient_nitku"]
                ).strip()
            if vals.get("bp21_recipient_nitku_source"):
                vals["bp21_recipient_nitku_source"] = str(
                    vals["bp21_recipient_nitku_source"]
                ).strip()
        return vals_list

    def _l10n_id_pph21_has_valid_tax_subject_period(self):
        self.ensure_one()
        start_date = fields.Date.to_date(self.tax_subject_start_date)
        end_date = fields.Date.to_date(self.tax_subject_end_date)
        if not start_date or not end_date:
            return False
        return (
            start_date.year == self.tax_year
            and end_date.year == self.tax_year
            and start_date <= end_date
        )

    def write(self, vals):
        residency_fields = (
            "residency_scope",
            "residency_source",
            "tax_subject_start_date",
        )
        transitioning_profiles = self.env[self._name]
        correction_profiles = self.env[self._name]
        if vals.get("residency_scope") == "domestic_resident":
            transitioning_profiles = self.filtered(
                lambda profile: profile.residency_scope == "non_resident"
            )
        if set(residency_fields).intersection(vals):
            correction_profiles = self.filtered(
                lambda profile: profile.residency_scope == "domestic_resident"
                and any(
                    key in vals
                    and (
                        fields.Date.to_date(profile[key])
                        != fields.Date.to_date(vals[key])
                        if key == "tax_subject_start_date"
                        else profile[key] != vals[key]
                    )
                    for key in residency_fields
                )
            )
        profiles_to_check = transitioning_profiles | correction_profiles
        latest_pph26_date_by_profile = {}
        if profiles_to_check:
            snapshot_model = self.env[
                "l10n.id.payroll.pph26.calculation.snapshot"
            ]
            snapshot_domain = fields.Domain.OR(
                [
                    fields.Domain(
                        [
                            ("employee_id", "=", profile.employee_id.id),
                            ("tax_year", "=", profile.tax_year),
                        ]
                    )
                    for profile in profiles_to_check
                ]
            )
            # Record rules may hide another branch's snapshots; this aggregate
            # reads only dates for the exact employees and tax years being reviewed.
            grouped_snapshots = snapshot_model.sudo()._read_group(
                snapshot_domain,
                ["employee_id", "tax_year"],
                ["payment_date:max"],
            )
            latest_pph26_date_by_profile = {
                (employee.id, tax_year): fields.Date.to_date(latest_payment_date)
                for employee, tax_year, latest_payment_date in grouped_snapshots
            }
        for profile in transitioning_profiles:
            profile_key = (profile.employee_id.id, profile.tax_year)
            latest_pph26_date = latest_pph26_date_by_profile.get(profile_key)
            if not latest_pph26_date:
                continue
            if not self.env.user.has_group("l10n_id_payroll.group_pph21_user"):
                raise AccessError(
                    self.env._(
                        "Only a PPh 21 officer can review an employee's residency "
                        "transition after confirmed PPh 26 payments."
                    )
                )
            transition_date = fields.Date.to_date(
                vals.get("tax_subject_start_date")
            )
            review_source = (vals.get("residency_source") or "").strip()
            if (
                not transition_date
                or transition_date.year != profile.tax_year
                or transition_date <= latest_pph26_date
                or not vals.get("tax_subject_start_date")
                or not review_source
            ):
                raise UserError(
                    self.env._(
                        "Review the non-resident to domestic-resident transition, "
                        "provide updated residency evidence, and set the PPh 21 "
                        "tax obligation start date after the last confirmed "
                        "PPh 26 payment."
                    )
                )
        correction_profiles_with_snapshots = correction_profiles.filtered(
            lambda profile: (profile.employee_id.id, profile.tax_year)
            in latest_pph26_date_by_profile
        )
        if correction_profiles_with_snapshots:
            if not self.env.user.has_group("l10n_id_payroll.group_pph21_user"):
                raise AccessError(
                    self.env._(
                        "Only a PPh 21 officer can correct residency data after "
                        "confirmed PPh 26 payments."
                    )
                )
            if (
                "residency_source" not in vals
                or not (vals.get("residency_source") or "").strip()
                or "tax_subject_start_date" not in vals
                or not vals.get("tax_subject_start_date")
            ):
                raise UserError(
                    self.env._(
                        "A PPh 21 officer must provide reviewed residency evidence "
                        "and the tax obligation start date when correcting a profile "
                        "after confirmed PPh 26 payments."
                    )
                )
        if (
            "ptkp_code" in vals
            or "tax_id_number" in vals
            or "bp21_recipient_nitku" in vals
            or "bp21_recipient_nitku_source" in vals
        ):
            vals = dict(vals)
            if vals.get("ptkp_code"):
                vals["ptkp_code"] = str(vals["ptkp_code"]).strip()
            if vals.get("tax_id_number"):
                vals["tax_id_number"] = str(vals["tax_id_number"]).strip()
            if vals.get("bp21_recipient_nitku"):
                vals["bp21_recipient_nitku"] = str(
                    vals["bp21_recipient_nitku"]
                ).strip()
            if vals.get("bp21_recipient_nitku_source"):
                vals["bp21_recipient_nitku_source"] = str(
                    vals["bp21_recipient_nitku_source"]
                ).strip()
        if "ptkp_code" in vals and "ptkp_review_state" not in vals:
            vals = dict(vals, ptkp_review_state="not_reviewed")
        if {
            "tax_id_type",
            "tax_id_number",
        } & vals.keys() and "tax_id_state" not in vals:
            vals = dict(vals, tax_id_state="not_reviewed")
        if {"tax_id_type", "tax_id_number"} & vals.keys():
            vals = dict(vals)
            if "bp21_recipient_nitku" not in vals:
                vals["bp21_recipient_nitku"] = False
            if "bp21_recipient_nitku_source" not in vals:
                vals["bp21_recipient_nitku_source"] = False
            if "bp21_recipient_nitku_reviewed" not in vals:
                vals["bp21_recipient_nitku_reviewed"] = False
        elif vals.get("tax_id_state") not in (None, "valid"):
            vals = dict(
                vals,
                bp21_recipient_nitku=False,
                bp21_recipient_nitku_source=False,
                bp21_recipient_nitku_reviewed=False,
            )
        elif (
            {"bp21_recipient_nitku", "bp21_recipient_nitku_source"} & vals.keys()
            and "bp21_recipient_nitku_reviewed" not in vals
        ):
            vals = dict(vals, bp21_recipient_nitku_reviewed=False)
        return super().write(vals)

    def _check_calculation_ready(self):
        self.ensure_one()
        if not self.residency_scope:
            raise UserError(
                self.env._(
                    "Record the employee tax residency before calculating PPh 21. "
                    "Tax residency is never inferred from nationality."
                )
            )
        if self.calculation_status == "needs_review":
            raise UserError(
                self.env._(
                    "Review the employee category, tax obligation period, PTKP code, "
                    "and tax ID state "
                    "before calculating PPh 21."
                )
            )
        if self.calculation_status == "unsupported_residency":
            raise UserError(
                self.env._("PPh 21 v1 supports domestic resident individuals only.")
            )
        if not self._l10n_id_pph21_has_valid_tax_subject_period():
            raise UserError(
                self.env._(
                    "Review the employee's PPh 21 tax obligation period before "
                    "calculating."
                )
            )
        return self

    @api.model
    def _get_for_pph26_employee(self, employee, payment_date):
        payment_date = fields.Date.to_date(payment_date)
        profiles = self.search(
            [
                ("employee_id", "=", employee.id),
                ("tax_year", "=", payment_date.year),
            ],
            limit=2,
        )
        if len(profiles) != 1:
            raise UserError(
                self.env._(
                    "Create one employee tax profile for this employee and "
                    "payment year before calculating PPh 26."
                )
            )
        profile = profiles
        if profile.residency_scope != "non_resident":
            raise UserError(
                self.env._(
                    "PPh 26 requires an explicitly classified non-resident."
                )
            )
        if not (profile.residency_source or "").strip():
            raise UserError(
                self.env._("Record tax residency evidence before calculating PPh 26.")
            )
        if not profile.residency_country_id:
            raise UserError(
                self.env._(
                    "Record the non-resident's tax residence country before "
                    "calculating PPh 26."
                )
            )
        if profile.employee_category not in ("permanent", "non_permanent"):
            raise UserError(
                self.env._("Review the employee category before calculating PPh 26.")
            )
        if not (profile.recipient_category_source or "").strip():
            raise UserError(
                self.env._(
                    "Record employee category evidence before calculating PPh 26."
                )
            )
        if not profile._l10n_id_pph21_has_valid_tax_subject_period():
            raise UserError(
                self.env._(
                    "Review the employee's tax obligation period before "
                    "calculating PPh 26."
                )
            )
        if profile.pph26_treatment == "treaty":
            profile._check_pph26_treaty_eligibility(payment_date)
        return profile

    def _check_pph26_treaty_eligibility(self, payment_date):
        self.ensure_one()
        payment_date = fields.Date.to_date(payment_date)
        complete = (
            self.residency_country_id
            and (self.pph26_treaty_article or "").strip()
            and 0 <= self.pph26_treaty_rate_percent <= 20
            and self.pph26_treaty_document_type
            and (self.pph26_treaty_document_reference or "").strip()
            and self.pph26_treaty_valid_from
            and self.pph26_treaty_valid_to
            and self.pph26_treaty_eligibility_reviewed
        )
        if not complete:
            raise UserError(
                self.env._(
                    "Treaty treatment requires a reviewed eligibility check, "
                    "treaty article and rate, residence country, valid Form DGT "
                    "or SKD WPLN reference, and validity dates."
                )
            )
        valid_from = fields.Date.to_date(self.pph26_treaty_valid_from)
        valid_to = fields.Date.to_date(self.pph26_treaty_valid_to)
        if valid_from > valid_to or not valid_from <= payment_date <= valid_to:
            raise UserError(
                self.env._(
                    "The reviewed treaty evidence must be valid on the PPh 26 "
                    "payment date."
                )
            )

    @api.constrains(
        "pph26_treatment",
        "residency_country_id",
        "pph26_treaty_article",
        "pph26_treaty_rate_percent",
        "pph26_treaty_document_type",
        "pph26_treaty_document_reference",
        "pph26_treaty_valid_from",
        "pph26_treaty_valid_to",
        "pph26_treaty_eligibility_reviewed",
    )
    def _check_pph26_treaty_profile(self):
        for profile in self:
            if profile.pph26_treatment != "treaty":
                continue
            if (
                not profile.residency_country_id
                or not (profile.pph26_treaty_article or "").strip()
                or not 0 <= profile.pph26_treaty_rate_percent <= 20
                or not profile.pph26_treaty_document_type
                or not (profile.pph26_treaty_document_reference or "").strip()
                or not profile.pph26_treaty_valid_from
                or not profile.pph26_treaty_valid_to
                or not profile.pph26_treaty_eligibility_reviewed
            ):
                raise ValidationError(
                    self.env._(
                        "Treaty treatment requires complete, reviewed treaty "
                        "eligibility evidence and valid supporting documents."
                    )
                )
            if profile.pph26_treaty_valid_from > profile.pph26_treaty_valid_to:
                raise ValidationError(
                    self.env._("Treaty evidence validity dates must be in order.")
                )

    @api.model
    def _get_for_employee(self, employee, tax_year):
        profiles = self.search(
            [
                ("employee_id", "=", employee.id),
                ("tax_year", "=", tax_year),
            ],
            limit=2,
        )
        if len(profiles) != 1:
            raise UserError(
                self.env._(
                    "Create one PPh 21 employee tax profile for this employee and tax "
                    "year before calculating."
                )
            )
        return profiles._check_calculation_ready()


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    l10n_id_pph21_profile_ids = fields.One2many(
        "l10n.id.payroll.pph21.employee.profile",
        "employee_id",
        string="PPh 21 Tax Profiles",
        groups="l10n_id_payroll.group_pph21_user",
    )
