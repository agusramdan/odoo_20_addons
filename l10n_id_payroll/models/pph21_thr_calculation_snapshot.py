from odoo import fields, models


class L10nIdPayrollPph21CalculationSnapshot(models.Model):
    _inherit = "l10n.id.payroll.pph21.calculation.snapshot"

    current_taxable_gross = fields.Monetary(currency_field="currency_id")
    same_period_prior_withholding_amount = fields.Monetary(
        currency_field="currency_id"
    )
    thr_source_values = fields.Json()
