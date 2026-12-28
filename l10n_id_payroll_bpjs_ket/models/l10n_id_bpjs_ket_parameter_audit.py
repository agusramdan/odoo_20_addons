from odoo import api, fields, models
from odoo.exceptions import UserError


class L10nIdBpjsKetParameterAudit(models.Model):
    _name = "l10n.id.bpjs.ket.parameter.audit"
    _description = "BPJS Ketenagakerjaan Statutory Parameter Change"
    _order = "changed_at desc, id desc"

    parameter_id = fields.Many2one(
        "l10n.id.bpjs.ket.parameter",
        required=True,
        ondelete="restrict",
        index=True,
    )
    changed_by_id = fields.Many2one("res.users", required=True, readonly=True)
    changed_at = fields.Datetime(required=True, readonly=True)
    change_reason = fields.Char(required=True, readonly=True)
    before_values = fields.Json(readonly=True)
    after_values = fields.Json(required=True, readonly=True)

    def write(self, values):
        raise UserError(
            self.env._(
                "BPJS Ketenagakerjaan parameter audit entries cannot be changed."
            )
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_audit_deletion(self):
        raise UserError(
            self.env._(
                "BPJS Ketenagakerjaan parameter audit entries cannot be deleted."
            )
        )
