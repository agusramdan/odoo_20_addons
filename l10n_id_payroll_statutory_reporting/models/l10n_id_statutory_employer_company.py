from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StatutoryEmployerCompany(models.Model):
    _name = "l10n.id.statutory.employer.company"
    _description = "Statutory Employer Odoo Company Mapping"
    _inherit = ["mail.thread"]
    _rec_name = "company_id"
    _order = "company_id, id"

    _company_unique = models.Constraint(
        "unique(company_id)",
        "An Odoo company can be mapped to only one legal employer.",
    )

    employer_id = fields.Many2one(
        "l10n.id.statutory.employer",
        required=True,
        ondelete="restrict",
        index=True,
        tracking=True,
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True, tracking=True
    )
    branch_reference = fields.Char(
        string="Branch Reference",
        tracking=True,
        help=(
            "Reference a reviewed employer or agency branch record. Do not infer "
            "employer identity from NPWP, a corporate parent, or Odoo hierarchy."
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
    reporting_scope_ids = fields.Many2many(
        "l10n.id.statutory.employer.scope",
        "l10n_id_statutory_scope_company_rel",
        "company_mapping_id",
        "scope_id",
        string="Program Reporting Scopes",
        copy=False,
    )

    @api.constrains(
        "verification_state", "employer_id", "verification_evidence", "verified_by", "verified_on"
    )
    def _check_verified_company(self):
        for mapping in self:
            if mapping.verification_state == "verified" and not (
                mapping.employer_id.verification_state == "verified"
                and (mapping.verification_evidence or "").strip()
                and mapping.verified_by
                and mapping.verified_on
            ):
                raise ValidationError(
                    self.env._(
                        "Verify the legal employer and cite company relationship evidence."
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if values.get("verification_state", "draft") != "draft":
                raise ValidationError(
                    self.env._("Create a company mapping as unverified, then review it.")
                )
            if values.get("verified_by") or values.get("verified_on"):
                raise ValidationError(
                    self.env._("Review metadata is recorded by the verification action.")
                )
            values.update(
                verification_state="draft", verified_by=False, verified_on=False
            )
        return super(
            StatutoryEmployerCompany,
            self.with_context(
                default_verification_state="draft",
                default_verified_by=False,
                default_verified_on=False,
            ),
        ).create(vals_list)

    def _invalidate_verification(self):
        self.reporting_scope_ids._invalidate_verification()
        return super(StatutoryEmployerCompany, self).write(
            {"verification_state": "draft", "verified_by": False, "verified_on": False}
        )

    def write(self, vals):
        protected = {"verification_state", "verified_by", "verified_on"}
        if protected & vals.keys():
            raise ValidationError(
                self.env._("Use the review action to change verification status.")
            )
        identity_fields = {
            "employer_id",
            "company_id",
            "branch_reference",
            "verification_evidence",
        }
        if identity_fields & vals.keys():
            self._invalidate_verification()
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_invalidate_verification(self):
        self.reporting_scope_ids._invalidate_verification()

    def action_verify(self):
        self.check_access("write")
        if any(mapping.employer_id.verification_state != "verified" for mapping in self):
            raise ValidationError(self.env._("Verify the legal employer first."))
        if any(not (mapping.verification_evidence or "").strip() for mapping in self):
            raise ValidationError(
                self.env._("Add company relationship evidence before verification.")
            )
        return super(StatutoryEmployerCompany, self).write(
            {
                "verification_state": "verified",
                "verified_by": self.env.user.id,
                "verified_on": fields.Datetime.now(),
            }
        )
