from odoo import api, fields, models
from odoo.exceptions import UserError


class L10nIdBpjsKesParameterAudit(models.Model):
    _name = "l10n.id.bpjs.kes.parameter.audit"
    _description = "BPJS Kesehatan Statutory Parameter Change"
    _order = "changed_at desc, id desc"

    parameter_id = fields.Many2one(
        "l10n.id.bpjs.kes.parameter", required=True, ondelete="restrict", index=True
    )
    changed_by_id = fields.Many2one(
        "res.users", required=True, default=lambda self: self.env.user, readonly=True
    )
    changed_at = fields.Datetime(
        required=True, default=fields.Datetime.now, readonly=True
    )
    change_reason = fields.Char(required=True, readonly=True)
    employee_rate_before = fields.Float(readonly=True)
    employer_rate_before = fields.Float(readonly=True)
    additional_family_rate_before = fields.Float(readonly=True)
    wage_ceiling_before = fields.Monetary(readonly=True)
    employee_rate_after = fields.Float(readonly=True)
    employer_rate_after = fields.Float(readonly=True)
    additional_family_rate_after = fields.Float(readonly=True)
    wage_ceiling_after = fields.Monetary(readonly=True)
    currency_id = fields.Many2one(related="parameter_id.currency_id")

    def write(self, values):
        raise UserError(
            self.env._("BPJS Kesehatan parameter audit entries cannot be changed.")
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_audit_deletion(self):
        raise UserError(
            self.env._("BPJS Kesehatan parameter audit entries cannot be deleted.")
        )
