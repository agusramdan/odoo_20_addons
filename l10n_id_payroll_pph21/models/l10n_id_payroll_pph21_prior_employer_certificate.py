from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .npwp import normalize_npwp


class L10nIdPayrollPph21PriorEmployerCertificate(models.Model):
    _name = "l10n.id.payroll.pph21.prior.employer.certificate"
    _description = "PPh 21 Prior Employer Certificate"
    _rec_name = "certificate_number"
    _order = "tax_year, prior_employer_npwp, certificate_type, certificate_number, id"

    employee_profile_id = fields.Many2one(
        "l10n.id.payroll.pph21.employee.profile",
        string="Annual Employee Tax Profile",
        required=True,
        ondelete="cascade",
        index=True,
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    company_id = fields.Many2one(
        related="employee_profile_id.company_id", store=True, readonly=True, index=True
    )
    currency_id = fields.Many2one(related="company_id.currency_id", readonly=True)
    certificate_type = fields.Selection(
        [("bpa1", "BPA1"), ("bpa2", "BPA2")],
        string="Certificate Type",
        required=True,
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    certificate_number = fields.Char(
        string="Certificate Number",
        required=True,
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    prior_employer_npwp = fields.Char(
        string="Prior Employer NPWP",
        required=True,
        index=True,
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    tax_year = fields.Integer(
        required=True, index=True, groups="l10n_id_payroll_pph21.group_pph21_user"
    )
    net_income_amount = fields.Monetary(
        string="Net Income",
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    pph21_withheld_amount = fields.Monetary(
        string="PPh 21 Withheld",
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    combine_choice = fields.Selection(
        [
            ("pending", "Employee Choice Required"),
            ("include", "Include in Final Reconciliation"),
            ("exclude", "Exclude from Final Reconciliation"),
        ],
        string="Employee's Reconciliation Choice",
        required=True,
        default="pending",
        groups="l10n_id_payroll_pph21.group_pph21_user",
        help="Final reconciliation requires an explicit choice for every entered "
        "certificate.",
    )
    special_facility_manual_review = fields.Boolean(
        string="Special Facility Requires Manual Review",
        groups="l10n_id_payroll_pph21.group_pph21_user",
        help=(
            "Select when the certificate includes an excluded special tax facility. "
            "It cannot be included automatically."
        ),
    )

    _unique_certificate_reference = models.UniqueIndex(
        "(employee_profile_id, certificate_type, certificate_number, "
        "prior_employer_npwp, tax_year)",
        "This prior-employer certificate is already recorded for the annual employee "
        "profile.",
    )
    _valid_tax_year = models.Constraint(
        "CHECK (tax_year >= 1900 AND tax_year <= 9999)",
        "The prior-employer certificate tax year must be a valid calendar year.",
    )

    @api.model
    def _normalize_npwp(self, value):
        npwp = normalize_npwp(value)
        if not npwp:
            raise ValidationError(
                self.env._(
                    "Enter a prior employer NPWP with digits and standard separators, "
                    "containing 15 or 16 digits."
                )
            )
        return npwp

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            if values.get("prior_employer_npwp"):
                values["prior_employer_npwp"] = self._normalize_npwp(
                    values["prior_employer_npwp"]
                )
            if values.get("certificate_number"):
                values["certificate_number"] = str(values["certificate_number"]).strip()
        return vals_list

    def write(self, values):
        values = dict(values)
        if "prior_employer_npwp" in values:
            values["prior_employer_npwp"] = self._normalize_npwp(
                values["prior_employer_npwp"]
            )
        if values.get("certificate_number"):
            values["certificate_number"] = str(values["certificate_number"]).strip()
        return super().write(values)

    @api.constrains("employee_profile_id", "tax_year")
    def _check_profile_scope_and_year(self):
        for certificate in self:
            profile = certificate.employee_profile_id
            if not profile:
                continue
            if profile.residency_scope != "domestic_resident":
                raise ValidationError(
                    self.env._(
                        "Prior-employer certificates are supported for domestic "
                        "resident profiles only."
                    )
                )
            if certificate.tax_year != profile.tax_year:
                raise ValidationError(
                    self.env._(
                        "A prior-employer certificate tax year must match its annual "
                        "employee tax profile."
                    )
                )

    @api.constrains("prior_employer_npwp")
    def _check_prior_employer_npwp(self):
        for certificate in self:
            normalized = self._normalize_npwp(certificate.prior_employer_npwp)
            if normalized != certificate.prior_employer_npwp:
                raise ValidationError(
                    self.env._(
                        "Store the prior employer NPWP as digits without separators."
                    )
                )

    @api.constrains("certificate_number")
    def _check_certificate_number(self):
        if any(
            not certificate.certificate_number
            or not certificate.certificate_number.strip()
            for certificate in self
        ):
            raise ValidationError(
                self.env._("Enter the prior-employer certificate number.")
            )

    @api.constrains("net_income_amount", "pph21_withheld_amount")
    def _check_amounts(self):
        if any(
            certificate.net_income_amount < 0 or certificate.pph21_withheld_amount < 0
            for certificate in self
        ):
            raise ValidationError(
                self.env._(
                    "Prior-employer certificate income and PPh withheld cannot be "
                    "negative."
                )
            )
