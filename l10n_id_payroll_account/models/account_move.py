from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    l10n_id_bpjs_kes_payslip_id = fields.Many2one(
        "payroll.payslip",
        string="Payroll Payslip",
        ondelete="restrict",
        copy=False,
        index=True,
    )
    l10n_id_bpjs_kes_is_specific_move = fields.Boolean(
        string="BPJS Kesehatan Entry", copy=False, index=True
    )
    l10n_id_bpjs_kes_reversal_of_id = fields.Many2one(
        "account.move",
        string="BPJS Payroll Entry Reversed",
        ondelete="restrict",
        copy=False,
        index=True,
    )

    _one_bpjs_reversal_per_move = models.UniqueIndex(
        "(l10n_id_bpjs_kes_reversal_of_id)",
        "A BPJS payroll journal entry can have only one linked reversal.",
    )
