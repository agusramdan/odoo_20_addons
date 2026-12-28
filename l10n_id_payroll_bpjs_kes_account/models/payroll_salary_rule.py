from odoo import models
from odoo.exceptions import UserError


class PayrollSalaryRule(models.Model):
    _inherit = "payroll.salary.rule"

    def write(self, values):
        if (
            {"account_debit", "account_credit"}.intersection(values)
            and any(rule.l10n_id_bpjs_kes_result_kind for rule in self)
            and (values.get("account_debit") or values.get("account_credit"))
        ):
            raise UserError(
                self.env._(
                    "Configure BPJS accounts on the company instead of directly on a "
                    "BPJS salary rule."
                )
            )
        return super().write(values)
