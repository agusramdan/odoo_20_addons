from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StatutoryEmployerAssignment(models.Model):
    _name = "l10n.id.statutory.employer.assignment"
    _description = "Statutory Reporting User Assignment"
    _inherit = ["mail.thread"]
    _rec_name = "user_id"
    _order = "scope_id, user_id, id"

    _scope_user_unique = models.Constraint(
        "unique(scope_id, user_id)",
        "A user can have only one assignment per statutory reporting scope.",
    )

    scope_id = fields.Many2one(
        "l10n.id.statutory.employer.scope",
        required=True,
        ondelete="restrict",
        index=True,
        tracking=True,
    )
    user_id = fields.Many2one(
        "res.users",
        required=True,
        ondelete="restrict",
        index=True,
        domain=[("share", "=", False)],
        tracking=True,
    )
    active = fields.Boolean(default=True, tracking=True)
    evidence = fields.Text(tracking=True)

    @api.constrains("scope_id", "user_id", "active", "evidence")
    def _check_assignment(self):
        for assignment in self:
            if not assignment.active:
                continue
            if assignment.scope_id.verification_state != "verified":
                raise ValidationError(
                    self.env._("Assign users only to a verified statutory reporting scope.")
                )
            if assignment.user_id.share or not assignment.user_id.has_group(
                "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
            ):
                raise ValidationError(
                    self.env._("Assign an internal user with the Statutory Reporting User role.")
                )
            if not (assignment.evidence or "").strip():
                raise ValidationError(
                    self.env._("Record evidence for each statutory user assignment.")
                )
