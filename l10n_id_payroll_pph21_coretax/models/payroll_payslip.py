from odoo import models


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    def _l10n_id_pph21_snapshot_values(self, values):
        vals = super()._l10n_id_pph21_snapshot_values(values)
        vals["bpmp_position"] = self.contract_id.job_id.name
        return vals
