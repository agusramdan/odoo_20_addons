from odoo import api, models

from .bpjs_helpers import _bpjs_allowance_monthly_amount


class L10nIdPayrollFixedAllowance(models.Model):
    _inherit = "l10n.id.payroll.fixed.allowance"

    @api.depends(
        "amount_type",
        "amount",
        "percentage",
        "version_id.wage",
        "version_id.l10n_id_bpjs_kes_wage_frequency",
        "version_id.l10n_id_bpjs_kes_monthly_basic_wage",
        "version_id.l10n_id_bpjs_kes_monthly_wage_confirmed",
    )
    def _compute_monthly_amount(self):
        for allowance in self:
            allowance.monthly_amount = float(_bpjs_allowance_monthly_amount(allowance))

    @api.model_create_multi
    def create(self, vals_list):
        allowances = super().create(vals_list)
        allowances.version_id.write({"l10n_id_bpjs_kes_wage_reviewed": False})
        return allowances

    def write(self, values):
        versions = self.version_id
        if values.get("version_id"):
            versions |= self.env["hr.version"].browse(values["version_id"])
        result = super().write(values)
        if values:
            versions.write({"l10n_id_bpjs_kes_wage_reviewed": False})
        return result

    @api.ondelete(at_uninstall=False)
    def _invalidate_bpjs_review_on_delete(self):
        self.version_id.write({"l10n_id_bpjs_kes_wage_reviewed": False})
