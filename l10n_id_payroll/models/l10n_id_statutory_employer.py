from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StatutoryEmployer(models.Model):
    _name = "l10n.id.statutory.employer"
    _description = "Statutory Legal Employer"
    _inherit = ["mail.thread"]
    _rec_name = "name"
    _order = "name, id"

    name = fields.Char(required=True, tracking=True)
    legal_reference = fields.Char(
        string="Legal Employer Evidence Reference",
        tracking=True,
        help=(
            "Reference reviewed legal-entity evidence. A shared NPWP, parent, "
            "brand, or payroll service alone does not identify a shared employer."
        ),
    )
    verification_state = fields.Selection(
        [("draft", "Unverified"), ("verified", "Verified")],
        required=True,
        default="draft",
        readonly=True,
        copy=False,
        tracking=True,
    )
    verification_evidence = fields.Text(tracking=True)
    verified_by = fields.Many2one("res.users", readonly=True, copy=False, tracking=True)
    verified_on = fields.Datetime(readonly=True, copy=False, tracking=True)
    company_mapping_ids = fields.One2many(
        "l10n.id.statutory.employer.company", "employer_id", string="Odoo Companies"
    )
    scope_ids = fields.One2many(
        "l10n.id.statutory.employer.scope",
        "employer_id",
        string="Program Reporting Scopes",
    )

    @api.constrains("name")
    def _check_name(self):
        if any(not (employer.name or "").strip() for employer in self):
            raise ValidationError(self.env._("Enter the legal employer name."))

    @api.constrains(
        "legal_reference",
        "verification_state",
        "verification_evidence",
        "verified_by",
        "verified_on",
    )
    def _check_verified_employer(self):
        for employer in self:
            if employer.verification_state == "verified" and not (
                (employer.legal_reference or "").strip()
                and (employer.verification_evidence or "").strip()
                and employer.verified_by
                and employer.verified_on
            ):
                raise ValidationError(
                    self.env._(
                        "A verified legal employer requires evidence, reviewer, and review time."
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if values.get("verification_state", "draft") != "draft":
                raise ValidationError(
                    self.env._("Create a legal employer as unverified, then review it.")
                )
            if values.get("verified_by") or values.get("verified_on"):
                raise ValidationError(
                    self.env._("Review metadata is recorded by the verification action.")
                )
            values.update(
                verification_state="draft", verified_by=False, verified_on=False
            )
        return super(
            StatutoryEmployer,
            self.with_context(
                default_verification_state="draft",
                default_verified_by=False,
                default_verified_on=False,
            ),
        ).create(vals_list)

    def _invalidate_verification(self):
        self.company_mapping_ids._invalidate_verification()
        self.scope_ids._invalidate_verification()
        return super(StatutoryEmployer, self).write(
            {"verification_state": "draft", "verified_by": False, "verified_on": False}
        )

    def write(self, vals):
        protected = {"verification_state", "verified_by", "verified_on"}
        if protected & vals.keys():
            raise ValidationError(
                self.env._("Use the review action to change verification status.")
            )
        if {"name", "legal_reference", "verification_evidence"} & vals.keys():
            self._invalidate_verification()
        return super().write(vals)

    def action_verify(self):
        self.check_access("write")
        if any(
            not (employer.legal_reference or "").strip()
            or not (employer.verification_evidence or "").strip()
            for employer in self
        ):
            raise ValidationError(
                self.env._(
                    "Add the legal identity reference and evidence before verification."
                )
            )
        return super(StatutoryEmployer, self).write(
            {
                "verification_state": "verified",
                "verified_by": self.env.user.id,
                "verified_on": fields.Datetime.now(),
            }
        )
