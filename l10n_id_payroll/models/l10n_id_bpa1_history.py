from odoo import api, models
from odoo.exceptions import AccessError


class Bpa1History(models.AbstractModel):
    _name = "l10n.id.bpa1.history"
    _description = "Immutable BPA1 Export History"

    def write(self, vals):
        raise AccessError(self.env._("BPA1 history cannot be modified."))

    @api.ondelete(at_uninstall=False)
    def _unlink_except_uninstall(self):
        raise AccessError(self.env._("BPA1 history cannot be deleted."))
