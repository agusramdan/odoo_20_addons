from odoo import fields, models


class L10nIdPayrollThrEvent(models.Model):
    _name = "l10n.id.payroll.thr.event"
    _description = "Indonesian Religious Holiday Occurrence"
    _order = "event_date desc, id desc"

    name = fields.Char(required=True, index=True)
    event_date = fields.Date(required=True, index=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
        ondelete="restrict",
    )

    _unique_company_occurrence = models.UniqueIndex(
        "(company_id, name, event_date)",
        "A company can only have one record for a named holiday on an occurrence date.",
    )
