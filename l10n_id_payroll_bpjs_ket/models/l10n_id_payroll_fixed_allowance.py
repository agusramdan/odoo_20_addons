from odoo import api, models


class L10nIdPayrollFixedAllowance(models.Model):
    _inherit = "l10n.id.payroll.fixed.allowance"

    @api.model_create_multi
    def create(self, vals_list):
        allowances = super().create(vals_list)
        allowances.version_id.write(
            {
                "l10n_id_bpjs_ket_wage_reviewed": False,
                "l10n_id_bpjs_ket_no_fixed_allowances_confirmed": False,
            }
        )
        return allowances

    def write(self, values):
        versions = self.version_id
        if values.get("version_id"):
            versions |= self.env["hr.version"].browse(values["version_id"])
        result = super().write(values)
        if values:
            versions.write(
                {
                    "l10n_id_bpjs_ket_wage_reviewed": False,
                    "l10n_id_bpjs_ket_no_fixed_allowances_confirmed": False,
                }
            )
        return result

    def unlink(self):
        versions = self.version_id
        result = super().unlink()
        versions.write(
            {
                "l10n_id_bpjs_ket_wage_reviewed": False,
                "l10n_id_bpjs_ket_no_fixed_allowances_confirmed": False,
            }
        )
        return result
