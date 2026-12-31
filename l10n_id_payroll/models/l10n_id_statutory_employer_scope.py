from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StatutoryEmployerScope(models.Model):
    _name = "l10n.id.statutory.employer.scope"
    _description = "Statutory Employer Program Reporting Scope"
    _inherit = ["mail.thread"]
    _rec_name = "name"
    _order = "employer_id, program, name, id"

    employer_id = fields.Many2one(
        "l10n.id.statutory.employer",
        required=True,
        ondelete="restrict",
        index=True,
        tracking=True,
    )
    program = fields.Selection(
        [
            ("bpjs_kes", "BPJS Kesehatan"),
            ("bpjs_ket", "BPJS Ketenagakerjaan"),
            ("thr", "THR Keagamaan"),
        ],
        required=True,
        index=True,
        tracking=True,
    )
    name = fields.Char(required=True, tracking=True)
    bpjs_kesehatan_account = fields.Char(
        string="Confirmed BPJS Kesehatan Employer Account", tracking=True
    )
    bpjs_ketenagakerjaan_npp = fields.Char(
        string="BPJS Ketenagakerjaan NPP", tracking=True
    )
    bpjs_ketenagakerjaan_division = fields.Char(
        string="BPJS Ketenagakerjaan Division", tracking=True
    )
    thr_employer_reference = fields.Char(
        string="THR Employer Relationship Reference", tracking=True
    )
    thr_continuity_evidence = fields.Text(
        string="THR Continuity Review Evidence",
        tracking=True,
        help=(
            "Reference HR-reviewed employer relationship and service-continuity "
            "evidence. Do not store religion here."
        ),
    )
    company_mapping_ids = fields.Many2many(
        "l10n.id.statutory.employer.company",
        "l10n_id_statutory_scope_company_rel",
        "scope_id",
        "company_mapping_id",
        string="Source Odoo Companies and Branches",
        tracking=True,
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
    assignment_ids = fields.One2many(
        "l10n.id.statutory.employer.assignment",
        "scope_id",
        string="Assigned Users",
        copy=False,
    )

    @api.constrains("name")
    def _check_name(self):
        if any(not (scope.name or "").strip() for scope in self):
            raise ValidationError(self.env._("Enter a reporting scope name."))

    @api.constrains(
        "program",
        "employer_id",
        "bpjs_kesehatan_account",
        "bpjs_ketenagakerjaan_npp",
        "bpjs_ketenagakerjaan_division",
        "thr_employer_reference",
        "thr_continuity_evidence",
        "company_mapping_ids",
        "verification_state",
        "verification_evidence",
        "verified_by",
        "verified_on",
    )
    def _check_verified_scope(self):
        for scope in self:
            if scope.verification_state != "verified":
                continue
            if scope.employer_id.verification_state != "verified":
                raise ValidationError(
                    self.env._("Verify the legal employer before its program scope.")
                )
            if not scope.company_mapping_ids or any(
                mapping.employer_id != scope.employer_id
                or mapping.verification_state != "verified"
                for mapping in scope.company_mapping_ids
            ):
                raise ValidationError(
                    self.env._(
                        "Verified scopes need reviewed company mappings for the same employer."
                    )
                )
            if scope.program == "bpjs_kes" and not (
                (scope.bpjs_kesehatan_account or "").strip()
            ):
                raise ValidationError(
                    self.env._("Enter the confirmed BPJS Kesehatan employer account.")
                )
            if scope.program == "bpjs_ket" and not (
                (scope.bpjs_ketenagakerjaan_npp or "").strip()
                and (scope.bpjs_ketenagakerjaan_division or "").strip()
            ):
                raise ValidationError(
                    self.env._("Enter the confirmed BPJS Ketenagakerjaan NPP and division.")
                )
            if scope.program == "thr" and not (
                (scope.thr_employer_reference or "").strip()
                and (scope.thr_continuity_evidence or "").strip()
            ):
                raise ValidationError(
                    self.env._(
                        "Enter the THR employer relationship and reviewed continuity evidence."
                    )
                )
            if not (
                (scope.verification_evidence or "").strip()
                and scope.verified_by
                and scope.verified_on
            ):
                raise ValidationError(
                    self.env._(
                        "A verified scope requires evidence, reviewer, and review time."
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if values.get("verification_state", "draft") != "draft":
                raise ValidationError(
                    self.env._("Create a program scope as unverified, then review it.")
                )
            if values.get("verified_by") or values.get("verified_on"):
                raise ValidationError(
                    self.env._("Review metadata is recorded by the verification action.")
                )
            values.update(
                verification_state="draft", verified_by=False, verified_on=False
            )
        return super(
            StatutoryEmployerScope,
            self.with_context(
                default_verification_state="draft",
                default_verified_by=False,
                default_verified_on=False,
            ),
        ).create(vals_list)

    def _invalidate_verification(self):
        self.assignment_ids.filtered("active").write({"active": False})
        return super(StatutoryEmployerScope, self).write(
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
            "program",
            "name",
            "bpjs_kesehatan_account",
            "bpjs_ketenagakerjaan_npp",
            "bpjs_ketenagakerjaan_division",
            "thr_employer_reference",
            "thr_continuity_evidence",
            "company_mapping_ids",
            "verification_evidence",
        }
        if identity_fields & vals.keys():
            self._invalidate_verification()
        return super().write(vals)

    def action_verify(self):
        self.check_access("write")
        return super(StatutoryEmployerScope, self).write(
            {
                "verification_state": "verified",
                "verified_by": self.env.user.id,
                "verified_on": fields.Datetime.now(),
            }
        )
