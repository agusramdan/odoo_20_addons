from odoo import api, models
from odoo.exceptions import AccessError


class BpmpHistory(models.AbstractModel):
    _name = "l10n.id.bpmp.history"
    _description = "Immutable BPMP History"

    def write(self, vals):
        raise AccessError(self.env._("BPMP history cannot be modified."))

    @api.ondelete(at_uninstall=False)
    def _unlink_except_uninstall(self):
        raise AccessError(self.env._("BPMP history cannot be deleted."))
