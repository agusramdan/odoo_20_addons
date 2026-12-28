from odoo import fields, models


class L10nIdBpjsKesRefundClaim(models.Model):
    _name = "l10n.id.bpjs.kes.refund.claim"
    _description = "BPJS Kesehatan Full Refund Claim"

    original_payslip_id = fields.Many2one(
        "payroll.payslip", required=True, ondelete="restrict", index=True
    )
    refund_payslip_id = fields.Many2one(
        "payroll.payslip", ondelete="restrict", index=True
    )

    _one_full_refund_per_original = models.UniqueIndex(
        "(original_payslip_id)",
        "A BPJS Kesehatan contribution can be fully refunded only once.",
    )
    _one_original_per_refund = models.UniqueIndex(
        "(refund_payslip_id)",
        "A BPJS Kesehatan refund can reverse only one original contribution.",
    )
