from odoo import fields, models


class L10nIdBpjsKetActiveContribution(models.Model):
    _name = "l10n.id.bpjs.ket.active.contribution"
    _description = "Active BPJS Ketenagakerjaan Contribution Claim"

    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="restrict", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    contribution_month = fields.Date(required=True, index=True)
    payslip_id = fields.Many2one(
        "payroll.payslip", required=True, ondelete="restrict", index=True
    )

    _one_active_contribution_per_month = models.UniqueIndex(
        "(employee_id, company_id, contribution_month)",
        "An employee can have only one active BPJS Ketenagakerjaan contribution per "
        "company and month.",
    )
    _one_active_claim_per_payslip = models.UniqueIndex(
        "(payslip_id)",
        "A payslip can hold only one active BPJS Ketenagakerjaan contribution claim.",
    )
