from datetime import timedelta

from odoo import api, fields, models


class BpjsKesOperationData(models.AbstractModel):
    _name = "l10n.id.bpjs.kes.operation.data"
    _description = "BPJS Kesehatan Operation Details"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
    )
    user_id = fields.Many2one(
        "res.users",
        string="Responsible",
        required=True,
        check_company=True,
        default=lambda self: self.env.user,
        ondelete="restrict",
        domain=[("share", "=", False)],
    )
    operation_type = fields.Selection(
        [
            ("employer_registration", "Employer Registration"),
            ("employer_update", "Employer Update"),
            ("participant_registration", "Participant Registration"),
            ("participant_change", "Participant Data Change"),
            ("wage_change", "Wage Change"),
        ],
        required=True,
    )
    employee_id = fields.Many2one(
        "hr.employee", check_company=True, ondelete="restrict", index=True,
    )
    participant_field = fields.Char(
        string="Participant Field",
        copy=False,
        help="Name the single participant field being changed in this operation.",
    )
    participant_value = fields.Text(
        string="New Participant Value",
        copy=False,
        help="Enter only the new value for this worker and participant field.",
    )
    wage = fields.Float(string="New Monthly Wage (IDR)", digits=(16, 0))
    effective_date = fields.Date(required=True)
    description = fields.Char(required=True)
    source_evidence = fields.Text(required=True)
    deadline = fields.Date(
        compute="_compute_deadline",
        store=True,
        index=True,
        help=(
            "Participation-data changes must be reported to BPJS Kesehatan "
            "within seven days from the worker's change date (Perpres 117/2026, "
            "Article 26(2))."
        ),
    )
    agency_reference = fields.Char(copy=False)
    portal_evidence = fields.Text(copy=False)
    state = fields.Selection(
        [
            ("preparation", "Preparation"),
            ("submitted", "Submitted"),
            ("validated", "Validated"),
            ("finalized", "Finalized"),
            ("rejected", "Rejected"),
        ],
        required=True,
        default="preparation",
        readonly=True,
        copy=False,
    )

    @api.depends("operation_type", "effective_date")
    def _compute_deadline(self):
        for operation in self:
            operation.deadline = False
            has_reporting_deadline = operation.operation_type in (
                "participant_change", "wage_change",
            )
            if has_reporting_deadline and operation.effective_date:
                operation.deadline = operation.effective_date + timedelta(days=7)
