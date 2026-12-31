from odoo import fields, models


class L10nIdPayrollPph21WeeklyCalculationSnapshot(models.Model):
    _inherit = "l10n.id.payroll.pph21.calculation.snapshot"

    workdays = fields.Integer(readonly=True)
    average_daily_gross = fields.Monetary(
        string="Average Daily Gross",
        currency_field="currency_id",
        readonly=True,
    )
